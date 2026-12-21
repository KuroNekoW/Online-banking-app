from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from uuid import UUID, uuid4

from fastapi import HTTPException
from sqlalchemy import func

from app.db.models import OtpChallenge, OtpStatus, Transaction, TransactionEntry, Transfer, TransferStatus, User
from app.db.session import SessionLocal
from app.schemas.banking import OtpCode
from app.api.transfers import authenticate_transfer


def test_internal_transfer_is_idempotent_balanced_and_updates_balances(client, customers, db, fake_otp):
    payload = {
        "source_account_id": str(customers["alice_account"].id),
        "destination_account_number": customers["bob_account"].account_number,
        "amount": "250", "description": "Lunch", "idempotency_key": str(uuid4()),
    }
    created = client.post("/transfers", headers=customers["alice_headers"], json=payload)
    assert created.status_code == 201, created.text
    duplicate = client.post("/transfers", headers=customers["alice_headers"], json=payload)
    assert duplicate.status_code == 201
    assert duplicate.json()["id"] == created.json()["id"]
    transfer_id = created.json()["id"]
    confirmed = client.post(f"/transfers/{transfer_id}/confirm", headers=customers["alice_headers"])
    assert confirmed.status_code == 200, confirmed.text
    completed = client.post(f"/transfers/{transfer_id}/authenticate", headers=customers["alice_headers"], json={"code": fake_otp["alice@example.com"]})
    assert completed.status_code == 200, completed.text
    assert completed.json()["status"] == "completed"
    alice = client.get(f"/accounts/{customers['alice_account'].id}/balance", headers=customers["alice_headers"]).json()
    bob = client.get(f"/accounts/{customers['bob_account'].id}/balance", headers=customers["bob_headers"]).json()
    assert Decimal(alice["balance"]) == Decimal("750")
    assert Decimal(bob["balance"]) == Decimal("250")
    transfer = db.get(Transfer, transfer_id)
    assert db.query(Transfer).filter_by(id=transfer.id, status=TransferStatus.completed).count() == 1
    ledger_sum = db.query(func.sum(TransactionEntry.amount)).join(Transaction).filter(Transaction.transfer_id == transfer.id).scalar()
    assert ledger_sum == Decimal("0")


def test_transfer_rejects_insufficient_balance(client, customers):
    response = client.post("/transfers", headers=customers["alice_headers"], json={
        "source_account_id": str(customers["alice_account"].id),
        "destination_account_number": customers["bob_account"].account_number,
        "amount": "1001", "idempotency_key": str(uuid4()),
    })
    assert response.status_code == 400


def test_idempotency_key_reuse_with_changed_amount_is_conflict(client, customers):
    key = str(uuid4())
    payload = {
        "source_account_id": str(customers["alice_account"].id),
        "destination_account_number": customers["bob_account"].account_number,
        "amount": "100",
        "idempotency_key": key,
    }
    first = client.post("/transfers", headers=customers["alice_headers"], json=payload)
    changed = client.post(
        "/transfers",
        headers=customers["alice_headers"],
        json={**payload, "amount": "101"},
    )

    assert first.status_code == 201, first.text
    assert changed.status_code == 409


def test_internal_transfer_rejects_unknown_destination(client, customers):
    response = client.post("/transfers", headers=customers["alice_headers"], json={
        "source_account_id": str(customers["alice_account"].id),
        "destination_account_number": "100000000099",
        "amount": "10",
        "idempotency_key": str(uuid4()),
    })

    assert response.status_code == 404


def test_transfer_rejects_amount_above_documented_limit(client, customers):
    response = client.post("/transfers", headers=customers["alice_headers"], json={
        "source_account_id": str(customers["alice_account"].id),
        "destination_account_number": customers["bob_account"].account_number,
        "amount": "50000000.0001",
        "idempotency_key": str(uuid4()),
    })

    assert response.status_code == 422


def test_transfer_otp_locks_challenge_after_five_wrong_codes(client, customers, fake_otp, db):
    created = client.post("/transfers", headers=customers["alice_headers"], json={
        "source_account_id": str(customers["alice_account"].id),
        "destination_account_number": customers["bob_account"].account_number,
        "amount": "10",
        "idempotency_key": str(uuid4()),
    })
    transfer_id = created.json()["id"]
    confirmed = client.post(f"/transfers/{transfer_id}/confirm", headers=customers["alice_headers"])
    challenge_id = confirmed.json()["challenge_id"]
    valid_code = fake_otp["alice@example.com"]
    invalid_code = "000000" if valid_code != "000000" else "000001"

    for _ in range(5):
        response = client.post(
            f"/transfers/{transfer_id}/authenticate",
            headers=customers["alice_headers"],
            json={"code": invalid_code},
        )
        assert response.status_code == 400

    challenge = db.get(OtpChallenge, challenge_id)
    assert challenge.attempt_count == 5
    assert challenge.status == OtpStatus.rejected
    rejected = client.post(
        f"/transfers/{transfer_id}/authenticate",
        headers=customers["alice_headers"],
        json={"code": valid_code},
    )
    assert rejected.status_code == 400


def test_expired_transfer_otp_is_rejected(client, customers, fake_otp, db):
    created = client.post("/transfers", headers=customers["alice_headers"], json={
        "source_account_id": str(customers["alice_account"].id),
        "destination_account_number": customers["bob_account"].account_number,
        "amount": "10",
        "idempotency_key": str(uuid4()),
    })
    transfer_id = created.json()["id"]
    confirmed = client.post(f"/transfers/{transfer_id}/confirm", headers=customers["alice_headers"])
    challenge = db.get(OtpChallenge, UUID(confirmed.json()["challenge_id"]))
    challenge.expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
    db.commit()

    response = client.post(
        f"/transfers/{transfer_id}/authenticate",
        headers=customers["alice_headers"],
        json={"code": fake_otp["alice@example.com"]},
    )

    assert response.status_code == 400
    db.refresh(challenge)
    assert challenge.status == OtpStatus.expired


def test_transfer_authentication_rolls_back_partial_ledger_on_failure(
    client, customers, fake_otp, monkeypatch, db
):
    created = client.post("/transfers", headers=customers["alice_headers"], json={
        "source_account_id": str(customers["alice_account"].id),
        "destination_account_number": customers["bob_account"].account_number,
        "amount": "100",
        "idempotency_key": str(uuid4()),
    })
    transfer_id = created.json()["id"]
    client.post(f"/transfers/{transfer_id}/confirm", headers=customers["alice_headers"])
    user = db.get(User, customers["alice"].id)
    original_flush = db.flush
    flush_count = 0

    def fail_while_flushing_entries(*args, **kwargs):
        nonlocal flush_count
        flush_count += 1
        if flush_count == 3:
            raise RuntimeError("simulated database failure before commit")
        return original_flush(*args, **kwargs)

    monkeypatch.setattr(db, "flush", fail_while_flushing_entries)
    try:
        authenticate_transfer(
            UUID(transfer_id),
            OtpCode(code=fake_otp["alice@example.com"]),
            user,
            db,
        )
        raise AssertionError("expected simulated failure")
    except RuntimeError as error:
        assert "simulated database failure" in str(error)
    finally:
        monkeypatch.setattr(db, "flush", original_flush)
        db.rollback()

    transfer = db.get(Transfer, UUID(transfer_id))
    ledger_count = db.query(Transaction).filter(Transaction.transfer_id == transfer.id).count()
    alice_balance = client.get(
        f"/accounts/{customers['alice_account'].id}/balance",
        headers=customers["alice_headers"],
    ).json()["balance"]
    assert transfer.status == TransferStatus.pending_authentication
    assert ledger_count == 0
    assert Decimal(alice_balance) == Decimal("1000")


def test_concurrent_transfers_cannot_spend_same_balance_twice(
    client, customers, fake_otp, monkeypatch, db
):
    transfer_ids = []
    for amount in ("700", "500"):
        created = client.post("/transfers", headers=customers["alice_headers"], json={
            "source_account_id": str(customers["alice_account"].id),
            "destination_account_number": customers["bob_account"].account_number,
            "amount": amount,
            "idempotency_key": str(uuid4()),
        })
        assert created.status_code == 201, created.text
        transfer_id = created.json()["id"]
        confirmed = client.post(
            f"/transfers/{transfer_id}/confirm", headers=customers["alice_headers"]
        )
        assert confirmed.status_code == 200, confirmed.text
        transfer_ids.append(transfer_id)

    # OTP delivery is outside this concurrency test; both challenges are treated as valid.
    monkeypatch.setattr(
        "app.api.transfers.verify_otp",
        lambda session, challenge_id, code, purpose: session.get(OtpChallenge, challenge_id),
    )

    def authenticate(transfer_id):
        session = SessionLocal()
        try:
            user = session.get(User, customers["alice"].id)
            authenticate_transfer(
                UUID(transfer_id), OtpCode(code="123456"), user, session
            )
            return 200
        except HTTPException as error:
            return error.status_code
        finally:
            session.close()

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(authenticate, transfer_ids))

    assert sorted(results) == [200, 400]
    db.expire_all()
    completed = db.query(Transfer).filter(
        Transfer.id.in_([UUID(item) for item in transfer_ids]),
        Transfer.status == TransferStatus.completed,
    ).one()
    balance = client.get(
        f"/accounts/{customers['alice_account'].id}/balance",
        headers=customers["alice_headers"],
    ).json()["balance"]
    assert Decimal(balance) == Decimal("1000") - completed.amount

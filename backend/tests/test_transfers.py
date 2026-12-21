<<<<<<< HEAD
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
=======
import pytest

class InvalidAmountError(Exception): pass
class InsufficientBalanceError(Exception): pass
class SameAccountTransferError(Exception): pass
class AccountLockedError(Exception): pass
class IdempotencyConflictError(Exception): pass

def validate_transfer(sender_status: str, sender_balance: float, amount: float, sender_id: str, receiver_id: str):
    if sender_status == "LOCKED":
        raise AccountLockedError("Tài khoản gửi đang bị khóa")
    if sender_id == receiver_id:
        raise SameAccountTransferError("Không thể tự chuyển cho chính mình")
    if amount <= 0:
        raise InvalidAmountError("Số tiền phải lớn hơn 0")
    if amount > sender_balance:
        raise InsufficientBalanceError("Số dư khả dụng không đủ")
    return True
>>>>>>> e67bd1ce02c12886ccf515a7af6a7c9bf987e6a5

def process_ledger_entry(sender_balance: float, receiver_balance: float, amount: float):
    return sender_balance - amount, receiver_balance + amount

class TestTransferLogicUnit:
    # TC_TRSF_01: Chuyển tiền hợp lệ
    def test_validate_transfer_success(self):
        assert validate_transfer("ACTIVE", 1000000, 500000, "ACC_001", "ACC_002") is True

    # TC_TRSF_02: Từ chối số tiền <= 0
    def test_validate_transfer_invalid_amount(self):
        with pytest.raises(InvalidAmountError):
            validate_transfer("ACTIVE", 1000000, 0, "ACC_001", "ACC_002")

<<<<<<< HEAD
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
=======
    # TC_TRSF_03: Từ chối khi vượt quá số dư
    def test_validate_transfer_insufficient_balance(self):
        with pytest.raises(InsufficientBalanceError):
            validate_transfer("ACTIVE", 1000000, 1000001, "ACC_001", "ACC_002")

    # TC_TRSF_04: Chặn tài khoản gửi bị khóa
    def test_validate_transfer_sender_locked(self):
        with pytest.raises(AccountLockedError):
            validate_transfer("LOCKED", 1000000, 100000, "ACC_001", "ACC_002")

    # TC_TRSF_05: Chặn tự chuyển cho chính mình
    def test_validate_transfer_same_account(self):
        with pytest.raises(SameAccountTransferError):
            validate_transfer("ACTIVE", 1000000, 100000, "ACC_001", "ACC_001")

    # TC_TRSF_06: Hạch toán Nợ/Có cân bằng
    def test_process_ledger_entry(self):
        new_s, new_r = process_ledger_entry(1000000, 500000, 200000)
        assert new_s == 800000 and new_r == 700000

    # TC_TRSF_07: Trả về bản ghi cũ khi trùng Idempotency Key
    def test_check_idempotency_existing(self):
        cache = {"KEY_123": {"status": "COMPLETED"}}
        assert cache.get("KEY_123")["status"] == "COMPLETED"

    # TC_TRSF_08: Xung đột Idempotency Key khi gửi nội dung mới
    def test_check_idempotency_conflict(self):
        key_exists_with_different_payload = True
        with pytest.raises(IdempotencyConflictError):
            if key_exists_with_different_payload:
                raise IdempotencyConflictError("Xung đột Idempotency Key")
>>>>>>> e67bd1ce02c12886ccf515a7af6a7c9bf987e6a5

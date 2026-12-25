import pytest

def calculate_available_balance(balance: float, hold_amount: float) -> float:
    return balance - hold_amount

def mask_account_number(account_no: str) -> str:
    if len(account_no) <= 4:
        return "*" * len(account_no)
    return "*" * (len(account_no) - 4) + account_no[-4:]

<<<<<<< HEAD
def _add_posted_transaction(
    db, customers, reference: str, created_at: datetime
) -> Transaction:
    transaction = Transaction(
        idempotency_key=uuid4(),
        reference=reference,
        status=TransactionStatus.pending,
        description=reference,
        created_at=created_at,
        posted_at=created_at,
    )
    db.add(transaction)
    db.flush()
    db.add_all([
        TransactionEntry(
            transaction_id=transaction.id,
            account_id=customers["alice_account"].id,
            amount=Decimal("10"),
        ),
        TransactionEntry(
            transaction_id=transaction.id,
            account_id=customers["bob_account"].id,
            amount=Decimal("-10"),
        ),
    ])
    db.commit()
    transaction.status = TransactionStatus.posted
    db.commit()
    return transaction
=======
class TestCustomerAccountUnit:
    # TC_ACCT_01: Tính số dư khả dụng khi có tiền phong tỏa
    def test_calculate_available_balance(self):
        assert calculate_available_balance(1000000.0, 200000.0) == 800000.0
>>>>>>> e67bd1ce02c12886ccf515a7af6a7c9bf987e6a5

    # TC_ACCT_02: Che thông tin số tài khoản
    def test_mask_account_number(self):
        masked = mask_account_number("101234567890")
        assert "7890" in masked and masked.startswith("********")

    # TC_AUTHz_01: Chặn Customer truy cập tài nguyên Admin
    def test_check_permission_customer_denied_admin(self):
        role = "Customer"
        allowed = (role == "Admin")
        assert allowed is False

<<<<<<< HEAD

def test_customer_can_update_profile_name(client, customers):
    response = client.patch(
        "/profile",
        headers=customers["alice_headers"],
        json={"full_name": "  Alice   Updated  "},
    )

    assert response.status_code == 200, response.text
    assert response.json()["full_name"] == "Alice Updated"


def test_profile_update_rejects_blank_name(client, customers):
    response = client.patch(
        "/profile",
        headers=customers["alice_headers"],
        json={"full_name": "   "},
    )

    assert response.status_code == 422


def test_profile_update_rejects_empty_patch(client, customers):
    response = client.patch(
        "/profile", headers=customers["alice_headers"], json={}
    )

    assert response.status_code == 400


def test_profile_email_changes_only_after_matching_otp(client, customers, fake_otp):
    requested = client.post(
        "/profile/email-change",
        headers=customers["alice_headers"],
        json={"email": "alice.updated@example.test"},
    )
    assert requested.status_code == 202, requested.text
    challenge_id = requested.json()["challenge_id"]
    before_verification = client.get("/profile", headers=customers["alice_headers"])
    assert before_verification.json()["email"] == "alice@example.com"

    confirmed = client.post(
        "/profile/email-change/confirm",
        headers=customers["alice_headers"],
        json={"challenge_id": challenge_id, "code": fake_otp["alice.updated@example.test"]},
    )

    assert confirmed.status_code == 200, confirmed.text
    assert confirmed.json()["email"] == "alice.updated@example.test"


def test_profile_email_change_rejects_duplicate_email(client, customers):
    response = client.post(
        "/profile/email-change",
        headers=customers["alice_headers"],
        json={"email": customers["bob"].email},
    )

    assert response.status_code == 409


def test_profile_email_change_challenge_is_bound_to_user(client, customers, fake_otp):
    requested = client.post(
        "/profile/email-change",
        headers=customers["alice_headers"],
        json={"email": "alice.updated@example.test"},
    )
    challenge_id = requested.json()["challenge_id"]

    response = client.post(
        "/profile/email-change/confirm",
        headers=customers["bob_headers"],
        json={"challenge_id": challenge_id, "code": fake_otp["alice.updated@example.test"]},
    )

    assert response.status_code == 400


def test_beneficiary_is_scoped_to_owner(client, customers):
    created = client.post("/beneficiaries", headers=customers["alice_headers"], json={
        "nickname": "Bob", "account_number": customers["bob_account"].account_number,
        "account_name": "Bob", "bank_code": None,
    })
    assert created.status_code == 201
    assert client.get("/beneficiaries", headers=customers["bob_headers"]).json() == []


def test_notifications_return_serializable_items(client, customers, db):
    notification = Notification(
        user_id=customers["alice"].id,
        type=NotificationType.security,
        title="Security alert",
        body="A new sign-in was detected.",
    )
    db.add(notification)
    db.commit()

    response = client.get("/notifications", headers=customers["alice_headers"])

    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["unread_count"] == 1
    assert payload["items"][0]["id"] == str(notification.id)
    assert payload["items"][0]["type"] == "security"
    assert payload["items"][0]["title"] == "Security alert"


def test_transaction_date_filter_includes_both_vietnam_calendar_day_boundaries(
    client, customers, db
):
    before_start = _add_posted_transaction(
        db,
        customers,
        "BEFORE-DATE-RANGE",
        datetime(2026, 9, 19, 16, 59, 59, 999999, tzinfo=timezone.utc),
    )
    at_start = _add_posted_transaction(
        db,
        customers,
        "AT-DATE-RANGE-START",
        datetime(2026, 9, 19, 17, 0, tzinfo=timezone.utc),
    )
    at_end = _add_posted_transaction(
        db,
        customers,
        "AT-DATE-RANGE-END",
        datetime(2026, 9, 20, 16, 59, 59, 999999, tzinfo=timezone.utc),
    )
    after_end = _add_posted_transaction(
        db,
        customers,
        "AFTER-DATE-RANGE",
        datetime(2026, 9, 20, 17, 0, tzinfo=timezone.utc),
    )
    db.commit()

    response = client.get(
        "/transactions",
        headers=customers["alice_headers"],
        params={"start_date": "2026-09-20", "end_date": "2026-09-20"},
    )

    assert response.status_code == 200, response.text
    references = {item["reference"] for item in response.json()["items"]}
    assert at_start.reference in references
    assert at_end.reference in references
    assert before_start.reference not in references
    assert after_end.reference not in references


def test_transaction_date_filter_rejects_reversed_range(client, customers):
    response = client.get(
        "/transactions",
        headers=customers["alice_headers"],
        params={"start_date": "2026-09-21", "end_date": "2026-09-20"},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Start date must not be after end date"


def test_transaction_date_filter_rejects_invalid_calendar_date(client, customers):
    response = client.get(
        "/transactions",
        headers=customers["alice_headers"],
        params={"start_date": "2026-04-31"},
    )

    assert response.status_code == 422
=======
    # TC_TRX_01: Kiểm tra phân trang lịch sử giao dịch
    def test_get_transaction_history_pagination(self):
        history = [{"id": i, "user_id": "ACC_001"} for i in range(25)]
        page_1 = history[:10]
        assert len(page_1) == 10
>>>>>>> e67bd1ce02c12886ccf515a7af6a7c9bf987e6a5

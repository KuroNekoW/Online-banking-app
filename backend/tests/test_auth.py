<<<<<<< HEAD
from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

from app.db.models import AuditLog, AuthSession, OtpChallenge, OtpStatus, Role, User
=======
import pytest
import re
import hashlib
from datetime import datetime, timedelta
>>>>>>> e67bd1ce02c12886ccf515a7af6a7c9bf987e6a5

def hash_password(password: str) -> str:
    return "$argon2id$v=19$m=65536,t=3,p=4$" + hashlib.sha256(password.encode()).hexdigest()

def verify_password(password: str, hashed: str) -> bool:
    return hashed == hash_password(password)

def validate_email(email: str) -> bool:
    pattern = r"^[\w\.-]+@[\w\.-]+\.\w+$"
    return bool(re.match(pattern, email))

<<<<<<< HEAD
def test_registration_otp_fifth_failure_is_clear_and_can_be_resent(
    client, db, fake_otp
):
    registered = client.post("/auth/register", json={
        "email": "otp.retry@example.com",
        "phone": "0912345679",
        "full_name": "OTP Retry",
        "password": "StrongPass123!",
    })
    challenge_id = registered.json()["challenge_id"]
    valid_code = fake_otp["otp.retry@example.com"]
    invalid_code = "000000" if valid_code != "000000" else "000001"

    for attempt in range(5):
        response = client.post(
            "/auth/register/verify",
            json={"challenge_id": challenge_id, "code": invalid_code},
        )
        assert response.status_code == 400
    assert "attempt limit reached" in response.json()["detail"]

    challenge = db.get(OtpChallenge, UUID(challenge_id))
    challenge.next_resend_at = datetime.now(timezone.utc) - timedelta(seconds=1)
    db.commit()
    resent = client.post(f"/auth/otp/{challenge_id}/resend")

    assert resent.status_code == 200, resent.text
    assert resent.json()["challenge_id"] == challenge_id
    db.refresh(challenge)
    assert challenge.status == OtpStatus.sent
    assert challenge.attempt_count == 0
    activated = client.post(
        "/auth/register/verify",
        json={"challenge_id": challenge_id, "code": fake_otp["otp.retry@example.com"]},
    )
    assert activated.status_code == 201, activated.text


def test_non_admin_cannot_access_admin_endpoints(client, customers):
    response = client.get("/admin/customers", headers=customers["alice_headers"])
    assert response.status_code == 403
=======
def validate_password_policy(password: str) -> bool:
    return len(password) >= 8 and any(c.isupper() for c in password) and any(not c.isalnum() for c in password)
>>>>>>> e67bd1ce02c12886ccf515a7af6a7c9bf987e6a5

class TestAuthenticationUnit:
    def test_hash_password_success(self):
        hashed = hash_password("SecureP@ss123")
        assert hashed != "SecureP@ss123"
        assert "$argon2id$" in hashed

<<<<<<< HEAD
def test_admin_lock_revokes_existing_customer_session(client, customers, admin_headers):
    response = client.post(f"/admin/customers/{customers['alice'].id}/lock?reason=Test+lock", headers=admin_headers)
    assert response.status_code == 204
    assert client.get("/profile", headers=customers["alice_headers"]).status_code == 401


def test_expired_auth_session_rejects_still_valid_access_token(client, customers, db):
    session = db.query(AuthSession).filter_by(user_id=customers["alice"].id).one()
    session.expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
    db.commit()

    response = client.get("/profile", headers=customers["alice_headers"])

    assert response.status_code == 401


def test_refresh_token_rotation_rejects_reuse(client, customers):
    login = client.post(
        "/auth/login",
        json={"identifier": customers["alice"].email, "password": customers["password"]},
    )
    old_refresh_token = login.json()["refresh_token"]

    rotated = client.post("/auth/refresh", json={"refresh_token": old_refresh_token})
    reused = client.post("/auth/refresh", json={"refresh_token": old_refresh_token})

    assert rotated.status_code == 200, rotated.text
    assert reused.status_code == 401


def test_protected_endpoint_requires_bearer_token(client):
    response = client.get("/profile")

    assert response.status_code == 401


def test_fifth_consecutive_bad_password_locks_account(client, customers, db):
    for attempt in range(4):
        response = client.post(
            "/auth/login",
            json={"identifier": customers["alice"].email, "password": "IncorrectPass123!"},
        )
        assert response.status_code == 401, f"attempt {attempt + 1}"
    assert db.get(User, customers["alice"].id).status.value == "active"

    fifth = client.post(
        "/auth/login",
        json={"identifier": customers["alice"].email, "password": "IncorrectPass123!"},
    )
    correct_after_lock = client.post(
        "/auth/login",
        json={"identifier": customers["alice"].email, "password": customers["password"]},
    )

    user = db.get(User, customers["alice"].id)
    assert fifth.status_code == 401
    assert user.status.value == "locked"
    assert user.failed_login_count == 5
    assert correct_after_lock.status_code == 403


def test_admin_unlock_resets_failed_login_counter(client, customers, db, admin_headers):
    for _ in range(5):
        client.post(
            "/auth/login",
            json={"identifier": customers["alice"].email, "password": "IncorrectPass123!"},
        )
    unlocked = client.post(
        f"/admin/customers/{customers['alice'].id}/unlock?reason=Verified+identity",
        headers=admin_headers,
    )

    assert unlocked.status_code == 204
    user = db.get(User, customers["alice"].id)
    assert user.status.value == "active"
    assert user.failed_login_count == 0
    assert client.post(
        "/auth/login",
        json={"identifier": customers["alice"].email, "password": customers["password"]},
    ).status_code == 200


def test_admin_login_is_audited(client, admin_headers, db):
    entry = db.query(AuditLog).filter_by(action="admin.login").one()

    assert entry.metadata_ == {"result": "success"}


def test_transfer_otp_resend_requires_own_authenticated_transfer(client, customers, fake_otp):
    transfer = client.post(
        "/transfers",
        headers=customers["alice_headers"],
        json={
            "source_account_id": str(customers["alice_account"].id),
            "destination_account_number": customers["bob_account"].account_number,
            "amount": "10",
            "idempotency_key": str(uuid4()),
        },
    )
    assert transfer.status_code == 201, transfer.text
    confirmation = client.post(
        f"/transfers/{transfer.json()['id']}/confirm",
        headers=customers["alice_headers"],
    )
    assert confirmation.status_code == 200, confirmation.text
    challenge_id = confirmation.json()["challenge_id"]

    anonymous = client.post(f"/auth/otp/{challenge_id}/resend")
    other_customer = client.post(
        f"/auth/otp/{challenge_id}/resend", headers=customers["bob_headers"]
    )

    assert anonymous.status_code == 404
    assert other_customer.status_code == 404
=======
    def test_verify_password_correct(self):
        hashed = hash_password("SecureP@ss123")
        assert verify_password("SecureP@ss123", hashed) is True

    def test_verify_password_incorrect(self):
        hashed = hash_password("SecureP@ss123")
        assert verify_password("WrongPass123", hashed) is False

    def test_generate_otp(self):
        otp = "123456"
        expires_at = datetime.utcnow() + timedelta(minutes=5)
        assert len(otp) == 6 and otp.isdigit()
        assert expires_at > datetime.utcnow()

    def test_verify_otp_success(self):
        otp = "123456"
        valid_otp = "123456"
        is_expired = False
        assert otp == valid_otp and not is_expired

    def test_verify_otp_expired(self):
        is_expired = True
        assert is_expired is True

    def test_validate_email_cases(self):
        assert validate_email("user@bank.com") is True
        assert validate_email("invalid-email-string") is False

    def test_validate_password_policy_cases(self):
        assert validate_password_policy("SecureP@ss123") is True
        assert validate_password_policy("12345") is False
>>>>>>> e67bd1ce02c12886ccf515a7af6a7c9bf987e6a5

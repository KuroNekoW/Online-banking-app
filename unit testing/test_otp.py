from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock, patch
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.db.models import OtpPurpose, OtpStatus, RegistrationRequest, Transfer, User
from app.services.otp import create_otp, mask_destination, resend_otp, verify_otp


class TestMaskDestination:
    @pytest.mark.parametrize(
        ("value", "expected"),
        [
            ("alice@example.com", "*" * 13 + ".com"),
            ("0901234567", "******4567"),
            ("1234", "1234"),
        ],
    )
    def test_mask_destination(self, value, expected):
        assert mask_destination(value) == expected


class TestCreateOtp:
    def test_create_otp_builds_challenge_and_delivers_code(self):
        db = MagicMock()

        with (
            patch("app.services.otp.secrets.randbelow", return_value=123456),
            patch("app.services.otp.hash_password", return_value="otp-hash"),
            patch("app.services.otp.deliver_otp") as deliver,
        ):
            challenge = create_otp(
                db,
                OtpPurpose.transfer_authentication,
                "alice@example.com",
                user_id=uuid4(),
            )

        assert challenge.purpose == OtpPurpose.transfer_authentication
        assert challenge.status == OtpStatus.sent
        assert challenge.destination_masked == "*" * 13 + ".com"
        assert challenge.code_hash == "otp-hash"
        assert challenge.send_count == 1
        db.add.assert_called_once_with(challenge)
        db.flush.assert_called_once()
        deliver.assert_called_once_with("alice@example.com", "123456")


class TestVerifyOtp:
    def challenge(self, **overrides):
        values = {
            "purpose": OtpPurpose.transfer_authentication,
            "status": OtpStatus.sent,
            "attempt_count": 0,
            "max_attempts": 5,
            "code_hash": "hash",
            "expires_at": datetime.now(timezone.utc) + timedelta(minutes=5),
        }
        values.update(overrides)
        return MagicMock(**values)

    def test_verify_otp_accepts_correct_code(self):
        challenge = self.challenge()
        db = MagicMock()
        db.get.return_value = challenge

        with patch("app.services.otp.verify_password", return_value=True):
            result = verify_otp(db, uuid4(), "123456", OtpPurpose.transfer_authentication)

        assert result.status == OtpStatus.verified
        assert challenge.verified_at is not None
        db.flush.assert_called_once()

    def test_verify_otp_rejects_wrong_code_and_increments_attempts(self):
        challenge = self.challenge()
        db = MagicMock()
        db.get.return_value = challenge

        with patch("app.services.otp.verify_password", return_value=False):
            with pytest.raises(HTTPException):
                verify_otp(db, uuid4(), "000000", OtpPurpose.transfer_authentication)

        assert challenge.attempt_count == 1
        db.commit.assert_called_once()

    def test_verify_otp_reaches_attempt_limit(self):
        challenge = self.challenge(attempt_count=4)
        db = MagicMock()
        db.get.return_value = challenge

        with patch("app.services.otp.verify_password", return_value=False):
            with pytest.raises(HTTPException) as error:
                verify_otp(db, uuid4(), "000000", OtpPurpose.transfer_authentication)

        assert challenge.status == OtpStatus.rejected
        assert "attempt limit reached" in error.value.detail

    def test_verify_otp_rejects_expired_challenge(self):
        challenge = self.challenge(expires_at=datetime.now(timezone.utc) - timedelta(seconds=1))
        db = MagicMock()
        db.get.return_value = challenge

        with pytest.raises(HTTPException):
            verify_otp(db, uuid4(), "123456", OtpPurpose.transfer_authentication)

        assert challenge.status == OtpStatus.expired
        db.commit.assert_called_once()

    def test_verify_otp_rejects_wrong_purpose(self):
        db = MagicMock()
        db.get.return_value = self.challenge(purpose=OtpPurpose.login_mfa)

        with pytest.raises(HTTPException):
            verify_otp(db, uuid4(), "123456", OtpPurpose.transfer_authentication)

    def test_verify_otp_rejects_already_rejected_at_attempt_limit(self):
        challenge = self.challenge(
            status=OtpStatus.rejected,
            attempt_count=5,
            max_attempts=5,
        )
        db = MagicMock()
        db.get.return_value = challenge

        with pytest.raises(HTTPException) as error:
            verify_otp(db, uuid4(), "123456", OtpPurpose.transfer_authentication)

        assert "attempt limit reached" in error.value.detail

    def test_verify_otp_rejects_invalid_challenge_status(self):
        challenge = self.challenge(status=OtpStatus.consumed)
        db = MagicMock()
        db.get.return_value = challenge

        with pytest.raises(HTTPException) as error:
            verify_otp(db, uuid4(), "123456", OtpPurpose.transfer_authentication)

        assert error.value.detail == "Invalid or expired OTP challenge"

    def test_verify_otp_rejects_missing_challenge(self):
        db = MagicMock()
        db.get.return_value = None

        with pytest.raises(HTTPException):
            verify_otp(db, uuid4(), "123456", OtpPurpose.transfer_authentication)

    def test_verify_otp_returns_already_verified_challenge(self):
        challenge = self.challenge(status=OtpStatus.verified)
        db = MagicMock()
        db.get.return_value = challenge

        assert verify_otp(db, uuid4(), "123456", OtpPurpose.transfer_authentication) == challenge


class TestResendOtp:
    def test_resend_rotates_challenge_and_delivers_code(self):
        challenge = MagicMock(
            status=OtpStatus.expired,
            send_count=1,
            max_sends=3,
            next_resend_at=datetime.now(timezone.utc) - timedelta(seconds=1),
            registration_request_id=None,
            user_id=uuid4(),
            transfer_id=None,
            purpose=OtpPurpose.profile_change,
            pending_email="new@example.com",
        )
        user = MagicMock(spec=User, email="old@example.com")
        db = MagicMock()
        db.get.return_value = user

        with (
            patch("app.services.otp.secrets.randbelow", return_value=123456),
            patch("app.services.otp.hash_password", return_value="new-hash"),
            patch("app.services.otp.deliver_otp") as deliver,
        ):
            result = resend_otp(db, challenge)

        assert result.status == OtpStatus.sent
        assert challenge.attempt_count == 0
        assert challenge.send_count == 2
        assert challenge.code_hash == "new-hash"
        deliver.assert_called_once_with("new@example.com", "123456")
        db.flush.assert_called_once()

    def test_resend_enforces_cooldown(self):
        challenge = MagicMock(
            status=OtpStatus.sent,
            send_count=1,
            max_sends=3,
            next_resend_at=datetime.now(timezone.utc) + timedelta(minutes=1),
        )

        with pytest.raises(HTTPException) as error:
            resend_otp(MagicMock(), challenge)

        assert error.value.status_code == 429

    def test_resend_enforces_send_limit_before_destination_lookup(self):
        challenge = MagicMock(
            status=OtpStatus.sent,
            send_count=3,
            max_sends=3,
            next_resend_at=datetime.now(timezone.utc) - timedelta(seconds=1),
        )
        db = MagicMock()

        with pytest.raises(HTTPException) as error:
            resend_otp(db, challenge)

        assert error.value.status_code == 429
        db.get.assert_not_called()

    def test_resend_rejects_destination_without_subject(self):
        challenge = MagicMock(
            status=OtpStatus.sent,
            send_count=1,
            max_sends=3,
            next_resend_at=datetime.now(timezone.utc) - timedelta(seconds=1),
            registration_request_id=None,
            user_id=uuid4(),
            transfer_id=None,
            purpose=OtpPurpose.profile_change,
            pending_email=None,
        )
        db = MagicMock()
        db.get.return_value = None

        with pytest.raises(HTTPException) as error:
            resend_otp(db, challenge)

        assert error.value.status_code == 400
        assert error.value.detail == "OTP destination is unavailable"

    def test_resend_rejects_challenge_without_subject_reference(self):
        challenge = MagicMock(
            status=OtpStatus.sent,
            send_count=1,
            max_sends=3,
            next_resend_at=datetime.now(timezone.utc) - timedelta(seconds=1),
            registration_request_id=None,
            user_id=None,
            transfer_id=None,
        )

        with pytest.raises(HTTPException) as error:
            resend_otp(MagicMock(), challenge)

        assert error.value.status_code == 400
        assert error.value.detail == "OTP destination is unavailable"

    def test_resend_rejects_consumed_challenge(self):
        challenge = MagicMock(status=OtpStatus.consumed)

        with pytest.raises(HTTPException) as error:
            resend_otp(MagicMock(), challenge)

        assert error.value.status_code == 400
        assert error.value.detail == "OTP challenge cannot be resent"

    def test_resend_uses_registration_request_destination(self):
        challenge = MagicMock(
            status=OtpStatus.expired,
            send_count=1,
            max_sends=3,
            next_resend_at=datetime.now(timezone.utc) - timedelta(seconds=1),
            registration_request_id=uuid4(),
            user_id=None,
            transfer_id=None,
            purpose=OtpPurpose.registration,
        )
        request = MagicMock(spec=RegistrationRequest, email="register@example.com")
        db = MagicMock()
        db.get.return_value = request

        with (
            patch("app.services.otp.secrets.randbelow", return_value=654321),
            patch("app.services.otp.hash_password", return_value="new-hash"),
            patch("app.services.otp.deliver_otp") as deliver,
        ):
            resend_otp(db, challenge)

        deliver.assert_called_once_with("register@example.com", "654321")

    def test_resend_uses_transfer_customer_destination(self):
        challenge = MagicMock(
            status=OtpStatus.expired,
            send_count=1,
            max_sends=3,
            next_resend_at=datetime.now(timezone.utc) - timedelta(seconds=1),
            registration_request_id=None,
            user_id=None,
            transfer_id=uuid4(),
            purpose=OtpPurpose.transfer_authentication,
        )
        transfer = MagicMock(spec=Transfer, customer_id=uuid4())
        user = MagicMock(spec=User, email="transfer@example.com")
        db = MagicMock()
        db.get.side_effect = [transfer, user]

        with (
            patch("app.services.otp.secrets.randbelow", return_value=111222),
            patch("app.services.otp.hash_password", return_value="new-hash"),
            patch("app.services.otp.deliver_otp") as deliver,
        ):
            resend_otp(db, challenge)

        deliver.assert_called_once_with("transfer@example.com", "111222")

import pytest
from pydantic import ValidationError
import re

from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    hash_token,
    new_refresh_secret,
    verify_password,
)
from app.schemas.auth import LoginRequest, RegisterRequest
from uuid import uuid4

import jwt


class TestPasswordSecurity:
    def test_hash_password_produces_non_plaintext_hash(self):
        password = "SecureP@ss123"

        password_hash = hash_password(password)

        assert password_hash != password
        assert verify_password(password, password_hash) is True

    def test_verify_password_rejects_wrong_password(self):
        password_hash = hash_password("SecureP@ss123")

        assert verify_password("WrongPass123", password_hash) is False

    def test_verify_password_rejects_malformed_hash(self):
        assert verify_password("SecureP@ss123", "not-an-argon2-hash") is False


class TestTokenSecurity:
    def test_access_token_round_trip(self):
        user_id = uuid4()
        session_id = uuid4()

        token = create_access_token(user_id, session_id, ["CUSTOMER"])
        payload = decode_access_token(token)

        assert payload["sub"] == str(user_id)
        assert payload["sid"] == str(session_id)
        assert payload["roles"] == ["CUSTOMER"]
        assert payload["type"] == "access"

    def test_decode_access_token_rejects_wrong_token_type(self):
        settings = __import__("app.core.config", fromlist=["get_settings"]).get_settings()
        payload = {
            "sub": str(uuid4()),
            "sid": str(uuid4()),
            "roles": ["CUSTOMER"],
            "type": "refresh",
        }
        token = jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)

        with pytest.raises(jwt.InvalidTokenError):
            decode_access_token(token)

    def test_refresh_secret_is_url_safe_and_long_enough(self):
        secret = new_refresh_secret()

        assert len(secret) >= 40
        assert re.fullmatch(r"[A-Za-z0-9_-]+", secret)

    def test_hash_token_is_deterministic_and_not_plaintext(self):
        token = "refresh-token-value"

        assert hash_token(token) == hash_token(token)
        assert hash_token(token) != token

    def test_decode_access_token_rejects_tampered_token(self):
        user_id = uuid4()
        session_id = uuid4()
        token = create_access_token(user_id, session_id, ["CUSTOMER"])
        tampered = f"{token[:-1]}{'A' if token[-1] != 'A' else 'B'}"

        with pytest.raises(jwt.InvalidTokenError):
            decode_access_token(tampered)


class TestAuthSchemas:
    @pytest.mark.parametrize(
        "email",
        ["user@bank.com", "first.last+test@example.co.uk"],
    )
    def test_register_request_accepts_valid_email(self, email):
        request = RegisterRequest(
            email=email,
            phone="0901234567",
            full_name="Test User",
            password="SecureP@ss123",
        )

        assert str(request.email) == email

    def test_register_request_rejects_invalid_email(self):
        with pytest.raises(ValidationError):
            RegisterRequest(
                email="invalid-email",
                phone="0901234567",
                full_name="Test User",
                password="SecureP@ss123",
            )

    @pytest.mark.parametrize("password", ["short", ""])
    def test_login_request_enforces_password_minimum_length(self, password):
        with pytest.raises(ValidationError):
            LoginRequest(identifier="user@bank.com", password=password)

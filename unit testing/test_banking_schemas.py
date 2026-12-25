from decimal import Decimal
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.schemas.banking import (
    BeneficiaryInput,
    OtpCode,
    ProfileEmailChange,
    ProfileEmailChangeConfirm,
    ProfileUpdate,
    TransferCreate,
)


class TestOtpCode:
    @pytest.mark.parametrize("code", ["123456", "000000", "999999"])
    def test_accepts_six_digits(self, code):
        assert OtpCode(code=code).code == code

    @pytest.mark.parametrize("code", ["12345", "1234567", "abcdef", "12 456"])
    def test_rejects_invalid_format(self, code):
        with pytest.raises(ValidationError):
            OtpCode(code=code)


class TestTransferCreate:
    def payload(self, **overrides):
        values = {
            "source_account_id": uuid4(),
            "destination_account_number": "100000000002",
            "amount": Decimal("100"),
            "idempotency_key": uuid4(),
        }
        values.update(overrides)
        return values

    def test_accepts_valid_transfer(self):
        transfer = TransferCreate(**self.payload())

        assert transfer.amount == Decimal("100")

    @pytest.mark.parametrize("amount", [0, -1, 50_000_000.0001])
    def test_rejects_amount_outside_allowed_range(self, amount):
        with pytest.raises(ValidationError):
            TransferCreate(**self.payload(amount=Decimal(str(amount))))

    def test_accepts_documented_maximum_amount(self):
        transfer = TransferCreate(**self.payload(amount=Decimal("50000000")))

        assert transfer.amount == Decimal("50000000")


class TestProfileUpdate:
    def test_accepts_no_full_name_update(self):
        assert ProfileUpdate(full_name=None).full_name is None

    def test_normalizes_full_name_whitespace(self):
        profile = ProfileUpdate(full_name="  Alice   Nguyen  ")

        assert profile.full_name == "Alice Nguyen"

    def test_rejects_normalized_single_character_name(self):
        with pytest.raises(ValidationError):
            ProfileUpdate(full_name="  A ")


class TestOtherBankingSchemas:
    def test_profile_email_is_normalized(self):
        profile = ProfileEmailChange(email="Alice.Example@Bank.Com")

        assert profile.email == "alice.example@bank.com"

    def test_profile_email_change_confirm_requires_six_digit_code(self):
        with pytest.raises(ValidationError):
            ProfileEmailChangeConfirm(challenge_id=uuid4(), code="12ab56")

    def test_beneficiary_accepts_valid_input(self):
        beneficiary = BeneficiaryInput(
            nickname="Bob",
            account_number="100000000002",
            account_name="Bob Customer",
        )

        assert beneficiary.account_number == "100000000002"

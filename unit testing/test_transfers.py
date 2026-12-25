from decimal import Decimal
from unittest.mock import MagicMock, patch
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.api.transfers import serialize, validate_source
from app.db.models import Account, AccountStatus, Transfer


class TestValidateSource:
    def test_validate_source_accepts_active_owned_funded_account(self):
        user = MagicMock(id=uuid4())
        account = MagicMock(
            id=uuid4(),
            owner_id=user.id,
            status=AccountStatus.active,
        )
        db = MagicMock()
        db.scalar.return_value = account

        with patch("app.api.transfers.account_balance", return_value=Decimal("1000")):
            assert validate_source(db, user, account.id, Decimal("500")) == account

    def test_validate_source_rejects_account_owned_by_another_user(self):
        user = MagicMock(id=uuid4())
        account = MagicMock(id=uuid4(), owner_id=uuid4())
        db = MagicMock()
        db.scalar.return_value = account

        with pytest.raises(HTTPException) as error:
            validate_source(db, user, account.id, Decimal("500"))

        assert error.value.status_code == 404

    def test_validate_source_rejects_locked_account(self):
        user = MagicMock(id=uuid4())
        account = MagicMock(
            id=uuid4(),
            owner_id=user.id,
            status=AccountStatus.frozen,
        )
        db = MagicMock()
        db.scalar.return_value = account

        with pytest.raises(HTTPException) as error:
            validate_source(db, user, account.id, Decimal("500"))

        assert error.value.status_code == 400

    def test_validate_source_rejects_insufficient_balance(self):
        user = MagicMock(id=uuid4())
        account = MagicMock(
            id=uuid4(),
            owner_id=user.id,
            status=AccountStatus.active,
        )
        db = MagicMock()
        db.scalar.return_value = account

        with patch("app.api.transfers.account_balance", return_value=Decimal("100")):
            with pytest.raises(HTTPException) as error:
                validate_source(db, user, account.id, Decimal("500"))

        assert error.value.status_code == 400


class TestSerialize:
    def test_serialize_maps_transfer_fields(self):
        transfer = MagicMock(spec=Transfer)
        transfer.id = uuid4()
        transfer.reference = "TRF-UNIT"
        transfer.type = MagicMock(value="internal")
        transfer.status = MagicMock(value="pending_authentication")
        transfer.source_account_id = uuid4()
        transfer.destination_account_id = uuid4()
        transfer.amount = Decimal("500")
        transfer.fee = Decimal("0")
        transfer.currency = "VND"
        transfer.description = "Unit test"
        transfer.created_at = MagicMock()
        transfer.completed_at = None

        response = serialize(transfer)

        assert response.id == transfer.id
        assert response.reference == "TRF-UNIT"
        assert response.amount == Decimal("500")

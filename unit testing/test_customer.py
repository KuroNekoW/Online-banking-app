from decimal import Decimal
from unittest.mock import MagicMock
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.api.customer import account_balance, own_account
from app.db.models import Account


class TestAccountBalance:
    def test_account_balance_sums_posted_entries(self):
        account_id = uuid4()
        db = MagicMock()
        posted_entries_query = db.query.return_value
        posted_entries_query.join.return_value.filter.return_value.scalar.return_value = Decimal("800000")

        assert account_balance(db, account_id) == Decimal("800000")
        db.query.assert_called_once()
        posted_entries_query.join.assert_called_once()
        posted_entries_query.join.return_value.filter.assert_called_once()

    def test_account_balance_returns_zero_when_no_entries(self):
        db = MagicMock()
        posted_entries_query = db.query.return_value
        posted_entries_query.join.return_value.filter.return_value.scalar.return_value = None

        assert account_balance(db, uuid4()) == Decimal("0")


class TestOwnAccount:
    def test_own_account_returns_account_for_owner(self):
        owner_id = uuid4()
        account_id = uuid4()
        account = Account(id=account_id, owner_id=owner_id)
        db = MagicMock()
        db.get.return_value = account

        assert own_account(db, MagicMock(id=owner_id), account_id) == account
        db.get.assert_called_once_with(Account, account_id)

    def test_own_account_rejects_account_owned_by_another_user(self):
        account_id = uuid4()
        account = Account(id=account_id, owner_id=uuid4())
        db = MagicMock()
        db.get.return_value = account

        with pytest.raises(HTTPException) as error:
            own_account(db, MagicMock(id=uuid4()), account_id)

        assert error.value.status_code == 404

    def test_own_account_rejects_missing_account(self):
        db = MagicMock()
        db.get.return_value = None
        account_id = uuid4()

        with pytest.raises(HTTPException) as error:
            own_account(db, MagicMock(id=uuid4()), account_id)

        assert error.value.status_code == 404
        db.get.assert_called_once_with(Account, account_id)

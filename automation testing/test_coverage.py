from datetime import datetime, timedelta, timezone
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import MagicMock, patch
from uuid import UUID, uuid4

import jwt
import pytest

from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError

from app.api import auth as auth_api

from app.api.customer import (
    save_beneficiary,
    transaction_detail,
)

from app.core.config import get_settings
from app.core.security import decode_access_token

from app.db.models import (
    Account,
    AccountStatus,
    Beneficiary,
    Role,
    Transaction,
    TransactionStatus,
    Transfer,
    TransferStatus,
    User,
    OtpPurpose,
    OtpStatus,
)

from app.schemas.auth import (
    OtpVerifyRequest,
    PasswordResetConfirmRequest,
)

from app.schemas.banking import BeneficiaryInput

from app.scripts import seed as seed_module

from app.services.otp import resend_otp

from helpers import (
    MODULES,
    cases,
    case,
    api,
    beneficiary_data,
    create_transfer,
    confirm_transfer,
    get_balance,
)


# =========================================================
# MODULE CONFIGURATION
# =========================================================

MODULES.update({

    "COV": (
        "White-box Coverage Testing",
        "Multiple Use Cases",
        "Technical and functional coverage",
    ),

})


# =========================================================
# TEST CASE DEFINITIONS
# =========================================================

@cases("COV", [

    (
        "Đăng ký khi hệ thống thiếu role CUSTOMER",
        "HTTP 500 và không tạo tài khoản",
    ),

    (
        "Gửi lại OTP chuyển tiền sai chủ sở hữu",
        "HTTP 404 và không gửi OTP",
    ),

    (
        "Đặt lại mật khẩu khi không tìm thấy người dùng",
        "HTTP 400",
    ),

    (
        "Vi phạm ràng buộc UNIQUE của người thụ hưởng",
        "Rollback và HTTP 409",
    ),

    (
        "Phát sinh IntegrityError khác khi lưu người thụ hưởng",
        "Rollback và chuyển tiếp ngoại lệ",
    ),

    (
        "Giao dịch không có bút toán đối tác",
        "Counterparty bằng null",
    ),

    (
        "Không tìm thấy tài khoản đối tác giao dịch",
        "Counterparty bằng null",
    ),

    (
        "Giao dịch chờ xác thực nhưng thiếu OTP challenge",
        "HTTP 400 và số dư không thay đổi",
    ),

    (
        "Kiểm tra loại token không đúng mục đích",
        "InvalidTokenError",
    ),

    (
        "Số tài khoản hệ thống demo đã được sử dụng",
        "RuntimeError và không ghi dữ liệu sai",
    ),

    (
        "Số tài khoản khách hàng demo đã được sử dụng",
        "RuntimeError và không ghi dữ liệu sai",
    ),

    (
        "Gửi lại OTP dựa trên transfer_id",
        "Gửi OTP đúng email chủ giao dịch",
    ),

    (
        "OTP không có thông tin người nhận",
        "HTTP 400 và không gửi email",
    ),

    (
        "OTP liên kết với giao dịch không tồn tại",
        "HTTP 400 và không gửi email",
    ),

    (
        "OTP liên kết với người dùng không tồn tại",
        "HTTP 400 và không gửi email",
    ),

])
def test_remaining_coverage(
    case,
    request,
):

    n = case.number

    if n == 1:

        check_missing_customer_role(case)

    elif n == 2:

        check_transfer_otp_ownership(
            case,
            request,
        )

    elif n == 3:

        check_missing_password_reset_user(case)

    elif n in (4, 5):

        check_beneficiary_integrity_error(
            case,
            duplicate=(n == 4),
        )

    elif n in (6, 7):

        check_missing_counterparty(
            case,
            include_counterparty=(n == 7),
        )

    elif n == 8:

        check_missing_transfer_challenge(
            case,
            request,
        )

    elif n == 9:

        check_invalid_token_type(case)

    elif n in (10, 11):

        check_seed_account_conflict(
            case,
            request,
            system_account=(n == 10),
        )

    elif n in (12, 13, 14, 15):

        check_otp_destination(
            case,
            n,
        )


# =========================================================
# COV-001
# MISSING CUSTOMER ROLE
# Target: app/api/auth.py
# =========================================================

def check_missing_customer_role(case):

    mock_db = MagicMock()

    challenge = SimpleNamespace(
        registration_request_id=uuid4(),
    )

    registration = SimpleNamespace(
        email="coverage.customer@example.com",
        phone="0901234567",
        full_name="Coverage Customer",
        password_hash="test-placeholder",
        verified_at=None,
        expires_at=(
            datetime.now(timezone.utc)
            + timedelta(minutes=10)
        ),
    )

    mock_db.get.return_value = registration

    user_query = MagicMock()

    user_query.filter.return_value.first.return_value = None

    role_query = MagicMock()

    role_query.filter.return_value.first.return_value = None

    def query_side_effect(model):

        if model is User:
            return user_query

        if model is Role:
            return role_query

        raise AssertionError(
            f"Unexpected query model: {model}"
        )

    mock_db.query.side_effect = query_side_effect

    payload = OtpVerifyRequest(
        challenge_id=uuid4(),
        code="123456",
    )

    with patch.object(
        auth_api,
        "verify_otp",
        return_value=challenge,
    ):

        with pytest.raises(HTTPException) as exc:

            auth_api.verify_registration(
                payload=payload,
                db=mock_db,
            )

    case.check(
        exc.value.status_code,
        500,
        "HTTP status",
    )

    case.check(
        exc.value.detail,
        "Customer role is not configured",
        "Error detail",
    )

    mock_db.commit.assert_not_called()

    mock_db.add.assert_not_called()

    case.check(
        mock_db.commit.called,
        False,
        "No user committed",
    )


# =========================================================
# COV-002
# TRANSFER OTP OWNERSHIP
# Target: app/api/auth.py
# =========================================================

def check_transfer_otp_ownership(
    case,
    request,
):

    api_call = request.getfixturevalue("api")

    customers = request.getfixturevalue(
        "customers"
    )

    fake_otp = request.getfixturevalue(
        "fake_otp"
    )

    transfer = create_transfer(
        api_call,
        customers,
    )

    confirmation = confirm_transfer(
        api_call,
        transfer,
    )

    challenge_id = confirmation[
        "challenge_id"
    ]

    fake_otp.clear()

    api_call(
        "POST",
        f"/auth/otp/{challenge_id}/resend",
        404,
        headers=customers["bob_headers"],
    )

    case.check(
        len(fake_otp),
        0,
        "OTP delivery count",
    )


# =========================================================
# COV-003
# PASSWORD RESET USER NOT FOUND
# Target: app/api/auth.py
# =========================================================

def check_missing_password_reset_user(case):

    mock_db = MagicMock()

    challenge = SimpleNamespace(
        user_id=uuid4(),
    )

    mock_db.get.return_value = None

    payload = PasswordResetConfirmRequest(
        challenge_id=uuid4(),
        code="123456",
        new_password="NewFixturePassword123!",
    )

    with patch.object(
        auth_api,
        "verify_otp",
        return_value=challenge,
    ):

        with pytest.raises(HTTPException) as exc:

            auth_api.confirm_password_reset(
                payload=payload,
                db=mock_db,
            )

    case.check(
        exc.value.status_code,
        400,
        "HTTP status",
    )

    case.check(
        exc.value.detail,
        "Invalid password reset request",
        "Error detail",
    )

    mock_db.commit.assert_not_called()

    case.check(
        mock_db.commit.called,
        False,
        "Password unchanged",
    )


# =========================================================
# COV-004 AND COV-005
# BENEFICIARY DATABASE EXCEPTIONS
# Target: app/api/customer.py
# =========================================================

def check_beneficiary_integrity_error(
    case,
    duplicate,
):

    mock_db = MagicMock()

    owner_id = uuid4()

    mock_db.scalar.return_value = owner_id

    # No duplicate found by the preliminary query.

    query = MagicMock()

    query.filter.return_value.first.return_value = None

    mock_db.query.return_value = query

    payload = BeneficiaryInput(
        **beneficiary_data(
            "123456789",
            "SIM",
        )
    )

    constraint_name = (
        "uq_beneficiary_destination"
        if duplicate
        else "other_database_constraint"
    )

    original_error = Exception(
        "Simulated database constraint error"
    )

    original_error.diag = SimpleNamespace(
        constraint_name=constraint_name,
    )

    database_error = IntegrityError(
        statement="INSERT INTO beneficiaries",
        params={},
        orig=original_error,
    )

    mock_db.commit.side_effect = database_error

    if duplicate:

        with pytest.raises(HTTPException) as exc:

            save_beneficiary(
                db=mock_db,
                owner_id=owner_id,
                payload=payload,
            )

        case.check(
            exc.value.status_code,
            409,
            "Duplicate beneficiary HTTP status",
        )

        case.check(
            exc.value.detail,
            "Beneficiary already exists",
            "Error detail",
        )

    else:

        with pytest.raises(IntegrityError) as exc:

            save_beneficiary(
                db=mock_db,
                owner_id=owner_id,
                payload=payload,
            )

        case.check(
            exc.value is database_error,
            True,
            "Original database error propagated",
        )

    mock_db.commit.assert_called_once()

    mock_db.rollback.assert_called_once()

    mock_db.refresh.assert_not_called()

    case.check(
        mock_db.rollback.called,
        True,
        "Database rollback",
    )


# =========================================================
# COV-006 AND COV-007
# TRANSACTION WITHOUT COUNTERPARTY INFORMATION
# Target: app/api/customer.py
# =========================================================

def check_missing_counterparty(
    case,
    include_counterparty,
):

    mock_db = MagicMock()

    owner_id = uuid4()

    account_id = uuid4()

    transaction_id = uuid4()

    owned_account = SimpleNamespace(
        id=account_id,
        account_number="100000000001",
    )

    current_user = SimpleNamespace(
        id=owner_id,
        accounts=[owned_account],
    )

    own_entry = SimpleNamespace(
        id=uuid4(),
        account_id=account_id,
        amount=Decimal("-100"),
    )

    entries = [own_entry]

    if include_counterparty:

        counterparty_entry = SimpleNamespace(
            id=uuid4(),
            account_id=uuid4(),
            amount=Decimal("100"),
        )

        entries.append(
            counterparty_entry
        )

    transaction = SimpleNamespace(
        id=transaction_id,
        reference="TEST-COVERAGE-TRANSACTION",
        status=TransactionStatus.posted,
        description="Coverage fixture",
        transfer_id=None,
        created_at=datetime.now(timezone.utc),
        posted_at=datetime.now(timezone.utc),
        entries=entries,
    )

    (
        mock_db.query.return_value
        .options.return_value
        .filter.return_value
        .first
    ).return_value = transaction

    mock_db.get.return_value = None

    result = transaction_detail(
        transaction_id=transaction_id,
        current_user=current_user,
        db=mock_db,
    )

    case.check(
        result["counterparty"],
        None,
        "Counterparty detail",
    )

    case.check(
        result["direction"],
        "debit",
        "Transaction direction",
    )

    case.check(
        result["amount"],
        Decimal("100"),
        "Transaction amount",
    )

    case.check(
        result["transaction_type"],
        "ledger",
        "Transaction type",
    )

    if include_counterparty:

        mock_db.get.assert_called_once_with(
            Account,
            counterparty_entry.account_id,
        )

    else:

        mock_db.get.assert_not_called()


# =========================================================
# COV-008
# TRANSFER WITHOUT OTP CHALLENGE
# Target: app/api/transfers.py
# =========================================================

def check_missing_transfer_challenge(
    case,
    request,
):

    api_call = request.getfixturevalue("api")

    customers = request.getfixturevalue(
        "customers"
    )

    db = request.getfixturevalue("db")

    transfer = create_transfer(
        api_call,
        customers,
    )

    transfer_id = UUID(
        transfer["id"]
    )

    stored_transfer = db.get(
        Transfer,
        transfer_id,
    )

    # Prepare an inconsistent state in the isolated test DB.
    # No actual OTP challenge is created.

    stored_transfer.status = (
        TransferStatus.pending_authentication
    )

    db.commit()

    balance_before = get_balance(
        api_call
    )

    response = api_call(
        "POST",
        f"/transfers/{transfer_id}/authenticate",
        400,
        payload={
            "code": "123456",
        },
    )

    case.check(
        response["detail"],
        "OTP challenge not found",
        "Error detail",
    )

    balance_after = get_balance(
        api_call
    )

    case.check(
        balance_after,
        balance_before,
        "Balance unchanged",
    )

    transaction_count = db.query(
        Transaction
    ).filter(
        Transaction.transfer_id == transfer_id,
    ).count()

    case.check(
        transaction_count,
        0,
        "No ledger transaction created",
    )


# =========================================================
# COV-009
# TOKEN TYPE VALIDATION
# Target: app/core/security.py
# =========================================================

def check_invalid_token_type(case):

    # Unit test for the application's token-type validation.
    # The JWT decoder is replaced only during this test.

    decoded_fixture = {
        "type": "unexpected_test_type",
    }

    with patch(
        "app.core.security.jwt.decode",
        return_value=decoded_fixture,
    ) as mock_decode:

        with pytest.raises(
            jwt.InvalidTokenError
        ) as exc:

            decode_access_token(
                "local-unit-test-placeholder"
            )

        mock_decode.assert_called_once()

    case.check(
        str(exc.value),
        "Unexpected token type",
        "Token type validation",
    )


# =========================================================
# COV-010 AND COV-011
# DEMO ACCOUNT NUMBER CONFLICTS
# Target: app/scripts/seed.py
# =========================================================

def check_seed_account_conflict(
    case,
    request,
    system_account,
):

    db = request.getfixturevalue("db")

    settings = get_settings()

    admin = db.query(User).filter(
        User.email == settings.seed_admin_email,
    ).one()

    customer_role = db.query(Role).filter(
        Role.code == "CUSTOMER",
    ).one()

    if system_account:

        conflict_number = (
            seed_module.DEMO_SYSTEM_ACCOUNT_NUMBER
        )

    else:

        conflict_number = (
            seed_module.DEMO_CUSTOMERS[0][
                "account_number"
            ]
        )

    existing_account = Account(
        owner_id=admin.id,
        account_number=conflict_number,
        currency="VND",
        status=AccountStatus.active,
    )

    db.add(existing_account)

    db.commit()

    original_account_id = existing_account.id

    original_owner_id = admin.id

    user_count_before = db.query(
        User
    ).count()

    transaction_count_before = db.query(
        Transaction
    ).count()

    with pytest.raises(RuntimeError) as exc:

        seed_module.seed_demo_customers(
            db,
            customer_role,
            settings.seed_demo_password,
        )

    db.rollback()

    case.check(
        conflict_number in str(exc.value),
        True,
        "Conflicting account number detected",
    )

    case.check(
        "already in use" in str(exc.value),
        True,
        "Conflict exception",
    )

    existing = db.get(
        Account,
        original_account_id,
    )

    case.check(
        existing.owner_id,
        original_owner_id,
        "Original account owner preserved",
    )

    case.check(
        db.query(User).count(),
        user_count_before,
        "No additional demo customer committed",
    )

    case.check(
        db.query(Transaction).count(),
        transaction_count_before,
        "No opening transaction committed",
    )


# =========================================================
# COV-012 TO COV-015
# OTP DESTINATION RESOLUTION
# Target: app/services/otp.py
# =========================================================

def check_otp_destination(
    case,
    number,
):

    mock_db = MagicMock()

    customer_id = uuid4()

    transfer_id = uuid4()

    destination_email = (
        "coverage.otp@example.com"
    )

    challenge = SimpleNamespace(

        id=uuid4(),

        registration_request_id=None,

        user_id=None,

        transfer_id=(
            None
            if number == 13
            else transfer_id
        ),

        purpose=OtpPurpose.transfer_authentication,

        status=OtpStatus.sent,

        send_count=1,

        max_sends=5,

        attempt_count=2,

        next_resend_at=(
            datetime.now(timezone.utc)
            - timedelta(minutes=1)
        ),

        expires_at=(
            datetime.now(timezone.utc)
            + timedelta(minutes=5)
        ),

        pending_email=None,

        code_hash="test-placeholder",
    )

    transfer = SimpleNamespace(
        id=transfer_id,
        customer_id=customer_id,
    )

    customer = SimpleNamespace(
        id=customer_id,
        email=destination_email,
    )

    def get_side_effect(model, key):

        if model is Transfer:

            if key != transfer_id:
                return None

            if number == 14:
                return None

            return transfer

        if model is User:

            if key != customer_id:
                return None

            if number == 15:
                return None

            return customer

        raise AssertionError(
            f"Unexpected model requested: {model}"
        )

    mock_db.get.side_effect = get_side_effect

    with patch(
        "app.services.otp.deliver_otp"
    ) as mock_delivery:

        if number == 12:

            result = resend_otp(
                mock_db,
                challenge,
            )

            mock_delivery.assert_called_once()

            recipient = (
                mock_delivery.call_args.args[0]
            )

            case.check(
                recipient,
                destination_email,
                "OTP recipient",
            )

            case.check(
                result.send_count,
                2,
                "Send count",
            )

            case.check(
                result.attempt_count,
                0,
                "Reset attempt count",
            )

            case.check(
                result.status,
                OtpStatus.sent,
                "OTP status",
            )

            mock_db.flush.assert_called_once()

        else:

            with pytest.raises(
                HTTPException
            ) as exc:

                resend_otp(
                    mock_db,
                    challenge,
                )

            case.check(
                exc.value.status_code,
                400,
                "HTTP status",
            )

            case.check(
                exc.value.detail,
                "OTP destination is unavailable",
                "Error detail",
            )

            mock_delivery.assert_not_called()

            mock_db.flush.assert_not_called()

            case.check(
                mock_delivery.called,
                False,
                "No OTP delivered",
            )
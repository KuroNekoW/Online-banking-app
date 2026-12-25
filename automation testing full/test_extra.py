from datetime import datetime, timedelta, timezone
from decimal import Decimal
from uuid import UUID, uuid4
from unittest.mock import MagicMock, patch
import runpy

import pytest

from fastapi import HTTPException

from app.core.config import get_settings

from app.db.models import (
    Account,
    AccountStatus,
    User,
    UserStatus,
    Role,
    Permission,
    Transaction,
    TransactionEntry,
    OtpChallenge,
    OtpPurpose,
    OtpStatus,
    RegistrationRequest,
    Transfer,
    TransferStatus,
)

from app.db.session import get_db

from app.schemas.banking import ProfileUpdate

from app.scripts import seed as seed_module

from app.services.otp import (
    verify_otp,
    resend_otp,
)

from app.services.otp_delivery import deliver_otp

from helpers import (
    MODULES,
    cases,
    case,
    api,
    registration_data,
    register_customer,
    login_customer,
    beneficiary_data,
    create_beneficiary,
    transfer_data,
    create_transfer,
    confirm_transfer,
    complete_transfer,
    get_balance,
    admin_action,
)


# =========================================================
# ADDITIONAL MODULES
# =========================================================

MODULES.update({

    "SEED": (
        "Database Initialization",
        "System Initialization",
        "Technical testing",
    ),

    "INF": (
        "Infrastructure & Validation",
        "Technical testing",
        "Technical testing",
    ),

    "AUTX": (
        "Authentication & Session",
        "UC-C01, UC-C02, UC-C03, UC-C06",
        "FR-001–FR-009",
    ),

    "OTPX": (
        "OTP Verification",
        "UC-C07, UC-C33",
        "FR-009, FR-021",
    ),

    "TRFX": (
        "Money Transfer",
        "UC-C22, UC-C32, UC-C33, UC-C34",
        "FR-017–FR-027",
    ),

    "CUSX": (
        "Customer & Transaction",
        "UC-C14, UC-C36, UC-C39",
        "FR-010–FR-012, FR-028–FR-029",
    ),

    "ADMX": (
        "Administration",
        "UC-A03, UC-A04, UC-A07, UC-A08",
        "FR-035–FR-038",
    ),
})

# =========================================================
# MODULE 13 - DATABASE INITIALIZATION
# =========================================================

@cases("SEED", [

    (
        "Khởi tạo lại role và permission đã tồn tại",
        "Không phát sinh role hoặc permission trùng",
    ),

    (
        "Khôi phục quyền ADMIN cho tài khoản quản trị",
        "Tài khoản có lại vai trò ADMIN",
    ),

    (
        "Khởi tạo dữ liệu khách hàng demo",
        "Tạo đủ tài khoản và giao dịch mở sổ",
    ),

    (
        "Chạy seed demo nhiều lần",
        "Không tạo thêm tài khoản hoặc giao dịch trùng",
    ),

    (
        "Khôi phục CUSTOMER role cho tài khoản demo",
        "Vai trò CUSTOMER được bổ sung",
    ),

    (
        "Chạy chức năng khởi tạo dữ liệu chính",
        "Hoàn thành khởi tạo với demo bật và tắt",
    ),

])
def test_seed_extended(
    case,
    db,
    monkeypatch,
    capsys,
):

    n = case.number

    settings = get_settings()

    if n == 1:

        roles_before = db.query(Role).count()

        permissions_before = db.query(
            Permission
        ).count()

        seed_module.seed(db)

        case.check(
            db.query(Role).count(),
            roles_before,
            "Role count",
        )

        case.check(
            db.query(Permission).count(),
            permissions_before,
            "Permission count",
        )

    elif n == 2:

        admin = db.query(User).filter(
            User.email == settings.seed_admin_email,
        ).one()

        admin_role = db.query(Role).filter(
            Role.code == "ADMIN",
        ).one()

        admin.roles.remove(admin_role)

        db.commit()

        seed_module.seed(db)

        db.refresh(admin)

        case.check(
            "ADMIN" in [
                role.code for role in admin.roles
            ],
            True,
            "Admin role restored",
        )

    elif n in (3, 4, 5):

        monkeypatch.setattr(
            settings,
            "seed_demo_data",
            True,
        )

        seed_module.seed(db)

        if n == 3:

            for definition in seed_module.DEMO_CUSTOMERS:

                account = db.query(Account).filter(
                    Account.account_number
                    == definition["account_number"],
                ).one()

                transaction = db.query(
                    Transaction
                ).filter(
                    Transaction.reference
                    == definition["funding_reference"],
                ).one()

                entry = db.query(
                    TransactionEntry
                ).filter(
                    TransactionEntry.transaction_id
                    == transaction.id,

                    TransactionEntry.account_id
                    == account.id,
                ).one()

                case.check(
                    entry.amount,
                    definition["opening_balance"],
                    "Opening balance",
                )

        elif n == 4:

            accounts_before = db.query(
                Account
            ).count()

            users_before = db.query(
                User
            ).count()

            transactions_before = db.query(
                Transaction
            ).count()

            seed_module.seed(db)

            case.check(
                db.query(Account).count(),
                accounts_before,
                "Account count",
            )

            case.check(
                db.query(User).count(),
                users_before,
                "User count",
            )

            case.check(
                db.query(Transaction).count(),
                transactions_before,
                "Opening transaction count",
            )

        elif n == 5:

            email = seed_module.DEMO_CUSTOMERS[0][
                "email"
            ]

            user = db.query(User).filter(
                User.email == email,
            ).one()

            customer_role = db.query(Role).filter(
                Role.code == "CUSTOMER",
            ).one()

            user.roles.remove(customer_role)

            db.commit()

            seed_module.seed(db)

            db.refresh(user)

            case.check(
                "CUSTOMER" in [
                    role.code for role in user.roles
                ],
                True,
                "Customer role restored",
            )

    elif n == 6:

        monkeypatch.setattr(
            settings,
            "seed_demo_data",
            False,
        )

        seed_module.main()

        first_output = capsys.readouterr().out

        case.check(
            "Demo accounts are enabled" in first_output,
            False,
            "Demo disabled",
        )

        monkeypatch.setattr(
            settings,
            "seed_demo_data",
            True,
        )

        seed_module.main()

        second_output = capsys.readouterr().out

        case.check(
            "Demo accounts are enabled" in second_output,
            True,
            "Demo enabled",
        )

        db.expire_all()

        for definition in seed_module.DEMO_CUSTOMERS:

            account = db.query(Account).filter(
                Account.account_number
                == definition["account_number"],
            ).first()

            case.check(
                account is not None,
                True,
                "Demo account created",
            )

# =========================================================
# MODULE 14 - INFRASTRUCTURE AND VALIDATION
# =========================================================

@cases("INF", [

    (
        "Kiểm tra gửi email OTP bằng SMTP giả lập",
        "Email được tạo và gửi đúng thông tin",
    ),

    (
        "Kiểm tra khởi tạo và đóng database session",
        "Session được đóng sau khi sử dụng",
    ),

    (
        "Kiểm tra giá trị null của họ tên",
        "ProfileUpdate chấp nhận trường tùy chọn null",
    ),

    (
        "Kiểm tra điểm khởi chạy của seed script",
        "Seed script thực thi thành công",
    ),

])
def test_infrastructure(
    case,
    monkeypatch,
    capsys,
):

    n = case.number

    if n == 1:

        settings = get_settings()

        destination = "customer@example.com"

        sample_code = "123456"

        with patch(
            "app.services.otp_delivery.smtplib.SMTP"
        ) as mock_smtp:

            smtp_client = (
                mock_smtp.return_value
                .__enter__.return_value
            )

            deliver_otp(
                destination,
                sample_code,
            )

            mock_smtp.assert_called_once_with(
                settings.smtp_host,
                settings.smtp_port,
                timeout=5,
            )

            smtp_client.send_message.assert_called_once()

            message = (
                smtp_client.send_message
                .call_args.args[0]
            )

            case.check(
                message["To"],
                destination,
                "Recipient",
            )

            case.check(
                message["From"],
                settings.email_from,
                "Sender",
            )

            case.check(
                message["Subject"],
                "Your Mobile Banking verification code",
                "Email subject",
            )

            case.check(
                sample_code in message.get_content(),
                True,
                "OTP included in email",
            )

    elif n == 2:

        mock_session = MagicMock()

        with patch(
            "app.db.session.SessionLocal",
            return_value=mock_session,
        ):

            generator = get_db()

            session = next(generator)

            case.check(
                session is mock_session,
                True,
                "Session created",
            )

            generator.close()

            mock_session.close.assert_called_once()

            case.check(
                mock_session.close.called,
                True,
                "Session closed",
            )

    elif n == 3:

        profile = ProfileUpdate(
            full_name=None
        )

        case.check(
            profile.full_name,
            None,
            "Optional full name",
        )

    elif n == 4:

        settings = get_settings()

        monkeypatch.setattr(
            settings,
            "seed_demo_data",
            False,
        )

        result = runpy.run_path(
            seed_module.__file__,
            run_name="__main__",
        )

        capsys.readouterr()

        case.check(
            result["__name__"],
            "__main__",
            "Seed entry point",
        )

# =========================================================
# MODULE 15 - AUTHENTICATION EXTENDED
# =========================================================

@cases("AUTX", [

    (
        "Xác thực yêu cầu đăng ký đã hết hạn",
        "HTTP 400",
    ),

    (
        "Email đã tồn tại tại thời điểm kích hoạt",
        "HTTP 409",
    ),

    (
        "Gửi lại OTP không tồn tại",
        "HTTP 400",
    ),

    (
        "Tài khoản đạt giới hạn đăng nhập sai",
        "Tài khoản bị khóa và phiên bị thu hồi",
    ),

    (
        "Làm mới phiên khi tài khoản bị khóa",
        "HTTP 401",
    ),

    (
        "Đăng xuất không có thông tin xác thực",
        "HTTP 401",
    ),

    (
        "Đăng xuất bằng token không hợp lệ",
        "HTTP 401",
    ),

    (
        "Đăng xuất lại phiên đã thu hồi",
        "HTTP 401",
    ),

    (
        "Đổi mật khẩu với mật khẩu hiện tại sai",
        "HTTP 400",
    ),

    (
        "Truy cập hồ sơ với thông tin xác thực không hợp lệ",
        "HTTP 401",
    ),

])
def test_authentication_extended(
    case,
    api,
    customers,
    fake_otp,
    db,
):

    n = case.number

    alice = customers["alice"]

    if n in (1, 2):

        data = registration_data()

        challenge_id = register_customer(
            api
        )

        challenge = db.get(
            OtpChallenge,
            UUID(challenge_id),
        )

        registration = db.get(
            RegistrationRequest,
            challenge.registration_request_id,
        )

        if n == 1:

            registration.expires_at = (
                datetime.now(timezone.utc)
                - timedelta(minutes=1)
            )

        else:

            registration.email = alice.email

        db.commit()

        api(
            "POST",
            "/auth/register/verify",
            400 if n == 1 else 409,
            payload={
                "challenge_id": challenge_id,
                "code": fake_otp[data["email"]],
            },
        )

    elif n == 3:

        api(
            "POST",
            f"/auth/otp/{uuid4()}/resend",
            400,
            headers={},
        )

    elif n == 4:

        settings = get_settings()

        alice.failed_login_count = (
            settings.max_failed_login_attempts - 1
        )

        db.commit()

        api(
            "POST",
            "/auth/login",
            401,
            payload={
                "identifier": alice.email,
                "password": "IncorrectFixture123!",
            },
        )

        db.refresh(alice)

        case.check(
            alice.status,
            UserStatus.locked,
            "Account locked",
        )

        api(
            "GET",
            "/auth/me",
            401,
        )

    elif n == 5:

        session = login_customer(
            api,
            customers,
        )

        alice.status = UserStatus.locked

        db.commit()

        api(
            "POST",
            "/auth/refresh",
            401,
            payload={
                "refresh_token": session["refresh_token"],
            },
        )

    elif n == 6:

        api(
            "POST",
            "/auth/logout",
            401,
            headers={},
        )

    elif n == 7:

        api(
            "POST",
            "/auth/logout",
            401,
            headers={
                "Authorization": "Bearer invalid-test-token",
            },
        )

    elif n == 8:

        api(
            "POST",
            "/auth/logout",
            204,
        )

        api(
            "POST",
            "/auth/logout",
            401,
        )

    elif n == 9:

        api(
            "POST",
            "/auth/change-password",
            400,
            payload={
                "current_password": "IncorrectFixture123!",
                "new_password": "UpdatedFixture123!",
            },
        )

    elif n == 10:

        api(
            "GET",
            "/profile",
            401,
            headers={
                "Authorization": "Bearer invalid-test-token",
            },
        )

# =========================================================
# MODULE 16 - OTP EXTENDED
# =========================================================

@cases("OTPX", [

    (
        "Xác thực OTP không đúng mục đích",
        "HTTP 400",
    ),

    (
        "Xác thực OTP đã bị từ chối do hết lượt",
        "HTTP 400",
    ),

    (
        "Xác thực OTP đã được sử dụng",
        "HTTP 400",
    ),

    (
        "Kiểm tra trạng thái OTP đã xác minh",
        "Trả về cùng challenge đã xác minh",
    ),

    (
        "Nhập sai OTP tại lần cuối được phép",
        "OTP chuyển sang trạng thái rejected",
    ),

    (
        "Gửi lại OTP đã được sử dụng",
        "HTTP 400",
    ),

    (
        "Gửi lại OTP vượt giới hạn",
        "HTTP 429",
    ),

    (
        "Gửi lại OTP thay đổi email",
        "OTP được gửi tới email mới",
    ),

    (
        "Gửi lại OTP chuyển tiền",
        "OTP được gửi tới chủ giao dịch",
    ),

    (
        "Gửi lại OTP thay đổi email của tài khoản khác",
        "HTTP 404",
    ),

])
def test_otp_extended(
    case,
    api,
    customers,
    fake_otp,
    db,
):

    n = case.number

    if n <= 7:

        challenge_id = register_customer(
            api
        )

        challenge = db.get(
            OtpChallenge,
            UUID(challenge_id),
        )

        email = registration_data()["email"]

        correct_code = fake_otp[email]

        if n == 1:

            with pytest.raises(
                HTTPException
            ) as exc:

                verify_otp(
                    db,
                    challenge.id,
                    correct_code,
                    OtpPurpose.password_reset,
                )

            case.check(
                exc.value.status_code,
                400,
                "HTTP status",
            )

        elif n == 2:

            challenge.status = OtpStatus.rejected

            challenge.attempt_count = (
                challenge.max_attempts
            )

            db.commit()

            with pytest.raises(
                HTTPException
            ) as exc:

                verify_otp(
                    db,
                    challenge.id,
                    correct_code,
                    OtpPurpose.registration,
                )

            case.check(
                exc.value.status_code,
                400,
                "HTTP status",
            )

        elif n == 3:

            challenge.status = OtpStatus.consumed

            challenge.consumed_at = datetime.now(
                timezone.utc
            )

            db.commit()

            with pytest.raises(
                HTTPException
            ) as exc:

                verify_otp(
                    db,
                    challenge.id,
                    correct_code,
                    OtpPurpose.registration,
                )

            case.check(
                exc.value.status_code,
                400,
                "Consumed OTP rejected",
            )

        elif n == 4:

            verified = verify_otp(
                db,
                challenge.id,
                correct_code,
                OtpPurpose.registration,
            )

            result = verify_otp(
                db,
                challenge.id,
                correct_code,
                OtpPurpose.registration,
            )

            case.check(
                result.id,
                verified.id,
                "Same verified challenge",
            )

            case.check(
                result.status,
                OtpStatus.verified,
                "OTP status",
            )

        elif n == 5:

            challenge.attempt_count = (
                challenge.max_attempts - 1
            )

            db.commit()

            wrong_code = (
                "000000"
                if correct_code != "000000"
                else "000001"
            )

            api(
                "POST",
                "/auth/register/verify",
                400,
                payload={
                    "challenge_id": challenge_id,
                    "code": wrong_code,
                },
            )

            db.refresh(challenge)

            case.check(
                challenge.status,
                OtpStatus.rejected,
                "OTP status",
            )

        elif n == 6:

            challenge.status = OtpStatus.consumed

            challenge.consumed_at = datetime.now(
                timezone.utc
            )

            db.commit()

            api(
                "POST",
                f"/auth/otp/{challenge_id}/resend",
                400,
            )

        elif n == 7:

            challenge.send_count = (
                challenge.max_sends
            )

            db.commit()

            api(
                "POST",
                f"/auth/otp/{challenge_id}/resend",
                429,
            )

    elif n in (8, 10):

        new_email = "newprofile@example.com"

        response = api(
            "POST",
            "/profile/email-change",
            202,
            payload={
                "email": new_email,
            },
        )

        challenge_id = response[
            "challenge_id"
        ]

        challenge = db.get(
            OtpChallenge,
            UUID(challenge_id),
        )

        challenge.next_resend_at = (
            datetime.now(timezone.utc)
            - timedelta(seconds=1)
        )

        db.commit()

        fake_otp.clear()

        if n == 8:

            api(
                "POST",
                f"/auth/otp/{challenge_id}/resend",
            )

            case.check(
                new_email in fake_otp,
                True,
                "Delivered to new email",
            )

        else:

            api(
                "POST",
                f"/auth/otp/{challenge_id}/resend",
                404,
                headers=customers["bob_headers"],
            )

            case.check(
                len(fake_otp),
                0,
                "No OTP delivered",
            )

    elif n == 9:

        transfer = create_transfer(
            api,
            customers,
        )

        confirmation = confirm_transfer(
            api,
            transfer,
        )

        challenge_id = confirmation[
            "challenge_id"
        ]

        challenge = db.get(
            OtpChallenge,
            UUID(challenge_id),
        )

        challenge.next_resend_at = (
            datetime.now(timezone.utc)
            - timedelta(seconds=1)
        )

        db.commit()

        fake_otp.clear()

        api(
            "POST",
            f"/auth/otp/{challenge_id}/resend",
        )

        case.check(
            customers["alice"].email in fake_otp,
            True,
            "Delivered to sender",
        )

# =========================================================
# MODULE 17 - TRANSFER EXTENDED
# =========================================================

@cases("TRFX", [

    (
        "Xem chi tiết lệnh chuyển tiền bằng ID",
        "HTTP 200 và đúng transfer ID",
    ),

    (
        "Xem lệnh chuyển tiền không tồn tại",
        "HTTP 404",
    ),

    (
        "Tạo giao dịch từ tài khoản không thuộc người gửi",
        "HTTP 404",
    ),

    (
        "Chuyển tiền từ tài khoản bị đóng băng",
        "HTTP 400",
    ),

    (
        "Chuyển tiền đến tài khoản bị đóng băng",
        "HTTP 400",
    ),

    (
        "Xác nhận lại giao dịch đã hoàn thành",
        "Không tạo giao dịch mới",
    ),

    (
        "Xác thực lại giao dịch đã hoàn thành",
        "Không ghi nợ lần thứ hai",
    ),

    (
        "Xác thực giao dịch chưa được xác nhận",
        "HTTP 409",
    ),

])
def test_transfer_extended(
    case,
    api,
    customers,
    fake_otp,
    db,
):

    n = case.number

    if n == 1:

        transfer = create_transfer(
            api,
            customers,
        )

        result = api(
            "GET",
            f"/transfers/{transfer['id']}",
        )

        case.check(
            result["id"],
            transfer["id"],
            "Transfer ID",
        )

        case.check(
            result["status"],
            "draft",
            "Initial status",
        )

    elif n == 2:

        api(
            "GET",
            f"/transfers/{uuid4()}",
            404,
        )

    elif n == 3:

        payload = transfer_data(
            customers
        )

        payload["source_account_id"] = str(
            customers["bob_account"].id
        )

        api(
            "POST",
            "/transfers",
            404,
            payload=payload,
        )

    elif n in (4, 5):

        account = (
            customers["alice_account"]
            if n == 4
            else customers["bob_account"]
        )

        account.status = AccountStatus.frozen

        db.commit()

        api(
            "POST",
            "/transfers",
            400,
            payload=transfer_data(
                customers
            ),
        )

    elif n in (6, 7):

        transfer = complete_transfer(
            api,
            customers,
            fake_otp,
        )

        balance_before = get_balance(api)

        if n == 6:

            result = api(
                "POST",
                f"/transfers/{transfer['id']}/confirm",
            )

            case.check(
                result["transfer"]["status"],
                "completed",
                "Transfer status",
            )

        else:

            result = api(
                "POST",
                f"/transfers/{transfer['id']}/authenticate",
                payload={
                    "code": fake_otp[
                        customers["alice"].email
                    ],
                },
            )

            case.check(
                result["status"],
                "completed",
                "Transfer status",
            )

        balance_after = get_balance(api)

        case.check(
            balance_after,
            balance_before,
            "No additional debit",
        )

        history = api(
            "GET",
            "/transactions",
            params={
                "direction": "debit",
            },
        )

        case.check(
            history["total"],
            1,
            "Debit transaction count",
        )

    elif n == 8:

        transfer = create_transfer(
            api,
            customers,
        )

        api(
            "POST",
            f"/transfers/{transfer['id']}/authenticate",
            409,
            payload={
                "code": "123456",
            },
        )

        case.check(
            get_balance(api),
            Decimal("1000"),
            "Balance unchanged",
        )

# =========================================================
# MODULE 18 - CUSTOMER EXTENDED
# =========================================================

@cases("CUSX", [

    (
        "Kiểm tra trạng thái hoạt động của API",
        "HTTP 200 và status bằng ok",
    ),

    (
        "Xác nhận thay đổi email không có yêu cầu hợp lệ",
        "HTTP 400",
    ),

    (
        "Email bị sử dụng trước khi xác nhận OTP",
        "HTTP 409",
    ),

    (
        "Lọc lịch sử theo tài khoản",
        "Chỉ trả về giao dịch đúng tài khoản",
    ),

    (
        "Lọc lịch sử theo ngày bắt đầu và ngày kết thúc",
        "Trả về giao dịch nằm trong khoảng ngày",
    ),

    (
        "Lọc giao dịch ngoài khoảng ngày",
        "Không có giao dịch",
    ),

    (
        "Xem chi tiết giao dịch không tồn tại",
        "HTTP 404",
    ),

    (
        "Xem chi tiết giao dịch không thuộc tài khoản",
        "HTTP 404",
    ),

])
def test_customer_extended(
    case,
    api,
    customers,
    fake_otp,
    db,
):

    n = case.number

    if n == 1:

        result = api(
            "GET",
            "/health",
        )

        case.check(
            result["status"],
            "ok",
            "API health",
        )

    elif n == 2:

        api(
            "POST",
            "/profile/email-change/confirm",
            400,
            payload={
                "challenge_id": str(uuid4()),
                "code": "123456",
            },
        )

    elif n == 3:

        email = "temporary@example.com"

        response = api(
            "POST",
            "/profile/email-change",
            202,
            payload={
                "email": email,
            },
        )

        customers["bob"].email = email

        db.commit()

        api(
            "POST",
            "/profile/email-change/confirm",
            409,
            payload={
                "challenge_id": response["challenge_id"],
                "code": fake_otp[email],
            },
        )

        db.rollback()

        profile = api(
            "GET",
            "/profile",
        )

        case.check(
            profile["email"],
            "alice@example.com",
            "Original email preserved",
        )

    elif n == 4:

        account_id = str(
            customers["alice_account"].id
        )

        result = api(
            "GET",
            "/transactions",
            params={
                "account_id": account_id,
            },
        )

        case.check(
            result["total"],
            1,
            "Transaction count",
        )

        entries = result["items"][0]["entries"]

        case.check(
            any(
                entry["account_id"] == account_id
                for entry in entries
            ),
            True,
            "Account ownership",
        )

    elif n in (5, 6):

        transaction = db.query(Transaction).filter(
            Transaction.reference == "TEST-FUNDING",
        ).one()

        vietnam_timezone = timezone(
            timedelta(hours=7)
        )

        transaction_date = (
            transaction.created_at
            .astimezone(vietnam_timezone)
            .date()
        )

        if n == 5:

            start_date = transaction_date

            end_date = transaction_date

        else:

            start_date = (
                transaction_date
                + timedelta(days=1)
            )

            end_date = (
                transaction_date
                + timedelta(days=2)
            )

        result = api(
            "GET",
            "/transactions",
            params={
                "start_date": start_date.isoformat(),
                "end_date": end_date.isoformat(),
            },
        )

        case.check(
            result["total"],
            1 if n == 5 else 0,
            "Filtered transactions",
        )

    elif n == 7:

        api(
            "GET",
            f"/transactions/{uuid4()}",
            404,
        )

    elif n == 8:

        transaction = db.query(Transaction).filter(
            Transaction.reference == "TEST-FUNDING",
        ).one()

        api(
            "GET",
            f"/transactions/{transaction.id}",
            404,
            headers=customers["bob_headers"],
        )

# =========================================================
# MODULE 19 - ADMIN EXTENDED
# =========================================================

@cases("ADMX", [

    (
        "Lọc khách hàng theo trạng thái hoạt động",
        "Chỉ trả về khách hàng active",
    ),

    (
        "Xem chi tiết khách hàng không tồn tại",
        "HTTP 404",
    ),

    (
        "Khóa khách hàng không tồn tại",
        "HTTP 404",
    ),

    (
        "Mở khóa khách hàng không tồn tại",
        "HTTP 404",
    ),

])
def test_admin_extended(
    case,
    api,
    customers,
    admin_headers,
):

    n = case.number

    path = "/admin/customers"

    if n == 1:

        result = api(
            "GET",
            path,
            headers=admin_headers,
            params={
                "account_status": "active",
            },
        )

        case.check(
            result["total"] >= 2,
            True,
            "Active customers found",
        )

        case.check(
            all(
                customer["status"] == "active"
                for customer in result["items"]
            ),
            True,
            "All customers are active",
        )

    elif n == 2:

        api(
            "GET",
            f"{path}/{uuid4()}",
            404,
            headers=admin_headers,
        )

    elif n == 3:

        api(
            "POST",
            f"{path}/{uuid4()}/lock",
            404,
            headers=admin_headers,
            params={
                "reason": "Automation testing",
            },
        )

    elif n == 4:

        api(
            "POST",
            f"{path}/{uuid4()}/unlock",
            404,
            headers=admin_headers,
            params={
                "reason": "Automation testing",
            },
        )
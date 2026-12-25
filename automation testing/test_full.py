from datetime import datetime, timedelta, timezone
from decimal import Decimal
from uuid import UUID, uuid4

from fastapi.testclient import TestClient

from app.db.models import (
    OtpChallenge,
    UserStatus,
)

from helpers import (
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
# MODULE 01 - REGISTRATION
# =========================================================

@cases("REG", [

    ("Đăng ký tài khoản hợp lệ",
     "HTTP 201 và nhận challenge_id"),

    ("Kích hoạt tài khoản bằng OTP hợp lệ",
     "HTTP 201 và tạo tài khoản ngân hàng"),

    ("Đăng ký email đã tồn tại",
     "HTTP 409"),

    ("Đăng ký số điện thoại đã tồn tại",
     "HTTP 409"),

    ("Email không đúng định dạng",
     "HTTP 422"),

    ("Số điện thoại quá ngắn",
     "HTTP 422"),

    ("Họ tên chỉ có một ký tự",
     "HTTP 422"),

    ("Mật khẩu dưới 8 ký tự",
     "HTTP 422"),

])
def test_registration(
    case,
    api,
    customers,
    fake_otp,
):

    n = case.number

    data = registration_data()

    if n == 1:

        response = api(
            "POST",
            "/auth/register",
            201,
            payload=data,
        )

        case.check(
            bool(response["challenge_id"]),
            True,
            "Challenge created",
        )

    elif n == 2:

        challenge_id = register_customer(api)

        response = api(
            "POST",
            "/auth/register/verify",
            201,
            payload={
                "challenge_id": challenge_id,
                "code": fake_otp[data["email"]],
            },
        )

        case.check(
            bool(response["account_id"]),
            True,
            "Account created",
        )

    else:

        invalid_data = {

            3: (
                "email",
                customers["alice"].email,
                409,
            ),

            4: (
                "phone",
                customers["alice"].phone,
                409,
            ),

            5: (
                "email",
                "invalid-email",
                422,
            ),

            6: (
                "phone",
                "123",
                422,
            ),

            7: (
                "full_name",
                "A",
                422,
            ),

            8: (
                "password",
                "1234567",
                422,
            ),
        }

        field, value, expected = invalid_data[n]

        data[field] = value

        api(
            "POST",
            "/auth/register",
            expected,
            payload=data,
        )

# =========================================================
# MODULE 02 - LOGIN AND AUTHENTICATION
# =========================================================

@cases("AUTH", [

    ("Đăng nhập bằng email hợp lệ",
     "HTTP 200 và có access token"),

    ("Đăng nhập bằng số điện thoại hợp lệ",
     "HTTP 200"),

    ("Đăng nhập tài khoản không tồn tại",
     "HTTP 401"),

    ("Đăng nhập sai mật khẩu",
     "HTTP 401"),

    ("Bỏ trống tên đăng nhập",
     "HTTP 422"),

    ("Bỏ trống mật khẩu",
     "HTTP 422"),

    ("Mật khẩu dưới độ dài tối thiểu",
     "HTTP 422"),

    ("Đăng nhập tài khoản bị khóa",
     "HTTP 403"),

    ("Đăng nhập đúng đặt lại bộ đếm sai",
     "failed_login_count bằng 0"),

    ("Đăng nhập tài khoản Admin",
     "Có vai trò ADMIN"),

])
def test_authentication(
    case,
    api,
    customers,
    db,
    admin_headers,
):

    n = case.number

    alice = customers["alice"]

    data = {
        "identifier": alice.email,
        "password": customers["password"],
    }

    if n == 1:

        response = login_customer(
            api,
            customers,
        )

        case.check(
            bool(response["access_token"]),
            True,
            "Access token issued",
        )

    elif n == 2:

        data["identifier"] = alice.phone

        api(
            "POST",
            "/auth/login",
            payload=data,
        )

    elif n in (3, 4, 5, 6, 7):

        invalid_data = {

            3: (
                "identifier",
                "missing@example.com",
                401,
            ),

            4: (
                "password",
                "WrongPassword123!",
                401,
            ),

            5: (
                "identifier",
                "",
                422,
            ),

            6: (
                "password",
                "",
                422,
            ),

            7: (
                "password",
                "1234567",
                422,
            ),
        }

        field, value, expected = invalid_data[n]

        data[field] = value

        api(
            "POST",
            "/auth/login",
            expected,
            payload=data,
        )

    elif n == 8:

        alice.status = UserStatus.locked

        db.commit()

        api(
            "POST",
            "/auth/login",
            403,
            payload=data,
        )

    elif n == 9:

        alice.failed_login_count = 3

        db.commit()

        login_customer(
            api,
            customers,
        )

        db.refresh(alice)

        case.check(
            alice.failed_login_count,
            0,
            "Failed login count",
        )

    elif n == 10:

        result = api(
            "GET",
            "/auth/me",
            headers=admin_headers,
        )

        case.check(
            "ADMIN" in result["roles"],
            True,
            "Admin role",
        )

# =========================================================
# MODULE 03 - OTP VERIFICATION
# =========================================================

@cases("OTP", [

    ("Xác thực OTP chính xác",
     "HTTP 201"),

    ("Xác thực OTP không chính xác",
     "HTTP 400"),

    ("Xác thực OTP đã hết hạn",
     "HTTP 400"),

    ("OTP chỉ có 5 chữ số",
     "HTTP 422"),

    ("OTP có 7 chữ số",
     "HTTP 422"),

    ("OTP chứa ký tự chữ",
     "HTTP 422"),

    ("Gửi lại OTP trong thời gian chờ",
     "HTTP 429"),

    ("Gửi lại OTP sau thời gian chờ",
     "HTTP 200"),

])
def test_otp(
    case,
    api,
    fake_otp,
    db,
):

    n = case.number

    challenge_id = register_customer(api)

    email = registration_data()["email"]

    correct_code = fake_otp[email]

    payload = {
        "challenge_id": challenge_id,
        "code": correct_code,
    }

    if n == 1:

        api(
            "POST",
            "/auth/register/verify",
            201,
            payload=payload,
        )

    elif n == 2:

        payload["code"] = (
            "000000"
            if correct_code != "000000"
            else "000001"
        )

        api(
            "POST",
            "/auth/register/verify",
            400,
            payload=payload,
        )

    elif n == 3:

        challenge = db.get(
            OtpChallenge,
            UUID(challenge_id),
        )

        challenge.expires_at = (
            datetime.now(timezone.utc)
            - timedelta(minutes=1)
        )

        db.commit()

        api(
            "POST",
            "/auth/register/verify",
            400,
            payload=payload,
        )

    elif n in (4, 5, 6):

        invalid_codes = {
            4: "12345",
            5: "1234567",
            6: "123A56",
        }

        payload["code"] = invalid_codes[n]

        api(
            "POST",
            "/auth/register/verify",
            422,
            payload=payload,
        )

    elif n == 7:

        api(
            "POST",
            f"/auth/otp/{challenge_id}/resend",
            429,
        )

    elif n == 8:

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

        response = api(
            "POST",
            f"/auth/otp/{challenge_id}/resend",
        )

        case.check(
            response["challenge_id"],
            challenge_id,
            "Challenge ID",
        )

        case.check(
            email in fake_otp,
            True,
            "New OTP delivered",
        )

# =========================================================
# MODULE 04 - SESSION MANAGEMENT
# =========================================================

@cases("SES", [

    ("Truy cập thông tin với phiên hợp lệ",
     "HTTP 200"),

    ("Truy cập khi không có token",
     "HTTP 401"),

    ("Đăng xuất thành công",
     "HTTP 204"),

    ("Sử dụng phiên sau đăng xuất",
     "HTTP 401"),

    ("Làm mới phiên đăng nhập",
     "HTTP 200 và cấp refresh token mới"),

    ("Sử dụng lại refresh token cũ",
     "HTTP 401"),

])
def test_session(
    case,
    api,
    customers,
):

    n = case.number

    if n == 1:

        result = api(
            "GET",
            "/auth/me",
        )

        case.check(
            result["email"],
            customers["alice"].email,
            "Current user",
        )

    elif n == 2:

        api(
            "GET",
            "/auth/me",
            401,
            headers={},
        )

    elif n == 3:

        api(
            "POST",
            "/auth/logout",
            204,
        )

    elif n == 4:

        api(
            "POST",
            "/auth/logout",
            204,
        )

        api(
            "GET",
            "/auth/me",
            401,
        )

    elif n in (5, 6):

        session = login_customer(
            api,
            customers,
        )

        old_token = session["refresh_token"]

        refreshed = api(
            "POST",
            "/auth/refresh",
            payload={
                "refresh_token": old_token,
            },
        )

        if n == 5:

            case.check(
                refreshed["refresh_token"] != old_token,
                True,
                "Refresh token rotated",
            )

        else:

            api(
                "POST",
                "/auth/refresh",
                401,
                payload={
                    "refresh_token": old_token,
                },
            )

# =========================================================
# MODULE 05 - PASSWORD MANAGEMENT
# =========================================================

@cases("PWD", [

    ("Yêu cầu đặt lại mật khẩu hợp lệ",
     "HTTP 200 và nhận challenge_id"),

    ("Yêu cầu đặt lại mật khẩu tài khoản không tồn tại",
     "HTTP 404"),

    ("Đặt lại mật khẩu bằng OTP đúng",
     "HTTP 204"),

    ("Đặt lại mật khẩu với mật khẩu quá ngắn",
     "HTTP 422"),

    ("Đổi mật khẩu hợp lệ",
     "HTTP 204"),

    ("Đổi mật khẩu với mật khẩu mới quá ngắn",
     "HTTP 422"),

    ("Phiên cũ bị thu hồi sau đổi mật khẩu",
     "HTTP 401"),

    ("Đăng nhập bằng mật khẩu mới",
     "HTTP 200"),

])
def test_password(
    case,
    api,
    customers,
    fake_otp,
):

    n = case.number

    email = customers["alice"].email

    new_password = "UpdatedPassword123!"

    if n == 1:

        response = api(
            "POST",
            "/auth/password-reset",
            params={
                "identifier": email,
            },
        )

        case.check(
            bool(response["challenge_id"]),
            True,
            "Challenge created",
        )

    elif n == 2:

        api(
            "POST",
            "/auth/password-reset",
            404,
            params={
                "identifier": "missing@example.com",
            },
        )

    elif n in (3, 4):

        response = api(
            "POST",
            "/auth/password-reset",
            params={
                "identifier": email,
            },
        )

        api(
            "POST",
            "/auth/password-reset/confirm",
            204 if n == 3 else 422,
            payload={
                "challenge_id": response["challenge_id"],
                "code": fake_otp[email],
                "new_password": (
                    new_password
                    if n == 3
                    else "123"
                ),
            },
        )

    else:

        api(
            "POST",
            "/auth/change-password",
            422 if n == 6 else 204,
            payload={
                "current_password": customers["password"],
                "new_password": (
                    "123"
                    if n == 6
                    else new_password
                ),
            },
        )

        if n == 7:

            api(
                "GET",
                "/auth/me",
                401,
            )

        elif n == 8:

            response = api(
                "POST",
                "/auth/login",
                payload={
                    "identifier": email,
                    "password": new_password,
                },
            )

            case.check(
                bool(response["access_token"]),
                True,
                "Login with new password",
            )

# =========================================================
# MODULE 06 - USER PROFILE
# =========================================================

@cases("PRF", [

    ("Xem thông tin cá nhân",
     "HTTP 200 và đúng tài khoản"),

    ("Cập nhật họ tên hợp lệ",
     "Họ tên được chuẩn hóa"),

    ("Cập nhật họ tên chỉ chứa khoảng trắng",
     "HTTP 422"),

    ("Cập nhật hồ sơ không có dữ liệu",
     "HTTP 400"),

    ("Thay đổi sang email đã tồn tại",
     "HTTP 409"),

    ("Thay đổi sang email hiện tại",
     "HTTP 400"),

    ("Kiểm tra email trước khi xác thực OTP",
     "Email cũ được giữ nguyên"),

    ("Thay đổi email bằng OTP hợp lệ",
     "Email mới được cập nhật"),

])
def test_profile(
    case,
    api,
    customers,
    fake_otp,
):

    n = case.number

    old_email = customers["alice"].email

    new_email = "updated@example.com"

    if n == 1:

        result = api(
            "GET",
            "/profile",
        )

        case.check(
            result["email"],
            old_email,
            "Profile email",
        )

    elif n == 2:

        result = api(
            "PATCH",
            "/profile",
            payload={
                "full_name": "  Alice   Updated  ",
            },
        )

        case.check(
            result["full_name"],
            "Alice Updated",
            "Full name",
        )

    elif n == 3:

        api(
            "PATCH",
            "/profile",
            422,
            payload={
                "full_name": "   ",
            },
        )

    elif n == 4:

        api(
            "PATCH",
            "/profile",
            400,
            payload={},
        )

    elif n in (5, 6):

        api(
            "POST",
            "/profile/email-change",
            409 if n == 5 else 400,
            payload={
                "email": (
                    customers["bob"].email
                    if n == 5
                    else old_email
                ),
            },
        )

    elif n in (7, 8):

        request = api(
            "POST",
            "/profile/email-change",
            202,
            payload={
                "email": new_email,
            },
        )

        if n == 8:

            api(
                "POST",
                "/profile/email-change/confirm",
                payload={
                    "challenge_id": request["challenge_id"],
                    "code": fake_otp[new_email],
                },
            )

        profile = api(
            "GET",
            "/profile",
        )

        case.check(
            profile["email"],
            new_email if n == 8 else old_email,
            "Profile email",
        )

# =========================================================
# MODULE 07 - ACCOUNT MANAGEMENT
# =========================================================

@cases("ACC", [

    ("Xem danh sách tài khoản",
     "Có đúng một tài khoản của Alice"),

    ("Xem chi tiết tài khoản",
     "Trả về đúng số tài khoản"),

    ("Kiểm tra số dư tài khoản",
     "Số dư bằng 1000 VND"),

    ("Kiểm tra đơn vị tiền tệ",
     "Đơn vị VND"),

    ("Xem tài khoản của khách hàng khác",
     "HTTP 404"),

    ("Xem số dư của khách hàng khác",
     "HTTP 404"),

])
def test_account(
    case,
    api,
    customers,
):

    n = case.number

    account = customers["alice_account"]

    path = f"/accounts/{account.id}"

    if n == 1:

        result = api(
            "GET",
            "/accounts",
        )

        case.check(
            len(result),
            1,
            "Account count",
        )

        case.check(
            result[0]["id"],
            str(account.id),
            "Account ID",
        )

    elif n == 2:

        result = api(
            "GET",
            path,
        )

        case.check(
            result["account_number"],
            account.account_number,
            "Account number",
        )

    elif n == 3:

        result = api(
            "GET",
            path + "/balance",
        )

        case.check(
            Decimal(str(result["balance"])),
            Decimal("1000"),
            "Balance",
        )

    elif n == 4:

        result = api(
            "GET",
            path,
        )

        case.check(
            result["currency"],
            "VND",
            "Currency",
        )

    elif n == 5:

        api(
            "GET",
            path,
            404,
            headers=customers["bob_headers"],
        )

    elif n == 6:

        api(
            "GET",
            path + "/balance",
            404,
            headers=customers["bob_headers"],
        )

# =========================================================
# MODULE 08 - BENEFICIARY MANAGEMENT
# =========================================================

@cases("BEN", [

    ("Xem danh sách người thụ hưởng rỗng",
     "Danh sách rỗng"),

    ("Thêm người thụ hưởng nội bộ",
     "HTTP 201 và is_internal bằng True"),

    ("Thêm người thụ hưởng ngân hàng khác",
     "HTTP 201"),

    ("Xem danh sách sau khi thêm",
     "Có một người thụ hưởng"),

    ("Thêm trùng người thụ hưởng nội bộ",
     "HTTP 409"),

    ("Thêm trùng người thụ hưởng khác ngân hàng",
     "HTTP 409"),

    ("Chỉnh sửa tên gợi nhớ",
     "Cập nhật thành công"),

    ("Chỉnh sửa người thụ hưởng của người khác",
     "HTTP 404"),

    ("Xóa người thụ hưởng hợp lệ",
     "HTTP 204 và danh sách rỗng"),

    ("Xóa người thụ hưởng của người khác",
     "HTTP 404"),

    ("Chỉnh sửa trùng người thụ hưởng nội bộ",
     "HTTP 409 và chỉ một bản ghi khớp"),

    ("Chỉnh sửa trùng người thụ hưởng liên ngân hàng",
     "HTTP 409 và chỉ một bản ghi khớp"),

])
def test_beneficiary(
    case,
    api,
    customers,
    client,
    db,
):

    n = case.number

    path = "/beneficiaries"

    if n == 1:

        result = api(
            "GET",
            path,
        )

        case.check(
            len(result),
            0,
            "Beneficiary count",
        )

    elif n == 2:

        result = create_beneficiary(api)

        case.check(
            result["is_internal"],
            True,
            "Internal beneficiary",
        )

    elif n == 3:

        create_beneficiary(
            api,
            "987654321",
            "SIM",
        )

    elif n == 4:

        create_beneficiary(api)

        result = api(
            "GET",
            path,
        )

        case.check(
            len(result),
            1,
            "Beneficiary count",
        )

    elif n in (5, 6):

        bank = None if n == 5 else "SIM"

        number = (
            "100000000002"
            if n == 5
            else "987654321"
        )

        create_beneficiary(
            api,
            number,
            bank,
        )

        api(
            "POST",
            path,
            409,
            payload=beneficiary_data(
                number,
                bank,
            ),
        )

    elif n in (7, 8):

        item = create_beneficiary(api)

        data = beneficiary_data()

        data["nickname"] = "Updated Bob"

        headers = (
            customers["alice_headers"]
            if n == 7
            else customers["bob_headers"]
        )

        api(
            "PATCH",
            f"{path}/{item['id']}",
            200 if n == 7 else 404,
            headers=headers,
            payload=data,
        )

        if n == 7:

            result = api(
                "GET",
                path,
            )

            case.check(
                result[0]["nickname"],
                "Updated Bob",
                "Nickname",
            )

    elif n in (9, 10):

        item = create_beneficiary(api)

        headers = (
            customers["alice_headers"]
            if n == 9
            else customers["bob_headers"]
        )

        api(
            "DELETE",
            f"{path}/{item['id']}",
            204 if n == 9 else 404,
            headers=headers,
        )

        result = api(
            "GET",
            path,
        )

        case.check(
            len(result),
            0 if n == 9 else 1,
            "Remaining beneficiaries",
        )

    elif n in (11, 12):

        bank = None if n == 11 else "SIM"

        create_beneficiary(
            api,
            "123456789",
            bank,
        )

        second = create_beneficiary(
            api,
            "123456780",
            bank,
        )

        with TestClient(
            client.app,
            raise_server_exceptions=False,
        ) as http:

            response = http.patch(
                f"{path}/{second['id']}",
                headers=customers["alice_headers"],
                json=beneficiary_data(
                    "123456789",
                    bank,
                ),
            )

        db.rollback()

        result = api(
            "GET",
            path,
        )

        matches = [
            item
            for item in result
            if item["account_number"] == "123456789"
            and item["bank_code"] == bank
        ]

        case.check(
            (response.status_code, len(matches)),
            (409, 1),
            "HTTP status and matching records",
        )

# =========================================================
# MODULE 09 - MONEY TRANSFER
# =========================================================

@cases("TRF", [

    ("Chuyển số tiền âm",
     "HTTP 422"),

    ("Chuyển số tiền bằng 0",
     "HTTP 422"),

    ("Chuyển đúng số dư khả dụng",
     "HTTP 201"),

    ("Chuyển vượt số dư",
     "HTTP 400"),

    ("Chuyển đúng hạn mức 50 triệu nhưng thiếu số dư",
     "HTTP 400"),

    ("Chuyển vượt hạn mức 50 triệu",
     "HTTP 422"),

    ("Chuyển đến tài khoản không tồn tại",
     "HTTP 404"),

    ("Chuyển đến chính tài khoản nguồn",
     "HTTP 400"),

    ("Tạo lại yêu cầu với cùng idempotency key",
     "Trả về cùng transfer ID"),

    ("Sử dụng cùng key nhưng thay đổi số tiền",
     "HTTP 409"),

    ("Xác nhận chuyển tiền hợp lệ",
     "pending_authentication"),

    ("Xác nhận lại khi đang chờ OTP",
     "HTTP 409"),

    ("Xác thực chuyển tiền bằng OTP sai",
     "HTTP 400 và không trừ tiền"),

    ("Hoàn thành chuyển tiền nội bộ",
     "completed"),

    ("Kiểm tra số dư sau chuyển tiền",
     "Alice 900 VND và Bob 100 VND"),

    ("Tra cứu giao dịch bằng mã tham chiếu",
     "Đúng transfer ID và trạng thái"),

    ("Tra cứu giao dịch của người khác",
     "HTTP 404"),

    ("Chuyển tiền liên ngân hàng mô phỏng",
     "pending_external"),

])
def test_transfer(
    case,
    api,
    customers,
    fake_otp,
):

    n = case.number

    if n <= 6:

        values = {

            1: ("-1", 422),

            2: ("0", 422),

            3: ("1000", 201),

            4: ("1001", 400),

            5: ("50000000", 400),

            6: ("50000001", 422),

        }

        amount, status = values[n]

        api(
            "POST",
            "/transfers",
            status,
            payload=transfer_data(
                customers,
                amount,
            ),
        )

        case.check(
            get_balance(api),
            Decimal("1000"),
            "Balance before authentication",
        )

    elif n in (7, 8):

        data = transfer_data(customers)

        data["destination_account_number"] = (
            "999999999999"
            if n == 7
            else customers["alice_account"].account_number
        )

        api(
            "POST",
            "/transfers",
            404 if n == 7 else 400,
            payload=data,
        )

    elif n in (9, 10):

        data = transfer_data(customers)

        first = api(
            "POST",
            "/transfers",
            201,
            payload=data,
        )

        if n == 9:

            second = api(
                "POST",
                "/transfers",
                201,
                payload=data,
            )

            case.check(
                second["id"],
                first["id"],
                "Transfer ID",
            )

        else:

            data["amount"] = "200"

            api(
                "POST",
                "/transfers",
                409,
                payload=data,
            )

    elif n in (11, 12, 13):

        transfer = create_transfer(
            api,
            customers,
        )

        confirmation = confirm_transfer(
            api,
            transfer,
        )

        if n == 11:

            case.check(
                confirmation["transfer"]["status"],
                "pending_authentication",
                "Transfer status",
            )

        elif n == 12:

            api(
                "POST",
                f"/transfers/{transfer['id']}/confirm",
                409,
            )

        else:

            correct = fake_otp[
                customers["alice"].email
            ]

            wrong = (
                "000000"
                if correct != "000000"
                else "000001"
            )

            api(
                "POST",
                f"/transfers/{transfer['id']}/authenticate",
                400,
                payload={
                    "code": wrong,
                },
            )

            case.check(
                get_balance(api),
                Decimal("1000"),
                "Balance after invalid OTP",
            )

    elif n in (14, 15, 16, 17, 18):

        transfer = complete_transfer(
            api,
            customers,
            fake_otp,
            external=(n == 18),
        )

        if n == 14:

            case.check(
                transfer["status"],
                "completed",
                "Transfer status",
            )

        elif n == 15:

            sender = get_balance(api)

            receiver = get_balance(
                api,
                customers["bob_headers"],
            )

            case.check(
                sender,
                Decimal("900"),
                "Sender balance",
            )

            case.check(
                receiver,
                Decimal("100"),
                "Receiver balance",
            )

            case.check(
                sender + receiver,
                Decimal("1000"),
                "Total balance",
            )

        elif n in (16, 17):

            reference = transfer["reference"]

            headers = (
                customers["alice_headers"]
                if n == 16
                else customers["bob_headers"]
            )

            result = api(
                "GET",
                f"/transfers/by-reference/{reference}",
                200 if n == 16 else 404,
                headers=headers,
            )

            if n == 16:

                case.check(
                    result["id"],
                    transfer["id"],
                    "Transfer ID",
                )

                case.check(
                    result["status"],
                    "completed",
                    "Transfer status",
                )

        else:

            case.check(
                transfer["status"],
                "pending_external",
                "External transfer status",
            )

# =========================================================
# MODULE 10 - TRANSACTION HISTORY
# =========================================================

@cases("HIS", [

    ("Xem lịch sử giao dịch",
     "Có dữ liệu giao dịch ban đầu"),

    ("Lọc giao dịch tiền vào",
     "Bob có một giao dịch ghi có"),

    ("Lọc giao dịch tiền ra",
     "Alice có một giao dịch ghi nợ"),

    ("Xem chi tiết giao dịch",
     "Đúng số tiền và chiều giao dịch"),

    ("Kiểm tra che số tài khoản đối tác",
     "Không hiển thị đầy đủ tài khoản khác chủ"),

    ("Ngày bắt đầu lớn hơn ngày kết thúc",
     "HTTP 400"),

    ("Ngày không tồn tại trong lịch",
     "HTTP 422"),

    ("Kiểm tra phân trang lịch sử",
     "Hai trang trả về hai giao dịch khác nhau"),

])
def test_history(
    case,
    api,
    customers,
    fake_otp,
):

    n = case.number

    if n == 1:

        result = api(
            "GET",
            "/transactions",
        )

        case.check(
            result["total"],
            1,
            "Initial transaction count",
        )

    elif n in (2, 3, 4, 5):

        transfer = complete_transfer(
            api,
            customers,
            fake_otp,
        )

        direction = (
            "credit"
            if n == 2
            else "debit"
        )

        headers = (
            customers["bob_headers"]
            if n == 2
            else customers["alice_headers"]
        )

        result = api(
            "GET",
            "/transactions",
            headers=headers,
            params={
                "direction": direction,
            },
        )

        case.check(
            result["total"],
            1,
            "Transaction count",
        )

        transaction = result["items"][0]

        case.check(
            transaction["transfer_id"],
            transfer["id"],
            "Related transfer",
        )

        if n in (4, 5):

            detail = api(
                "GET",
                f"/transactions/{transaction['id']}",
                headers=headers,
            )

            if n == 4:

                case.check(
                    detail["direction"],
                    "debit",
                    "Direction",
                )

                case.check(
                    Decimal(str(detail["amount"])),
                    Decimal("100"),
                    "Transaction amount",
                )

            else:

                counterparty = detail["counterparty"]

                case.check(
                    counterparty["account_number"],
                    None,
                    "Full account number",
                )

                case.check(
                    counterparty[
                        "account_number_masked"
                    ].endswith("0002"),
                    True,
                    "Masked account number",
                )

    elif n == 6:

        api(
            "GET",
            "/transactions",
            400,
            params={
                "start_date": "2026-12-31",
                "end_date": "2026-12-01",
            },
        )

    elif n == 7:

        api(
            "GET",
            "/transactions",
            422,
            params={
                "start_date": "2026-02-30",
            },
        )

    elif n == 8:

        complete_transfer(
            api,
            customers,
            fake_otp,
            "100",
        )

        complete_transfer(
            api,
            customers,
            fake_otp,
            "200",
        )

        pages = []

        for page in [1, 2]:

            result = api(
                "GET",
                "/transactions",
                params={
                    "direction": "debit",
                    "page": page,
                    "page_size": 1,
                },
            )

            case.check(
                result["total"],
                2,
                "Total transactions",
            )

            case.check(
                len(result["items"]),
                1,
                "Page size",
            )

            pages.append(
                result["items"][0]["id"]
            )

        case.check(
            pages[0] != pages[1],
            True,
            "Different transactions",
        )

# =========================================================
# MODULE 11 - NOTIFICATIONS
# =========================================================

@cases("NOT", [

    ("Xem danh sách thông báo rỗng",
     "Không có thông báo chưa đọc"),

    ("Kiểm tra thông báo sau chuyển tiền",
     "Có một thông báo mới"),

    ("Kiểm tra trường user_id trong thông báo",
     "user_id đúng chủ sở hữu"),

    ("Đánh dấu thông báo đã đọc",
     "HTTP 204 và unread_count bằng 0"),

    ("Lọc thông báo chưa đọc",
     "Không trả thông báo đã đọc"),

    ("Đọc thông báo của tài khoản khác",
     "HTTP 404"),

])
def test_notification(
    case,
    api,
    customers,
    fake_otp,
):

    n = case.number

    if n == 1:

        result = api(
            "GET",
            "/notifications",
        )

        case.check(
            result["unread_count"],
            0,
            "Unread count",
        )

        case.check(
            len(result["items"]),
            0,
            "Notification count",
        )

        return

    transfer = complete_transfer(
        api,
        customers,
        fake_otp,
    )

    result = api(
        "GET",
        "/notifications",
    )

    notification = result["items"][0]

    if n == 2:

        case.check(
            result["unread_count"],
            1,
            "Unread count",
        )

        case.check(
            notification["transfer_id"],
            transfer["id"],
            "Transfer ID",
        )

    elif n == 3:

        case.check(
            notification["user_id"],
            str(customers["alice"].id),
            "Notification owner",
        )

    elif n in (4, 5):

        api(
            "POST",
            f"/notifications/{notification['id']}/read",
            204,
        )

        updated = api(
            "GET",
            "/notifications",
            params={
                "unread_only": n == 5,
            },
        )

        case.check(
            updated["unread_count"],
            0,
            "Unread count",
        )

        if n == 5:

            case.check(
                len(updated["items"]),
                0,
                "Unread notifications",
            )

    elif n == 6:

        api(
            "POST",
            f"/notifications/{notification['id']}/read",
            404,
            headers=customers["bob_headers"],
        )

        unchanged = api(
            "GET",
            "/notifications",
        )

        case.check(
            unchanged["unread_count"],
            1,
            "Owner unread count",
        )

# =========================================================
# MODULE 12 - ADMINISTRATION
# =========================================================

@cases("ADM", [

    ("Kiểm tra phiên đăng nhập Admin",
     "Có vai trò ADMIN"),

    ("Customer truy cập chức năng Admin",
     "HTTP 403"),

    ("Admin xem danh sách khách hàng",
     "Có ít nhất hai khách hàng"),

    ("Admin tìm kiếm khách hàng tồn tại",
     "Tìm thấy Bob"),

    ("Admin tìm kiếm khách hàng không tồn tại",
     "Không có kết quả"),

    ("Admin xem chi tiết khách hàng",
     "Thông tin đúng khách hàng Bob"),

    ("Admin khóa khách hàng",
     "Trạng thái locked"),

    ("Khách hàng đăng nhập sau khi bị khóa",
     "HTTP 403"),

    ("Admin mở khóa khách hàng",
     "Trạng thái active"),

    ("Khách hàng đăng nhập sau khi mở khóa",
     "HTTP 200"),

    ("Admin xem danh sách vai trò",
     "Có vai trò CUSTOMER và ADMIN"),

    ("Admin gán vai trò hợp lệ",
     "HTTP 200 và có role CUSTOMER"),

    ("Admin gán vai trò không tồn tại",
     "HTTP 404"),

    ("Admin thay đổi vai trò của chính mình",
     "HTTP 400"),

    ("Kiểm tra Audit Log sau thao tác quản trị",
     "Tồn tại sự kiện customer.lock"),

])
def test_admin(
    case,
    api,
    customers,
    admin_headers,
):

    n = case.number

    h = admin_headers

    bob = customers["bob"]

    uid = str(bob.id)

    path = "/admin/customers"

    if n == 1:

        result = api(
            "GET",
            "/auth/me",
            headers=h,
        )

        case.check(
            "ADMIN" in result["roles"],
            True,
            "Admin role",
        )

    elif n == 2:

        api(
            "GET",
            path,
            403,
            headers=customers["alice_headers"],
        )

    elif n == 3:

        result = api(
            "GET",
            path,
            headers=h,
        )

        case.check(
            result["total"] >= 2,
            True,
            "Customer list available",
        )

    elif n == 4:

        result = api(
            "GET",
            path,
            headers=h,
            params={
                "q": "bob",
            },
        )

        case.check(
            result["total"],
            1,
            "Search result count",
        )

        case.check(
            result["items"][0]["id"],
            uid,
            "Customer ID",
        )

    elif n == 5:

        result = api(
            "GET",
            path,
            headers=h,
            params={
                "q": "missing_customer_se113",
            },
        )

        case.check(
            result["total"],
            0,
            "Search result count",
        )

    elif n == 6:

        result = api(
            "GET",
            f"{path}/{uid}",
            headers=h,
        )

        case.check(
            result["email"],
            bob.email,
            "Customer email",
        )

    elif n in (7, 8, 9, 10):

        admin_action(
            api,
            h,
            uid,
            "lock",
        )

        if n in (9, 10):

            admin_action(
                api,
                h,
                uid,
                "unlock",
            )

        if n in (7, 9):

            result = api(
                "GET",
                f"{path}/{uid}",
                headers=h,
            )

            case.check(
                result["status"],
                "locked" if n == 7 else "active",
                "Customer status",
            )

        else:

            api(
                "POST",
                "/auth/login",
                403 if n == 8 else 200,
                payload={
                    "identifier": bob.email,
                    "password": customers["password"],
                },
            )

    elif n == 11:

        roles = api(
            "GET",
            "/admin/roles",
            headers=h,
        )

        codes = [
            role["code"]
            for role in roles
        ]

        case.check(
            "CUSTOMER" in codes,
            True,
            "CUSTOMER role",
        )

        case.check(
            "ADMIN" in codes,
            True,
            "ADMIN role",
        )

    elif n == 12:

        result = api(
            "PUT",
            f"/admin/users/{uid}/role",
            headers=h,
            payload={
                "role_code": "CUSTOMER",
            },
        )

        case.check(
            "CUSTOMER" in result["roles"],
            True,
            "Assigned role",
        )

    elif n == 13:

        api(
            "PUT",
            f"/admin/users/{uid}/role",
            404,
            headers=h,
            payload={
                "role_code": "UNKNOWN_ROLE",
            },
        )

    elif n == 14:

        admin = api(
            "GET",
            "/auth/me",
            headers=h,
        )

        api(
            "PUT",
            f"/admin/users/{admin['id']}/role",
            400,
            headers=h,
            payload={
                "role_code": "CUSTOMER",
            },
        )

    elif n == 15:

        admin_action(
            api,
            h,
            uid,
            "lock",
        )

        logs = api(
            "GET",
            "/admin/audit-logs",
            headers=h,
        )

        found = any(
            log["action"] == "customer.lock"
            and str(log["target_id"]) == uid
            for log in logs
        )

        case.check(
            found,
            True,
            "Customer lock audit log",
        )


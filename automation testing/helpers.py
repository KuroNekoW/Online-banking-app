from decimal import Decimal
from uuid import uuid4

import pytest


# =========================================================
# MODULE INFORMATION
# =========================================================

MODULES = {

    "REG": (
        "Registration",
        "UC-C01",
        "FR-001, FR-002",
    ),

    "AUTH": (
        "Login & Authentication",
        "UC-C02",
        "FR-003, FR-004",
    ),

    "OTP": (
        "OTP Verification",
        "UC-C07",
        "FR-009",
    ),

    "SES": (
        "Session Management",
        "UC-C02, UC-C03",
        "FR-003, FR-005",
    ),

    "PWD": (
        "Password Management",
        "UC-C04, UC-C05, UC-C06",
        "FR-006, FR-007, FR-008",
    ),

    "PRF": (
        "User Profile",
        "UC-C13, UC-C14",
        "FR-010, FR-011, FR-012",
    ),

    "ACC": (
        "Account Management",
        "UC-C15, UC-C16, UC-C17",
        "FR-013–FR-016",
    ),

    "BEN": (
        "Beneficiary Management",
        "UC-C26, UC-C27, UC-C28, UC-C29",
        "FR-019",
    ),

    "TRF": (
        "Money Transfer",
        "UC-C22, UC-C23, UC-C32, UC-C33, UC-C34",
        "FR-017–FR-018, FR-020–FR-027",
    ),

    "HIS": (
        "Transaction History",
        "UC-C36, UC-C39",
        "FR-028, FR-029",
    ),

    "NOT": (
        "Notifications",
        "UC-C66",
        "FR-030–FR-032",
    ),

    "ADM": (
        "Administration",
        "UC-A01, UC-A03, UC-A04, UC-A07, UC-A08, UC-A10",
        "FR-033–FR-041",
    ),
}


# =========================================================
# TEST CASE DECORATOR
# =========================================================

def cases(prefix, definitions):

    parameters = []

    for index, definition in enumerate(
        definitions,
        start=1,
    ):

        name, expected = definition

        test_id = f"{prefix}-{index:03d}"

        parameters.append(
            pytest.param(
                (test_id, name, expected),
                id=test_id,
            )
        )

    return pytest.mark.parametrize(
        "case",
        parameters,
        indirect=True,
    )


# =========================================================
# TEST CASE METADATA
# =========================================================

class TestScenario:

    __test__ = False

    def __init__(
        self,
        request,
        test_id,
        name,
        expected,
    ):

        self.request = request

        self.test_id = test_id

        self.number = int(
            test_id.split("-")[1]
        )

        self.prefix = test_id.split("-")[0]

        self.name = name
        self.expected = expected

        self.actual = []

        module, use_case, requirement = MODULES[
            self.prefix
        ]

        self.add_property(
            "test_id",
            test_id,
        )

        self.add_property(
            "module",
            module,
        )

        self.add_property(
            "use_case",
            use_case,
        )

        self.add_property(
            "requirement",
            requirement,
        )

        self.add_property(
            "description",
            name,
        )

        self.add_property(
            "expected",
            expected,
        )

    def add_property(self, key, value):

        self.request.node.user_properties.append(
            (key, str(value))
        )

    def record(self, value):

        self.actual.append(
            str(value)
        )

    def check(
        self,
        actual,
        expected,
        label="Result",
    ):

        self.record(
            f"{label}: {actual}"
        )

        assert actual == expected, (
            f"{label} | "
            f"Expected: {expected} | "
            f"Actual: {actual}"
        )

    def finish(self):

        self.add_property(
            "actual",
            " | ".join(self.actual),
        )


@pytest.fixture
def case(request):

    test_id, name, expected = request.param

    scenario = TestScenario(
        request,
        test_id,
        name,
        expected,
    )

    yield scenario

    scenario.finish()


# =========================================================
# API HELPER
# =========================================================

@pytest.fixture
def api(client, customers, case):

    def call(
        method,
        path,
        expected=200,
        headers=None,
        payload=None,
        params=None,
    ):

        if headers is None:

            headers = customers[
                "alice_headers"
            ]

        response = client.request(
            method,
            path,
            headers=headers,
            json=payload,
            params=params,
        )

        case.record(
            f"{method} {path} -> HTTP {response.status_code}"
        )

        assert response.status_code == expected, (
            f"{method} {path} | "
            f"Expected HTTP {expected} | "
            f"Actual HTTP {response.status_code}"
        )

        if response.content:

            return response.json()

        return None

    return call


# =========================================================
# REGISTRATION DATA
# =========================================================

def registration_data():

    return {
        "email": "sample@example.com",
        "phone": "0901111111",
        "full_name": "Sample Customer",
        "password": "DemoPass123!",
    }


def register_customer(api):

    data = registration_data()

    response = api(
        "POST",
        "/auth/register",
        201,
        payload=data,
    )

    return response["challenge_id"]


# =========================================================
# LOGIN HELPER
# =========================================================

def login_customer(api, customers):

    return api(
        "POST",
        "/auth/login",
        payload={
            "identifier": customers["alice"].email,
            "password": customers["password"],
        },
    )


# =========================================================
# BENEFICIARY HELPER
# =========================================================

def beneficiary_data(
    number="100000000002",
    bank=None,
):

    return {
        "nickname": "Bob",
        "account_name": "Demo Bob",
        "account_number": number,
        "bank_code": bank,
    }


def create_beneficiary(
    api,
    number="100000000002",
    bank=None,
):

    return api(
        "POST",
        "/beneficiaries",
        201,
        payload=beneficiary_data(
            number,
            bank,
        ),
    )


# =========================================================
# TRANSFER HELPER
# =========================================================

def transfer_data(
    customers,
    amount="100",
    external=False,
):

    data = {
        "source_account_id": str(
            customers["alice_account"].id
        ),
        "destination_account_number": "100000000002",
        "amount": amount,
        "description": "SE113 Automation Testing",
        "idempotency_key": str(uuid4()),
    }

    if external:

        data["destination_bank_code"] = "SIM"

        data["destination_account_number"] = (
            "987654321"
        )

    return data


def create_transfer(
    api,
    customers,
    amount="100",
    external=False,
):

    return api(
        "POST",
        "/transfers",
        201,
        payload=transfer_data(
            customers,
            amount,
            external,
        ),
    )


def confirm_transfer(api, transfer):

    return api(
        "POST",
        f"/transfers/{transfer['id']}/confirm",
    )


def complete_transfer(
    api,
    customers,
    fake_otp,
    amount="100",
    external=False,
):

    transfer = create_transfer(
        api,
        customers,
        amount,
        external,
    )

    confirm_transfer(
        api,
        transfer,
    )

    code = fake_otp[
        customers["alice"].email
    ]

    return api(
        "POST",
        f"/transfers/{transfer['id']}/authenticate",
        payload={
            "code": code,
        },
    )


# =========================================================
# ACCOUNT HELPER
# =========================================================

def get_balance(api, headers=None):

    accounts = api(
        "GET",
        "/accounts",
        headers=headers,
    )

    return Decimal(
        str(accounts[0]["balance"])
    )


# =========================================================
# ADMIN HELPER
# =========================================================

def admin_action(
    api,
    admin_headers,
    user_id,
    action,
):

    return api(
        "POST",
        f"/admin/customers/{user_id}/{action}",
        204,
        headers=admin_headers,
        params={
            "reason": "SE113 Automation Testing"
        },
    )
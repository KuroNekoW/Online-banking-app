import os
import shutil
import subprocess
import sys
import tempfile

from pathlib import Path
from xml.etree import ElementTree as ET

from report import export_report


# =========================================================
# CONFIGURATION
# =========================================================

BASE_DIR = Path(__file__).resolve().parent

REPORT_DIR = BASE_DIR / "reports"

XML_REPORT = REPORT_DIR / "api.xml"

COVERAGE_JSON = REPORT_DIR / "coverage.json"

COVERAGE_HTML = REPORT_DIR / "coverage"

EXCEL_REPORT = (
    REPORT_DIR / "Automation_Test_Report.xlsx"
)

EXPECTED_DATABASE = (
    "postgresql+psycopg://qa:qa@db:5432/banking_test"
)

EXPECTED_TEST_CASES = 178

TEST_FILES = [
    "test_full.py",
    "test_extra.py",
    "test_coverage.py",
]

SUPPORT_FILES = [
    "helpers.py",
]


# =========================================================
# VALIDATE DATABASE
# =========================================================

def validate_database():

    database_url = os.environ.get(
        "TEST_DATABASE_URL"
    )

    if database_url != EXPECTED_DATABASE:

        raise RuntimeError(
            "Automation Testing must use the "
            "dedicated banking_test database."
        )

    print("[OK] Test database validated.")


# =========================================================
# VALIDATE REQUIRED FILES
# =========================================================

def validate_files():

    required_files = (
        TEST_FILES + SUPPORT_FILES
    )

    for filename in required_files:

        path = BASE_DIR / filename

        if not path.is_file():

            available = sorted(
                file.name
                for file in BASE_DIR.glob("*.py")
            )

            raise FileNotFoundError(
                f"Missing required file: {filename}\n"
                f"Available Python files: {available}"
            )

        print(
            f"[OK] Found {filename}"
        )

    conftest = Path(
        "/code/tests/conftest.py"
    )

    if not conftest.is_file():

        raise FileNotFoundError(
            "Cannot find backend/tests/conftest.py"
        )

    print("[OK] Found conftest.py")


# =========================================================
# PREPARE REPORT DIRECTORY
# =========================================================

def prepare_reports():

    REPORT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    generated_files = [
        XML_REPORT,
        COVERAGE_JSON,
        EXCEL_REPORT,
    ]

    for file in generated_files:

        if file.exists():

            try:

                file.unlink()

            except PermissionError as exc:

                raise PermissionError(
                    f"Cannot overwrite {file.name}. "
                    "Please close the open report first."
                ) from exc

    if COVERAGE_HTML.exists():

        shutil.rmtree(
            COVERAGE_HTML
        )

    print("[OK] Report directory prepared.")


# =========================================================
# TEST EXECUTION
# =========================================================

def run_tests():

    print()
    print("=" * 70)
    print("SE113.R11 - GROUP 5")
    print("ONLINE BANKING APPLICATION")
    print("FULL AUTOMATION AND WHITE-BOX TESTING")
    print("=" * 70)

    print("API Automation Testing    : 113")
    print("Extended Testing          :  50")
    print("White-box Coverage Tests  :  15")
    print("-" * 70)

    print(
        f"Expected total            : "
        f"{EXPECTED_TEST_CASES}"
    )

    print("=" * 70)

    with tempfile.TemporaryDirectory() as temp:

        temp_dir = Path(temp)

        shutil.copy(
            "/code/tests/conftest.py",
            temp_dir / "conftest.py",
        )

        for filename in (
            TEST_FILES + SUPPORT_FILES
        ):

            shutil.copy(
                BASE_DIR / filename,
                temp_dir / filename,
            )

        test_paths = [
            str(temp_dir / filename)
            for filename in TEST_FILES
        ]

        command = [

            sys.executable,

            "-m",

            "pytest",

            *test_paths,

            "-v",

            "--tb=short",

            "--disable-warnings",

            "-o",

            "junit_family=xunit1",

            f"--junitxml={XML_REPORT}",

            "--cov=app",

            "--cov-branch",

            "--cov-report=term-missing",

            f"--cov-report=html:{COVERAGE_HTML}",

            f"--cov-report=json:{COVERAGE_JSON}",
        ]

        result = subprocess.run(
            command,
            cwd="/code",
        )

        return result.returncode


# =========================================================
# CHECK TEST COUNT
# =========================================================

def check_test_count():

    root = ET.parse(
        XML_REPORT
    ).getroot()

    test_cases = list(
        root.iter("testcase")
    )

    actual_count = len(test_cases)

    print()
    print("=" * 70)
    print("TEST CASE COUNT")
    print("=" * 70)

    print(
        f"Expected : {EXPECTED_TEST_CASES}"
    )

    print(
        f"Actual   : {actual_count}"
    )

    if actual_count != EXPECTED_TEST_CASES:

        print(
            "[WARNING] Test count differs "
            "from the expected total."
        )

        return False

    print(
        "[OK] All expected test cases were recorded."
    )

    return True


# =========================================================
# MAIN
# =========================================================

def main():

    print("=" * 70)

    print("PREPARING AUTOMATION TESTING")

    print("=" * 70)

    validate_database()

    validate_files()

    prepare_reports()

    exit_code = run_tests()

    if not XML_REPORT.exists():

        print(
            "ERROR: Pytest did not generate "
            "the XML report."
        )

        return exit_code or 1

    count_correct = check_test_count()

    export_report(
        XML_REPORT,
        EXCEL_REPORT,
        COVERAGE_JSON,
        expected_total=EXPECTED_TEST_CASES,
    )

    print()
    print("=" * 70)
    print("REPORT GENERATED")
    print("=" * 70)

    print(
        f"Excel    : {EXCEL_REPORT}"
    )

    print(
        f"XML      : {XML_REPORT}"
    )

    print(
        f"JSON     : {COVERAGE_JSON}"
    )

    print(
        f"Coverage : {COVERAGE_HTML / 'index.html'}"
    )

    print("=" * 70)

    if not count_correct:

        return exit_code or 1

    return exit_code


if __name__ == "__main__":

    sys.exit(main())
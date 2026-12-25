import json

from collections import Counter, defaultdict

from datetime import datetime

from xml.etree import ElementTree as ET

from openpyxl import Workbook

from openpyxl.styles import (
    Font,
    PatternFill,
    Alignment,
    Border,
    Side,
)

from openpyxl.utils import get_column_letter


# =========================================================
# COLOR CONFIGURATION
# =========================================================

NAVY = "17365D"
BLUE = "DCE6F1"
GREEN = "C6EFCE"
RED = "FFC7CE"
YELLOW = "FFEB9C"
WHITE = "FFFFFF"
LIGHT = "F2F7FC"
TEAL = "147D78"


# =========================================================
# READ PYTEST RESULTS
# =========================================================

def read_results(xml_path):

    root = ET.parse(xml_path).getroot()

    results = []

    for testcase in root.iter("testcase"):

        properties = {}

        for prop in testcase.findall(
            "./properties/property"
        ):

            properties[
                prop.get("name")
            ] = prop.get("value", "")

        status = "PASS"

        error_message = ""

        for tag, label in [

            ("error", "ERROR"),

            ("failure", "FAIL"),

            ("skipped", "SKIPPED"),

        ]:

            node = testcase.find(tag)

            if node is not None:

                status = label

                error_message = node.get(
                    "message",
                    "",
                )

                break

        test_name = testcase.get(
            "name",
            "",
        )

        actual = properties.get(
            "actual",
            "",
        )

        if error_message:

            actual = (
                actual
                + " | "
                + error_message
            ).strip(" |")

        if not actual:

            actual = (
                "All assertions passed"
                if status == "PASS"
                else status
            )

        results.append({

            "id": properties.get(
                "test_id",
                test_name,
            ),

            "module": properties.get(
                "module",
                "Unknown",
            ),

            "requirement": properties.get(
                "requirement",
                "",
            ),

            "use_case": properties.get(
                "use_case",
                "",
            ),

            "description": properties.get(
                "description",
                test_name,
            ),

            "expected": properties.get(
                "expected",
                "",
            ),

            "actual": actual,

            "status": status,

            "duration": round(
                float(
                    testcase.get("time", 0)
                ),
                3,
            ),

            "function": test_name,

        })

    return results


# =========================================================
# COMMON FORMATTING
# =========================================================

def fill(color):

    return PatternFill(
        fill_type="solid",
        fgColor=color,
    )


def set_widths(
    sheet,
    widths,
):

    for index, width in enumerate(
        widths,
        start=1,
    ):

        letter = get_column_letter(index)

        sheet.column_dimensions[
            letter
        ].width = width


def add_title(
    sheet,
    title,
    columns,
):

    sheet.merge_cells(
        start_row=1,
        start_column=1,
        end_row=1,
        end_column=columns,
    )

    cell = sheet["A1"]

    cell.value = title

    cell.fill = fill(NAVY)

    cell.font = Font(
        name="Calibri",
        bold=True,
        size=15,
        color=WHITE,
    )

    cell.alignment = Alignment(
        horizontal="center",
        vertical="center",
    )

    sheet.row_dimensions[1].height = 42

    sheet.sheet_view.showGridLines = False


def add_headers(
    sheet,
    headers,
    row=3,
):

    for column, title in enumerate(
        headers,
        start=1,
    ):

        cell = sheet.cell(
            row,
            column,
            title,
        )

        cell.fill = fill(NAVY)

        cell.font = Font(
            name="Calibri",
            size=11,
            bold=True,
            color=WHITE,
        )

        cell.alignment = Alignment(
            horizontal="center",
            vertical="center",
            wrap_text=True,
        )

    sheet.row_dimensions[row].height = 35


def style_table(
    sheet,
    start_row,
    end_row,
    columns,
):

    border = Border(

        left=Side(
            style="thin",
            color="D9E2F3",
        ),

        right=Side(
            style="thin",
            color="D9E2F3",
        ),

        top=Side(
            style="thin",
            color="D9E2F3",
        ),

        bottom=Side(
            style="thin",
            color="D9E2F3",
        ),
    )

    for row in range(
        start_row,
        end_row + 1,
    ):

        for column in range(
            1,
            columns + 1,
        ):

            cell = sheet.cell(
                row,
                column,
            )

            cell.border = border

            cell.font = Font(
                name="Calibri",
                size=11,
            )

            cell.alignment = Alignment(
                vertical="center",
                wrap_text=True,
            )

            if row % 2 == 0:

                cell.fill = fill(LIGHT)


def format_percentage(cell):

    value = cell.value

    if not isinstance(
        value,
        (float, int),
    ):

        return

    cell.number_format = "0.00%"

    if value >= 1:

        cell.fill = fill(GREEN)

    elif value >= 0.9:

        cell.fill = fill(YELLOW)

    else:

        cell.fill = fill(RED)


def calculate_rate(
    covered,
    total,
):

    if total == 0:
        return "N/A"

    return covered / total


# =========================================================
# SUMMARY SHEET
# =========================================================

def create_summary(
    workbook,
    results,
    coverage,
    expected_total,
):

    sheet = workbook.active

    sheet.title = "Tổng quan"

    add_title(
        sheet,
        "BÁO CÁO KIỂM THỬ TỰ ĐỘNG",
        2,
    )

    counts = Counter(
        item["status"]
        for item in results
    )

    total = len(results)

    passed = counts["PASS"]

    failed = counts["FAIL"]

    errors = counts["ERROR"]

    skipped = counts["SKIPPED"]

    pass_rate = (
        passed / total
        if total
        else 0
    )

    duration = sum(
        item["duration"]
        for item in results
    )

    unique_ids = len({

        item["id"]

        for item in results

    })

    totals = coverage.get(
        "totals",
        {},
    )

    statements = totals.get(
        "num_statements",
        0,
    )

    covered_statements = totals.get(
        "covered_lines",
        0,
    )

    missing_statements = totals.get(
        "missing_lines",
        0,
    )

    branches = totals.get(
        "num_branches",
        0,
    )

    covered_branches = totals.get(
        "covered_branches",
        0,
    )

    missing_branches = totals.get(
        "missing_branches",
        0,
    )

    statement_rate = calculate_rate(
        covered_statements,
        statements,
    )

    branch_rate = calculate_rate(
        covered_branches,
        branches,
    )

    combined_rate = calculate_rate(
        covered_statements + covered_branches,
        statements + branches,
    )

    data = [

        ("Môn học", "SE113.R11"),

        ("Nhóm thực hiện", "Nhóm 5"),

        ("Hệ thống", "Online Banking App"),

        (
            "Loại kiểm thử",
            "API, Integration và White-box Testing",
        ),

        (
            "Framework",
            "Pytest, FastAPI TestClient, Mock",
        ),

        (
            "Database",
            "PostgreSQL - banking_test",
        ),

        (
            "Thời gian xuất báo cáo",
            datetime.now().strftime(
                "%d/%m/%Y %H:%M:%S"
            ),
        ),

        ("Số test case dự kiến", expected_total),

        ("Tổng số kết quả", total),

        ("Số Test ID duy nhất", unique_ids),

        ("Passed", passed),

        ("Failed", failed),

        ("Error", errors),

        ("Skipped", skipped),

        ("Pass Rate", pass_rate),

        (
            "Tổng thời gian các ca (giây)",
            round(duration, 3),
        ),

        ("Tổng số câu lệnh", statements),

        ("Câu lệnh đã thực thi", covered_statements),

        ("Câu lệnh chưa thực thi", missing_statements),

        ("Statement Coverage", statement_rate),

        ("Tổng số nhánh", branches),

        ("Nhánh đã thực thi", covered_branches),

        ("Nhánh chưa thực thi", missing_branches),

        ("Branch Coverage", branch_rate),

        ("Combined Coverage", combined_rate),

    ]

    for row, (label, value) in enumerate(
        data,
        start=3,
    ):

        left = sheet.cell(
            row,
            1,
            label,
        )

        right = sheet.cell(
            row,
            2,
            value,
        )

        left.fill = fill(BLUE)

        left.font = Font(
            bold=True,
            name="Calibri",
        )

        right.alignment = Alignment(
            horizontal="center",
            vertical="center",
            wrap_text=True,
        )

        if label == "Passed":

            right.fill = fill(GREEN)

        elif label in (

            "Failed",

            "Error",

            "Câu lệnh chưa thực thi",

            "Nhánh chưa thực thi",

        ):

            if (
                not coverage
                and label in (
                    "Câu lệnh chưa thực thi",
                    "Nhánh chưa thực thi",
                )
            ):

                right.value = "N/A"

            else:

                right.fill = fill(
                    RED if value else GREEN
                )

        elif label == "Skipped":

            right.fill = fill(
                YELLOW if value else GREEN
            )

        elif label in (

            "Pass Rate",

            "Statement Coverage",

            "Branch Coverage",

            "Combined Coverage",

        ):

            format_percentage(right)

        elif label in (

            "Tổng số kết quả",

            "Số Test ID duy nhất",

        ):

            right.fill = fill(
                GREEN
                if value == expected_total
                else RED
            )

        sheet.row_dimensions[row].height = 25

    set_widths(
        sheet,
        [40, 50],
    )

    print()

    print("=" * 70)
    print("AUTOMATION TEST SUMMARY")
    print("=" * 70)

    print(f"Expected  : {expected_total}")
    print(f"Total     : {total}")
    print(f"Passed    : {passed}")
    print(f"Failed    : {failed}")
    print(f"Error     : {errors}")
    print(f"Skipped   : {skipped}")
    print(f"Pass Rate : {pass_rate:.2%}")

    print("-" * 70)

    if isinstance(
        statement_rate,
        (int, float),
    ):

        print(
            f"Statement Coverage : "
            f"{statement_rate:.2%}"
        )

    if isinstance(
        branch_rate,
        (int, float),
    ):

        print(
            f"Branch Coverage    : "
            f"{branch_rate:.2%}"
        )

    if isinstance(
        combined_rate,
        (int, float),
    ):

        print(
            f"Combined Coverage  : "
            f"{combined_rate:.2%}"
        )

    print("=" * 70)

    if total != expected_total:

        print(
            "[WARNING] Unexpected test count."
        )

    if unique_ids != total:

        print(
            "[WARNING] Duplicate Test IDs detected."
        )


# =========================================================
# MODULE SUMMARY SHEET
# =========================================================

def create_module_summary(
    workbook,
    results,
):

    sheet = workbook.create_sheet(
        "Theo chức năng"
    )

    add_title(
        sheet,
        "THỐNG KÊ THEO CHỨC NĂNG",
        7,
    )

    headers = [
        "Module",
        "Total",
        "Passed",
        "Failed",
        "Error",
        "Skipped",
        "Pass Rate",
    ]

    add_headers(
        sheet,
        headers,
    )

    modules = defaultdict(Counter)

    for result in results:

        module = result["module"]

        status = result["status"]

        modules[module][status] += 1

    row = 4

    for module, counts in modules.items():

        total = sum(
            counts.values()
        )

        passed = counts["PASS"]

        values = [

            module,

            total,

            passed,

            counts["FAIL"],

            counts["ERROR"],

            counts["SKIPPED"],

            passed / total if total else 0,

        ]

        for column, value in enumerate(
            values,
            start=1,
        ):

            sheet.cell(
                row,
                column,
                value,
            )

        sheet.row_dimensions[row].height = 30

        row += 1

    style_table(
        sheet,
        4,
        row - 1,
        7,
    )

    for index in range(4, row):

        sheet.cell(
            index,
            3,
        ).fill = fill(GREEN)

        for column in (4, 5):

            cell = sheet.cell(
                index,
                column,
            )

            cell.fill = fill(
                RED if cell.value else GREEN
            )

        format_percentage(
            sheet.cell(index, 7)
        )

    set_widths(
        sheet,
        [38, 14, 14, 14, 14, 14, 18],
    )

    sheet.freeze_panes = "B4"

    sheet.auto_filter.ref = (
        f"A3:G{max(3, row - 1)}"
    )


# =========================================================
# TEST DETAILS SHEET
# =========================================================

def create_details(
    workbook,
    results,
):

    sheet = workbook.create_sheet(
        "Chi tiết kiểm thử"
    )

    add_title(
        sheet,
        "CHI TIẾT KẾT QUẢ AUTOMATION TESTING",
        11,
    )

    headers = [

        "Test ID",

        "Module",

        "Requirement ID",

        "Use Case ID",

        "Test Case Description",

        "Expected Result",

        "Actual Result",

        "Status",

        "Duration (s)",

        "Test Function",

        "Defect ID",

    ]

    add_headers(
        sheet,
        headers,
    )

    for row, result in enumerate(
        results,
        start=4,
    ):

        defect_id = ""

        if result["id"] in (

            "BEN-011",

            "BEN-012",

        ):

            defect_id = "DEF-BEN-01"

        values = [

            result["id"],

            result["module"],

            result["requirement"],

            result["use_case"],

            result["description"],

            result["expected"],

            result["actual"],

            result["status"],

            result["duration"],

            result["function"],

            defect_id,

        ]

        for column, value in enumerate(
            values,
            start=1,
        ):

            sheet.cell(
                row,
                column,
                value,
            )

        actual_length = len(
            result["actual"]
        )

        sheet.row_dimensions[row].height = min(
            300,
            max(
                65,
                20 * (actual_length // 55 + 1),
            ),
        )

    style_table(
        sheet,
        4,
        len(results) + 3,
        11,
    )

    for row in range(
        4,
        len(results) + 4,
    ):

        status = sheet.cell(row, 8)

        if status.value == "PASS":

            status.fill = fill(GREEN)

        elif status.value in (
            "FAIL",
            "ERROR",
        ):

            status.fill = fill(RED)

        else:

            status.fill = fill(YELLOW)

        status.font = Font(
            name="Calibri",
            bold=True,
        )

        status.alignment = Alignment(
            horizontal="center",
            vertical="center",
        )

    set_widths(
        sheet,
        [
            16,
            30,
            30,
            30,
            48,
            45,
            75,
            15,
            16,
            45,
            18,
        ],
    )

    sheet.freeze_panes = "C4"

    sheet.auto_filter.ref = (
        f"A3:K{len(results) + 3}"
    )


# =========================================================
# CODE COVERAGE SHEET
# =========================================================

def create_coverage(
    workbook,
    coverage,
):

    sheet = workbook.create_sheet(
        "Code Coverage"
    )

    add_title(
        sheet,
        "BÁO CÁO ĐỘ BAO PHỦ MÃ NGUỒN",
        10,
    )

    headers = [

        "Source File",

        "Statements",

        "Covered Statements",

        "Missing Statements",

        "Statement Coverage",

        "Branches",

        "Covered Branches",

        "Missing Branches",

        "Branch Coverage",

        "Combined Coverage",

    ]

    add_headers(
        sheet,
        headers,
    )

    files = coverage.get(
        "files",
        {},
    )

    row = 4

    for filename, info in files.items():

        summary = info.get(
            "summary",
            {},
        )

        statements = summary.get(
            "num_statements",
            0,
        )

        covered = summary.get(
            "covered_lines",
            0,
        )

        missing = summary.get(
            "missing_lines",
            0,
        )

        branches = summary.get(
            "num_branches",
            0,
        )

        covered_branches = summary.get(
            "covered_branches",
            0,
        )

        missing_branches = summary.get(
            "missing_branches",
            0,
        )

        statement_rate = calculate_rate(
            covered,
            statements,
        )

        branch_rate = calculate_rate(
            covered_branches,
            branches,
        )

        combined_rate = calculate_rate(
            covered + covered_branches,
            statements + branches,
        )

        values = [

            filename,

            statements,

            covered,

            missing,

            statement_rate,

            branches,

            covered_branches,

            missing_branches,

            branch_rate,

            combined_rate,

        ]

        for column, value in enumerate(
            values,
            start=1,
        ):

            sheet.cell(
                row,
                column,
                value,
            )

        sheet.row_dimensions[row].height = 30

        row += 1

    style_table(
        sheet,
        4,
        row - 1,
        10,
    )

    for index in range(
        4,
        row,
    ):

        for column in (5, 9, 10):

            format_percentage(
                sheet.cell(index, column)
            )

        for column in (4, 8):

            cell = sheet.cell(
                index,
                column,
            )

            cell.fill = fill(
                RED if cell.value else GREEN
            )

    set_widths(
        sheet,
        [
            45,
            16,
            22,
            22,
            22,
            16,
            20,
            20,
            20,
            22,
        ],
    )

    sheet.freeze_panes = "B4"

    sheet.auto_filter.ref = (
        f"A3:J{max(3, row - 1)}"
    )


# =========================================================
# MISSING COVERAGE SHEET
# =========================================================

def create_missing_coverage(
    workbook,
    coverage,
):

    sheet = workbook.create_sheet(
        "Missing Coverage"
    )

    add_title(
        sheet,
        "CÁC DÒNG VÀ NHÁNH CHƯA ĐƯỢC KIỂM THỬ",
        6,
    )

    headers = [

        "Source File",

        "Missing Statements",

        "Missing Lines",

        "Missing Branches",

        "Branch Details",

        "Status",

    ]

    add_headers(
        sheet,
        headers,
    )

    files = coverage.get(
        "files",
        {},
    )

    row = 4

    for filename, info in files.items():

        missing_lines = info.get(
            "missing_lines",
            [],
        )

        missing_branches = info.get(
            "missing_branches",
            [],
        )

        if not missing_lines and not missing_branches:

            continue

        line_text = ", ".join(
            str(line)
            for line in missing_lines
        )

        branch_text = ", ".join(
            f"{start} → {end}"
            for start, end in missing_branches
        )

        values = [

            filename,

            len(missing_lines),

            line_text,

            len(missing_branches),

            branch_text,

            "NEED TEST",

        ]

        for column, value in enumerate(
            values,
            start=1,
        ):

            sheet.cell(
                row,
                column,
                value,
            )

        sheet.row_dimensions[row].height = max(
            50,
            min(
                250,
                20 * (
                    len(branch_text) // 45 + 1
                ),
            ),
        )

        row += 1

    if row == 4:

        sheet.merge_cells(
            "A4:F4"
        )

        cell = sheet["A4"]

        if coverage.get(
            "meta",
            {},
        ).get("branch_coverage") and files:

            cell.value = (
                "100% STATEMENT AND BRANCH COVERAGE "
                "IN THE MEASURED SCOPE"
            )

            cell.fill = fill(GREEN)

        else:

            cell.value = (
                "COVERAGE DATA IS UNAVAILABLE OR INCOMPLETE"
            )

            cell.fill = fill(YELLOW)

        cell.font = Font(
            name="Calibri",
            size=13,
            bold=True,
        )

        cell.alignment = Alignment(
            horizontal="center",
            vertical="center",
        )

        sheet.row_dimensions[4].height = 40

    else:

        style_table(
            sheet,
            4,
            row - 1,
            6,
        )

        for index in range(
            4,
            row,
        ):

            status = sheet.cell(
                index,
                6,
            )

            status.fill = fill(RED)

            status.font = Font(
                bold=True,
                name="Calibri",
            )

        sheet.auto_filter.ref = (
            f"A3:F{row - 1}"
        )

    set_widths(
        sheet,
        [
            40,
            20,
            55,
            20,
            65,
            18,
        ],
    )

    sheet.freeze_panes = "B4"


# =========================================================
# EXPORT FINAL EXCEL REPORT
# =========================================================

def export_report(
    xml_path,
    excel_path,
    coverage_path,
    expected_total=178,
):

    results = read_results(
        xml_path
    )

    coverage = {}

    if coverage_path.exists():

        coverage = json.loads(
            coverage_path.read_text(
                encoding="utf-8"
            )
        )

    workbook = Workbook()

    create_summary(
        workbook,
        results,
        coverage,
        expected_total,
    )

    create_module_summary(
        workbook,
        results,
    )

    create_details(
        workbook,
        results,
    )

    create_coverage(
        workbook,
        coverage,
    )

    create_missing_coverage(
        workbook,
        coverage,
    )

    workbook.save(
        excel_path
    )
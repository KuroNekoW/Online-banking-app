from pathlib import Path
import json, xml.etree.ElementTree as ET, html, sys, hashlib, os
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

R = Path("reports")


def read(name):
    return json.loads((R / name).read_text())


xml = ET.parse(R / "NUnit.xml").getroot()
passed = xml.get("result") == "Passed"
results = {n.get("name").split("_")[0]: n for n in xml.iter("test-case")}
rows = read("actual.json")
actual = {x[0]: x[3] for x in rows}
cases = [l.split("\t") for l in Path("Tests/cases.tsv").read_text().splitlines()[1:]]
assert len(cases) == len(results) == len(rows) == len(actual) > 0
tests = []
for id, f, x, y in cases:
    t = results[id]
    tests.append([id, f, x, y, actual[id], t.get("result"), float(t.get("duration"))])
    passed &= t.get("result") == "Passed" and y == actual[id]
raw = read("coverage.json")
modules = []
functions = []
full = []
scopes = []
for path, v in raw["files"].items():
    name = Path(path).name
    selected = {
        "customer.py": ["account_balance", "own_account"],
        "transfers.py": ["serialize", "get_own_transfer", "validate_source"],
    }.get(name)
    if selected is None:
        selected = [f for f in v["functions"] if f]
    for f in selected:
        s = v["functions"][f]["summary"]
        functions.append(
            [
                name,
                f,
                int(s["covered_lines"] > 0),
                s["covered_lines"],
                s["num_statements"],
            ]
        )
    subset = name in ("customer.py", "transfers.py")
    metrics = (
        [v["functions"][f]["summary"] for f in selected] if subset else [v["summary"]]
    )
    a, b, c, d = [
        sum(s[k] for s in metrics)
        for k in ("covered_lines", "num_statements", "covered_branches", "num_branches")
    ]
    modules.append(
        [name, " + ".join(selected) if subset else "Toàn bộ file", a, b, c, d]
    )
    s = v["summary"]
    full.append(
        [
            name,
            s["covered_lines"],
            s["num_statements"],
            s["covered_branches"],
            s["num_branches"],
            str(v["missing_lines"]),
        ]
    )
    scopes.append([name, hashlib.sha256(Path(path).read_bytes()).hexdigest()])
assert len(modules) == 6
a, b, c, d = [sum(r[i] for r in modules) for i in range(2, 6)]
paths = read("paths.json")
matrix = []
track = []
stats = []
counts = {"C": [0, 0], "D": [0, 0]}
for f, v in paths.items():
    for k, (line, expr) in v["points"].items():
        ids = [
            [id for id, t in v["logs"].items() if t.get(k) == bval] for bval in [1, 0]
        ]
        matrix.append([f, k, line, expr, *[", ".join(g) for g in ids]])
        counts[k[0]][0] += sum(bool(g) for g in ids)
        counts[k[0]][1] += 2
    for id, t in v["logs"].items():
        track.append(
            [
                f,
                id,
                " → ".join(
                    k + ("T" if val else "F")
                    for k, val in t.items()
                    if k.startswith("D")
                ),
                "✓" if id in v["basis"] else "",
            ]
        )
    stats.append([f, len(v["basis"]), v["V"], ", ".join(v["basis"])])
assert len(stats) == 3
rank = sum(z[1] for z in stats)
dim = sum(z[2] for z in stats)
summary = []


def metric(k, a, b, scope):
    global passed
    summary.append([k, a, b, f"{a/b:.2%}", scope])
    passed &= a == b


metric("NUnit • Passed", int(xml.get("passed")), len(cases), "6 nhóm • NUnitLite")
metric("Statement", a, b, "4 file + 5 hàm chọn trước")
metric("Branch", c, d, "4 file + 5 hàm chọn trước")
metric("Combined", a + c, b + d, "Câu lệnh và nhánh")
metric(
    "Function",
    sum(t[2] for t in functions),
    len(functions),
    "Hàm có ít nhất một dòng thân hàm chạy",
)
metric("Condition", *counts["C"], "3 hàm • các toán hạng trong if")
metric("Decision", *counts["D"], "3 hàm • quyết định if")
metric("Basis Path", rank, dim, "3 hàm • 192 ca cô lập và 1 ca SQLite")
baseline = sum(len(v["isolated_basis"]) for v in paths.values())
note = f"Chỉ với các ca cô lập, hạng là {baseline}/{dim}. Ca bổ sung UT-OTP-033 dùng hai phiên SQLite theo thứ tự xác định. Vết D7 đúng, D8 sai được kiểm tra trên mã gốc. Không suy rộng sang PostgreSQL."
otp_trace = paths["verify_otp"]["logs"].get("UT-OTP-033", {})
passed &= (otp_trace.get("D7"), otp_trace.get("D8")) == (1, 0)
passed &= all(r[1] == r[2] for r in stats)
wb = Workbook()
wb.remove(wb.active)
parts = [
    """<!DOCTYPE html><html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>SE113 · NUnit</title><style>body{font:15px/1.5 system-ui;margin:4vw auto;padding:0 4vw;color:#183852;max-width:1200px}h1{letter-spacing:-1px}h2{margin-top:32px}div{overflow:auto}table{border-collapse:collapse;width:100%}td,th{text-align:left;padding:9px 12px;white-space:pre-wrap;min-width:76px}th{background:#163551;color:white}tr:nth-child(odd){background:#edf5fa}a,strong{color:#007364}p{max-width:950px}</style><strong>SE113 / NHÓM 5 / CHƯƠNG 7</strong><h1>Mobile Online Banking · NUnit</h1>"""
]
parts.append(
    "<p>"
    + note
    + '</p><p><a href="htmlcov/index.html">Coverage.py • toàn bộ 6 file</a> · <a href="NUnit.xml">NUnit XML</a> · <a href="Unit_Test_Report.xlsx">Excel</a></p>'
)


def table(name, headers, rows, widths):
    ws = wb.create_sheet(name)
    ws.sheet_view.showGridLines = False
    ws.freeze_panes = "B3"
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(widths))
    ws.cell(1, 1, "SE113     /     NHÓM 5      •      " + name.upper())
    ws.row_dimensions[1].height = 34
    ws.append(headers)
    parts.append("<h2>" + name + "</h2><div><table>")
    for row in rows:
        ws.append(row)
    for i, row in enumerate([headers] + rows, 2):
        parts.append("<tr>")
        for j, v in enumerate(row, 1):
            tag = "th" if i == 2 else "td"
            parts.append("<" + tag + ">" + html.escape(str(v)) + "</" + tag + ">")
        parts.append("</tr>")
    parts.append("</table></div>")
    for j, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(j)].width = w
    for i, r in enumerate(ws, 1):
        if i > 1:
            ws.row_dimensions[i].height = (
                30
                if i == 2
                else max(
                    27,
                    17
                    * max(
                        1 + int(len(str(cell.value)) * 1.14 / widths[j])
                        for j, cell in enumerate(r)
                    ),
                )
            )
        for cell in r:
            cell.fill = PatternFill(
                "solid",
                fgColor=(
                    "183852"
                    if i == 1
                    else "096D70" if i == 2 else "ECF4FA" if i % 2 else "FFFFFF"
                ),
            )
            cell.font = Font(
                name="Calibri",
                size=11,
                bold=i <= 2,
                color="FFFFFF" if i <= 2 else "163551",
            )
            cell.alignment = Alignment(vertical="center", wrap_text=True, indent=1)
    ws.auto_filter.ref = "A2:" + get_column_letter(len(widths)) + str(len(rows) + 2)
    return ws


s = table(
    "Tổng quan",
    ["Chỉ số", "Đạt", "Tổng", "Tỷ lệ", "Phạm vi"],
    summary,
    [30, 12, 12, 14, 58],
)
s.merge_cells("A13:E13")
s["A13"] = note
s["A13"].alignment = Alignment(wrap_text=True)
s.row_dimensions[13].height = 49
table(
    "Phạm vi",
    ["Module", "Đối tượng", "Dòng đạt", "Tổng dòng", "Nhánh đạt", "Tổng nhánh"],
    modules,
    [20, 56, 16, 17, 17, 18],
)
table(
    "Hàm",
    ["Module", "Hàm", "Đã gọi", "Dòng đạt", "Tổng dòng"],
    functions,
    [22, 48, 14, 15, 16],
)
table("Đường đi", ["Hàm", "Hạng", "V(G)", "Các ca độc lập"], stats, [28, 12, 12, 78])
table(
    "Ma trận",
    ["Hàm", "Mã", "Dòng", "Điều kiện", "True", "False"],
    matrix,
    [26, 12, 10, 53, 48, 48],
)
table(
    "Vết chạy",
    ["Hàm", "ID", "Quyết định theo thứ tự", "Cơ sở"],
    track,
    [28, 20, 70, 14],
)
table(
    "NUnit",
    ["ID", "Nhóm hàm", "Đầu vào", "Mong đợi", "Thực tế", "Kết quả", "Giây"],
    tests,
    [19, 34, 28, 40, 40, 14, 15],
)
table(
    "Toàn bộ file",
    ["Module", "Dòng đạt", "Tổng dòng", "Nhánh đạt", "Tổng nhánh", "Dòng thiếu"],
    full,
    [23, 15, 15, 15, 17, 70],
)
table("Phiên bản", ["Module", "SHA-256"], scopes, [25, 95])
wb.save(R / "Unit_Test_Report.xlsx")
(R / "index.html").write_text("".join(parts) + "</html>", encoding="utf-8")
print(*summary, sep="\n")
if not passed:
    sys.exit("Scope check failed")
if "--strict" in sys.argv and (rank, dim) != (17, 17):
    sys.exit("Expected 17 independent paths")
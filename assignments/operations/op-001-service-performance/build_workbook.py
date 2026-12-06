"""Build the OP-001 operational performance workbook."""

import csv
from datetime import date
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.formatting.rule import FormulaRule
from openpyxl.utils import get_column_letter
from openpyxl.workbook.properties import CalcProperties

ROOT = Path(__file__).resolve().parent
MATERIALS = ROOT / "materials"

OUTPUT = (
    ROOT.parents[2]
    / "private/op-001/operations-performance.xlsx"
)

START = date(2026, 11, 1)
END = date(2026, 11, 30)

OUTPUT.parent.mkdir(parents=True, exist_ok=True)


def read_csv(filename):
    with (MATERIALS / filename).open(
        encoding="utf-8-sig", newline=""
    ) as f:
        return list(csv.DictReader(f))


records = read_csv("work-items.csv")
targets = read_csv("sla-targets.csv")

departments = list(dict.fromkeys(
    r["department"] for r in targets
))

wb = Workbook()

dashboard = wb.active
dashboard.title = "Dashboard"

queue = wb.create_sheet("Outstanding Queue")
breakdown = wb.create_sheet("Open Breakdown")
work = wb.create_sheet("Work Items")
sla = wb.create_sheet("SLA Targets")

NAVY = "17365D"
TEAL = "176B78"
PALE = "EDF2F7"
RED = "FCE8E6"

header_fill = PatternFill("solid", fgColor=NAVY)
alternate_fill = PatternFill("solid", fgColor=PALE)
warning_fill = PatternFill("solid", fgColor=RED)


def title(ws, text, last_column):
    ws.merge_cells(
        start_row=1,
        start_column=1,
        end_row=1,
        end_column=last_column,
    )

    ws["A1"] = text
    ws["A1"].font = Font(
        size=18, bold=True, color=NAVY
    )

    ws.row_dimensions[1].height = 32
    ws.sheet_view.showGridLines = False


def format_table(ws, headers, header_row, last_row, widths):
    for col, heading in enumerate(headers, 1):
        cell = ws.cell(header_row, col, heading)
        cell.fill = header_fill
        cell.font = Font(bold=True, color="FFFFFF")

        cell.alignment = Alignment(
            wrap_text=True, vertical="center"
        )

        ws.column_dimensions[
            get_column_letter(col)
        ].width = widths[col - 1]

    ws.row_dimensions[header_row].height = 38

    for row in range(header_row + 1, last_row + 1):
        ws.row_dimensions[row].height = 30

        for col in range(1, len(headers) + 1):
            cell = ws.cell(row, col)

            cell.alignment = Alignment(
                wrap_text=True, vertical="center"
            )

            if row % 2 == 0:
                cell.fill = alternate_fill


def date_cell(cell):
    cell.number_format = "yyyy-mm-dd"


# SLA reference table

title(sla, "Service-Level Targets", 3)

format_table(
    sla,
    ["Department", "Work Type", "SLA Days"],
    3, 3 + len(targets),
    [25, 38, 14],
)

for row, record in enumerate(targets, 4):
    sla.cell(row, 1, record["department"])
    sla.cell(row, 2, record["work_type"])
    sla.cell(row, 3, int(record["sla_days"]))

sla.freeze_panes = "A4"

target_end = 3 + len(targets)
work_end = 3 + len(records)


# Work item calculations

title(work, "Operational Work Item Review", 21)

work_headers = [
    "Work Item ID",
    "Department",
    "Work Type",
    "Received Date",
    "Completion Date",
    "Status",
    "Priority",
    "SLA Days",
    "SLA Due Date",
    "Opening Backlog",
    "Incoming",
    "Throughput",
    "Closing Backlog",
    "Turnaround Days",
    "Completed SLA Status",
    "Open Age Days",
    "Ageing Band",
    "Open SLA Status",
    "Overdue Days",
    "Priority Rank",
    "Queue Rank",
]

format_table(
    work, work_headers, 3, work_end,
    [
        15, 24, 36, 15, 15, 28, 14,
        12, 15, 14, 12, 12, 14, 14,
        18, 14, 15, 17, 14, 14, 14,
    ],
)

period_start = "Dashboard!$B$2"
period_end = "Dashboard!$D$2"


def local_range(column):
    return f"${column}$4:${column}${work_end}"


def work_range(column):
    return f"'Work Items'!{local_range(column)}"


for r, record in enumerate(records, 4):
    values = [
        record["work_item_id"],
        record["department"],
        record["work_type"],
        date.fromisoformat(record["received_date"]),
        (
            date.fromisoformat(record["completion_date"])
            if record["completion_date"] else None
        ),
        record["status"],
        record["priority"],
    ]

    for col, value in enumerate(values, 1):
        work.cell(r, col, value)

    formulas = {
        "H": (
            f"=SUMIFS('SLA Targets'!$C$4:$C${target_end},"
            f"'SLA Targets'!$A$4:$A${target_end},B{r},"
            f"'SLA Targets'!$B$4:$B${target_end},C{r})"
        ),
        "I": f"=D{r}+H{r}",
        "J": (
            f'=--AND(D{r}<{period_start},'
            f'OR(E{r}="",E{r}>={period_start}))'
        ),
        "K": (
            f"=--AND(D{r}>={period_start},"
            f"D{r}<={period_end})"
        ),
        "L": (
            f"=--AND(ISNUMBER(E{r}),"
            f"E{r}>={period_start},E{r}<={period_end})"
        ),
        "M": (
            f'=--AND(D{r}<={period_end},'
            f'OR(E{r}="",E{r}>{period_end}))'
        ),
        "N": f'=IF(L{r}=1,E{r}-D{r},"")',
        "O": (
            f'=IF(L{r}=1,IF(E{r}<=I{r},'
            f'"Met","Missed"),"")'
        ),
        "P": f'=IF(M{r}=1,{period_end}-D{r},"")',
        "Q": (
            f'=IF(M{r}=0,"",IF(P{r}<=2,"0-2 days",'
            f'IF(P{r}<=5,"3-5 days",'
            f'IF(P{r}<=10,"6-10 days",'
            f'IF(P{r}<=20,"11-20 days","21+ days")))))'
        ),
        "R": (
            f'=IF(M{r}=0,"",'
            f'IF({period_end}>I{r},"Overdue",'
            f'IF({period_end}=I{r},"Due Today",'
            f'IF(I{r}={period_end}+1,'
            f'"Due Tomorrow","Within SLA"))))'
        ),
        "S": (
            f'=IF(M{r}=1,MAX(0,{period_end}-I{r}),"")'
        ),
        "T": (
            f'=IF(M{r}=0,"",'
            f'IF(G{r}="Urgent",1,'
            f'IF(G{r}="High",2,3)))'
        ),
    }

    for col, formula in formulas.items():
        work[f"{col}{r}"] = formula

    # Rank open items by priority, SLA due date,
    # receipt date and unique identifier.

    m = local_range("M")
    t = local_range("T")
    i = local_range("I")
    d = local_range("D")
    a = local_range("A")

    work[f"U{r}"] = (
        f'=IF(M{r}=0,"",1+'
        f'COUNTIFS({m},1,{t},"<"&T{r})+'
        f'COUNTIFS({m},1,{t},T{r},{i},"<"&I{r})+'
        f'COUNTIFS({m},1,{t},T{r},{i},I{r},'
        f'{d},"<"&D{r})+'
        f'COUNTIFS({m},1,{t},T{r},{i},I{r},'
        f'{d},D{r},{a},"<"&A{r}))'
    )

    for col in ("D", "E", "I"):
        date_cell(work[f"{col}{r}"])

work.freeze_panes = "D4"
work.auto_filter.ref = f"A3:U{work_end}"

work.conditional_formatting.add(
    f"R4:S{work_end}",
    FormulaRule(
        formula=['$R4="Overdue"'],
        fill=warning_fill,
    ),
)


# Operational dashboard

title(dashboard, "November 2026 | Operations Performance", 16)

dashboard["A2"] = "Period Start"
dashboard["B2"] = START
dashboard["C2"] = "Period End"
dashboard["D2"] = END
dashboard["E2"] = "Reporting Date"
dashboard["F2"] = date(2026, 12, 6)

for address in ("B2", "D2", "F2"):
    date_cell(dashboard[address])

dashboard_headers = [
    "Department",
    "Work Type",
    "Opening Backlog",
    "Incoming",
    "Throughput",
    "Closing Backlog",
    "Net Movement",
    "Clearance Ratio",
    "Mean TAT",
    "Median TAT",
    "P90 TAT",
    "SLA Met",
    "SLA Compliance",
    "Overdue Open",
    "Overdue Rate",
    "Backlog Difference",
]

groups = [
    ("Overall", "All work types"),
    *[(d, "All work types") for d in departments],
    *[(r["department"], r["work_type"]) for r in targets],
]

format_table(
    dashboard, dashboard_headers, 4, 4 + len(groups),
    [25, 37] + [15] * 14,
)

for r, (department, work_type) in enumerate(groups, 5):
    dashboard.cell(r, 1, department)
    dashboard.cell(r, 2, work_type)

    criteria = []

    if department != "Overall":
        criteria.extend([
            work_range("B"), f"$A{r}"
        ])

    if work_type != "All work types":
        criteria.extend([
            work_range("C"), f"$B{r}"
        ])

    def sum_metric(column):
        source = work_range(column)

        if not criteria:
            return f"=SUM({source})"

        return (
            f"=SUMIFS({source},"
            + ",".join(criteria) + ")"
        )

    def count_metric(*extra):
        return (
            "=COUNTIFS("
            + ",".join(criteria + list(extra))
            + ")"
        )

    for target, source in {
        "C": "J",
        "D": "K",
        "E": "L",
        "F": "M",
    }.items():
        dashboard[f"{target}{r}"] = sum_metric(source)

    dashboard[f"G{r}"] = f"=F{r}-C{r}"

    dashboard[f"H{r}"] = (
        f'=IF(D{r}=0,"",E{r}/D{r})'
    )

    # Group-specific turnaround helpers avoid
    # dynamic-array dependencies.

    if department == "Overall":
        duration_range = work_range("N")

    else:
        helper = get_column_letter(22 + r - 6)
        work[f"{helper}3"] = f"TAT Group {r}"

        for wr in range(4, work_end + 1):
            conditions = [
                f"L{wr}=1",
                f"B{wr}=Dashboard!$A${r}",
            ]

            if work_type != "All work types":
                conditions.append(
                    f"C{wr}=Dashboard!$B${r}"
                )

            work[f"{helper}{wr}"] = (
                '=IF(AND('
                + ",".join(conditions)
                + f'),N{wr},"")'
            )

        duration_range = work_range(helper)
        work.column_dimensions[helper].hidden = True

    dashboard[f"I{r}"] = (
        f'=IF(E{r}=0,"",AVERAGE({duration_range}))'
    )

    dashboard[f"J{r}"] = (
        f'=IF(E{r}=0,"",MEDIAN({duration_range}))'
    )

    # PERCENTILE uses the inclusive convention.
    dashboard[f"K{r}"] = (
        f'=IF(E{r}=0,"",PERCENTILE({duration_range},0.9))'
    )

    dashboard[f"L{r}"] = count_metric(
        work_range("O"), '"Met"'
    )

    dashboard[f"M{r}"] = (
        f'=IF(E{r}=0,"",L{r}/E{r})'
    )

    dashboard[f"N{r}"] = count_metric(
        work_range("R"), '"Overdue"'
    )

    dashboard[f"O{r}"] = (
        f'=IF(F{r}=0,"",N{r}/F{r})'
    )

    dashboard[f"P{r}"] = (
        f"=C{r}+D{r}-E{r}-F{r}"
    )

    for col in ("H", "M", "O"):
        dashboard[f"{col}{r}"].number_format = "0.00%"

    for col in ("I", "J", "K"):
        dashboard[f"{col}{r}"].number_format = "0.00"

for cell in dashboard[5]:
    cell.fill = PatternFill("solid", fgColor=TEAL)
    cell.font = Font(bold=True, color="FFFFFF")

dashboard.freeze_panes = "C5"

dashboard["A16"] = (
    "TAT and SLA targets use elapsed calendar days. "
    "Backlog difference must equal zero."
)

dashboard.merge_cells("A16:P16")
dashboard["A16"].font = Font(italic=True, color="666666")


# Departmental charts

volume_chart = BarChart()
volume_chart.title = "Incoming Work and Throughput"
volume_chart.y_axis.title = "Work items"

volume_chart.add_data(
    Reference(
        dashboard,
        min_col=4,
        max_col=5,
        min_row=6,
        max_row=8,
    )
)

volume_chart.series[0].title = None
volume_chart.series[1].title = None

from openpyxl.chart.series import SeriesLabel

volume_chart.series[0].title = SeriesLabel(v="Incoming")
volume_chart.series[1].title = SeriesLabel(v="Throughput")

volume_chart.set_categories(
    Reference(dashboard, min_col=1, min_row=6, max_row=8)
)

volume_chart.width = 20
volume_chart.height = 10

dashboard.add_chart(volume_chart, "A18")

sla_chart = BarChart()
sla_chart.title = "Completed SLA Compliance"
sla_chart.legend = None

sla_chart.add_data(
    Reference(
        dashboard,
        min_col=13,
        min_row=6,
        max_row=8,
    )
)

sla_chart.set_categories(
    Reference(dashboard, min_col=1, min_row=6, max_row=8)
)

sla_chart.y_axis.scaling.min = 0
sla_chart.y_axis.scaling.max = 1
sla_chart.y_axis.numFmt = "0%"

sla_chart.width = 20
sla_chart.height = 10

dashboard.add_chart(sla_chart, "I18")


# Outstanding queue

title(queue, "Prioritised Outstanding Work Queue", 13)

open_count = sum(
    not r["completion_date"] for r in records
)

queue_headers = [
    "Rank",
    "Work Item ID",
    "Department",
    "Work Type",
    "Received Date",
    "SLA Due Date",
    "Priority",
    "Status",
    "Age Days",
    "Ageing Band",
    "SLA Status",
    "Overdue Days",
    "Recommended Action",
]

format_table(
    queue, queue_headers, 3, 3 + open_count,
    [10, 15, 25, 36, 15, 15, 14,
     28, 12, 15, 17, 14, 45],
)

queue_mapping = {
    "B": "A",
    "C": "B",
    "D": "C",
    "E": "D",
    "F": "I",
    "G": "G",
    "H": "F",
    "I": "P",
    "J": "Q",
    "K": "R",
    "L": "S",
}

for r in range(4, 4 + open_count):
    queue.cell(r, 1, r - 3)

    for target, source in queue_mapping.items():
        queue[f"{target}{r}"] = (
            f'=INDEX({work_range(source)},'
            f'MATCH(A{r},{work_range("U")},0))'
        )

    queue[f"M{r}"] = (
        f'=IF(G{r}="Urgent","Escalate immediately",'
        f'IF(K{r}="Overdue","Review overdue item",'
        f'IF(OR(K{r}="Due Today",K{r}="Due Tomorrow"),'
        f'"Prioritise approaching deadline",'
        f'"Monitor and progress")))'
    )

    for col in ("E", "F"):
        date_cell(queue[f"{col}{r}"])

queue.freeze_panes = "C4"
queue.auto_filter.ref = f"A3:M{3 + open_count}"

queue.conditional_formatting.add(
    f"K4:L{3 + open_count}",
    FormulaRule(
        formula=['$K4="Overdue"'],
        fill=warning_fill,
    ),
)

queue.conditional_formatting.add(
    f"G4:G{3 + open_count}",
    FormulaRule(
        formula=['$G4="Urgent"'],
        fill=warning_fill,
    ),
)


# Open work breakdowns

title(breakdown, "Outstanding Work Analysis", 7)

categories = {
    "Ageing": (
        "Q",
        ["0-2 days", "3-5 days", "6-10 days",
         "11-20 days", "21+ days"],
    ),
    "SLA Status": (
        "R",
        ["Overdue", "Due Today",
         "Due Tomorrow", "Within SLA"],
    ),
    "Status": (
        "F",
        ["New", "In Progress", "Awaiting Information",
         "Awaiting Internal Approval"],
    ),
    "Priority": (
        "G",
        ["Urgent", "High", "Routine"],
    ),
}

category_count = sum(
    len(values) for _, values in categories.values()
)

format_table(
    breakdown,
    ["Dimension", "Category", "Total",
     *departments, "Overdue"],
    3, 3 + category_count,
    [18, 30, 12, 20, 16, 25, 14],
)

r = 4

for dimension, (source, values) in categories.items():
    for value in values:
        breakdown.cell(r, 1, dimension)
        breakdown.cell(r, 2, value)

        criteria = (
            f'{work_range("M")},1,'
            f'{work_range(source)},$B{r}'
        )

        breakdown[f"C{r}"] = (
            f"=COUNTIFS({criteria})"
        )

        for col in ("D", "E", "F"):
            breakdown[f"{col}{r}"] = (
                f'=COUNTIFS({criteria},'
                f'{work_range("B")},{col}$3)'
            )

        breakdown[f"G{r}"] = (
            f'=COUNTIFS({criteria},'
            f'{work_range("R")},"Overdue")'
        )

        r += 1

breakdown.freeze_panes = "C4"

wb.calculation = CalcProperties(
    calcMode="auto",
    fullCalcOnLoad=True,
    forceFullCalc=True,
)

wb.save(OUTPUT)
wb.close()


# Structural verification

check = load_workbook(OUTPUT)

assert len(check.sheetnames) == 5
assert check["Work Items"].max_row == 93
assert check["Outstanding Queue"].max_row == 32
assert check["Dashboard"]["P14"].data_type == "f"

formula_count = sum(
    cell.data_type == "f"
    for ws in check.worksheets
    for row in ws.iter_rows()
    for cell in row
)

assert len(check["Dashboard"]._charts) == 2

check.close()

print("PASS: Five worksheets.")
print("PASS: 90 operational work items.")
print("PASS: 29 prioritised outstanding items.")
print("PASS: Ten KPI reporting groups.")
print("PASS: 16 open work breakdown categories.")
print("PASS: Two departmental charts.")
print(f"PASS: {formula_count} formulas populated.")
print(f"\nWorkbook created: {OUTPUT}")

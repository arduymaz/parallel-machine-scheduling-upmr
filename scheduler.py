# Parallel machine scheduling (model UPMR-S, Fanjul-Peyro et al., 2017)
# Access (data) -> Python (model) -> Excel (result)

import os
import pyodbc
from pulp import *
from openpyxl import Workbook
from openpyxl.styles import PatternFill

folder = os.path.dirname(os.path.abspath(__file__))

# ---------- 1) READ DATA FROM ACCESS ----------
connection = pyodbc.connect("Driver={Microsoft Access Driver (*.mdb, *.accdb)};DBQ=" + os.path.join(folder, "workshop.accdb"))
cursor = connection.cursor()

machine_name, job_name, setting = {}, {}, {}
d, p, r, u = {}, {}, {}, {}     # due hour, processing time, operators needed, eligible (1/0)

for i, name in cursor.execute("SELECT MachineID, MachineName FROM Machines"):
    machine_name[i] = name
for j, name, due in cursor.execute("SELECT JobID, JobName, DueHour FROM Jobs"):
    job_name[j] = name
    d[j] = due
for i, j, time, operators, eligible in cursor.execute("SELECT MachineID, JobID, ProcTime, OperatorsNeeded, Eligible FROM MachineJob"):
    p[i, j] = time
    r[i, j] = operators
    u[i, j] = eligible
for name, number in cursor.execute("SELECT SettingName, SettingValue FROM Settings"):
    setting[name] = number
connection.close()

Rmax = setting["TotalOperators"]
Kmax = setting["Horizon"]
I = list(machine_name)          # machines
J = list(job_name)              # jobs
K = range(1, Kmax + 1)          # hours
H = {(i, j): range(p[i, j], Kmax + 1) for i in I for j in J}    # hours in which job j can finish on machine i

# ---------- 2) DECISION VARIABLES ----------
model = LpProblem("Scheduling", LpMinimize)
x = LpVariable.dicts("x", [(i, j, k) for i in I for j in J for k in H[i, j]], cat="Binary")
Cmax = LpVariable("Cmax", lowBound=0)

# Short names for the sums used in the constraints
assigned, running, finish, start = {}, {}, {}, {}
for j in J:
    for i in I:
        assigned[i, j] = lpSum(x[i, j, k] for k in H[i, j])
        for t in K:
            running[i, j, t] = lpSum(x[i, j, k] for k in H[i, j] if t <= k <= t + p[i, j] - 1)
    finish[j] = lpSum(k * x[i, j, k] for i in I for k in H[i, j])
    start[j] = finish[j] - lpSum(p[i, j] * assigned[i, j] for i in I)

# ---------- 3) OBJECTIVE ----------
model += Cmax

# ---------- 4) CONSTRAINTS ----------
# (1) Cmax is at least the finish time of every job
for j in J:
    model += finish[j] <= Cmax

# (2) Every job is assigned to exactly one machine
for j in J:
    model += lpSum(assigned[i, j] for i in I) == 1

# (3) A machine processes at most one job in any hour
for i in I:
    for t in K:
        model += lpSum(running[i, j, t] for j in J) <= 1

# (4) The operators used in any hour cannot exceed Rmax
for t in K:
    model += lpSum(r[i, j] * running[i, j, t] for i in I for j in J) <= Rmax

# (5) A job can only go to an eligible machine
for i in I:
    for j in J:
        model += assigned[i, j] <= u[i, j]

# (6) Every job must finish by its due hour
for j in J:
    model += finish[j] <= d[j]


# ---------- 5) SOLVE ----------
model.solve(PULP_CBC_CMD(msg=0))
print("Status:", LpStatus[model.status])
if LpStatus[model.status] != "Optimal":
    raise SystemExit("No schedule satisfies all constraints. Excel was not updated.")
print("Objective value:", value(model.objective))

# ---------- 6) EXCEL ----------
wb = Workbook()
table = wb.active
table.title = "Schedule"
table.append(["Machine", "Job", "Start", "Finish", "Operators", "Due hour"])
gantt = wb.create_sheet("Gantt")
gantt.append(["Hour"] + list(K))
for i in I:
    gantt.append([machine_name[i]])

colors = ["F4B183", "9DC3E6", "A9D18E", "FFD966", "C9A6E4", "F4A6A6", "8FD3CF", "C9C9C9"]
used = {t: 0 for t in K}        # operators used in each hour

for (i, j, k) in x:
    if x[i, j, k].value() > 0.5:            # job j is on machine i and finishes in hour k
        begin = k - p[i, j]
        print(machine_name[i], "|", job_name[j], "|", begin, "->", k)
        table.append([machine_name[i], job_name[j], begin, k, r[i, j], d[j]])
        for t in range(begin + 1, k + 1):
            cell = gantt.cell(I.index(i) + 2, t + 1, job_name[j])
            cell.fill = PatternFill("solid", fgColor=colors[j % 8])
            used[t] += r[i, j]

gantt.append(["Operators used"] + list(used.values()))
table.append(["Objective value", value(model.objective)])
for sheet in wb:
    for column in "ABCDEFGHIJKLMNOPQ":
        sheet.column_dimensions[column].width = 16

wb.save(os.path.join(folder, "result.xlsx"))
print("Result written to result.xlsx")

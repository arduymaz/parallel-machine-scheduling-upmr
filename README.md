# Parallel Machine Scheduling with Operator Limits

An integer programming model that schedules the jobs of a plastic injection molding workshop. It decides which machine processes each job and when, so that the last job finishes as early as possible, while the number of available operators is limited.

The data is read from **Microsoft Access**, the model is solved in **Python** (PuLP + CBC), and the schedule and Gantt chart are written to **Excel**.

![Gantt chart of the optimal schedule](gantt.png)

## The problem

- 3 machines, 8 jobs, 4 operators and a planning horizon of 16 hours
- Processing time and the number of operators needed depend on both the job and the machine
- Goal: minimize the makespan (Cmax), the finish time of the last job

A free machine has to wait if there are not enough free operators, so assignment and timing must be decided together.

## The model

The base is the **UPMR-S** model of Fanjul-Peyro, Perea and Ruiz (2017). Constraints (5) and (6) were added in this project.

The binary variable $x_{ijk}$ is 1 if job $j$ is processed on machine $i$ and finishes at hour $k$.

| No | Constraint | Source |
|---|---|---|
| (1) | Cmax is at least the finish time of every job | Article |
| (2) | Every job is assigned to exactly one machine | Article |
| (3) | A machine processes at most one job in any hour | Article |
| (4) | The operators used in any hour cannot exceed the limit | Article |
| (5) | A job can only go to an eligible machine, because a mold may not fit every machine | **Added** |
| (6) | Every job must finish by its due hour | **Added** |

Model size: 324 binary variables, 1 continuous variable and 112 constraints.

## Results

Only the `TotalOperators` value in Access changes between these runs. The code stays the same.

| Operators | Cmax (hours) |
|---|---|
| 2 | Infeasible: the due hours cannot be met |
| 3 | 12 |
| **4 (base case)** | **9** |
| 5 | 8 |

There can be more than one optimal schedule, so your run may place jobs differently while Cmax stays the same.

## Files

| File | Content |
|---|---|
| `scheduler.py` | Reads the data, builds and solves the model, writes the Excel file |
| `workshop.accdb` | Input data: machines, jobs, processing times, operators, settings |
| `result.xlsx` | Output: `Schedule` and `Gantt` sheets |
| `requirements.txt` | Python packages |

## How to run

You need Windows, Python 3 and the Microsoft Access driver. The driver comes with Microsoft Access, or with the free Microsoft Access Database Engine. Python and the driver must both be 64-bit or both be 32-bit.

```
pip install -r requirements.txt
python scheduler.py
```

Keep `scheduler.py` and `workshop.accdb` in the same folder, and close `result.xlsx` before running. PuLP 4 is not supported, so `requirements.txt` installs an earlier version.

To try another scenario, change the values in the Access tables, save, and run the program again.

## Notes

The data is illustrative. It does not come from a real plant.
AI tools were used as an aid during development.

## Reference

Fanjul-Peyro, L., Perea, F., & Ruiz, R. (2017). Models and matheuristics for the unrelated parallel machine scheduling problem with additional resources. *European Journal of Operational Research, 260*, 482–493. https://doi.org/10.1016/j.ejor.2017.01.002

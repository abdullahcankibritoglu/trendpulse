# TrendPulse Academy — Gate B foundation

The Academy is deliberately separate from `reference/`: exercises expose a small independent problem, not production implementation code. Each lesson contains a manual calculation, a TODO task, automated tests, a reference solution, common failure modes, business interpretation, interview questions, and a completion check.

Create an isolated workspace (solutions are deliberately excluded):

```powershell
.\.venv\Scripts\python.exe academy\academy.py init --lesson 01_raw_inspection --destination C:\Temp\trendpulse-lesson-01
.\.venv\Scripts\python.exe academy\academy.py validate --workspace C:\Temp\trendpulse-lesson-01
```

The five Gate B lessons are raw inspection, cleaning, quality validation, relational modelling, and SQL window functions. A failed validation is expected until the learner replaces the TODO body; it is never a production-pipeline failure.

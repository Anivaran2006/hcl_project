# Oracle Database Setup & Execution Guide

> [!NOTE]
> Live Oracle Database execution was **not** run in this development environment because neither Oracle Database (XE/Free), SQL*Plus, SQLcl, nor Docker is installed locally. All SQL semantics and analytical outputs (`RANK()`, `DENSE_RANK()`, `ROW_NUMBER()`, batting/bowling views, and career/season stats) are verified locally via automated SQLite SQL parity tests in [`tests/test_sql_parity.py`](../tests/test_sql_parity.py).

## 1. Prerequisites
- Oracle Database 19c / 21c / 23ai Free (or Oracle Autonomous Database)
- SQL\*Plus / SQLcl / Oracle SQL Developer
- Python `oracledb` (`pip install -r requirements.txt` — runs in Thin Mode without requiring Oracle Instant Client)

## 2. Create Schema & Views
```bash
sqlplus ipl_user/password@localhost:1521/FREEPDB1 @sql/01_schema_ddl.sql
sqlplus ipl_user/password@localhost:1521/FREEPDB1 @sql/02_views.sql
```

## 3. Load Processed Star-Schema Data
Set credentials via environment variables and run the automated Python bulk loader:
```powershell
$env:ORACLE_USER = "ipl_user"
$env:ORACLE_PASSWORD = "your_password"
$env:ORACLE_DSN = "localhost:1521/FREEPDB1"

python -m src.oracle_loader --dry-run   # Validate payloads before DB connection
python -m src.oracle_loader             # Bulk insert in FK dependency order
```

## 4. Run Analytical Queries
```bash
sqlplus ipl_user/password@localhost:1521/FREEPDB1 @sql/03_analytical_queries.sql
```

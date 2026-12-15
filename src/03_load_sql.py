"""
03_load_sql.py
--------------
Creates data/cricket_analytics.db from sql/schema.sql, loads cleaned CSVs
from data/clean/, executes all 7 analytical queries in sql/queries.sql, and
saves results to reports/query_1.csv through reports/query_7.csv.
"""

from pathlib import Path
import sqlite3
import pandas as pd


BASE_DIR = Path(__file__).resolve().parent.parent
CLEAN_DIR = BASE_DIR / "data" / "clean"
SQL_DIR = BASE_DIR / "sql"
REPORTS_DIR = BASE_DIR / "reports"
DB_PATH = BASE_DIR / "data" / "cricket_analytics.db"


def split_sql_statements(sql_text: str) -> list[str]:
    """Strip SQL line comments and split semicolon-delimited statements."""
    lines = []
    for line in sql_text.splitlines():
        stripped = line.strip()
        if not stripped.startswith("--"):
            lines.append(line)
    cleaned_sql = "\n".join(lines)
    return [stmt.strip() for stmt in cleaned_sql.split(";") if stmt.strip()]


def load_database(db_path: Path) -> sqlite3.Connection:
    """Create schema and load cleaned CSV tables into SQLite with FK checks enabled."""
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON;")

    schema_sql = (SQL_DIR / "schema.sql").read_text(encoding="utf-8")
    conn.executescript(schema_sql)

    dim_players = pd.read_csv(CLEAN_DIR / "dim_players.csv", keep_default_na=False)
    dim_matches = pd.read_csv(CLEAN_DIR / "dim_matches.csv", keep_default_na=False)
    fact_perf = pd.read_csv(CLEAN_DIR / "fact_player_performance.csv")

    dim_players.to_sql("dim_players", conn, if_exists="append", index=False)
    dim_matches.to_sql("dim_matches", conn, if_exists="append", index=False)
    fact_perf.to_sql("fact_player_performance", conn, if_exists="append", index=False)
    conn.commit()

    return conn


def run_analytical_queries(conn: sqlite3.Connection) -> None:
    """Execute each query in sql/queries.sql and export to reports/query_N.csv."""
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    queries_sql = (SQL_DIR / "queries.sql").read_text(encoding="utf-8")
    statements = split_sql_statements(queries_sql)

    if len(statements) != 7:
        raise ValueError(f"Expected 7 SQL queries in queries.sql, found {len(statements)}.")

    for idx, stmt in enumerate(statements, start=1):
        df = pd.read_sql_query(stmt, conn)
        out_path = REPORTS_DIR / f"query_{idx}.csv"
        df.to_csv(out_path, index=False)
        print(f"Saved {out_path.name}: {len(df)} rows, {len(df.columns)} columns")


def main() -> None:
    """Build SQLite database, load cleaned tables, and export all 7 query CSVs."""
    conn = load_database(DB_PATH)
    try:
        counts = {}
        for tbl in ("dim_players", "dim_matches", "fact_player_performance"):
            counts[tbl] = conn.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0]
        print(f"Loaded {DB_PATH}: {counts}")
        run_analytical_queries(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()

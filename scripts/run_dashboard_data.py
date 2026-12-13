"""Rebuild the tables the dashboard's findings page reads (results/part3/*.csv). About ten seconds.

    python scripts/run_dashboard_data.py
"""
from arla_mmm.dashboard_data import build_tables, save_tables

if __name__ == "__main__":
    out = save_tables(build_tables())
    print(f"wrote {len(list(out.glob('*.csv')))} tables to {out}")

"""Optional, local analysis using valid requests and reported neighborhood labels."""
import sqlite3
import pandas as pd
from phase2_inputs import ROOT, read_requests
from equity_sensitivity import parking_enforcement


def load(db, frames):
    for frame in frames:
        rows = frame[frame.valid & frame.category.notna()]
        clean = rows[['month','system','category','neighborhood','elapsed']].assign(
            closed=rows.closed.notna(), parking=parking_enforcement(rows),
            mature=rows.opened + pd.Timedelta(days=30) <= rows.cutoff,
            unclosed=rows.closed.isna() | rows.elapsed.gt(720))
        clean.to_sql('requests',db,index=False,if_exists='append')


def queries(db):
    for query in (ROOT/'sql/portfolio.sql').read_text(encoding='utf8').split(';'):
        if query.strip():
            yield pd.read_sql_query(query,db)


if __name__ == '__main__':
    path = ROOT/'build/requests.sqlite'
    path.parent.mkdir(exist_ok=True)
    if path.exists():
        raise SystemExit('Database already exists. Choose a fresh destination before rebuilding.')
    with sqlite3.connect(path) as db:
        load(db,read_requests())
        for result in queries(db):
            print(result.to_string(index=False))

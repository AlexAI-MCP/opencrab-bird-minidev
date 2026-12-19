"""Offline BIRD Mini-Dev replay for three local, isolated, read-only database instances."""

import hashlib
import json
import os
import re
import sqlite3
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path

import psycopg
import pymysql

HERE = Path(__file__).resolve().parent
FIELDS = ["sqlite", "mysql", "postgresql"]


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(file):
    with file.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def sqlite_authorize(op, arg, func, db, obj):
    if op not in {
        sqlite3.SQLITE_READ,
        sqlite3.SQLITE_FUNCTION,
        sqlite3.SQLITE_SELECT,
        sqlite3.SQLITE_RECURSIVE,
    }:
        return sqlite3.SQLITE_DENY
    if op == sqlite3.SQLITE_FUNCTION and str(func).lower() in {
        "load_extension",
        "eval",
        "readfile",
        "writefile",
        "fts3_tokenizer",
    }:
        return sqlite3.SQLITE_DENY
    return sqlite3.SQLITE_OK


def connect(engine, name, root):
    if engine == "sqlite":
        p = (root / "sqlite" / (name + ".sqlite")).resolve(strict=True)
        db = sqlite3.connect(
            p.as_uri() + "?mode=ro&immutable=1", uri=True, cached_statements=0
        )
        db.execute("PRAGMA query_only=ON")
        db.execute("PRAGMA trusted_schema=OFF")
        db.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 16000000)
        db.set_authorizer(sqlite_authorize)
        end = time.monotonic() + 60
        db.set_progress_handler(lambda: int(time.monotonic() > end), 10000)
        return db
    if engine == "mysql":
        db = pymysql.connect(
            unix_socket=os.environ["BIRD_MY_SOCKET"],
            user=os.getenv("BIRD_MY_USER", "reader"),
            password=os.getenv("BIRD_MY_PASSWORD", ""),
            database=name,
            charset="utf8mb4",
            autocommit=True,
            read_timeout=65,
        )
        with db.cursor() as cur:
            cur.execute("SET SESSION MAX_EXECUTION_TIME=60000")
            cur.execute("SET SESSION TRANSACTION READ ONLY")
        return db
    return psycopg.connect(
        host=os.environ["BIRD_PG_SOCKET_DIR"],
        port=int(os.getenv("BIRD_PG_PORT", "5432")),
        dbname=name,
        user=os.getenv("BIRD_PG_USER", "reader"),
        autocommit=True,
        options="-c statement_timeout=60000 -c default_transaction_read_only=on -c timezone=UTC",
    )


def execute(engine, db, sql, root):
    require(re.match(r"^\s*(WITH|SELECT)\b", sql, re.I), "Expected read-only statement")
    with closing(connect(engine, db, root)) as conn, closing(conn.cursor()) as cur:
        cur.execute(sql)
        result = set()
        for row in cur:
            result.add(row)
            require(len(result) <= 500000, "Distinct row limit")
        return result


def grade(item):
    engine, q, prediction, root = item
    db = q["db_id"]
    for label, sql in [("reference", q["SQL"]), ("prediction", prediction)]:
        try:
            rows = execute(engine, db, sql, root)
        except (sqlite3.DatabaseError, psycopg.Error, pymysql.MySQLError) as e:
            return engine, 0, [q["question_id"], label, type(e).__name__]
        if label == "reference":
            reference = rows
    return engine, int(reference == rows), None


def main(root):
    prediction_file = HERE / "predictions.jsonl"
    m = json.loads((HERE / "manifest.json").read_text())
    require(m["predictions_sha256"] == digest(prediction_file), "Prediction hash")
    for name, expected in m["source_sha256"].items():
        require(digest(root / name) == expected, "Fixture mismatch " + name)
    preds = [json.loads(line) for line in prediction_file.read_text().splitlines()]
    tasks = []
    for d in FIELDS:
        questions = [
            json.loads(l)
            for l in (root / ("mini_dev_" + d + ".jsonl")).read_text().splitlines()
        ]
        require(len(preds) == len(questions) == 500, "Incomplete input")
        for i, (p, q) in enumerate(zip(preds, questions)):
            require(
                i == p["question_id"] == q["question_id"] and p["db_id"] == q["db_id"],
                "Alignment",
            )
            tasks.append((d, q, p[d], root))
    scores = Counter()
    errors = []
    with ThreadPoolExecutor(max_workers=4) as pool:
        for engine, match, error in pool.map(grade, tasks):
            scores[engine] += match
            if error:
                errors.append([engine] + error)
    print(
        json.dumps(
            {
                "counts": scores,
                "errors": errors,
                "overall": round(sum(scores.values()) / 15, 2),
            },
            indent=2,
        )
    )
    require(
        dict(scores) in [entry["counts"] for entry in m["replays"]]
        and errors == m["errors"],
        "Replay differs from the recorded outcomes",
    )


if __name__ == "__main__":
    main(Path(sys.argv[1]))

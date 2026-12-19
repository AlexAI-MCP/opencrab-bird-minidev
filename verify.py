"""Offline replay for the OpenCrab Mini-Dev SQLite submission. Python 3.11+."""

import argparse
import json
import re
import sqlite3
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def require(condition, message):
    if not condition:
        raise ValueError(message)


def checked(path, digest):
    with path.open("rb") as f:
        import hashlib

        require(hashlib.file_digest(f, "sha256").hexdigest() == digest, path)
    return path


def read_rows(path, statement):
    require(
        re.match(r"\s*(?:SELECT|WITH)\b", statement, re.IGNORECASE), "Expected SELECT"
    )
    allowed = {
        sqlite3.SQLITE_READ,
        sqlite3.SQLITE_SELECT,
        sqlite3.SQLITE_FUNCTION,
        sqlite3.SQLITE_RECURSIVE,
    }

    def authorize(op, arg, name, schema, source):
        if op not in allowed or (
            op == sqlite3.SQLITE_FUNCTION
            and str(name).lower()
            in {"load_extension", "readfile", "writefile", "fts3_tokenizer", "eval"}
        ):
            return sqlite3.SQLITE_DENY
        return sqlite3.SQLITE_OK

    with closing(
        sqlite3.connect(
            path.resolve().as_uri() + "?mode=ro&immutable=1",
            uri=True,
            cached_statements=0,
        )
    ) as db:
        db.execute("PRAGMA trusted_schema=OFF")
        db.execute("PRAGMA query_only=ON")
        db.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 16000000)
        db.set_authorizer(authorize)
        end = time.monotonic() + 60
        db.set_progress_handler(lambda: int(time.monotonic() > end), 20000)
        result = set()
        for row in db.execute(statement):
            result.add(row)
            require(len(result) <= 500000, "Row limit")
        return result


def run(item):
    db, q, sql = item
    try:
        predicted = read_rows(db, sql)
    except sqlite3.Error as error:
        return q["db_id"], 0, (q["question_id"], str(error))
    reference = read_rows(db, q["SQL"])
    return q["db_id"], int(predicted == reference), None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("questions", type=Path)
    parser.add_argument("databases", type=Path)
    parser.add_argument("--before", action="store_true")
    args = parser.parse_args()
    m = json.loads((ROOT / "manifest.json").read_text())
    questions = list(
        map(
            json.loads,
            checked(args.questions, m["questions_sha256"]).read_text().splitlines(),
        )
    )
    dbs = {
        name: checked(args.databases / (name + ".sqlite"), digest)
        for name, digest in m["databases_sha256"].items()
    }
    checked(ROOT / "predictions.jsonl", m["predictions_sha256"])
    predictions = list(
        map(json.loads, (ROOT / "predictions.jsonl").read_text().splitlines())
    )
    require(
        len(questions) == len(predictions) == 500 and len(dbs) == 11, "Incomplete data"
    )
    tasks = []
    for i, (q, p) in enumerate(zip(questions, predictions)):
        require(
            q["question_id"] == p["question_id"] == i and q["db_id"] == p["db_id"], i
        )
        sql = p.get("before_sql", p["sql"]) if args.before else p["sql"]
        tasks.append((dbs[p["db_id"]], q, sql))
    with ProcessPoolExecutor(3) as pool:
        results = list(pool.map(run, tasks))
    by_db = Counter()
    for name, ok, error in results:
        by_db[name] += ok
        if error:
            print("Prediction failed", error)
    correct = sum(by_db.values())
    print(
        json.dumps(
            {
                "sqlite": sqlite3.sqlite_version,
                "n": len(tasks),
                "matches": correct,
                "ex_percent": correct / 5,
                "by_database": by_db,
            },
            indent=2,
        )
    )
    if not args.before:
        require(
            dict(by_db) == m["matches_by_database"] and correct == m["matches"],
            "Score differs",
        )
        require(all(x[2] is None for x in results), "Execution error")


if __name__ == "__main__":
    main()

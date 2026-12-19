# OpenCrab + Claude Opus 5.5 on BIRD Mini-Dev 2026

**93.27% overall execution accuracy** on the [public 2026 development set](https://huggingface.co/datasets/birdsql/bird_mini_dev/tree/5b256b5a9c17478f06ed6912612e9a14d17065c8/data). Evaluated December 19, 2026.

| Engine | Matches | EX |
|---|---:|---:|
| SQLite | 475/500 | 95.00% |
| MySQL | 455/500 | 91.00% |
| PostgreSQL | 469/500 | 93.80% |
| **Overall** | **1,399/1,500** | **93.27%** |

[All 1,500 predictions](predictions.jsonl) · [Fixture hashes and totals](manifest.json) · [Offline scorer](verify.py)

## Replay variation

We report the original complete run, **1,399/1,500 (93.27%)**, reproduced exactly in the final full replay. Three fresh replays of the same frozen predictions produced the following counts.

| Replay | SQLite | MySQL | PostgreSQL | Total |
|---|---:|---:|---:|---:|
| 1 | 475 | 456 | 469 | 1,400 |
| 2 | 475 | 456 | 468 | 1,399 |
| 3 | 475 | 455 | 469 | 1,399 |

We did not select the best engine scores across runs. In an isolated check on MySQL student_club, a reference result varied across executions while its paired prediction stayed fixed. The one-match PostgreSQL variation did not recur in a separate 500-question check and remains unexplained. We applied the same exact comparison in every run. The reference timeout below occurred on all three replays. The manifest records all three outcomes.


## System

We used one generative model, Claude Opus 5.5 (`claude-opus-5-5`), for SQL generation, critique, dialect repair and arbitration. OpenCrab SaaS retrieval supplied up to five ranked table suggestions when available. We used the full table and column inventory and public question/evidence, with partial column descriptions and categorical profiles in parts of the run. The rankings were hints. The model could use other tables. Retrieval can use embeddings and reranking. The score covers the external benchmark harness and cached retrieval together. We did not measure the isolated contribution of retrieval or run a separate end-to-end LocalCrab evaluation.

1. **Starting predictions.** We reused a previously generated 500-query Opus SQLite set, including a selective same-model review of 50 queries. We did not use the answers of any other model to select predictions in this submission.
2. **Execution and dialect adaptation.** We applied a deterministic SQLite planning pass to eligible correlated EXISTS queries and translated the SQL with SQLGlot plus custom rules for identifiers, date functions, patterns, casts, ratios and grouping. We executed against real database instances. The model reviewed all 500 drafts with schema and execution information. We sent 33 dialect cases with execution errors or cross-engine differences back for repair.
3. **Value checks.** We provided additional category-value and join multiplicity probes on 118 questions. We accepted a changed result only after checking the new SQL across engines.
4. **Second solutions.** The same model independently attempted every SQLite problem without the first SQL. We prioritized 140 questions using wording, output shape and cross-engine signals, then covered the other 360. Of the 500 alternatives, 498 ran. When the result differed on SQLite, the model saw two solutions in permuted order and selected or revised one. We considered 38 disagreements, including one follow-up for an omitted verdict, and kept the incumbent if the alternative failed checks. We did not use correctness labels for this comparison.
5. **Numeric and execution policies.** We tested global numeric policies and selected a complete pipeline by public development performance. We used decimal accumulators for floating-point monetary differences, decimal arithmetic for selected rounded ratios and floating-point arithmetic for unrounded means and divisions. We also extended the SQLite planner for substring filters. We used normalized result signatures as diagnostics during development. Only exact result-set comparison counts for EX.

We also ran a domain-focused review over 236 questions in four databases (schools, thrombosis, Formula 1 and finance) with real table sizes, column cardinalities and frequent-value summaries. Of three proposed changes one passed the execution and changed-result checks. This stage contributed three additional matches across the engines.

## Development exposure and limitations

This is an iterative public development result. We previously evaluated other models, combinations and public baselines on the split, examined errors and slow statements, and compared whole-pipeline scores. We used that experience to choose diagnostics and improve rules. We supplied no reference SQL or correctness labels in the solver and judge prompts. We did not combine the best per-question answers by consulting grades. We froze the complete predictions and replayed them with a separate scorer. There was no hidden-test or Harbor run. Earlier experiments used the original SQLite archive, including an older toxicology file. Final execution used the 2026 fixtures.

The [BIRD EX comparator](https://github.com/bird-bench/mini_dev/blob/1c49a375e76c471e218564da3f4617513d33e371/evaluation/evaluation_ex.py) compares sets of tuples. Our local implementation uses exact equality, including the order of columns. Output row order and duplicate rows do not affect the score. We use no numeric tolerance. We allow 60 seconds per statement and count errors or timeouts as zero. **MySQL ID 486 had a reference-side timeout** and remains in the denominator with zero credit. The scorer runs the reference first and skips the prediction when the reference fails. All submitted predictions executed during separate diagnostic checks. Engine settings and hardware can affect timings and arithmetic.

## Replay

The included verifier replays frozen predictions offline. It requires neither the model nor OpenCrab credentials. We used Python 3.12.13, SQLite 3.50.4, MySQL 8.4.7, PostgreSQL 17.12, PyMySQL 1.2.4 and psycopg 3.3.10. Translation used SQLGlot 30.41.0.

1. Put the three [annotation files](https://huggingface.co/datasets/birdsql/bird_mini_dev/tree/5b256b5a9c17478f06ed6912612e9a14d17065c8/data) in `fixtures/` with their original names. The manifest pins their SHA-256 hashes.
2. Obtain the [SQLite](https://hub.docker.com/r/3036197201/bird-mini-dev-sqlite/tags), [MySQL](https://hub.docker.com/r/3036197201/bird-mini-dev-mysql/tags) and [PostgreSQL](https://hub.docker.com/r/3036197201/bird-mini-dev-postgresql/tags) database images from the official dataset card. We used the per-database tags starting with `harbor-minidev1024-r1-` and ending in `-1e876b3a`. Place the SQLite seed files at `fixtures/sqlite/<db_id>.sqlite` and the unmodified compressed dumps at `fixtures/mysql/<db_id>.sql.gz` and `fixtures/postgresql/<db_id>.sql.gz`. There are 11 databases per engine.
3. Restore the dumps in isolated, local database servers with one database per ID and a read-only user called `reader`. We used MySQL with lower_case_table_names=1 and utf8mb4, and PostgreSQL with UTF-8 and C locale. The scorer verifies source file hashes. The operator is responsible for loading matching database contents. Use static databases throughout the run.
4. From this directory, set the local socket locations and run the verifier. The PostgreSQL client reads its normal local authentication configuration. Set the optional MySQL password environment variable only if your local reader requires one.

```sh
python3 -m pip install 'psycopg[binary]==3.3.10' 'PyMySQL==1.2.4'
export BIRD_MY_SOCKET=/path/to/mysql.sock
export BIRD_PG_SOCKET_DIR=/path/to/postgres/socket/directory
export BIRD_PG_PORT=5432
python3 verify.py fixtures
```

The verifier uses four workers. It checks alignment and hashes, prints the actual score, and compares the counts and error list with the recorded runs. The checks happen after scoring and never modify the measured results. The report includes no database files, reference answers, model logs or private project sources.

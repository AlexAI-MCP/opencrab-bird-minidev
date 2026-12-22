# OpenCrab + Claude Opus 5.6 + GPT-6.3 Astra

**95.00%** overall execution accuracy on the [public BIRD Mini-Dev 2026 development set](https://huggingface.co/datasets/birdsql/bird_mini_dev/tree/5b256b5a9c17478f06ed6912612e9a14d17065c8/data) on December 22, 2026. This is a two-model system evaluated locally. The median of 5 full replays was **94.93%**. The earlier [single-model Opus 5.5 entry](../opus-2026/README.md) used a different pipeline.

| Engine | Matches | Execution accuracy |
|---|---:|---:|
| SQLite | 483/500 | 96.60% |
| MySQL | 465/500 | 93.00% |
| PostgreSQL | 477/500 | 95.40% |
| **Overall** | **1,425/1,500** | **95.00%** |

[All 1,500 predicted SQL statements](predictions.jsonl) · [Fixture hashes and scores](manifest.json) · [Offline verifier](verify.py)

## What we measured

We used 500 aligned public questions on 11 databases for each of three engines. We followed the [BIRD execution accuracy comparator](https://github.com/bird-bench/mini_dev/blob/1c49a375e76c471e218564da3f4617513d33e371/evaluation/evaluation_ex.py) and compared sets of database-driver tuples with exact equality. Column order matters. Row order and duplicate rows do not. We used no numeric tolerance in scoring. A statement had 60 seconds. Errors scored zero and stayed in the denominator. MySQL question 486 had a reference-side timeout. All predicted statements ran during the separate execution checks.

## Frozen replays

The headline reports the original complete evaluation of the selected pipeline. The development scorer can cache evaluations of identical prediction and reference SQL pairs. We then ran the included verifier from scratch against all three engines on the identical file. We report every replay of this file, including lower scores. We never combine the best engine scores from separate runs. In an additional MySQL check, we repeated 499 pairs four times each, excluding the reference timeout. For 1 pair, the reference varied and the prediction stayed fixed, changing the match decision.

| Run | SQLite | MySQL | PostgreSQL | Total | EX |
|---|---:|---:|---:|---:|---:|
| Replay 1 | 483 | 464 | 477 | 1,424 | 94.93% |
| Replay 2 | 483 | 464 | 477 | 1,424 | 94.93% |
| Replay 3 | 483 | 465 | 477 | 1,425 | 95.00% |
| Replay 4 | 483 | 464 | 477 | 1,424 | 94.93% |
| Replay 5 | 483 | 464 | 477 | 1,424 | 94.93% |

## Method

1. We generated separate drafts for every problem using Claude Opus 5.6 (`claude-opus-5-6`, max) and GPT-6.3 Astra (`gpt-6.3-astra`, ultra). We used the public question and clarification, table and column information, up to five previously retrieved OpenCrab SaaS table hints, and column profiles from up to 12,000 rows per table. Profiles included null counts, cardinality, frequent values and potential numeric strings. The hints were optional and the full schema remained available. OpenCrab retrieval can use embedding and reranking models.
2. An external harness used OpenCrab SQL planning and SQLGlot-based translation with target catalog metadata. We executed read-only SQL on local databases. We probed data values and join multiplicities. Each generator reviewed its own execution errors and cross-engine differences. Two interrupted jobs were retried before scoring. One Astra SQLite draft needed a retry. Opus and Astra reviewed 41 and 48 engine-specific cases respectively. We used approximate signatures only to triage candidates, followed by direct comparisons on SQLite and selected native queries.
3. We presented 37 disagreements to both models with opposite A/B order, samples of differing rows and the public schema. Both judges selected the Opus candidate on 14 and the Astra candidate on eight. For the remaining 15 a further review considered both opinions. We assigned these cases alternately to Astra (eight) and Opus (seven) as the final reviewer. Where no discrepancy was detected, we preferred cross-engine consistency and then shorter SQL.
4. In a separate audit Astra reviewed all 500 of its own drafts. It suggested 29 changes. Of these, 17 changed the SQLite result while agreeing across the engines under the diagnostic comparison. Seven fell outside the 37 disagreements. We evaluated both applying all seven and having both models review the seven in opposite order and accepting only unanimous changes. The submitted version stops after joint adjudication. The two subsequent checks are reported as separate experiments.

## Development comparisons and limitations

| Method | SQLite | MySQL | PostgreSQL | Total | EX |
|---|---:|---:|---:|---:|---:|
| GPT-6.3 Astra alone | 468 | 453 | 463 | 1,384 | 92.27% |
| Claude Opus 5.6 alone | 479 | 459 | 472 | 1,410 | 94.00% |
| Opus baseline, modified only when both judges chose Astra | 483 | 464 | 477 | 1,424 | 94.93% |
| **Joint adjudication of 37 disagreements** | 483 | 465 | 477 | 1,425 | 95.00% |
| Joint adjudication plus seven further revisions | 480 | 462 | 474 | 1,416 | 94.40% |
| Joint adjudication plus unanimously endorsed further revisions | 482 | 464 | 476 | 1,422 | 94.80% |

We iterated on this public development set. We saw aggregate solo scores before completing adjudication and evaluated complete alternative pipelines, including further review after the first joint score. We selected at the pipeline level. The solver and reviewer prompts contained no reference SQL, per-question correctness labels or competing systems' predictions. We did not use grades to choose a winner per question. An earlier generation of the system had also been developed on this split. This is a development score with model and pipeline selection, with no hidden-test evaluation. It covers OpenCrab retrieval together with the external harness. The paired result alone cannot isolate the effect of retrieval or reasoning effort.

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

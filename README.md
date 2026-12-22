# OpenCrab BIRD Mini-Dev 2026 evaluation reports

[OpenCrab with Claude Opus 5.6 and GPT-6.3 Astra](duo-2026/README.md) scored 95.00% overall EX in the initial three-engine development evaluation. The median over 5 fresh replays was 94.93%. The report includes all predictions, complete replays and pipeline comparisons.

The [three-engine evaluation with Claude Opus 5.5](opus-2026/README.md) includes all 1,500 SQL predictions, database hashes and an offline scorer.

The earlier SQLite-only submission below was withdrawn before merging. Its files remain here for reproducibility.

## OpenCrab + Gemini 4 Neon Medium on BIRD Mini-Dev 2026

**SQLite execution accuracy was 91.80% (459/500).** All 500 predictions ran successfully. This report covers the public development split and SQLite only. MySQL, PostgreSQL and the three-engine average are unevaluated.

| Stage | Matches | EX | Timeouts |
|---|---:|---:|---:|
| Reviewed SQL from Gemini 4 Neon Medium | 457/500 | 91.40% | 2 |
| Same predictions after automatic query planning | 459/500 | 91.80% | 0 |

## How we produced the predictions

OpenCrab indexed public database schema information. We cached up to five suggested tables per question from OpenCrab SaaS retrieval. The SQL generation harness passed each question and its evidence, the full table and column inventory for that database, and the available hints to Gemini 4 Neon Medium. The model could use tables outside the hints. This measurement includes the external SQL harness and does not isolate the contribution of retrieval.

We used existing model outputs from December 18, 2026. The recorded model identifier was `gemini-4-neon-medium`. The first 50 questions were processed in groups of 3, 12 and 35, with the first 3 also used for a pipeline check. The remaining 450 were processed in groups of 50 with additional column descriptions. The solver was asked to write one read-only SQLite statement per question. Generation and review prompts did not supply reference SQL or grades.

For the last 400 questions, diagnostics ranked candidates in two pools of 200. Signals included execution errors, empty or null results, potential duplicate counts, exclusions, ties, precision and checks of stored values. The same model reviewed 25 statements in each pool and replaced two in total. The earlier execution diagnostics used the original Mini-Dev database archive. Both scores above were recomputed on the 2026 fixtures, including the updated toxicology file. No other model's SQL or judge decisions were used to select the submitted answers. We also explored other models and combinations on this public split.

## What changed after development feedback

We examined prior errors and timeouts, including three slow queries, before developing a deterministic SQL optimization. We applied the same pass to all 500 reviewed predictions on December 19. It uses SQLite query plans and SQLGlot 30.41.0 to identify positive correlated EXISTS predicates with a single equality key. For eligible filters or CASE conditions, it tests membership in a subquery of non-null keys instead. It retains a rewrite only when the number of correlated plan nodes decreases. No reference query, correctness flag, question ID or database-specific lookup enters that pass.

The pass changed 17 statements. The two additional matches were both timeouts in the baseline run (IDs 171 and 178). None of the other 498 correctness outcomes changed. This gain measures execution under a time budget. The optimizer did not correct an observed wrong answer by changing its intended meaning. Runtime and timeout outcomes can vary across machines.

This is a development result with prior exposure to the public split, including earlier grading and error analysis. The final evaluation reuses saved model responses. We did not rerun generation from scratch or perform a hidden-test evaluation. The report covers OpenCrab SaaS retrieval. No separate LocalCrab score is claimed.

## Reproduce the score

- [500 predictions](predictions.jsonl) include the submission in `sql` and the original statement in `before_sql` wherever the optimizer made a change.
- [Manifest](manifest.json) records file hashes, runtime versions and per-database matches.
- [Offline verifier](verify.py) uses the Python standard library. It reproduces scoring from the saved predictions. The model and retrieval service are unnecessary for replay.

Use Python 3.11 or later and static, offline copies of the [2026 questions](https://huggingface.co/datasets/birdsql/bird_mini_dev/blob/5b256b5a9c17478f06ed6912612e9a14d17065c8/data/mini_dev_sqlite.jsonl) and [official SQLite fixtures](https://hub.docker.com/r/3036197201/bird-mini-dev-sqlite/tags). For each database, use the tag `harbor-minidev1024-r1-<db_id>-<first 12 characters of SHA-256>-1e876b3a`. Place each database in `db/<db_id>.sqlite`. The updated toxicology file has a SHA-256 beginning with `4df4094208e0`. The verifier checks all file hashes before scoring.

```sh
python3 verify.py mini_dev_sqlite.jsonl db
python3 verify.py mini_dev_sqlite.jsonl db --before
```

We implemented the [BIRD execution accuracy comparator](https://github.com/bird-bench/mini_dev/blob/1c49a375e76c471e218564da3f4617513d33e371/evaluation/evaluation_ex.py) locally. Each statement runs on a separate read-only connection with a 60-second progress deadline. Three worker processes compare exact sets of row tuples. Row order and duplicate rows do not affect the score. Column order matters. No numeric tolerance is applied. Failed predictions score zero. This was a direct SQLite evaluation outside the Harbor harness.

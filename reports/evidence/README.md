# Supporting evidence

This directory preserves non-sensitive copies of the metrics, classification reports, experiment provenance, retrieval evaluation, plot files, selected-model metadata, aggregate article-length statistics, and test outcomes referenced by the report. The original records remain in `ml/results/` and `ml/artifacts/` at repository revision `314917f3b2eb7059c742b46f4d859e6552d9b7ca`.

No raw BBC article text or serialized model payload is copied here. The evaluation query file contains the small synthetic/review query set used by the repository experiment. `test_results.json` records the checks run during report preparation on 26 December 2026.

`database_dictionary.csv`, `database_indexes.csv`, and `database_schema_metadata.json` are generated from the repository's SQLAlchemy metadata without opening a database connection. The field report covers 16 application tables and 131 columns. Run `PYTHONPATH=backend .venv/bin/python reports/scripts/export_database_dictionary.py` to regenerate those three files.

`dataset_length_summary.json` and `figures/dataset_overview.png` contain aggregate word-count bins and summary statistics for the cleaned dataset. They do not include article text.

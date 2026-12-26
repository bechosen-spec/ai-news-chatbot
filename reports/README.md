# AI News Chatbot project report

This directory contains the complete technical report and separate executive and machine-learning deliverables. They were built from repository revision `314917f3b2eb7059c742b46f4d859e6552d9b7ca` and production observations made on 26 December 2026.

- `AI_News_Chatbot_Complete_Technical_Report.docx` and `.pdf` contain 10 chapters, 10 appendices, 25 chapter figures, 26 numbered tables, 19 editable diagrams, and 54 figure or screenshot items across the full report. The final PDF is 55 A4 pages.
- `AI_News_Chatbot_Executive_Summary.docx` and `.pdf` provide a 3-page client summary.
- `appendices/ML_Experimental_Results.docx` and `.pdf` preserve the saved ML comparison and 11 figures. The appendix PDF is 8 A4 pages.
- `diagrams/` contains 19 rendered PNG diagrams and editable Mermaid source definitions in `diagrams/sources/`.
- `evidence/` contains non-sensitive copies of metrics, classification reports, retrieval evaluation data, model metadata, source plots, an aggregate article-length distribution, a 131-column schema dictionary, index metadata, and the test summary. The original experiment records remain untouched under `ml/`.
- `production_evidence/screenshots/` contains clean, unauthenticated production UI captures. The signed-in chat capture is omitted for privacy.
- `evidence_manifest.json` maps claims to repository artifacts, test results, and the exact production verification boundaries.
- `scripts/build_report.py` regenerates the Word documents from tracked metrics, saved plots, source and current screenshot files. `scripts/export_database_dictionary.py` regenerates database evidence without connecting to a database. Export the Word documents to PDF, run `scripts/update_report_indexes.py`, then export the main Word report again so the contents and figure/table registers reflect the rendered page numbers. Visually inspect the exact PDFs before distribution.

The deployment-plan database counts are marked historical because the production database was not queried during report generation. Production services and data were not modified.

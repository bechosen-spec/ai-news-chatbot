from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "backend"))
from app.db.models import Base  # noqa: E402

OUTPUT = ROOT / "reports" / "evidence"
TABLE_PURPOSE = {
    "users": "User identity and credential state",
    "roles": "Role catalog",
    "user_roles": "User and role association",
    "auth_sessions": "Opaque session and CSRF state",
    "data_sources": "Publisher/feed configuration",
    "article_categories": "Five-topic category catalog",
    "news_articles": "Publisher-attributed article metadata and excerpts",
    "classification_predictions": "Classifier output and review state",
    "user_feedback": "Reader feedback on predictions",
    "user_preferences": "Reader filters and retention preferences",
    "chat_conversations": "Persistent conversation ownership and metadata",
    "chat_messages": "Stored turns, citations, and response state",
    "ingestion_runs": "Bounded ingestion execution totals",
    "ingestion_failures": "Ingestion stage failure details",
    "administrative_audit_logs": "Administrative action audit trail",
    "retrieval_metadata": "Lexical retrieval document features",
}


def describe(table_name: str, column_name: str, foreign_keys: list[str], primary_key: bool) -> str:
    if foreign_keys:
        return "References " + ", ".join(foreign_keys) + "."
    if primary_key:
        return (
            f"Primary identifier for {TABLE_PURPOSE.get(table_name, table_name.replace('_', ' '))}."
        )
    if column_name in {
        "created_at",
        "updated_at",
        "deleted_at",
        "expires_at",
        "last_seen_at",
        "started_at",
        "finished_at",
        "published_at",
        "ingested_at",
        "reviewed_at",
    } or column_name.endswith("_at"):
        return f"Timestamp field for {column_name.replace('_', ' ')}."
    if (
        column_name.startswith("is_")
        or column_name.startswith("has_")
        or column_name.endswith("_enabled")
    ):
        return f"Boolean status flag for {column_name.replace('_', ' ')}."
    if column_name.endswith("_hash"):
        return f"Stored hash value for {column_name.removesuffix('_hash').replace('_', ' ')}."
    if column_name.endswith("_url") or column_name == "url":
        return f"URL value for {column_name.replace('_', ' ')}."
    if (
        column_name.endswith("_count")
        or column_name.endswith("_total")
        or column_name.endswith("_limit")
    ):
        return f"Numeric value for {column_name.replace('_', ' ')}."
    purpose = TABLE_PURPOSE.get(table_name, table_name.replace("_", " "))
    return f"Stored {column_name.replace('_', ' ')} value for {purpose}."


def main() -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    rows: list[dict[str, str]] = []
    index_rows: list[dict[str, str]] = []
    table_rows: list[dict[str, object]] = []
    for table in sorted(Base.metadata.sorted_tables, key=lambda item: item.name):
        for col in table.columns:
            targets = sorted(
                {f"{fk.column.table.name}.{fk.column.name}" for fk in col.foreign_keys}
            )
            rows.append(
                {
                    "table": table.name,
                    "table_purpose": TABLE_PURPOSE.get(table.name, table.name.replace("_", " ")),
                    "column": col.name,
                    "database_type": str(col.type),
                    "primary_key": str(bool(col.primary_key)).lower(),
                    "foreign_key_target": ", ".join(targets),
                    "nullable": str(bool(col.nullable)).lower(),
                    "unique_column": str(bool(col.unique)).lower(),
                    "description": describe(table.name, col.name, targets, bool(col.primary_key)),
                }
            )
        table_rows.append(
            {
                "table": table.name,
                "column_count": len(table.columns),
                "index_count": len(table.indexes),
                "foreign_key_constraint_count": sum(
                    1 for c in table.constraints if c.__class__.__name__ == "ForeignKeyConstraint"
                ),
                "unique_constraint_count": sum(
                    1 for c in table.constraints if c.__class__.__name__ == "UniqueConstraint"
                )
                + sum(1 for c in table.columns if c.unique),
            }
        )
        for index in sorted(table.indexes, key=lambda item: item.name or ""):
            index_rows.append(
                {
                    "table": table.name,
                    "index_name": index.name or "",
                    "unique": str(bool(index.unique)).lower(),
                    "columns": ", ".join(col.name for col in index.columns),
                }
            )
    with (OUTPUT / "database_dictionary.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    with (OUTPUT / "database_indexes.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(
            stream, fieldnames=["table", "index_name", "unique", "columns"], lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(index_rows)
    summary = {
        "source": "backend/app/db/models.py SQLAlchemy metadata",
        "scope": "repository schema metadata only; no database connection or production query",
        "application_tables": len(Base.metadata.tables),
        "columns": sum(len(table.columns) for table in Base.metadata.tables.values()),
        "explicit_index_objects": len(index_rows),
        "foreign_key_constraints": sum(
            1
            for table in Base.metadata.tables.values()
            for constraint in table.constraints
            if constraint.__class__.__name__ == "ForeignKeyConstraint"
        ),
        "unique_constraint_objects_including_unique_columns": sum(
            sum(
                1
                for constraint in table.constraints
                if constraint.__class__.__name__ == "UniqueConstraint"
            )
            + sum(1 for column in table.columns if column.unique)
            for table in Base.metadata.tables.values()
        ),
        "per_table": table_rows,
    }
    (OUTPUT / "database_schema_metadata.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8"
    )
    print(
        json.dumps(
            {
                "dictionary_rows": len(rows),
                "index_rows": len(index_rows),
                "tables": len(table_rows),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()

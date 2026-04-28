import dagster as dg

from src.pipeline.extraction.store_asset import store_journals
from src.pipeline.resources.storage_resource import SQLiteStorageResource


def _fetch(context: dg.AssetCheckExecutionContext, storage: SQLiteStorageResource) -> dict | None:
    """Retrieve the journal record for the current partition from SQLite."""
    return storage.get_journal_by_file_path(context.partition_key)


@dg.asset_check(
    asset=store_journals,
    blocking=False,
    description="Warns when no title could be extracted.",
)
def check_title_present(
    context: dg.AssetCheckExecutionContext,
    storage: SQLiteStorageResource,
) -> dg.AssetCheckResult:
    journal = _fetch(context, storage)
    if journal is None:
        return dg.AssetCheckResult(
            passed=False,
            severity=dg.AssetCheckSeverity.ERROR,
            description="Journal record not found in database.",
        )
    title = journal.get("title") or ""
    return dg.AssetCheckResult(
        passed=bool(title.strip()),
        severity=dg.AssetCheckSeverity.WARN,
        description=f"title='{title}'" if title else "No title extracted.",
        metadata={"title": title},
    )


@dg.asset_check(
    asset=store_journals,
    blocking=False,
    description="Warns when no authors could be extracted.",
)
def check_authors_present(
    context: dg.AssetCheckExecutionContext,
    storage: SQLiteStorageResource,
) -> dg.AssetCheckResult:
    journal = _fetch(context, storage)
    if journal is None:
        return dg.AssetCheckResult(
            passed=False,
            severity=dg.AssetCheckSeverity.ERROR,
            description="Journal record not found in database.",
        )
    authors = journal.get("authors") or []
    return dg.AssetCheckResult(
        passed=len(authors) > 0,
        severity=dg.AssetCheckSeverity.WARN,
        description=f"{len(authors)} author(s) found." if authors else "No authors extracted.",
        metadata={"author_count": len(authors), "authors": str(authors)},
    )


@dg.asset_check(
    asset=store_journals,
    blocking=False,
    description="Warns when no abstract (or a very short one) was extracted.",
)
def check_abstract_present(
    context: dg.AssetCheckExecutionContext,
    storage: SQLiteStorageResource,
) -> dg.AssetCheckResult:
    journal = _fetch(context, storage)
    if journal is None:
        return dg.AssetCheckResult(
            passed=False,
            severity=dg.AssetCheckSeverity.ERROR,
            description="Journal record not found in database.",
        )
    abstract = journal.get("abstract") or ""
    length = len(abstract.strip())
    return dg.AssetCheckResult(
        passed=length >= 50,
        severity=dg.AssetCheckSeverity.WARN,
        description=f"Abstract length: {length} chars.",
        metadata={"abstract_length": length},
    )


@dg.asset_check(
    asset=store_journals,
    blocking=False,
    description=(
        "Measures overall extraction completeness across the four core fields "
        "(title, authors, abstract, main_findings). Warns if fewer than 75 % are populated."
    ),
)
def check_extraction_completeness(
    context: dg.AssetCheckExecutionContext,
    storage: SQLiteStorageResource,
) -> dg.AssetCheckResult:
    journal = _fetch(context, storage)
    if journal is None:
        return dg.AssetCheckResult(
            passed=False,
            severity=dg.AssetCheckSeverity.ERROR,
            description="Journal record not found in database.",
        )

    required = ["title", "authors", "abstract", "main_findings"]
    missing = [f for f in required if not journal.get(f)]
    completeness_pct = round((len(required) - len(missing)) / len(required) * 100)

    return dg.AssetCheckResult(
        passed=completeness_pct >= 75,
        severity=dg.AssetCheckSeverity.WARN,
        description=f"Completeness: {completeness_pct}%.",
        metadata={
            "completeness_pct": completeness_pct,
            "missing_fields": missing,
        },
    )

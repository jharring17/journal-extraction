import dagster as dg

from src.pipeline.logger import logger
from src.pipeline.partitions import file_partitions
from src.pipeline.resources.storage_resource import SQLiteStorageResource


@dg.asset(
    group_name="storage",
    kinds={"python", "sqlite"},
    partitions_def=file_partitions,
    description="Persists the extracted journal metadata for this partition to SQLite.",
)
def store_journals(
    context: dg.AssetExecutionContext,
    extract_structure: dict,
    storage: SQLiteStorageResource,
) -> None:
    doc_id = extract_structure.get("id", "unknown")
    file_name = extract_structure["file_name"]

    logger.info(f"Storing '{file_name}' (id={doc_id})")
    storage.upsert_journal(extract_structure)
    logger.info(f"Successfully stored '{file_name}'")

    context.add_output_metadata(
        {
            "id": doc_id,
            "file_name": file_name,
            "title": extract_structure.get("title") or "N/A",
        }
    )

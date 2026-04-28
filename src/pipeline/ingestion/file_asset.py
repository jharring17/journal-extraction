"""Validates a single file path (the partition key) and emits its metadata."""

import os

import dagster as dg

from src.pipeline.logger import logger
from src.pipeline.partitions import file_partitions
from src.pipeline.resources.storage_resource import SQLiteStorageResource

ALLOWED_EXTENSIONS = {"pdf", "txt"}


@dg.asset(
    group_name="ingestion",
    kinds={"python"},
    partitions_def=file_partitions,
    description=(
        "Validates the file for the current partition and returns its metadata. "
        "Logs a warning if the file is already stored (re-run will overwrite)."
    ),
)
def collect_files(
    context: dg.AssetExecutionContext,
    storage: SQLiteStorageResource,
) -> dict:
    file_path = context.partition_key

    if not os.path.isfile(file_path):
        raise FileNotFoundError(f"File not found: {file_path}")

    fname = os.path.basename(file_path)
    if "." not in fname:
        raise ValueError(f"File has no extension: {fname}")

    name, ext = fname.rsplit(".", 1)
    ext = ext.lower()

    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError(f"Unsupported file type: .{ext}")

    if file_path in storage.get_processed_file_paths():
        logger.info(f"'{fname}' already stored — this run will overwrite the existing record")

    logger.info(f"Validated file: {fname}")
    return {"file_path": file_path, "file_name": name, "file_extension": ext}

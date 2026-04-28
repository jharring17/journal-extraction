import json
import os

import dagster as dg
from dagster import (
    AssetSelection,
    Definitions,
    RunRequest,
    SensorEvaluationContext,
    define_asset_job,
    sensor,
)

from settings import settings
from src.pipeline.extraction.asset_checks import (
    check_abstract_present,
    check_authors_present,
    check_extraction_completeness,
    check_title_present,
)
from src.pipeline.extraction.llm_asset import extract_structure
from src.pipeline.extraction.preprocess_asset import preprocess_text
from src.pipeline.extraction.store_asset import store_journals
from src.pipeline.extraction.text_extract_asset import extract_text_from_doc
from src.pipeline.ingestion.file_asset import collect_files
from src.pipeline.partitions import file_partitions
from src.pipeline.resources.llm_resource import AnthropicResource
from src.pipeline.resources.mongo_resource import MongoStorageResource

# ---------------------------------------------------------------------------
# Data directory watched by the sensor
# ---------------------------------------------------------------------------
_DATA_DIR = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "..", "data")
)
_WATCHED_EXTENSIONS = (".pdf", ".txt")

# ---------------------------------------------------------------------------
# Job
# ---------------------------------------------------------------------------
journal_extraction_job = define_asset_job(
    name="journal_extraction_job",
    selection=AssetSelection.all(),
    partitions_def=file_partitions,
    description=(
        "Extracts, preprocesses, and stores journal metadata for a single file "
        "partition. One run per file; triggered automatically by new_file_sensor."
    ),
)

# ---------------------------------------------------------------------------
# Sensor — manages dynamic partition keys and triggers per-file runs.
#
# The sensor is the primary scheduler. A separate daily schedule is omitted
# because dynamic-partition schedules require knowing the partition keys at
# schedule time, which the sensor already handles incrementally.
# ---------------------------------------------------------------------------
@sensor(job=journal_extraction_job, minimum_interval_seconds=30)
def new_file_sensor(context: SensorEvaluationContext):
    """
    Watches the data directory. When new PDF/TXT files appear it:
      1. Registers their paths as new dynamic partition keys.
      2. Yields one RunRequest per new file.
    Already-seen files are tracked in the sensor cursor (a JSON list of paths).
    """
    known: set[str] = set(json.loads(context.cursor) if context.cursor else [])

    try:
        current: set[str] = {
            os.path.join(_DATA_DIR, f)
            for f in os.listdir(_DATA_DIR)
            if f.lower().endswith(_WATCHED_EXTENSIONS)
        }
    except FileNotFoundError:
        return

    new_files = sorted(current - known)
    if not new_files:
        return

    context.update_cursor(json.dumps(sorted(current)))

    return dg.SensorResult(
        run_requests=[RunRequest(partition_key=fp) for fp in new_files],
        dynamic_partitions_requests=[
            file_partitions.build_add_request(new_files)
        ],
    )


# ---------------------------------------------------------------------------
# Definitions
# ---------------------------------------------------------------------------
defs = Definitions(
    assets=[
        collect_files,
        extract_text_from_doc,
        preprocess_text,
        extract_structure,
        store_journals,
    ],
    asset_checks=[
        check_title_present,
        check_authors_present,
        check_abstract_present,
        check_extraction_completeness,
    ],
    jobs=[journal_extraction_job],
    sensors=[new_file_sensor],
    resources={
        "llm": AnthropicResource(
            api_key=settings.anthropic_api_key or "mock",
            model=settings.anthropic_model,
            # Enable mock mode when MOCK_LLM=true or no API key is configured.
            mock_mode=settings.mock_llm or not bool(settings.anthropic_api_key),
        ),
        "storage": MongoStorageResource(
            uri=settings.mongodb_uri,
            db_name=settings.mongodb_db_name,
        ),
    },
)

import re

import dagster as dg

from src.pipeline.logger import logger
from src.pipeline.partitions import file_partitions


def _clean(text: str) -> str:
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{2,}", "\n", text)
    return text.strip()


@dg.asset(
    group_name="extraction",
    kinds={"python"},
    partitions_def=file_partitions,
    description="Normalises whitespace in the document body and in each detected section.",
)
def preprocess_text(extract_text_from_doc: dict) -> dict:
    file_name = extract_text_from_doc["file_name"]
    content = extract_text_from_doc.get("content", "")

    if not content.strip():
        logger.warning(f"Empty content for '{file_name}', skipping preprocessing")
        return extract_text_from_doc

    logger.info(f"Preprocessing '{file_name}'")

    clean_sections = [
        {"heading": s["heading"], "content": _clean(s["content"])}
        for s in extract_text_from_doc.get("sections", [])
    ]

    return {**extract_text_from_doc, "content": _clean(content), "sections": clean_sections}

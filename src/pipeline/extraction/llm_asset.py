import hashlib
import os

import dagster as dg

from src.pipeline.logger import logger
from src.pipeline.partitions import file_partitions
from src.pipeline.resources.llm_resource import AnthropicResource

# ---------------------------------------------------------------------------
# Mock extraction — returned when mock_mode=True (no API key required).
# ---------------------------------------------------------------------------

def _mock_extraction(doc: dict) -> dict:
    file_name = doc["file_name"]
    sections = doc.get("sections") or []
    return {
        "title": f"Mock Title — {file_name}",
        "authors": ["Alice Smith", "Bob Jones"],
        "abstract": (
            "This is a mock abstract generated for testing purposes. "
            "It represents what would normally be extracted from the document "
            "using the Anthropic API."
        ),
        "keywords": ["document extraction", "mock data", "dagster", "testing"],
        "doi": f"10.0000/mock.{abs(hash(file_name)) % 100000:05d}",
        "journal_name": "Journal of Mock Research",
        "publication_year": "2024",
        "main_findings": (
            "Mock extraction successfully returned structured data without "
            "requiring a live API connection."
        ),
        "methodology": (
            "Hardcoded mock responses are used in place of LLM inference "
            "during development and testing."
        ),
        "sections": [
            {"heading": s["heading"], "summary": f"Mock summary of the '{s['heading']}' section."}
            for s in sections[:6]
        ] or [
            {"heading": "Introduction", "summary": "Mock introduction summary."},
            {"heading": "Methods", "summary": "Mock methods summary."},
            {"heading": "Results", "summary": "Mock results summary."},
            {"heading": "Conclusion", "summary": "Mock conclusion summary."},
        ],
    }

# ---------------------------------------------------------------------------
# Tool definition — forces a structured response with a guaranteed schema.
# ---------------------------------------------------------------------------

_EXTRACTION_TOOL = {
    "name": "extract_journal_metadata",
    "description": "Extract structured metadata from an academic journal document.",
    "input_schema": {
        "type": "object",
        "properties": {
            "title": {
                "type": "string",
                "description": "Full paper title",
            },
            "authors": {
                "type": "array",
                "items": {"type": "string"},
                "description": "All author names listed in the document",
            },
            "abstract": {
                "type": "string",
                "description": "Abstract text verbatim or closest match",
            },
            "keywords": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Keywords listed in the paper; empty array if none",
            },
            "doi": {
                "type": "string",
                "description": "DOI identifier (e.g. 10.1000/xyz123); null if not found",
            },
            "journal_name": {
                "type": "string",
                "description": "Journal or conference name; null if not found",
            },
            "publication_year": {
                "type": "string",
                "description": "Four-digit publication year as a string; null if not found",
            },
            "main_findings": {
                "type": "string",
                "description": "1-2 sentence summary of the key results or contributions",
            },
            "methodology": {
                "type": "string",
                "description": "Brief description of the research approach or methods used",
            },
            "sections": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "heading": {"type": "string"},
                        "summary": {"type": "string"},
                    },
                    "required": ["heading", "summary"],
                },
                "description": "Major paper sections with a one-sentence summary each",
            },
        },
        "required": [
            "title",
            "authors",
            "abstract",
            "keywords",
            "doi",
            "journal_name",
            "publication_year",
            "main_findings",
            "methodology",
            "sections",
        ],
    },
}

_SYSTEM_PROMPT = (
    "You are a scientific literature analyst. "
    "Extract structured metadata from the academic document provided by the user. "
    "Always call the extract_journal_metadata tool with your findings. "
    "Use null for string fields that cannot be determined, and [] for array fields."
)

# ---------------------------------------------------------------------------
# Content builder — sections are prioritised so the most informative parts
# of the document fill the context window first.
# ---------------------------------------------------------------------------

_MAX_CONTENT_CHARS = 12_000
_PRIORITY_KEYWORDS = frozenset(
    ["abstract", "introduction", "conclusion", "result", "discussion", "finding"]
)


def _build_extraction_content(doc: dict) -> str:
    sections = doc.get("sections") or []

    if not sections:
        return doc.get("content", "")[:_MAX_CONTENT_CHARS]

    priority, others = [], []
    for s in sections:
        if any(kw in s["heading"].lower() for kw in _PRIORITY_KEYWORDS):
            priority.append(s)
        else:
            others.append(s)

    parts: list[str] = []
    total = 0
    for s in priority + others:
        block = f"## {s['heading']}\n{s['content']}"
        if total + len(block) > _MAX_CONTENT_CHARS:
            remaining = _MAX_CONTENT_CHARS - total
            if remaining > 300:
                parts.append(block[:remaining] + "…")
            break
        parts.append(block)
        total += len(block)

    return "\n\n".join(parts)


# ---------------------------------------------------------------------------
# Asset
# ---------------------------------------------------------------------------

@dg.asset(
    group_name="extraction",
    kinds={"python", "anthropic"},
    partitions_def=file_partitions,
    retry_policy=dg.RetryPolicy(
        max_retries=3,
        delay=30,
        backoff=dg.Backoff.EXPONENTIAL,
    ),
    description=(
        "Uses Claude with tool use to extract structured journal metadata. "
        "Prioritises key sections (abstract, intro, conclusion) when building "
        "the prompt. Retries up to 3 times with exponential backoff on failure."
    ),
)
def extract_structure(
    context: dg.AssetExecutionContext,
    preprocess_text: dict,
    llm: AnthropicResource,
) -> dict:
    file_name = preprocess_text["file_name"]
    doc_id = hashlib.sha256(preprocess_text["file_path"].encode()).hexdigest()[:16]

    # ------------------------------------------------------------------
    # Mock path — no API call, returns deterministic placeholder data.
    # ------------------------------------------------------------------
    if llm.mock_mode:
        logger.info(f"[MOCK] Skipping LLM call for '{file_name}' — mock_mode=True")
        structured = _mock_extraction(preprocess_text)
        context.add_output_metadata({"mock": True, **{
            k: str(v) for k, v in structured.items() if k in ("title", "doi")
        }})
        return {**preprocess_text, "id": doc_id, **structured}

    # ------------------------------------------------------------------
    # Live path — calls Claude with tool use.
    # ------------------------------------------------------------------
    client = llm.get_client()
    model = llm.model
    extraction_content = _build_extraction_content(preprocess_text)

    logger.info(
        f"Running LLM extraction on '{file_name}' | "
        f"model={model} | content_chars={len(extraction_content):,}"
    )

    response = client.messages.create(
        model=model,
        max_tokens=2048,
        # System prompt is cached — reused across retries and future runs
        # without re-billing the input tokens.
        system=[
            {
                "type": "text",
                "text": _SYSTEM_PROMPT,
                "cache_control": {"type": "ephemeral"},
            }
        ],
        tools=[_EXTRACTION_TOOL],
        # Force the model to always call the extraction tool.
        tool_choice={"type": "tool", "name": "extract_journal_metadata"},
        messages=[
            {
                "role": "user",
                "content": f"Extract metadata from this document:\n\n{extraction_content}",
            }
        ],
    )

    # Pull the tool-use block — guaranteed to exist given tool_choice="tool".
    structured = {}
    for block in response.content:
        if block.type == "tool_use":
            structured = block.input
            break

    logger.info(
        f"Extraction complete for '{file_name}' — "
        f"title='{structured.get('title')}'"
    )

    context.add_output_metadata(
        {
            "title": structured.get("title") or "N/A",
            "authors": str(structured.get("authors") or []),
            "doi": structured.get("doi") or "N/A",
            "section_count": len(structured.get("sections") or []),
        }
    )

    return {**preprocess_text, "id": doc_id, **structured}

import re
import statistics

import dagster as dg
import pdfplumber

from src.pipeline.logger import logger
from src.pipeline.partitions import file_partitions

# ---------------------------------------------------------------------------
# PDF section detection
# ---------------------------------------------------------------------------

def _extract_pdf_content(file_path: str) -> tuple[str, list[dict]]:
    """
    Returns (full_text, sections) from a PDF.

    Headings are identified by font size: any line whose average character
    size is ≥20 % above the modal (body) font size is treated as a heading.
    """
    try:
        pdf_handle = pdfplumber.open(file_path)
    except Exception as exc:
        raise ValueError(
            f"'{file_path}' could not be opened as a PDF. "
            f"Ensure the file is a valid PDF (not a placeholder or renamed file). "
            f"Original error: {exc}"
        ) from exc

    with pdf_handle as pdf:
        # Sample characters from up to the first 5 pages to find body font size.
        sample_chars = []
        for page in pdf.pages[:min(5, len(pdf.pages))]:
            sample_chars.extend(page.chars)

        body_size = 10.0
        if sample_chars:
            sizes = [c["size"] for c in sample_chars if c.get("size", 0) > 0]
            if sizes:
                body_size = float(statistics.mode([round(s) for s in sizes]))

        heading_threshold = body_size * 1.2

        current_heading = "Preamble"
        current_lines: list[str] = []
        sections: list[dict] = []
        all_lines: list[str] = []

        for page in pdf.pages:
            words = page.extract_words(
                extra_attrs=["size"],
                keep_blank_chars=False,
                use_text_flow=True,
            )
            if not words:
                continue

            # Group words into lines by rounding top coordinate to nearest 2 pt.
            line_groups: dict[int, list[dict]] = {}
            for word in words:
                key = round(word["top"] / 2) * 2
                line_groups.setdefault(key, []).append(word)

            for top_key in sorted(line_groups):
                line_words = line_groups[top_key]
                line_text = " ".join(w["text"] for w in line_words).strip()
                if not line_text:
                    continue

                avg_size = sum(w.get("size", body_size) for w in line_words) / len(
                    line_words
                )
                all_lines.append(line_text)

                is_heading = (
                    avg_size >= heading_threshold
                    and len(line_text) <= 120
                    and not line_text.endswith(".")
                )

                if is_heading:
                    if current_lines:
                        sections.append(
                            {
                                "heading": current_heading,
                                "content": " ".join(current_lines),
                            }
                        )
                    current_heading = line_text
                    current_lines = []
                else:
                    current_lines.append(line_text)

        if current_lines:
            sections.append(
                {"heading": current_heading, "content": " ".join(current_lines)}
            )

    return "\n".join(all_lines), sections


# ---------------------------------------------------------------------------
# TXT section detection
# ---------------------------------------------------------------------------

_SECTION_HEADING_RE = re.compile(
    r"^(?:\d+[\.\s]+)?("
    r"abstract|introduction|background|related work|"
    r"methodology|methods?|experiments?|results?|"
    r"discussion|conclusion|references|acknowledgements?"
    r")[\s:]*$",
    re.IGNORECASE,
)


def _extract_txt_content(file_path: str) -> tuple[str, list[dict]]:
    """Returns (full_text, sections) from a plain-text file using regex heuristics."""
    for encoding in ("utf-8", "utf-8-sig", "latin-1"):
        try:
            with open(file_path, "r", encoding=encoding) as f:
                text = f.read()
            break
        except UnicodeDecodeError:
            continue
    else:
        raise ValueError(
            f"'{file_path}' could not be decoded as text. "
            "Ensure the file is a plain-text document, not a binary or pickle file."
        )

    sections: list[dict] = []
    current_heading = "Body"
    current_lines: list[str] = []

    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue

        is_heading = _SECTION_HEADING_RE.match(stripped) or (
            stripped.isupper() and 3 < len(stripped) < 80
        )

        if is_heading:
            if current_lines:
                sections.append(
                    {
                        "heading": current_heading,
                        "content": " ".join(current_lines),
                    }
                )
            current_heading = stripped
            current_lines = []
        else:
            current_lines.append(stripped)

    if current_lines:
        sections.append({"heading": current_heading, "content": " ".join(current_lines)})

    return text, sections


# ---------------------------------------------------------------------------
# Asset
# ---------------------------------------------------------------------------

@dg.asset(
    group_name="extraction",
    kinds={"python"},
    partitions_def=file_partitions,
    description=(
        "Extracts raw text and detects document sections. "
        "PDFs use font-size heuristics; TXT files use regex heading patterns."
    ),
)
def extract_text_from_doc(collect_files: dict) -> dict:
    file_path = collect_files["file_path"]
    file_ext = collect_files["file_extension"]
    file_name = collect_files["file_name"]

    logger.info(f"Extracting text from {file_name}.{file_ext}")

    if file_ext == "pdf":
        content, sections = _extract_pdf_content(file_path)
    elif file_ext == "txt":
        content, sections = _extract_txt_content(file_path)
    else:
        raise ValueError(f"Unsupported extension: .{file_ext}")

    logger.info(
        f"Extracted {len(content):,} chars across {len(sections)} section(s) "
        f"from {file_name}.{file_ext}"
    )
    return {**collect_files, "content": content, "sections": sections}

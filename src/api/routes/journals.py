import math
import os
import shutil
from datetime import datetime
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, UploadFile, File, status
from pydantic import BaseModel

from settings import settings

router = APIRouter(prefix="/journals", tags=["journals"])

_ALLOWED_EXTENSIONS = {".pdf", ".txt"}


# ---------------------------------------------------------------------------
# Dependency — yields the MongoDB collection from app state
# ---------------------------------------------------------------------------

def get_col(request: Request):
    return request.app.state.col


ColDep = Annotated[object, Depends(get_col)]


# ---------------------------------------------------------------------------
# Response models
# ---------------------------------------------------------------------------

class JournalSection(BaseModel):
    heading: str
    summary: str


class Journal(BaseModel):
    id: str
    file_name: str
    file_path: str
    title: Optional[str] = None
    authors: list[str] = []
    abstract: Optional[str] = None
    keywords: list[str] = []
    doi: Optional[str] = None
    journal_name: Optional[str] = None
    publication_year: Optional[str] = None
    main_findings: Optional[str] = None
    methodology: Optional[str] = None
    sections: list[JournalSection] = []
    extracted_at: Optional[datetime] = None


class PaginatedJournals(BaseModel):
    data: list[Journal]
    total: int
    page: int
    limit: int
    pages: int


class SearchResponse(BaseModel):
    data: list[Journal]
    query: str
    total: int


class UploadResponse(BaseModel):
    message: str
    file_name: str
    file_path: str


class DeleteResponse(BaseModel):
    message: str
    id: str


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@router.get("", response_model=PaginatedJournals, summary="List all journals")
def list_journals(
    col: ColDep,
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(20, ge=1, le=100, description="Results per page"),
):
    skip = (page - 1) * limit
    total = col.count_documents({})
    docs = list(
        col.find({}, {"_id": 0, "raw_content": 0})
        .sort("extracted_at", -1)
        .skip(skip)
        .limit(limit)
    )
    return PaginatedJournals(
        data=[Journal(**d) for d in docs],
        total=total,
        page=page,
        limit=limit,
        pages=max(1, math.ceil(total / limit)),
    )


@router.get("/search", response_model=SearchResponse, summary="Full-text search across journals")
def search_journals(
    col: ColDep,
    q: str = Query(..., min_length=1, description="Search query"),
    limit: int = Query(20, ge=1, le=100),
):
    docs = list(
        col.find(
            {"$text": {"$search": q}},
            {"_id": 0, "raw_content": 0, "score": {"$meta": "textScore"}},
        )
        .sort([("score", {"$meta": "textScore"})])
        .limit(limit)
    )
    return SearchResponse(
        data=[Journal(**d) for d in docs],
        query=q,
        total=len(docs),
    )


@router.get("/{journal_id}", response_model=Journal, summary="Get a single journal by ID")
def get_journal(journal_id: str, col: ColDep):
    doc = col.find_one({"id": journal_id}, {"_id": 0})
    if doc is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal not found")
    return Journal(**doc)


@router.post(
    "/upload",
    response_model=UploadResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Upload a PDF or TXT file for extraction",
)
def upload_journal(file: UploadFile = File(...)):
    filename = file.filename or ""
    _, ext = os.path.splitext(filename.lower())

    if ext not in _ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Unsupported file type '{ext}'. Allowed: {sorted(_ALLOWED_EXTENSIONS)}",
        )

    data_dir = os.path.abspath(settings.data_directory)
    os.makedirs(data_dir, exist_ok=True)
    dest = os.path.join(data_dir, filename)

    with open(dest, "wb") as out:
        shutil.copyfileobj(file.file, out)

    return UploadResponse(
        message="File saved — the extraction pipeline will process it shortly.",
        file_name=filename,
        file_path=dest,
    )


@router.delete("/{journal_id}", response_model=DeleteResponse, summary="Delete a journal record")
def delete_journal(journal_id: str, col: ColDep):
    result = col.delete_one({"id": journal_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal not found")
    return DeleteResponse(message="Journal deleted.", id=journal_id)

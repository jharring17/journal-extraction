"""Router for document-based queries"""

import sqlite3
from fastapi import APIRouter

doc_router = APIRouter()

@doc_router.get("/documents", tags=["documents"])
async def get_documents():
    
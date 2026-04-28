from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pymongo import MongoClient, TEXT

from settings import settings
from src.api.routes.journals import router as journals_router


# ---------------------------------------------------------------------------
# Lifespan — create / close the shared MongoDB client
# ---------------------------------------------------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):
    client = MongoClient(settings.mongodb_uri, serverSelectionTimeoutMS=5000)
    col = client[settings.mongodb_db_name]["journals"]

    # Idempotent index creation — safe to call on every startup
    col.create_index("id", unique=True, background=True)
    col.create_index("file_path", unique=True, background=True)
    col.create_index(
        [
            ("title", TEXT),
            ("abstract", TEXT),
            ("keywords", TEXT),
            ("authors", TEXT),
            ("main_findings", TEXT),
        ],
        name="full_text_search",
        background=True,
    )

    app.state.mongo_client = client
    app.state.col = col

    yield

    client.close()


# ---------------------------------------------------------------------------
# App
# ---------------------------------------------------------------------------

app = FastAPI(
    title="Journal Extraction API",
    description=(
        "REST API for querying scientific journal metadata extracted by the "
        "Dagster pipeline and stored in MongoDB."
    ),
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # tighten in production
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(journals_router)


@app.get("/health", tags=["system"], summary="Health check")
def health():
    try:
        app.state.mongo_client.admin.command("ping")
        db_status = "connected"
    except Exception as exc:
        db_status = f"error: {exc}"
    return {"status": "ok", "db": db_status}

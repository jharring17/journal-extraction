from contextlib import contextmanager
from datetime import datetime, timezone

import dagster as dg
from pymongo import MongoClient, TEXT, ASCENDING, DESCENDING
from pymongo.collection import Collection


class MongoStorageResource(dg.ConfigurableResource):
    """Dagster resource that persists extracted journal data to MongoDB."""

    uri: str = "mongodb://localhost:27017"
    db_name: str = "journals"
    collection_name: str = "journals"

    @contextmanager
    def _connect(self):
        """Yields a MongoDB collection, closing the client on exit."""
        client = MongoClient(self.uri, serverSelectionTimeoutMS=5000)
        try:
            yield client[self.db_name][self.collection_name]
        finally:
            client.close()

    def _ensure_indexes(self, col: Collection) -> None:
        """Create indexes idempotently — safe to call on every write."""
        col.create_index("id", unique=True, background=True)
        col.create_index("file_path", unique=True, background=True)
        col.create_index([("extracted_at", DESCENDING)], background=True)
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

    # ------------------------------------------------------------------
    # Writes
    # ------------------------------------------------------------------

    def upsert_journal(self, journal: dict) -> None:
        with self._connect() as col:
            self._ensure_indexes(col)
            doc = {k: v for k, v in journal.items() if k != "_id"}
            doc["extracted_at"] = datetime.now(timezone.utc)
            col.update_one({"id": journal["id"]}, {"$set": doc}, upsert=True)

    def delete_journal(self, journal_id: str) -> bool:
        with self._connect() as col:
            result = col.delete_one({"id": journal_id})
            return result.deleted_count > 0

    # ------------------------------------------------------------------
    # Reads
    # ------------------------------------------------------------------

    def get_all_journals(self, skip: int = 0, limit: int = 20) -> list[dict]:
        with self._connect() as col:
            cursor = (
                col.find({}, {"_id": 0, "raw_content": 0})
                .sort("extracted_at", DESCENDING)
                .skip(skip)
                .limit(limit)
            )
            return list(cursor)

    def count_journals(self) -> int:
        with self._connect() as col:
            return col.count_documents({})

    def get_journal_by_id(self, journal_id: str) -> dict | None:
        with self._connect() as col:
            return col.find_one({"id": journal_id}, {"_id": 0})

    def get_journal_by_file_path(self, file_path: str) -> dict | None:
        with self._connect() as col:
            return col.find_one({"file_path": file_path}, {"_id": 0})

    def get_processed_file_paths(self) -> set[str]:
        with self._connect() as col:
            return {
                doc["file_path"]
                for doc in col.find({}, {"file_path": 1, "_id": 0})
            }

    def search_journals(self, query: str, limit: int = 20) -> list[dict]:
        with self._connect() as col:
            self._ensure_indexes(col)
            cursor = col.find(
                {"$text": {"$search": query}},
                {"_id": 0, "raw_content": 0, "score": {"$meta": "textScore"}},
            ).sort([("score", {"$meta": "textScore"})]).limit(limit)
            return list(cursor)

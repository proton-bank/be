from __future__ import annotations

from pathlib import Path

from dataclasses import dataclass
from typing import Any, Dict, List, Optional

import lancedb
from openai import OpenAI

from app.config import settings

# text-embedding-3-small dimension
EMBEDDING_DIM = 1536


@dataclass
class FAQSearchResult:
    faq_id: str
    score: float
    metadata: Dict[str, Any]


def _embed(text: str) -> list[float]:
    client = OpenAI(api_key=settings.OPENAI_API_KEY or None)
    resp = client.embeddings.create(
        model=settings.OPENAI_EMBEDDING_MODEL,
        input=text,
    )
    return resp.data[0].embedding


def _where_clause(where: Optional[Dict[str, Any]]) -> str:
    if not where:
        return "1 = 1"
    parts = []
    for k, v in where.items():
        if v is None:
            parts.append(f"{k} IS NULL")
        elif isinstance(v, str):
            escaped = v.replace("'", "''")
            parts.append(f"{k} = '{escaped}'")
        else:
            parts.append(f"{k} = {v}")
    return " AND ".join(parts)


class FAQStore:
    """Wrapper around a LanceDB table for FAQ embeddings."""

    TABLE_NAME = "faq_embeddings"

    def __init__(self) -> None:
        path = settings.LANCE_DB_PATH
        Path(path).mkdir(parents=True, exist_ok=True)
        self._db = lancedb.connect(path)
        self._table = self._get_or_create_table()

    def _get_or_create_table(self):
        names = list(self._db.table_names())
        if self.TABLE_NAME in names:
            return self._db.open_table(self.TABLE_NAME)
        # Create empty table with one placeholder row then delete it (LanceDB empty table workaround)
        placeholder = {
            "id": "",
            "text": "",
            "vector": [0.0] * EMBEDDING_DIM,
            "category_id": "",
            "is_published": 0,
            "created_by": "",
        }
        table = self._db.create_table(self.TABLE_NAME, [placeholder], mode="overwrite")
        table.delete("id = ''")
        return table

    def upsert(
        self,
        *,
        faq_id: str,
        question: str,
        answer: str,
        metadata: Dict[str, Any],
    ) -> None:
        """Create or update a single FAQ embedding."""
        document = f"Q: {question}\nA: {answer}"
        vector = _embed(document)
        category_id = (metadata.get("category_id") or "") if metadata else ""
        is_published = int(metadata.get("is_published", 0)) if metadata else 0
        created_by = (metadata.get("created_by") or "") if metadata else ""

        # Remove existing row for this faq_id (upsert semantics)
        faq_id_escaped = str(faq_id).replace("'", "''")
        self._table.delete(where=f"id = '{faq_id_escaped}'")

        row = {
            "id": faq_id,
            "text": document,
            "vector": vector,
            "category_id": category_id,
            "is_published": is_published,
            "created_by": created_by,
        }
        self._table.add([row])

    def delete(self, *, faq_id: str) -> None:
        faq_id_escaped = str(faq_id).replace("'", "''")
        self._table.delete(where=f"id = '{faq_id_escaped}'")

    def search(
        self,
        *,
        query: str,
        limit: int = 5,
        where: Optional[Dict[str, Any]] = None,
    ) -> List[FAQSearchResult]:
        query_vector = _embed(query)
        where_sql = _where_clause(where)
        results = (
            self._table.search(query_vector)
            .distance_type("cosine")
            .where(where_sql)
            .limit(limit)
            .to_list()
        )
        hits: List[FAQSearchResult] = []
        for row in results:
            # Cosine distance: lower = more similar. Convert to score (higher = better).
            dist = float(row.get("_distance", 0.0))
            score = 1.0 - dist
            metadata = {
                "category_id": row.get("category_id") or None,
                "is_published": row.get("is_published"),
                "created_by": row.get("created_by"),
            }
            hits.append(
                FAQSearchResult(
                    faq_id=str(row["id"]),
                    score=score,
                    metadata=metadata,
                )
            )
        return hits


faq_store = FAQStore()

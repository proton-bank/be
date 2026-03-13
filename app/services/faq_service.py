from typing import Any

import aiosqlite

from app.repositories import faq_repo
from app.vectordb import faq_store


async def list_categories(db: aiosqlite.Connection) -> list[dict[str, Any]]:
    return await faq_repo.list_categories(db)


async def list_faqs(db: aiosqlite.Connection) -> list[dict[str, Any]]:
    return await faq_repo.list_faqs(db)


async def get_faq(db: aiosqlite.Connection, *, faq_id: str) -> dict[str, Any]:
    faq = await faq_repo.get_faq_by_id(db, faq_id)
    if not faq:
        raise ValueError("FAQ not found")
    return faq


async def search_faqs(
    db: aiosqlite.Connection,
    *,
    query: str,
    category_id: str | None,
    is_published: bool,
    limit: int,
) -> list[dict[str, Any]]:
    where: dict[str, Any] = {"is_published": int(is_published)}
    if category_id:
        where["category_id"] = category_id

    hits = faq_store.search(query=query, limit=limit, where=where)
    if not hits:
        return []

    # Fetch FAQs by IDs from SQLite to ensure data is fresh
    faq_ids = [h.faq_id for h in hits]
    rows = await faq_repo.list_faqs_by_ids(db, faq_ids)
    faq_by_id = {row["id"]: dict(row) for row in rows}

    results: list[dict[str, Any]] = []
    for h in hits:
        faq = faq_by_id.get(h.faq_id)
        if not faq:
            continue
        results.append({"faq": faq, "score": h.score})
    return results


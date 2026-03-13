import uuid
from typing import Any

import aiosqlite


def _row_to_dict(row: aiosqlite.Row) -> dict[str, Any]:
    """Convert aiosqlite.Row to dict (Row is not directly dict()-able)."""
    return dict(zip(row.keys(), row))


async def create_category(
    db: aiosqlite.Connection, *, name: str, description: str = ""
) -> dict[str, Any]:
    category_id = str(uuid.uuid4())
    await db.execute(
        """
        INSERT INTO faq_categories (id, name, description)
        VALUES (?, ?, ?)
        """,
        (category_id, name, description),
    )
    return {"id": category_id, "name": name, "description": description}


async def list_categories(db: aiosqlite.Connection) -> list[dict[str, Any]]:
    cursor = await db.execute(
        """
        SELECT *
        FROM faq_categories
        ORDER BY sort_order ASC, created_at ASC
        """
    )
    rows = await cursor.fetchall()
    await cursor.close()
    return [_row_to_dict(r) for r in rows]


async def create_faq(
    db: aiosqlite.Connection,
    *,
    category_id: str | None,
    question: str,
    answer: str,
    is_published: bool,
    created_by: str,
) -> dict[str, Any]:
    faq_id = str(uuid.uuid4())
    await db.execute(
        """
        INSERT INTO faqs (
            id, category_id, question, answer,
            is_published, created_by
        )
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (faq_id, category_id, question, answer, int(is_published), created_by),
    )
    return {
        "id": faq_id,
        "category_id": category_id,
        "question": question,
        "answer": answer,
        "is_published": is_published,
        "created_by": created_by,
    }


async def get_faq_by_id(db: aiosqlite.Connection, faq_id: str) -> dict[str, Any] | None:
    cursor = await db.execute("SELECT * FROM faqs WHERE id = ?", (faq_id,))
    row = await cursor.fetchone()
    await cursor.close()
    return _row_to_dict(row) if row else None


async def list_faqs(db: aiosqlite.Connection) -> list[dict[str, Any]]:
    cursor = await db.execute(
        """
        SELECT *
        FROM faqs
        ORDER BY created_at DESC
        """
    )
    rows = await cursor.fetchall()
    await cursor.close()
    return [_row_to_dict(r) for r in rows]


async def list_faqs_by_ids(
    db: aiosqlite.Connection, faq_ids: list[str]
) -> list[dict[str, Any]]:
    if not faq_ids:
        return []
    placeholders = ",".join("?" for _ in faq_ids)
    query = f"SELECT * FROM faqs WHERE id IN ({placeholders})"
    cursor = await db.execute(query, faq_ids)
    rows = await cursor.fetchall()
    await cursor.close()
    return [_row_to_dict(r) for r in rows]

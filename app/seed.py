import asyncio
from pathlib import Path

import aiosqlite

from app.config import settings
from app.repositories import faq_repo
from app.vectordb import faq_store


def _parse_faq_md(content: str) -> dict | None:
    """Parse one FAQ .md: frontmatter (category, question) and body (answer)."""
    parts = content.split("---", 2)
    if len(parts) < 3:
        return None
    front = parts[1].strip()
    body = parts[2].strip()
    data: dict[str, str] = {}
    for line in front.splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            data[k.strip()] = v.strip()
    category = data.get("category", "").strip()
    question = data.get("question", "").strip()
    if not category or not question:
        return None
    return {"category": category, "question": question, "answer": body or question}


async def seed_faqs(db: aiosqlite.Connection) -> None:
    """
    FAQ seed: một nơi duy nhất.
    - Nếu chưa có FAQ trong SQLite: đọc .md → insert SQLite → sync VectorDB.
    - Nếu đã có FAQ: chỉ sync SQLite → VectorDB (đồng bộ embedding), không insert thêm.
    """
    cursor = await db.execute("SELECT COUNT(*) FROM faqs")
    (count,) = (await cursor.fetchone()) or (0,)
    await cursor.close()

    if count == 0:
        faqs_dir = Path(__file__).resolve().parent / "data" / "faqs"
        if faqs_dir.is_dir():
            category_name_to_id: dict[str, str] = {}
            for path in sorted(faqs_dir.glob("*.md")):
                raw = path.read_text(encoding="utf-8")
                parsed = _parse_faq_md(raw)
                if not parsed:
                    continue
                name = parsed["category"]
                if name not in category_name_to_id:
                    cat = await faq_repo.create_category(db, name=name, description="")
                    category_name_to_id[name] = cat["id"]
                category_id = category_name_to_id[name]
                await faq_repo.create_faq(
                    db,
                    category_id=category_id,
                    question=parsed["question"],
                    answer=parsed["answer"],
                    is_published=True,
                    created_by=settings.SYSTEM_USER_ID,
                )
            await db.commit()

    # Luôn đồng bộ toàn bộ FAQ từ SQLite sang VectorDB (upsert idempotent)
    faqs = await faq_repo.list_faqs(db)
    for faq in faqs:
        faq_store.upsert(
            faq_id=faq["id"],
            question=faq["question"],
            answer=faq["answer"],
            metadata={
                "category_id": faq["category_id"],
                "is_published": int(faq["is_published"]),
                "created_by": faq["created_by"],
            },
        )


async def seed(db: aiosqlite.Connection) -> None:
    # check if system user already exists
    cursor = await db.execute(
        "SELECT id FROM users WHERE id = ?", (settings.SYSTEM_USER_ID,)
    )
    row = await cursor.fetchone()
    await cursor.close()
    if row:
        await seed_faqs(db)
        return

    # create SYSTEM user
    await db.execute(
        """
        INSERT INTO users (id, username, full_name, pin_hash, role, is_active)
        VALUES (?, 'SYSTEM', 'System Account', 'N/A', 'admin', 1)
        """,
        (settings.SYSTEM_USER_ID,),
    )

    # create SYSTEM account with configured initial balance
    await db.execute(
        """
        INSERT INTO accounts (id, user_id, account_number, balance, currency)
        VALUES (?, ?, '0000000000', ?, 'VND')
        """,
        (settings.SYSTEM_ACCOUNT_ID, settings.SYSTEM_USER_ID, settings.SYSTEM_INITIAL_BALANCE),
    )

    await db.commit()
    await seed_faqs(db)


async def main() -> None:
    db = await aiosqlite.connect(settings.DATABASE_PATH)
    try:
        await seed(db)
    finally:
        await db.close()


if __name__ == "__main__":
    asyncio.run(main())

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.database import get_db
from app.schemas.faq import CategoryResponse, FAQResponse, FAQSearchResult
from app.services import faq_service


router = APIRouter()


@router.get("", response_model=list[FAQResponse])
async def list_faqs(db=Depends(get_db)):
    faqs = await faq_service.list_faqs(db)
    return [FAQResponse(**faq) for faq in faqs]


@router.get("/search", response_model=list[FAQSearchResult])
async def search_faqs(
    q: str = Query(..., min_length=1),
    category_id: str | None = None,
    is_published: bool = True,
    limit: int = Query(5, ge=1, le=20),
    db=Depends(get_db),
):
    results = await faq_service.search_faqs(
        db,
        query=q,
        category_id=category_id,
        is_published=is_published,
        limit=limit,
    )
    return [FAQSearchResult(faq=FAQResponse(**r["faq"]), score=r["score"]) for r in results]


@router.get("/categories", response_model=list[CategoryResponse])
async def list_categories(db=Depends(get_db)):
    cats = await faq_service.list_categories(db)
    return [CategoryResponse(**c) for c in cats]


@router.get("/{faq_id}", response_model=FAQResponse)
async def get_faq(faq_id: str, db=Depends(get_db)):
    try:
        faq = await faq_service.get_faq(db, faq_id=faq_id)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        ) from exc
    return FAQResponse(**faq)

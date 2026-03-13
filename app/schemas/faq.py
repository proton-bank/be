from pydantic import BaseModel


class CategoryResponse(BaseModel):
    id: str
    name: str
    description: str
    sort_order: int
    created_at: str


class FAQResponse(BaseModel):
    id: str
    category_id: str | None
    question: str
    answer: str
    is_published: bool
    created_by: str
    created_at: str
    updated_at: str


class FAQSearchResult(BaseModel):
    faq: FAQResponse
    score: float


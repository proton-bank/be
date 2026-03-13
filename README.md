# Proton Bank – Backend

Backend ngân hàng số (AskChat, PayChat). Chi tiết: [docs/DESIGN.md](docs/DESIGN.md).

## Setup

```bash
poetry install
```

Chỉnh `.env` nếu cần.

## Database

Schema trong `sql/schema.sql`. App không tạo bảng — chạy khi setup hoặc sau khi sửa schema:

```bash
sqlite3 proton_bank.db < sql/schema.sql
```

## Chạy

```bash
poetry run uvicorn app.main:app --reload
```

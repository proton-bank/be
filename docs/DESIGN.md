# Proton Banking Platform - Backend Design Document

## 1. Tổng quan

Xây dựng backend cho một nền tảng ngân hàng số (Digital Banking) với hai khả năng chính:

- **AskChat**: Hỏi đáp FAQs trong lĩnh vực ngân hàng số
- **PayChat**: Chuyển tiền qua chatbot (Agent) song song với giao diện UI truyền thống

### Nguyên tắc thiết kế

- Mọi business logic đều nằm trong **Service Layer** duy nhất
- **REST API** (cho UI) và **Tool Interface** (cho Agent) đều gọi chung Service Layer
- Agent sử dụng OpenAI GPT-5.4 Completion (non-streaming)
- Đơn giản, dễ demo, dễ mở rộng

---

## 2. Kiến trúc tổng thể

```
┌─────────────┐     ┌─────────────┐
│   Frontend   │     │  Agent Chat │
│   (UI/Web)   │     │  (AskChat/  │
│              │     │   PayChat)  │
└──────┬───────┘     └──────┬──────┘
       │                    │
       │ REST API           │ Chat API
       ▼                    ▼
┌──────────────────────────────────────┐
│            FastAPI Gateway           │
│                                      │
│  ┌──────────┐    ┌────────────────┐  │
│  │ REST API │    │  Agent Router  │  │
│  │ Endpoints│    │  (Chat API)    │  │
│  └────┬─────┘    └───────┬────────┘  │
│       │                  │           │
│       │          ┌───────▼────────┐  │
│       │          │  OpenAI GPT5.4 │  │
│       │          │  + Tool Calling│  │
│       │          └───────┬────────┘  │
│       │                  │           │
│       ▼                  ▼           │
│  ┌───────────────────────────────┐   │
│  │       Service Layer           │   │
│  │  ┌─────────┐ ┌────────────┐   │   │
│  │  │ Account │ │  Transfer  │   │   │
│  │  │ Service │ │  Service   │   │   │
│  │  └─────────┘ └────────────┘   │   │
│  │  ┌─────────┐ ┌────────────┐   │   │
│  │  │   FAQ   │ │  Auth      │   │   │
│  │  │ Service │ │  Service   │   │   │
│  │  └─────────┘ └────────────┘   │   │
│  └───────────────────────────────┘   │
│                  │                   │
│       ┌──────────┴──────────┐        │
│       ▼                     ▼        │
│  ┌──────────┐        ┌──────────┐    │
│  │  SQLite  │        │  FAQ KB  │    │
│  │   (DB)   │        │ (Vector/ │    │
│  │          │        │  JSON)   │    │
│  └──────────┘        └──────────┘    │
└──────────────────────────────────────┘
```

---

## 3. Data Models

### 3.1 users (Người dùng)

| Field       | Type         | Constraint       | Description                       |
|-------------|--------------|------------------|-----------------------------------|
| id          | TEXT (UUID)  | PK               | Primary key                       |
| username    | TEXT         | UNIQUE, NOT NULL | Tên đăng nhập                     |
| full_name   | TEXT         | NOT NULL         | Họ và tên                         |
| pin_hash    | TEXT         | NOT NULL         | PIN 6 số (bcrypt hash)            |
| role        | TEXT         | NOT NULL         | 'admin' hoặc 'user'              |
| is_active   | INTEGER      | DEFAULT 1        | 1 = active, 0 = disabled         |
| created_at  | TEXT (ISO)   | NOT NULL         | Ngày tạo                          |

> **Roles**: Khi sign-up, user chọn role:
> - `admin`: có thêm quyền quản lý FAQ (CRUD)
> - `user`: sử dụng các tính năng thông thường (xem tài khoản, chuyển tiền, hỏi FAQ)

### 3.2 accounts (Tài khoản ngân hàng)

| Field          | Type         | Constraint       | Description                  |
|----------------|--------------|------------------|------------------------------|
| id             | TEXT (UUID)  | PK               | Primary key                  |
| user_id        | TEXT (UUID)  | FK → users, NOT NULL | Chủ tài khoản            |
| account_number | TEXT         | UNIQUE, NOT NULL | Số tài khoản (10 digits)     |
| balance        | REAL         | NOT NULL, DEFAULT 0 | Số dư (VND)              |
| currency       | TEXT         | DEFAULT 'VND'    | Đơn vị tiền tệ              |
| created_at     | TEXT (ISO)   | NOT NULL         | Ngày tạo                     |

### 3.3 transactions (Giao dịch)

| Field              | Type         | Constraint       | Description                       |
|--------------------|--------------|------------------|-----------------------------------|
| id                 | TEXT (UUID)  | PK               | Primary key                       |
| from_account_id    | TEXT (UUID)  | FK → accounts   | Tài khoản gửi                    |
| to_account_id      | TEXT (UUID)  | FK → accounts   | Tài khoản nhận                   |
| amount             | REAL         | NOT NULL         | Số tiền chuyển (VND)              |
| description        | TEXT         |                  | Nội dung chuyển tiền              |
| status             | TEXT         | NOT NULL         | 'pending' / 'success' / 'failed' |
| created_at         | TEXT (ISO)   | NOT NULL         | Thời gian giao dịch               |

### 3.4 faq_categories (Danh mục FAQ)

| Field       | Type         | Constraint       | Description                   |
|-------------|--------------|------------------|-------------------------------|
| id          | TEXT (UUID)  | PK               | Primary key                   |
| name        | TEXT         | UNIQUE, NOT NULL | Tên danh mục (vd: "Tài khoản", "Chuyển tiền") |
| description | TEXT         |                  | Mô tả danh mục               |
| sort_order  | INTEGER      | DEFAULT 0        | Thứ tự hiển thị              |
| created_at  | TEXT (ISO)   | NOT NULL         | Ngày tạo                      |

### 3.5 faqs (Câu hỏi thường gặp)

| Field        | Type         | Constraint       | Description                           |
|--------------|--------------|------------------|---------------------------------------|
| id           | TEXT (UUID)  | PK               | Primary key                           |
| category_id  | TEXT (UUID)  | FK → faq_categories, NULL OK | Danh mục (nullable)       |
| question     | TEXT         | NOT NULL         | Câu hỏi                              |
| answer       | TEXT         | NOT NULL         | Câu trả lời                          |
| is_published | INTEGER      | DEFAULT 1        | 1 = hiển thị, 0 = ẩn                 |
| created_by   | TEXT (UUID)  | FK → users       | Admin tạo FAQ                         |
| created_at   | TEXT (ISO)   | NOT NULL         | Ngày tạo                              |
| updated_at   | TEXT (ISO)   | NOT NULL         | Lần cập nhật cuối                     |

> **Lưu ý**: Bảng `faqs` là **source of truth**. Mỗi khi admin tạo/sửa/xóa FAQ,
> hệ thống sẽ tự động đồng bộ embedding sang **ChromaDB** (collection: `faq_embeddings`).
> Agent dùng ChromaDB để semantic search khi user hỏi, sau đó trả về FAQ ID → truy ngược SQLite lấy answer đầy đủ.

### 3.6 chat_sessions (Phiên chat)

| Field       | Type         | Constraint       | Description                   |
|-------------|--------------|------------------|-------------------------------|
| id          | TEXT (UUID)  | PK               | Primary key                   |
| user_id     | TEXT (UUID)  | FK → users       | Chủ phiên chat                |
| title       | TEXT         |                  | Tiêu đề phiên (auto-gen)     |
| created_at  | TEXT (ISO)   | NOT NULL         | Ngày tạo                      |
| updated_at  | TEXT (ISO)   | NOT NULL         | Cập nhật cuối                  |

### 3.7 chat_messages (Tin nhắn trong phiên)

| Field       | Type         | Constraint       | Description                            |
|-------------|--------------|------------------|----------------------------------------|
| id          | TEXT (UUID)  | PK               | Primary key                            |
| session_id  | TEXT (UUID)  | FK → chat_sessions, NOT NULL | Phiên chat               |
| role        | TEXT         | NOT NULL         | 'user' / 'assistant' / 'system' / 'tool' |
| content     | TEXT         |                  | Nội dung tin nhắn                      |
| tool_call_id| TEXT         |                  | ID tool call (nếu role = tool)         |
| tool_name   | TEXT         |                  | Tên tool được gọi (nếu có)            |
| created_at  | TEXT (ISO)   | NOT NULL         | Thời gian gửi                          |

---

## 4. API Endpoints (REST - cho UI)

### 4.1 Auth

| Method | Endpoint            | Description                      | Role      |
|--------|---------------------|----------------------------------|-----------|
| POST   | `/api/auth/signup`  | Đăng ký (username, PIN, role)    | public    |
| POST   | `/api/auth/login`   | Đăng nhập bằng username + PIN    | public    |

### 4.2 Account

| Method | Endpoint                         | Description                | Role      |
|--------|----------------------------------|----------------------------|-----------|
| GET    | `/api/accounts/me`               | Lấy thông tin tài khoản    | user+     |
| GET    | `/api/accounts/{account_number}` | Tra cứu tài khoản theo STK | user+     |

### 4.3 Transfer

| Method | Endpoint                  | Description              | Role      |
|--------|---------------------------|--------------------------|-----------|
| POST   | `/api/transfers`          | Thực hiện chuyển tiền    | user+     |
| GET    | `/api/transfers/history`  | Lịch sử giao dịch        | user+     |

### 4.4 FAQ Management

| Method | Endpoint                  | Description                    | Role      |
|--------|---------------------------|--------------------------------|-----------|
| GET    | `/api/faqs`               | Danh sách FAQ (có phân trang)  | public    |
| GET    | `/api/faqs/{id}`          | Chi tiết một FAQ               | public    |
| POST   | `/api/faqs`               | Tạo FAQ mới                    | admin     |
| PUT    | `/api/faqs/{id}`          | Cập nhật FAQ                   | admin     |
| DELETE | `/api/faqs/{id}`          | Xóa FAQ                        | admin     |
| GET    | `/api/faqs/categories`    | Danh sách categories           | public    |
| POST   | `/api/faqs/categories`    | Tạo category mới               | admin     |

### 4.5 Chat (Agent)

| Method | Endpoint             | Description                    | Role      |
|--------|----------------------|--------------------------------|-----------|
| POST   | `/api/chat`          | Gửi tin nhắn, nhận phản hồi   | user+     |
| GET    | `/api/chat/sessions` | Danh sách phiên chat           | user+     |

---

## 5. Agent Tool Interface

Agent (GPT-5.4) sẽ được cung cấp các tools sau để thao tác thay người dùng:

### 5.1 Tool Definitions

```python
AGENT_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_account_balance",
            "description": "Lấy số dư tài khoản hiện tại của người dùng",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "lookup_account",
            "description": "Tra cứu thông tin tài khoản theo số tài khoản",
            "parameters": {
                "type": "object",
                "properties": {
                    "account_number": {
                        "type": "string",
                        "description": "Số tài khoản cần tra cứu (10 chữ số)"
                    }
                },
                "required": ["account_number"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "transfer_money",
            "description": "Chuyển tiền từ tài khoản người dùng sang tài khoản khác",
            "parameters": {
                "type": "object",
                "properties": {
                    "to_account_number": {
                        "type": "string",
                        "description": "Số tài khoản người nhận"
                    },
                    "amount": {
                        "type": "number",
                        "description": "Số tiền cần chuyển (VND)"
                    },
                    "description": {
                        "type": "string",
                        "description": "Nội dung chuyển tiền"
                    }
                },
                "required": ["to_account_number", "amount"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_transaction_history",
            "description": "Lấy lịch sử giao dịch gần đây của người dùng",
            "parameters": {
                "type": "object",
                "properties": {
                    "limit": {
                        "type": "integer",
                        "description": "Số lượng giao dịch cần lấy (mặc định 10)"
                    }
                },
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "search_faq",
            "description": "Tìm kiếm câu trả lời cho các câu hỏi thường gặp về ngân hàng số",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Câu hỏi của người dùng"
                    }
                },
                "required": ["query"]
            }
        }
    }
]
```

### 5.2 Agent System Prompt

```
Bạn là trợ lý ngân hàng số của Proton Bank. Bạn có thể:
1. Trả lời các câu hỏi thường gặp (FAQs) về ngân hàng số
2. Giúp người dùng tra cứu số dư, thông tin tài khoản
3. Thực hiện chuyển tiền theo yêu cầu của người dùng

Quy tắc:
- Luôn xác nhận lại thông tin trước khi thực hiện chuyển tiền
- Trả lời bằng tiếng Việt
- Thân thiện, chuyên nghiệp
```

### 5.3 Tool Execution Flow

```
User message
    │
    ▼
Agent nhận message + tools definition
    │
    ▼
GPT-5.4 quyết định: trả lời trực tiếp HOẶC gọi tool
    │
    ├─► Trả lời trực tiếp → Return response
    │
    └─► Gọi tool(s) → Execute tool via Service Layer
                │
                ▼
        Tool result → Gửi lại GPT-5.4 → Final response
```

---

## 6. Tech Stack

| Component        | Technology                          |
|------------------|-------------------------------------|
| Language         | Python 3.11                         |
| Framework        | FastAPI                             |
| Database         | SQLite (via aiosqlite, pure SQL)    |
| VectorDB         | ChromaDB (embedded, cho FAQ search) |
| Embeddings       | OpenAI text-embedding-3-small      |
| LLM              | OpenAI GPT-5.4                      |
| Auth             | Simple PIN-based                    |
| Package Manager  | Poetry                              |
| Migration        | Manual SQL scripts (schema.sql)     |

> **Ghi chú**: Không dùng ORM, toàn bộ truy vấn DB dùng pure SQL qua aiosqlite.
> FAQ data được lưu trong SQLite (source of truth) và đồng bộ embedding sang ChromaDB để hỗ trợ semantic search.

---

## 7. Cấu trúc thư mục

```
proton_proj_be/
├── pyproject.toml
├── .env
├── docs/
│   └── DESIGN.md
├── sql/
│   └── schema.sql              # DDL tạo bảng (pure SQL)
├── app/
│   ├── __init__.py
│   ├── main.py                 # FastAPI app entry point
│   ├── config.py               # Settings / env config
│   ├── database.py             # aiosqlite connection pool & helpers
│   │
│   ├── repositories/           # Data access layer (pure SQL queries)
│   │   ├── __init__.py
│   │   ├── user_repo.py
│   │   ├── account_repo.py
│   │   ├── transaction_repo.py
│   │   ├── faq_repo.py
│   │   └── chat_repo.py
│   │
│   ├── schemas/                # Pydantic schemas (request/response)
│   │   ├── __init__.py
│   │   ├── auth.py
│   │   ├── account.py
│   │   ├── transfer.py
│   │   ├── faq.py
│   │   └── chat.py
│   │
│   ├── api/                    # REST API routes
│   │   ├── __init__.py
│   │   ├── auth.py
│   │   ├── accounts.py
│   │   ├── transfers.py
│   │   ├── faqs.py             # FAQ management (admin)
│   │   └── chat.py
│   │
│   ├── services/               # Business logic
│   │   ├── __init__.py
│   │   ├── auth_service.py
│   │   ├── account_service.py
│   │   ├── transfer_service.py
│   │   ├── faq_service.py      # CRUD + sync embedding to ChromaDB
│   │   └── chat_service.py
│   │
│   ├── vectordb/               # ChromaDB integration
│   │   ├── __init__.py
│   │   └── faq_store.py        # Embed & search FAQs via ChromaDB
│   │
│   ├── agent/                  # Agent / LLM integration
│   │   ├── __init__.py
│   │   ├── tools.py            # Tool definitions
│   │   ├── tool_executor.py    # Tool dispatch & execution
│   │   └── chat_agent.py       # OpenAI chat completion + tool loop
│   │
│   └── seed.py                 # Seed data + initial FAQ embeddings
│
└── tests/
    └── ...
```

---

## 8. Luồng xử lý chính

### 8.1 Chuyển tiền qua UI

```
1. User đăng nhập (POST /api/auth/login)
2. User xem số dư (GET /api/accounts/me)
3. User nhập thông tin chuyển tiền
4. POST /api/transfers → TransferService.execute()
5. Return kết quả
```

### 8.2 Chuyển tiền qua Agent

```
1. User: "Chuyển 500k cho tài khoản 1234567890"
2. POST /api/chat { message: "..." }
3. Agent gọi GPT-5.4 với tools
4. GPT-5.4 quyết định gọi tool "transfer_money"
5. tool_executor dispatch → TransferService.execute()
6. Kết quả tool → GPT-5.4 tổng hợp → Response
7. Return: "Đã chuyển 500,000 VND thành công..."
```

### 8.3 Hỏi đáp FAQ

```
1. User: "Làm sao để mở tài khoản?"
2. POST /api/chat { message: "..." }
3. Agent gọi GPT-5.4 với tools
4. GPT-5.4 gọi tool "search_faq" hoặc trả lời trực tiếp
5. Return câu trả lời
```

---

## 9. Seed Data cho Demo

### Users
| username | full_name       | PIN    | Role  |
|----------|-----------------|--------|-------|
| admin    | Admin Proton    | 000000 | admin |
| alice    | Alice Nguyen    | 123456 | user  |
| bob      | Bob Tran        | 654321 | user  |

### Accounts
| user     | account_number | balance        |
|----------|----------------|----------------|
| alice    | 1001000001     | 50,000,000 VND |
| bob      | 1001000002     | 30,000,000 VND |

### FAQ Categories
| name             | description                        |
|------------------|------------------------------------|
| Tài khoản        | Câu hỏi về mở/quản lý tài khoản   |
| Chuyển tiền      | Câu hỏi về giao dịch, hạn mức     |
| Bảo mật          | Câu hỏi về bảo mật, PIN, xác thực |
| Hỗ trợ           | Câu hỏi về hỗ trợ khách hàng      |

### FAQ Entries (mẫu)
| Category    | Question                              | Answer (tóm tắt)                                |
|-------------|---------------------------------------|--------------------------------------------------|
| Tài khoản   | Làm sao để mở tài khoản ngân hàng số? | Tải app Proton Bank, đăng ký với CCCD...         |
| Tài khoản   | Có thể mở nhiều tài khoản không?       | Mỗi user được mở tối đa 3 tài khoản...          |
| Chuyển tiền  | Hạn mức chuyển tiền một ngày?         | Tối đa 500 triệu VND/ngày cho cá nhân...        |
| Chuyển tiền  | Phí chuyển tiền là bao nhiêu?         | Nội bộ Proton Bank: miễn phí. Liên ngân hàng... |
| Chuyển tiền  | Chuyển tiền mất bao lâu?             | Nội bộ: tức thì. Liên ngân hàng: 1-3 phút...    |
| Bảo mật     | Cách đổi mã PIN?                     | Vào Cài đặt → Bảo mật → Đổi PIN...              |
| Bảo mật     | Quên PIN phải làm sao?               | Liên hệ hotline 1900-xxxx hoặc ra chi nhánh...   |
| Bảo mật     | Chính sách bảo mật dữ liệu?          | Mã hóa end-to-end, tuân thủ PCI DSS...           |
| Hỗ trợ      | Liên hệ hỗ trợ qua kênh nào?        | Hotline 24/7: 1900-xxxx, email, chat trong app...|
| Hỗ trợ      | Khiếu nại giao dịch sai?             | Gửi yêu cầu qua app trong 30 ngày kể từ GD...  |

---

## 10. Kế hoạch triển khai (Demo)

| Phase | Tasks                                    | Priority |
|-------|------------------------------------------|----------|
| 1     | Setup Poetry + FastAPI + SQLite          | P0       |
| 2     | Models + Database + Seed data            | P0       |
| 3     | Service Layer (Account, Transfer)        | P0       |
| 4     | REST API Endpoints                       | P0       |
| 5     | Agent Tools + OpenAI Integration         | P0       |
| 6     | Chat API Endpoint                        | P0       |
| 7     | FAQ Knowledge Base                       | P1       |
| 8     | Error handling + Validation              | P1       |

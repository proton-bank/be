-- Proton Bank - Database Schema
-- Pure SQL, SQLite compatible
-- Run: sqlite3 proton_bank.db < sql/schema.sql

PRAGMA journal_mode = WAL;
PRAGMA foreign_keys = ON;

-- ============================================================
-- 1. users
-- ============================================================
CREATE TABLE IF NOT EXISTS users (
    id              TEXT NOT NULL PRIMARY KEY,
    username        TEXT NOT NULL UNIQUE,
    full_name       TEXT NOT NULL,
    pin_hash        TEXT NOT NULL,
    role            TEXT NOT NULL DEFAULT 'user' CHECK (role IN ('admin', 'user')),
    is_active       INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    created_at      TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

-- ============================================================
-- 2. accounts
-- ============================================================
CREATE TABLE IF NOT EXISTS accounts (
    id              TEXT NOT NULL PRIMARY KEY,
    user_id         TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    account_number  TEXT NOT NULL UNIQUE,
    balance         REAL NOT NULL DEFAULT 0 CHECK (balance >= 0),
    currency        TEXT NOT NULL DEFAULT 'VND',
    created_at      TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

CREATE INDEX IF NOT EXISTS idx_accounts_user_id ON accounts(user_id);

-- ============================================================
-- 3. transactions
-- ============================================================
CREATE TABLE IF NOT EXISTS transactions (
    id              TEXT NOT NULL PRIMARY KEY,
    type            TEXT NOT NULL DEFAULT 'transfer' CHECK (type IN ('transfer', 'deposit', 'withdrawal')),
    from_account_id TEXT NOT NULL REFERENCES accounts(id),
    to_account_id   TEXT NOT NULL REFERENCES accounts(id),
    amount          REAL NOT NULL CHECK (amount > 0),
    description     TEXT DEFAULT '',
    status          TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'success', 'failed')),
    created_at      TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),

    CHECK (from_account_id != to_account_id)
);

CREATE INDEX IF NOT EXISTS idx_transactions_from ON transactions(from_account_id);
CREATE INDEX IF NOT EXISTS idx_transactions_to   ON transactions(to_account_id);
CREATE INDEX IF NOT EXISTS idx_transactions_created ON transactions(created_at DESC);

-- ============================================================
-- 4. faq_categories
-- ============================================================
CREATE TABLE IF NOT EXISTS faq_categories (
    id          TEXT NOT NULL PRIMARY KEY,
    name        TEXT NOT NULL UNIQUE,
    description TEXT DEFAULT '',
    sort_order  INTEGER NOT NULL DEFAULT 0,
    created_at  TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

-- ============================================================
-- 5. faqs
-- ============================================================
CREATE TABLE IF NOT EXISTS faqs (
    id           TEXT NOT NULL PRIMARY KEY,
    category_id  TEXT REFERENCES faq_categories(id) ON DELETE SET NULL,
    question     TEXT NOT NULL,
    answer       TEXT NOT NULL,
    is_published INTEGER NOT NULL DEFAULT 1 CHECK (is_published IN (0, 1)),
    created_by   TEXT NOT NULL REFERENCES users(id),
    created_at   TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    updated_at   TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

CREATE INDEX IF NOT EXISTS idx_faqs_category   ON faqs(category_id);
CREATE INDEX IF NOT EXISTS idx_faqs_published  ON faqs(is_published);
CREATE INDEX IF NOT EXISTS idx_faqs_created_by ON faqs(created_by);

-- ============================================================
-- 6. contacts (danh bạ thụ hưởng)
-- ============================================================
CREATE TABLE IF NOT EXISTS contacts (
    id              TEXT NOT NULL PRIMARY KEY,
    user_id         TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    contact_user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    nickname        TEXT DEFAULT '',
    created_at      TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),

    UNIQUE(user_id, contact_user_id),
    CHECK (user_id != contact_user_id)
);

CREATE INDEX IF NOT EXISTS idx_contacts_user ON contacts(user_id);

-- ============================================================
-- 7. conversations
-- ============================================================
CREATE TABLE IF NOT EXISTS conversations (
    id          TEXT NOT NULL PRIMARY KEY,
    user_id     TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title       TEXT,
    created_at  TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    updated_at  TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

CREATE INDEX IF NOT EXISTS idx_conversations_user ON conversations(user_id);

-- ============================================================
-- 8. messages
-- ============================================================
-- Lưu mọi message types theo OpenAI API: message, reasoning,
-- function_call, function_call_output
-- Reconstruct conversation: ORDER BY seq → map trực tiếp sang API format
CREATE TABLE IF NOT EXISTS messages (
    id                  TEXT NOT NULL PRIMARY KEY,
    conversation_id     TEXT NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    seq                 INTEGER NOT NULL,

    role                TEXT NOT NULL,   -- system | developer | user | assistant | tool
    type                TEXT NOT NULL,   -- message | reasoning | function_call | function_call_output

    content             TEXT,            -- JSON: message content (type=message)
    metadata            TEXT,            -- JSON: optional tags / source flags

    reasoning_summary   TEXT,            -- JSON: reasoning chain (type=reasoning)

    call_id             TEXT,            -- Links function_call ↔ function_call_output
    function_name       TEXT,
    function_arguments  TEXT,            -- JSON: tool input  (type=function_call)
    function_output     TEXT,            -- JSON: tool result (type=function_call_output)

    web_search_action   TEXT,            -- JSON: {query, sources} (web_search_call)

    status              TEXT,            -- in_progress | completed | failed

    created_at  TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    updated_at  TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),

    UNIQUE(conversation_id, seq)
);

CREATE INDEX IF NOT EXISTS idx_messages_conversation ON messages(conversation_id);
CREATE INDEX IF NOT EXISTS idx_messages_call_id      ON messages(call_id);

-- ============================================================
-- 9. openai_responses (API call tracking)
-- ============================================================
-- Mỗi lần gọi OpenAI API = 1 row. Trong một agent turn (tool loop)
-- có thể sinh nhiều rows.
CREATE TABLE IF NOT EXISTS openai_responses (
    id              TEXT NOT NULL PRIMARY KEY,
    conversation_id TEXT NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    response_id     TEXT,              -- OpenAI's response ID
    model           TEXT NOT NULL,

    input_tokens    INTEGER NOT NULL DEFAULT 0,
    cached_tokens   INTEGER NOT NULL DEFAULT 0,
    output_tokens   INTEGER NOT NULL DEFAULT 0,
    reasoning_tokens INTEGER NOT NULL DEFAULT 0,
    total_tokens    INTEGER NOT NULL DEFAULT 0,

    input_cost      REAL DEFAULT 0,
    output_cost     REAL DEFAULT 0,
    total_cost      REAL DEFAULT 0,

    latency_ms      INTEGER,
    status          TEXT NOT NULL DEFAULT 'completed',
    error           TEXT,              -- JSON: error details nếu failed

    created_at  TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

CREATE INDEX IF NOT EXISTS idx_openai_responses_conversation ON openai_responses(conversation_id);


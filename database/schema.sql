-- ============================================================
-- Hermes - AI Email Organizer
-- SQLite Database Schema
-- ============================================================

-- ------------------------------------------------------------
-- Emails table - stores fetched emails from Outlook
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS emails (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    outlook_id      TEXT UNIQUE NOT NULL,
    subject         TEXT,
    sender_email    TEXT,
    sender_name     TEXT,
    received_at     TIMESTAMP,
    body_preview    TEXT,
    body_full       TEXT,
    is_read         INTEGER DEFAULT 0,
    has_attachments INTEGER DEFAULT 0,
    folder          TEXT DEFAULT 'inbox',
    fetched_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ------------------------------------------------------------
-- Email Analysis table - stores LLM processed results
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS email_analysis (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    email_id            INTEGER REFERENCES emails(id) ON DELETE CASCADE,
    summary             TEXT,
    category            TEXT,
    priority            TEXT,
    action_needed       INTEGER DEFAULT 0,
    action_description  TEXT,
    deadline            TIMESTAMP,
    sentiment           TEXT,
    key_topics          TEXT,
    analyzed_at         TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    llm_model           TEXT
);

-- ------------------------------------------------------------
-- Senders table - tracks sender importance over time
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS senders (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    email             TEXT UNIQUE NOT NULL,
    name              TEXT,
    importance_score  REAL DEFAULT 0.5,
    email_count       INTEGER DEFAULT 0,
    last_email_at     TIMESTAMP,
    is_vip            INTEGER DEFAULT 0,
    notes             TEXT
);

-- ------------------------------------------------------------
-- Categories table - email categories
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS categories (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    name          TEXT UNIQUE NOT NULL,
    color         TEXT,
    icon          TEXT,
    auto_archive  INTEGER DEFAULT 0,
    created_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ------------------------------------------------------------
-- Default categories
-- ------------------------------------------------------------
INSERT OR IGNORE INTO categories (name, color, icon, auto_archive) VALUES
    ('Work',            '#4A90D9', 'briefcase',  0),
    ('Meeting',         '#7B68EE', 'calendar',   0),
    ('Action Required', '#E74C3C', 'exclamation',0),
    ('Notification',    '#95A5A6', 'bell',        1),
    ('Junk',            '#BDC3C7', 'trash',       1);

-- ------------------------------------------------------------
-- Indexes for performance
-- ------------------------------------------------------------
CREATE INDEX IF NOT EXISTS idx_emails_outlook_id  ON emails(outlook_id);
CREATE INDEX IF NOT EXISTS idx_emails_received_at ON emails(received_at);
CREATE INDEX IF NOT EXISTS idx_emails_sender      ON emails(sender_email);
CREATE INDEX IF NOT EXISTS idx_analysis_email_id  ON email_analysis(email_id);
CREATE INDEX IF NOT EXISTS idx_analysis_category  ON email_analysis(category);
CREATE INDEX IF NOT EXISTS idx_analysis_priority  ON email_analysis(priority);
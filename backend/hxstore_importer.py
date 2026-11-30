import sqlite3
import os
import base64
import re
from datetime import datetime, timezone
from bs4 import BeautifulSoup

# ============================================================
# Hermes - HxStore Importer
# Reads emails cracked from Outlook's HxStore.hxd via hxprobe
# and imports them into Hermes database
# ============================================================

HXSTORE_PATH = os.path.expanduser(
    '~/Library/Group Containers/UBF8T346G9.Office/Outlook/Outlook 15 Profiles/Main Profile/HxStore.hxd'
)
HXPROBE_BIN  = '/Users/bullocha/Code/hxstore-reverse-engineering/hxprobe/target/release/hxprobe'
TEMP_DB      = '/tmp/hermes_outlook.sqlite'


def crack_hxstore() -> str:
    """
    Runs hxprobe to convert HxStore.hxd to SQLite.
    Returns path to the SQLite database.
    """
    import shutil, subprocess

    # Copy HxStore (Outlook locks it while running)
    tmp_hxstore = '/tmp/HxStore_hermes.hxd'
    shutil.copy2(HXSTORE_PATH, tmp_hxstore)
    print(f'Copied HxStore ({os.path.getsize(tmp_hxstore):,} bytes)')

    # Run hxprobe
    result = subprocess.run(
        [HXPROBE_BIN, 'db', tmp_hxstore, TEMP_DB],
        capture_output=True, text=True
    )
    print(result.stdout.strip())
    if result.returncode != 0:
        raise Exception(f'hxprobe failed: {result.stderr}')

    return TEMP_DB


def fetch_emails(limit: int = 100, folder_filter: str = None, since_days: int = None) -> list:
    """
    Fetches emails from the cracked HxStore SQLite database.
    since_days: if set, only fetch emails from the last N days.
    Returns list of email dicts compatible with Hermes models.
    """
    if not os.path.exists(TEMP_DB):
        crack_hxstore()

    conn = sqlite3.connect(TEMP_DB)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    if since_days:
        from datetime import timedelta
        cutoff = (datetime.utcnow() - timedelta(days=since_days)).strftime('%Y-%m-%d %H:%M:%S')
        cur.execute("""
            SELECT id, sender, sender_name, subject, body, html,
                   sent_utc, sent_unix, recipients, message_id
            FROM messages
            WHERE subject IS NOT NULL
              AND sender IS NOT NULL
              AND sent_utc >= ?
            ORDER BY sent_unix DESC
            LIMIT ?
        """, (cutoff, limit))
    else:
        cur.execute("""
            SELECT id, sender, sender_name, subject, body, html,
                   sent_utc, sent_unix, recipients, message_id
            FROM messages
            WHERE subject IS NOT NULL
              AND sender IS NOT NULL
            ORDER BY sent_unix DESC
            LIMIT ?
        """, (limit,))

    emails = []
    for row in cur.fetchall():
        body_text = _clean_body(row['body'], row['html'])
        if not body_text or len(body_text) < 5:
            continue

        emails.append({
            'outlook_id':      row['message_id'] or f'hx_{row["id"]}',
            'subject':         row['subject'] or '(No Subject)',
            'sender_email':    row['sender'] or '',
            'sender_name':     row['sender_name'] or '',
            'received_at':     _parse_date(row['sent_utc']),
            'body_preview':    body_text[:255],
            'body_full':       row['html'] or body_text,
            'is_read':         True,
            'has_attachments': False,
            'folder':          'inbox'
        })

    conn.close()
    print(f'Fetched {len(emails)} emails from HxStore')
    return emails


def _clean_body(body: str, html: str) -> str:
    """Extracts clean text from body or HTML."""
    # body is sometimes base64 encoded
    if body:
        try:
            decoded = base64.b64decode(body).decode('utf-8', errors='replace')
            if len(decoded) > 10:
                return _strip_html(decoded)
        except:
            pass
        cleaned = _strip_html(body)
        if len(cleaned) > 10:
            return cleaned

    if html:
        return _strip_html(html)

    return body or ''


def _strip_html(text: str) -> str:
    """Strips HTML tags and returns plain text."""
    if not text:
        return ''
    try:
        soup = BeautifulSoup(text, 'html.parser')
        return soup.get_text(separator=' ', strip=True)[:2000]
    except:
        # Fallback: simple regex
        clean = re.sub(r'<[^>]+>', ' ', text)
        clean = re.sub(r'\s+', ' ', clean).strip()
        return clean[:2000]


def _parse_date(date_str: str) -> datetime:
    """Parses SQLite datetime string to datetime object."""
    try:
        return datetime.fromisoformat(date_str.replace('Z', '+00:00')).replace(tzinfo=None)
    except:
        return datetime.utcnow()

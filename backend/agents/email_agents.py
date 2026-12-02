import ollama
import re
import json
from datetime import datetime
from backend.llm_pipeline import OLLAMA_MODEL

# ============================================================
# Hermes - Email Agents
# 1. Auto-Reply Agent     - drafts replies to emails
# 2. Action Item Agent    - extracts to-do items from inbox
# 3. Meeting Agent        - detects meeting requests
# ============================================================


# -- 1. Auto-Reply Agent

def auto_reply_agent(subject: str, sender: str, body: str, tone: str = "professional") -> dict:
    """Drafts a reply to an email. tone: professional | friendly | brief"""
    tone_instructions = {
        "professional": "Write a formal, professional reply.",
        "friendly":     "Write a warm, friendly reply.",
        "brief":        "Write a very short reply, 2-3 sentences max."
    }
    instruction = tone_instructions.get(tone, tone_instructions["professional"])
    prompt = (
        instruction + "\n"
        + "Reply to this email. Write ONLY the reply body, no subject line.\n\n"
        + "From: " + sender + "\n"
        + "Subject: " + subject + "\n"
        + "Body: " + body[:1000]
    )
    try:
        response = ollama.chat(
            model=OLLAMA_MODEL,
            messages=[
                {"role": "system", "content": "You are Hermes, a professional email assistant. Write clear, concise email replies."},
                {"role": "user",   "content": prompt}
            ]
        )
        reply_text = response["message"]["content"].strip()
        return {"success": True, "reply": reply_text, "tone": tone, "generated_at": datetime.utcnow().isoformat()}
    except Exception as e:
        return {"success": False, "error": str(e), "reply": ""}


# -- 2. Action Item Agent

def action_item_agent(emails: list) -> dict:
    """Scans emails and extracts actionable to-do items."""
    if not emails:
        return {"success": True, "action_items": [], "total": 0}
    email_lines = "\n".join([
        "- From: " + (e.get("sender_name") or e.get("sender_email", "Unknown"))
        + " | Subject: " + e.get("subject", "No Subject")
        + " | Preview: " + e.get("body_preview", "")[:200]
        for e in emails[:20]
    ])
    prompt = (
        "You are an email assistant. Extract all action items from these emails.\n"
        + 'Return ONLY a JSON array. Each item: { "task": "what to do", "from": "sender", "subject": "subject", "priority": "High|Medium|Low", "deadline": "date or null" }' + "\n"
        + "Return [] if no action items found.\n\nEmails:\n" + email_lines
    )
    try:
        response = ollama.chat(
            model=OLLAMA_MODEL,
            messages=[
                {"role": "system", "content": "You are a task extraction assistant. Return valid JSON only."},
                {"role": "user",   "content": prompt}
            ]
        )
        raw = response["message"]["content"].strip()
        arr = re.search(r"\[.*\]", raw, re.DOTALL)
        items = json.loads(arr.group(0)) if arr else []
        return {"success": True, "action_items": items, "total": len(items), "scanned_emails": len(emails)}
    except Exception as e:
        return {"success": False, "error": str(e), "action_items": []}


# -- 3. Meeting Agent

def meeting_agent(emails: list) -> dict:
    """Detects meeting requests and calendar invites in emails."""
    if not emails:
        return {"success": True, "meetings": [], "total": 0}
    email_lines = "\n".join([
        "- From: " + (e.get("sender_name") or e.get("sender_email", "Unknown"))
        + " | Subject: " + e.get("subject", "No Subject")
        + " | Preview: " + e.get("body_preview", "")[:300]
        for e in emails[:20]
    ])
    prompt = (
        "Scan these emails for meeting requests, calendar invites, or scheduled calls.\n"
        + 'Return ONLY a JSON array. Each meeting: { "title": "title", "from": "organizer", "date": "date/time or null", "location": "location or null", "action_required": "Accept|Decline|TBD" }' + "\n"
        + "Return [] if no meetings found.\n\nEmails:\n" + email_lines
    )
    try:
        response = ollama.chat(
            model=OLLAMA_MODEL,
            messages=[
                {"role": "system", "content": "You are a calendar assistant. Return valid JSON only."},
                {"role": "user",   "content": prompt}
            ]
        )
        raw = response["message"]["content"].strip()
        arr = re.search(r"\[.*\]", raw, re.DOTALL)
        meetings = json.loads(arr.group(0)) if arr else []
        return {"success": True, "meetings": meetings, "total": len(meetings), "scanned_emails": len(emails)}
    except Exception as e:
        return {"success": False, "error": str(e), "meetings": []}
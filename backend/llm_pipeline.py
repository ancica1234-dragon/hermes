import json
import re
import ollama
from datetime import datetime

# ============================================================
# Hermes - LLM Pipeline
# Uses Ollama to run a local LLM to analyze emails
# No data leaves your machine!
# ============================================================

OLLAMA_MODEL = "mistral:latest"

VALID_CATEGORIES = ["Work", "Meeting", "Notification", "Action Required", "Junk"]
VALID_PRIORITIES = ["High", "Medium", "Low"]
VALID_SENTIMENTS = ["Positive", "Neutral", "Negative", "Urgent"]


def analyze_email(subject: str, sender: str, body: str) -> dict:
    """
    Analyzes an email using the local LLM.
    Returns structured analysis: summary, category, priority, action, sentiment, topics.
    """
    prompt = (
        "Analyze this email and return ONLY a JSON object with exactly these fields.\n"
        "category must be one of: Work, Meeting, Notification, Action Required, Junk\n"
        "priority must be one of: High, Medium, Low\n"
        "sentiment must be one of: Positive, Neutral, Negative, Urgent\n\n"
        "Return this exact structure:\n"
        "{\n"
        '  "summary": "1-2 sentence summary",\n'
        '  "category": "Work",\n'
        '  "priority": "Medium",\n'
        '  "action_needed": false,\n'
        '  "action_description": null,\n'
        '  "deadline": null,\n'
        '  "sentiment": "Neutral",\n'
        '  "key_topics": ["topic1", "topic2"]\n'
        "}\n\n"
        f"Email:\nFrom: {sender}\nSubject: {subject}\nBody: {body[:1000]}"
    )

    try:
        response = ollama.chat(
            model=OLLAMA_MODEL,
            messages=[
                {
                    "role": "system",
                    "content": "You are an email analyzer. Respond with valid JSON only. No markdown, no explanation."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ]
        )

        raw      = response['message']['content'].strip()
        analysis = _parse_json(raw)

        # Validate and sanitize fields
        if analysis.get('category') not in VALID_CATEGORIES:
            analysis['category'] = 'Work'
        if analysis.get('priority') not in VALID_PRIORITIES:
            analysis['priority'] = 'Medium'
        if analysis.get('sentiment') not in VALID_SENTIMENTS:
            analysis['sentiment'] = 'Neutral'

        analysis['llm_model']   = OLLAMA_MODEL
        analysis['analyzed_at'] = datetime.utcnow().isoformat()
        return analysis

    except Exception as e:
        print(f"LLM pipeline error: {e}")
        return _fallback_analysis()


def summarize_emails(emails: list) -> str:
    """
    Generates a daily digest summary of multiple emails.
    """
    if not emails:
        return "No emails to summarize."

    lines = "\n".join([
        f"- {e.get('sender','?')} | {e.get('subject','?')} | {e.get('priority','?')} priority"
        for e in emails[:15]
    ])

    prompt = (
        f"Summarize these emails in 3-5 bullet points. List top 3 urgent items first.\n\n"
        f"{lines}"
    )

    try:
        response = ollama.chat(
            model=OLLAMA_MODEL,
            messages=[{"role": "user", "content": prompt}]
        )
        return response['message']['content']
    except Exception as e:
        print(f"Digest error: {e}")
        return "Unable to generate digest at this time."



def smart_daily_digest(emails_data: dict) -> str:
    """
    Generates a structured smart daily briefing.
    emails_data contains: actions, meetings, high_priority, recent, stats
    """
    sections = []

    if emails_data.get("actions"):
        lines = [f"  - [{e['priority']}] {e['subject']} (from {e['sender']})"
                 for e in emails_data["actions"][:5]]
        sections.append("ACTION REQUIRED:\n" + "\n".join(lines))

    if emails_data.get("meetings"):
        lines = [f"  - {e['subject']} (from {e['sender']})"
                 for e in emails_data["meetings"][:3]]
        sections.append("MEETINGS:\n" + "\n".join(lines))

    if emails_data.get("high_priority"):
        lines = [f"  - {e['subject']} (from {e['sender']})"
                 for e in emails_data["high_priority"][:5]]
        sections.append("HIGH PRIORITY:\n" + "\n".join(lines))

    stats = emails_data.get("stats", {})
    context = "\n".join(sections)
    total_recent = stats.get("recent_count", 0)
    
    prompt = (
        f"You are Hermes, an AI email assistant. Generate a smart morning briefing based on this email data.\n"
        f"Be concise, actionable, and professional. Use bullet points.\n\n"
        f"Total emails in last 7 days: {total_recent}\n\n"
        f"{context}\n\n"
        f"Format your response as:\n"
        f"Good morning! Here is your daily briefing.\n\n"
        f"URGENT ({len(emails_data.get('actions', []))} items):\n"
        f"[list action items with what needs to be done]\n\n"
        f"MEETINGS TODAY:\n"
        f"[list any meetings or calls]\n\n"
        f"WORTH NOTING:\n"
        f"[2-3 other important items]\n\n"
        f"Keep the total response under 300 words."
    )

    try:
        response = ollama.chat(
            model=OLLAMA_MODEL,
            messages=[
                {"role": "system", "content": "You are Hermes, a smart email assistant. Be brief and actionable."},
                {"role": "user", "content": prompt}
            ]
        )
        return response['message']['content']
    except Exception as e:
        print(f"Smart digest error: {e}")
        return context or "Unable to generate digest."

def suggest_reply(subject: str, sender: str, body: str) -> str:
    """
    Suggests a professional reply to an email.
    """
    prompt = (
        f"Write a short professional reply to this email. Reply body only, no subject line.\n\n"
        f"From: {sender}\nSubject: {subject}\nBody: {body[:800]}"
    )

    try:
        response = ollama.chat(
            model=OLLAMA_MODEL,
            messages=[{"role": "user", "content": prompt}]
        )
        return response['message']['content']
    except Exception as e:
        print(f"Reply suggestion error: {e}")
        return "Unable to generate reply suggestion at this time."


# ── Helpers ──────────────────────────────────────────────────

def _parse_json(text: str) -> dict:
    """
    Parses JSON from LLM response.
    Handles markdown code fences and extracts first JSON block.
    """
    # 1. Try direct parse
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    # 2. Strip markdown code fences
    fenced = re.search(r'```(?:json)?\s*([\s\S]*?)```', text)
    if fenced:
        try:
            return json.loads(fenced.group(1).strip())
        except json.JSONDecodeError:
            pass

    # 3. Extract first { ... } block
    brace = re.search(r'\{[\s\S]*\}', text)
    if brace:
        try:
            return json.loads(brace.group(0))
        except json.JSONDecodeError:
            pass

    raise ValueError(f"Could not extract JSON from response: {text[:200]}")


def _fallback_analysis() -> dict:
    """Returns a safe default when LLM fails."""
    return {
        "summary":            "Unable to analyze this email.",
        "category":           "Work",
        "priority":           "Medium",
        "action_needed":      False,
        "action_description": None,
        "deadline":           None,
        "sentiment":          "Neutral",
        "key_topics":         [],
        "llm_model":          OLLAMA_MODEL,
        "analyzed_at":        datetime.utcnow().isoformat()
    }

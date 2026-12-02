import ollama
import re
import json
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import func
from backend.llm_pipeline import OLLAMA_MODEL
from backend.models.email_models import Email, EmailAnalysis
from backend.folder_rules import apply_folder_rules

# ============================================================
# Hermes - Workflow Agents
# 1. Auto-Organizer Agent  - sorts emails into folders
# 2. Priority Agent        - re-ranks inbox by urgency
# 3. Inbox Health Agent    - gives inbox health report
# ============================================================


# -- 1. Auto-Organizer Agent

def auto_organizer_agent(db: Session, limit: int = 100) -> dict:
    """Sorts inbox emails into folders using rules + AI category."""
    emails = db.query(Email).join(EmailAnalysis).filter(
        Email.folder == "inbox"
    ).order_by(Email.received_at.desc()).limit(limit).all()
    moved = []
    skipped = 0
    folder_map = {
        "Meeting":         "meetings",
        "Action Required": "action-required",
        "Notification":    "notifications",
        "Junk":            "junk",
        "Work":            "work",
    }
    for email in emails:
        try:
            rule_folder = apply_folder_rules(
                email.subject or "",
                email.sender_email or "",
                email.sender_name or ""
            )
            if rule_folder == "inbox" and email.analysis:
                category = email.analysis.category or "Work"
                new_folder = folder_map.get(category, "inbox")
            elif rule_folder != "inbox":
                new_folder = rule_folder
            else:
                skipped += 1
                continue
            if new_folder != "inbox":
                email.folder = new_folder
                moved.append({
                    "id":       email.id,
                    "subject":  email.subject,
                    "from":     email.sender_name or email.sender_email,
                    "moved_to": new_folder,
                    "reason":   email.analysis.category if email.analysis else "rule-based"
                })
        except Exception as e:
            print("Organizer error for email " + str(email.id) + ": " + str(e))
            skipped += 1
            continue
    db.commit()
    return {"success": True, "moved": len(moved), "skipped": skipped, "details": moved, "ran_at": datetime.utcnow().isoformat()}


# -- 2. Priority Agent

def priority_agent(db: Session, limit: int = 50) -> dict:
    """Re-ranks inbox emails by urgency using AI."""
    emails = db.query(Email).outerjoin(EmailAnalysis).filter(
        Email.folder == "inbox"
    ).order_by(Email.received_at.desc()).limit(limit).all()
    if not emails:
        return {"success": True, "ranked_emails": [], "total": 0}
    email_lines = "\n".join([
        str(i+1) + ". From: " + (e.sender_name or e.sender_email or "?") +
        " | Subject: " + (e.subject or "") +
        " | Priority: " + (e.analysis.priority if e.analysis else "Unknown") +
        " | Preview: " + (e.body_preview[:150] if e.body_preview else "")
        for i, e in enumerate(emails)
    ])
    prompt = (
        "Rank these inbox emails by urgency. Return ONLY a JSON array sorted most to least urgent.\n"
        + 'Each item: { "rank": 1, "subject": "subject", "from": "sender", "urgency": "Critical|High|Medium|Low", "reason": "why" }' + "\n"
        + "Focus on: deadlines, action required, senior senders.\n\nEmails:\n" + email_lines
    )
    try:
        response = ollama.chat(
            model=OLLAMA_MODEL,
            messages=[
                {"role": "system", "content": "You are an email prioritization expert. Return valid JSON only."},
                {"role": "user",   "content": prompt}
            ]
        )
        raw = response["message"]["content"].strip()
        arr = re.search(r"\[.*\]", raw, re.DOTALL)
        ranked = json.loads(arr.group(0)) if arr else []
        return {"success": True, "ranked_emails": ranked, "total": len(ranked), "ran_at": datetime.utcnow().isoformat()}
    except Exception as e:
        return {"success": False, "error": str(e), "ranked_emails": []}


# -- 3. Inbox Health Agent

def inbox_health_agent(db: Session) -> dict:
    """Analyzes inbox health and returns a detailed report with AI tips."""
    now            = datetime.utcnow()
    total          = db.query(Email).count()
    unread         = db.query(Email).filter(Email.is_read == False).count()
    inbox_count    = db.query(Email).filter(Email.folder == "inbox").count()
    action_count   = db.query(EmailAnalysis).filter(EmailAnalysis.action_needed == True).count()
    high_prio      = db.query(EmailAnalysis).filter(EmailAnalysis.priority == "High").count()
    junk_count     = db.query(Email).filter(Email.folder == "junk").count()
    analyzed_count = db.query(EmailAnalysis).count()
    week_ago       = now - timedelta(days=7)
    old_unread     = db.query(Email).filter(
        Email.folder == "inbox",
        Email.is_read == False,
        Email.received_at < week_ago
    ).count()
    top_senders = db.query(
        Email.sender_name, Email.sender_email, func.count(Email.id).label("count")
    ).group_by(Email.sender_email).order_by(func.count(Email.id).desc()).limit(5).all()
    score = 100
    if total > 0:
        unread_ratio = unread / total
        if unread_ratio > 0.5:   score -= 20
        elif unread_ratio > 0.3: score -= 10
    if old_unread > 20:   score -= 20
    elif old_unread > 5:  score -= 10
    if action_count > 10: score -= 15
    elif action_count > 5: score -= 8
    if total > 0 and junk_count > total * 0.3: score -= 15
    score = max(0, score)
    if score >= 80:   health_label = "Excellent"
    elif score >= 60: health_label = "Good"
    elif score >= 40: health_label = "Needs Attention"
    else:             health_label = "Critical"
    prompt = (
        "You are Hermes, an AI email assistant. Give 3 specific actionable tips to improve this inbox.\n\n"
        + "Inbox stats:\n"
        + "- Total emails: " + str(total) + "\n"
        + "- Unread: " + str(unread) + "\n"
        + "- Action required: " + str(action_count) + "\n"
        + "- High priority: " + str(high_prio) + "\n"
        + "- Old unread (7+ days): " + str(old_unread) + "\n"
        + "- Junk emails: " + str(junk_count) + "\n"
        + "- Health score: " + str(score) + "/100 (" + health_label + ")\n\n"
        + "Give 3 short, specific tips as bullet points."
    )
    try:
        response = ollama.chat(model=OLLAMA_MODEL, messages=[{"role": "user", "content": prompt}])
        suggestions = response["message"]["content"].strip()
    except Exception:
        suggestions = "Unable to generate suggestions at this time."
    return {
        "success":      True,
        "health_score": score,
        "health_label": health_label,
        "stats": {
            "total":           total,
            "unread":          unread,
            "inbox_count":     inbox_count,
            "action_required": action_count,
            "high_priority":   high_prio,
            "old_unread":      old_unread,
            "junk_count":      junk_count,
            "analyzed":        analyzed_count,
        },
        "top_senders": [
            {"name": s.sender_name or s.sender_email, "email": s.sender_email, "count": s.count}
            for s in top_senders
        ],
        "suggestions": suggestions,
        "ran_at":       datetime.utcnow().isoformat()
    }
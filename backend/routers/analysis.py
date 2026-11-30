from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from backend.database import get_db
from backend.models.email_models import Email, EmailAnalysis
from backend.llm_pipeline import analyze_email, summarize_emails, suggest_reply, smart_daily_digest

# ============================================================
# Hermes - Analysis Router
# Handles LLM analysis endpoints
# ============================================================

router = APIRouter()


@router.post("/{email_id}/analyze")
async def analyze_single_email(
    email_id: int,
    db: Session = Depends(get_db)
):
    """
    Runs LLM analysis on a single email.
    Useful for re-analyzing or analyzing on demand.
    """
    email = db.query(Email).filter(Email.id == email_id).first()
    if not email:
        raise HTTPException(status_code=404, detail="Email not found")

    result = analyze_email(
        subject = email.subject,
        sender  = email.sender_email,
        body    = email.body_preview
    )

    # Update or create analysis
    analysis = db.query(EmailAnalysis).filter(
        EmailAnalysis.email_id == email_id
    ).first()

    if analysis:
        analysis.summary            = result.get("summary")
        analysis.category           = result.get("category")
        analysis.priority           = result.get("priority")
        analysis.action_needed      = result.get("action_needed", False)
        analysis.action_description = result.get("action_description")
        analysis.sentiment          = result.get("sentiment")
        analysis.key_topics         = ",".join(result.get("key_topics", []))
        analysis.llm_model          = result.get("llm_model")
    else:
        analysis = EmailAnalysis(
            email_id           = email_id,
            summary            = result.get("summary"),
            category           = result.get("category"),
            priority           = result.get("priority"),
            action_needed      = result.get("action_needed", False),
            action_description = result.get("action_description"),
            sentiment          = result.get("sentiment"),
            key_topics         = ",".join(result.get("key_topics", [])),
            llm_model          = result.get("llm_model")
        )
        db.add(analysis)

    db.commit()
    return result


@router.get("/digest")
async def get_daily_digest(db: Session = Depends(get_db)):
    """
    Generates a smart daily briefing — actions, meetings, high priority, stats.
    """
    from datetime import datetime, timedelta
    from sqlalchemy import func

    # Get recent emails (last 30 days since hxstore data is older)
    cutoff = datetime.utcnow() - timedelta(days=30)

    # Action required emails
    actions = db.query(Email).join(EmailAnalysis).filter(
        EmailAnalysis.action_needed == True
    ).order_by(Email.received_at.desc()).limit(10).all()

    # Meeting emails
    meetings = db.query(Email).join(EmailAnalysis).filter(
        EmailAnalysis.category == "Meeting"
    ).order_by(Email.received_at.desc()).limit(5).all()

    # High priority emails (not already in actions)
    action_ids = {e.id for e in actions}
    high_priority = db.query(Email).join(EmailAnalysis).filter(
        EmailAnalysis.priority == "High",
        ~Email.id.in_(action_ids)
    ).order_by(Email.received_at.desc()).limit(8).all()

    # Stats
    total = db.query(Email).count()
    total_actions = db.query(EmailAnalysis).filter(EmailAnalysis.action_needed == True).count()
    total_high = db.query(EmailAnalysis).filter(EmailAnalysis.priority == "High").count()
    analyzed = db.query(EmailAnalysis).count()

    def fmt(emails):
        return [
            {
                "subject":  e.subject or "(no subject)",
                "sender":   e.sender_name or e.sender_email or "Unknown",
                "priority": e.analysis.priority if e.analysis else "Medium",
                "summary":  e.analysis.summary if e.analysis else "",
                "folder":   e.folder
            }
            for e in emails
        ]

    emails_data = {
        "actions":      fmt(actions),
        "meetings":     fmt(meetings),
        "high_priority": fmt(high_priority),
        "stats": {
            "total":         total,
            "total_actions": total_actions,
            "total_high":    total_high,
            "analyzed":      analyzed,
            "recent_count":  total
        }
    }

    digest = smart_daily_digest(emails_data)
    return {
        "digest": digest,
        "stats": emails_data["stats"],
        "action_count":   len(actions),
        "meeting_count":  len(meetings),
        "high_prio_count": len(high_priority)
    }


@router.get("/{email_id}/reply-suggestion")
async def get_reply_suggestion(
    email_id: int,
    db: Session = Depends(get_db)
):
    """
    Suggests a reply to an email using the local LLM.
    """
    email = db.query(Email).filter(Email.id == email_id).first()
    if not email:
        raise HTTPException(status_code=404, detail="Email not found")

    suggestion = suggest_reply(
        subject = email.subject,
        sender  = email.sender_email,
        body    = email.body_full or email.body_preview
    )
    return {"reply_suggestion": suggestion}
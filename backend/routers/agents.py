from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from backend.database import get_db, SessionLocal
from backend.models.email_models import Email, EmailAnalysis
from backend.agents.email_agents import auto_reply_agent, action_item_agent, meeting_agent
from backend.agents.workflow_agents import auto_organizer_agent, priority_agent, inbox_health_agent

# ============================================================
# Hermes - Agents Router
# Endpoints for all Email and Workflow agents
# ============================================================

router = APIRouter()


class ReplyRequest(BaseModel):
    email_id: int
    tone: Optional[str] = "professional"


# ── Email Agents ─────────────────────────────────────────────

@router.post("/reply")
async def draft_reply(request: ReplyRequest, db: Session = Depends(get_db)):
    """
    Auto-Reply Agent: drafts a reply to a specific email.
    tone: professional | friendly | brief
    """
    email = db.query(Email).filter(Email.id == request.email_id).first()
    if not email:
        raise HTTPException(status_code=404, detail="Email not found")

    result = auto_reply_agent(
        subject=email.subject or "",
        sender=email.sender_name or email.sender_email or "",
        body=email.body_full or email.body_preview or "",
        tone=request.tone
    )
    return result


@router.get("/action-items")
async def get_action_items(
    limit: int = 50,
    folder: str = "inbox",
    db: Session = Depends(get_db)
):
    """
    Action Item Agent: scans inbox and extracts to-do items.
    """
    emails = db.query(Email).filter(
        Email.folder == folder
    ).order_by(Email.received_at.desc()).limit(limit).all()

    email_dicts = [
        {
            "subject":      e.subject,
            "sender_name":  e.sender_name,
            "sender_email": e.sender_email,
            "body_preview": e.body_preview,
            "received_at":  str(e.received_at)
        }
        for e in emails
    ]
    return action_item_agent(email_dicts)


@router.get("/meetings")
async def detect_meetings(
    limit: int = 50,
    folder: str = "inbox",
    db: Session = Depends(get_db)
):
    """
    Meeting Agent: detects meeting requests in emails.
    """
    emails = db.query(Email).filter(
        Email.folder == folder
    ).order_by(Email.received_at.desc()).limit(limit).all()

    email_dicts = [
        {
            "subject":      e.subject,
            "sender_name":  e.sender_name,
            "sender_email": e.sender_email,
            "body_preview": e.body_preview,
            "received_at":  str(e.received_at)
        }
        for e in emails
    ]
    return meeting_agent(email_dicts)


# ── Workflow Agents ───────────────────────────────────────────

@router.post("/organize")
async def organize_inbox(
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """
    Auto-Organizer Agent: sorts inbox emails into folders using rules + AI.
    Folders: work, meetings, notifications, junk, action-required
    """
    return auto_organizer_agent(db, limit=limit)


@router.get("/priority")
async def rank_by_priority(
    limit: int = 50,
    db: Session = Depends(get_db)
):
    """
    Priority Agent: re-ranks inbox emails by urgency using AI.
    """
    return priority_agent(db, limit=limit)


@router.get("/inbox-health")
async def get_inbox_health(db: Session = Depends(get_db)):
    """
    Inbox Health Agent: analyzes inbox health and gives improvement tips.
    """
    return inbox_health_agent(db)


# ── Combined Agent Run ────────────────────────────────────────

@router.post("/run-all")
async def run_all_agents(
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """
    Runs all workflow agents in sequence:
    1. Auto-organize inbox
    2. Re-rank by priority
    3. Extract action items
    4. Detect meetings
    Returns a combined report.
    """
    def _run():
        db2 = SessionLocal()
        try:
            organize_result  = auto_organizer_agent(db2, limit=200)
            priority_result  = priority_agent(db2, limit=50)
            health_result    = inbox_health_agent(db2)

            # Get inbox emails for action/meeting agents
            emails = db2.query(Email).filter(
                Email.folder == "inbox"
            ).order_by(Email.received_at.desc()).limit(50).all()

            email_dicts = [
                {
                    "subject":      e.subject,
                    "sender_name":  e.sender_name,
                    "sender_email": e.sender_email,
                    "body_preview": e.body_preview,
                    "received_at":  str(e.received_at)
                }
                for e in emails
            ]

            action_result  = action_item_agent(email_dicts)
            meeting_result = meeting_agent(email_dicts)

            print(f"Agent run complete: organized={organize_result['moved']}, actions={action_result['total']}, meetings={meeting_result['total']}")
        except Exception as e:
            print(f"Agent run error: {e}")
        finally:
            db2.close()

    background_tasks.add_task(_run)
    return {
        "status":  "started",
        "message": "All agents are running in the background. Results will be ready shortly.",
        "agents":  ["auto-organizer", "priority-ranker", "inbox-health", "action-items", "meeting-detector"]
    }
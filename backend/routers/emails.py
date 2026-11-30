from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from backend.database import get_db, SessionLocal
from backend.models.email_models import Email, EmailAnalysis
from backend.email_fetcher import EmailFetcher
from backend.organizer import EmailOrganizer
from backend.routers.auth import token_store
from backend.hxstore_importer import fetch_emails as fetch_hxstore_emails
from backend.folder_rules import apply_folder_rules
from backend.llm_pipeline import analyze_email

router = APIRouter()

sync_status = {
    "running": False,
    "new": 0,
    "skipped": 0,
    "total": 0,
    "done": False,
    "error": None
}

analyze_status = {
    "running": False,
    "analyzed": 0,
    "remaining": 0,
    "total": 0,
    "done": False,
    "error": None
}


def get_fetcher() -> EmailFetcher:
    if "access_token" not in token_store:
        raise HTTPException(status_code=401, detail="Not authenticated.")
    fetcher = EmailFetcher()
    fetcher.access_token = token_store["access_token"]
    return fetcher


def _run_import(limit: int):
    """Fast import — saves all emails to DB without LLM analysis."""
    global sync_status
    sync_status = {"running": True, "new": 0, "skipped": 0, "total": 0, "done": False, "error": None}

    try:
        emails = fetch_hxstore_emails(limit=limit)
        sync_status["total"] = len(emails)
    except Exception as e:
        sync_status.update({"running": False, "error": str(e), "done": True})
        return

    db = SessionLocal()
    try:
        for i, email_data in enumerate(emails):
            existing = db.query(Email).filter(
                Email.outlook_id == email_data["outlook_id"]
            ).first()
            if existing:
                sync_status["skipped"] += 1
                continue

            try:
                email_obj = Email(
                    outlook_id      = email_data["outlook_id"],
                    subject         = email_data["subject"],
                    sender_email    = email_data["sender_email"],
                    sender_name     = email_data["sender_name"],
                    received_at     = email_data["received_at"],
                    body_preview    = email_data["body_preview"],
                    body_full       = email_data["body_full"],
                    is_read         = email_data["is_read"],
                    has_attachments = email_data["has_attachments"],
                    folder          = apply_folder_rules(email_data["subject"], email_data["sender_email"], email_data["sender_name"])
                )
                db.add(email_obj)
                db.flush()
                sync_status["new"] += 1
            except Exception:
                db.rollback()
                sync_status["skipped"] += 1
                continue

            if i % 100 == 0:
                db.commit()
                print(f"Import progress: {i}/{len(emails)}")

        db.commit()
        print(f"Import complete: {sync_status['new']} new, {sync_status['skipped']} skipped")
    except Exception as e:
        sync_status["error"] = str(e)
        db.rollback()
    finally:
        db.close()
        sync_status["running"] = False
        sync_status["done"] = True


def _run_analysis(batch_size: int):
    """Analyzes emails that don't have analysis yet, in small batches."""
    global analyze_status

    db = SessionLocal()
    try:
        # Find emails without analysis
        unanalyzed = db.query(Email).outerjoin(EmailAnalysis).filter(
            EmailAnalysis.id == None
        ).all()

        analyze_status = {
            "running": True,
            "analyzed": 0,
            "remaining": len(unanalyzed),
            "total": len(unanalyzed),
            "done": False,
            "error": None
        }

        print(f"Starting analysis of {len(unanalyzed)} emails")

        for i, email_obj in enumerate(unanalyzed[:batch_size]):
            try:
                analysis_data = analyze_email(
                    subject=email_obj.subject,
                    sender=email_obj.sender_email,
                    body=email_obj.body_preview or ""
                )
                analysis = EmailAnalysis(
                    email_id           = email_obj.id,
                    summary            = analysis_data.get("summary", ""),
                    category           = analysis_data.get("category", "Work"),
                    priority           = analysis_data.get("priority", "Medium"),
                    action_needed      = analysis_data.get("action_needed", False),
                    action_description = analysis_data.get("action_description"),
                    sentiment          = analysis_data.get("sentiment", "Neutral"),
                    key_topics         = ",".join(analysis_data.get("key_topics", []))
                )
                db.add(analysis)
                analyze_status["analyzed"] += 1
                analyze_status["remaining"] -= 1

                if i % 10 == 0:
                    db.commit()
                    print(f"Analysis progress: {i}/{min(batch_size, len(unanalyzed))}")

            except Exception as e:
                print(f"Analysis failed for email {email_obj.id}: {e}")

        db.commit()
        print(f"Analysis batch complete: {analyze_status['analyzed']} analyzed")
    except Exception as e:
        analyze_status["error"] = str(e)
        db.rollback()
    finally:
        db.close()
        analyze_status["running"] = False
        analyze_status["done"] = True


@router.get("/hxsync")
async def sync_hxstore(
    limit: int = 3078,
    background_tasks: BackgroundTasks = BackgroundTasks()
):
    """Fast import of all emails from HxStore — no LLM, just saves to DB."""
    if sync_status["running"]:
        return {"status": "already_running", **sync_status}
    background_tasks.add_task(_run_import, limit)
    return {"status": "started", "limit": limit, "message": f"Importing up to {limit} emails. Check /emails/hxsync/status"}


@router.get("/hxsync/status")
async def hxsync_status():
    return {"import": sync_status, "analysis": analyze_status}


@router.get("/analyze")
async def analyze_batch(
    batch_size: int = 50,
    background_tasks: BackgroundTasks = BackgroundTasks()
):
    """Runs LLM analysis on unanalyzed emails in batches."""
    if analyze_status["running"]:
        return {"status": "already_running", **analyze_status}
    background_tasks.add_task(_run_analysis, batch_size)
    return {"status": "started", "batch_size": batch_size, "message": f"Analyzing {batch_size} emails. Check /emails/hxsync/status"}


@router.get("/sync")
async def sync_emails(
    folder: str = "inbox",
    limit: int = 50,
    db: Session = Depends(get_db)
):
    fetcher = get_fetcher()
    organizer = EmailOrganizer(db=db, fetcher=fetcher)
    return organizer.sync_emails(folder=folder, limit=limit)


@router.get("/")
async def get_emails(
    category: str = None,
    priority: str = None,
    folder: str = None,
    q: str = None,
    limit: int = 50,
    db: Session = Depends(get_db)
):
    query = db.query(Email).outerjoin(EmailAnalysis)
    if category:
        query = query.filter(EmailAnalysis.category == category)
    if priority:
        query = query.filter(EmailAnalysis.priority == priority)
    if folder:
        query = query.filter(Email.folder == folder)
    else:
        # Default: only show inbox, exclude auto-sorted folders
        query = query.filter(Email.folder == 'inbox')
    if q:
        search = f'%{q}%'
        query = query.filter(
            Email.subject.ilike(search) |
            Email.sender_email.ilike(search) |
            Email.sender_name.ilike(search) |
            Email.body_preview.ilike(search)
        )
    emails = query.order_by(Email.received_at.desc()).limit(limit).all()
    return [
        {
            "id":                 e.id,
            "subject":            e.subject,
            "sender_email":       e.sender_email,
            "sender_name":        e.sender_name,
            "received_at":        e.received_at,
            "is_read":            e.is_read,
            "has_attachments":    e.has_attachments,
            "folder":             e.folder,
            "summary":            e.analysis.summary            if e.analysis else None,
            "category":           e.analysis.category           if e.analysis else None,
            "priority":           e.analysis.priority           if e.analysis else None,
            "action_needed":      e.analysis.action_needed      if e.analysis else None,
            "action_description": e.analysis.action_description if e.analysis else None,
            "sentiment":          e.analysis.sentiment          if e.analysis else None,
            "key_topics":         e.analysis.key_topics.split(",") if e.analysis and e.analysis.key_topics else []
        }
        for e in emails
    ]




@router.get("/threads")
async def get_threads(
    folder: str = None,
    category: str = None,
    q: str = None,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """
    Returns emails grouped by thread (normalized subject).
    Each thread shows the latest email + count of emails in thread.
    """
    from sqlalchemy import func
    import re

    def normalize_subject(subject: str) -> str:
        if not subject:
            return ""
        s = subject.strip()
        # Strip common prefixes repeatedly
        prefixes = ["re:", "fw:", "fwd:", "re :", "[external]", "external email --"]
        changed = True
        while changed:
            changed = False
            lower = s.lower()
            for p in prefixes:
                if lower.startswith(p):
                    s = s[len(p):].strip()
                    lower = s.lower()
                    changed = True
        return s

    # Get all emails with optional filters
    query = db.query(Email).outerjoin(EmailAnalysis)

    if folder:
        query = query.filter(Email.folder == folder)
    elif not category and not q:
        query = query.filter(Email.folder == "inbox")

    if category:
        query = query.filter(EmailAnalysis.category == category)
    if q:
        search = f"%{q}%"
        query = query.filter(
            Email.subject.ilike(search) |
            Email.sender_email.ilike(search) |
            Email.body_preview.ilike(search)
        )

    all_emails = query.order_by(Email.received_at.desc()).all()

    # Group by normalized subject
    threads = {}
    for email in all_emails:
        key = normalize_subject(email.subject or "").lower()[:80]
        if key not in threads:
            threads[key] = {
                "thread_subject": normalize_subject(email.subject or ""),
                "emails": [],
                "latest_date": email.received_at,
                "count": 0,
                "has_unread": False,
                "has_action": False,
                "priority": "Low",
            }
        t = threads[key]
        t["emails"].append(email)
        t["count"] += 1
        if not email.is_read:
            t["has_unread"] = True
        if email.analysis:
            if email.analysis.action_needed:
                t["has_action"] = True
            if email.analysis.priority == "High":
                t["priority"] = "High"
            elif email.analysis.priority == "Medium" and t["priority"] != "High":
                t["priority"] = "Medium"

    # Sort threads by latest date, return top N
    sorted_threads = sorted(
        threads.values(),
        key=lambda t: t["latest_date"] or "",
        reverse=True
    )[:limit]

    # Format response — latest email per thread + count
    result = []
    for t in sorted_threads:
        latest = t["emails"][0]  # already sorted desc
        senders = list(dict.fromkeys(
            e.sender_name or e.sender_email
            for e in t["emails"]
            if e.sender_email
        ))[:3]
        result.append({
            "thread_subject": t["thread_subject"],
            "count":          t["count"],
            "latest_date":    latest.received_at,
            "latest_id":      latest.id,
            "sender_email":   latest.sender_email,
            "sender_name":    latest.sender_name,
            "senders":        senders,
            "has_unread":     t["has_unread"],
            "has_action":     t["has_action"],
            "priority":       t["priority"],
            "folder":         latest.folder,
            "summary":        latest.analysis.summary if latest.analysis else None,
            "category":       latest.analysis.category if latest.analysis else None,
        })

    return result
@router.get("/stats/summary")
async def get_stats(db: Session = Depends(get_db)):
    total      = db.query(Email).count()
    unread     = db.query(Email).filter(Email.is_read == False).count()
    high_prio  = db.query(EmailAnalysis).filter(EmailAnalysis.priority == "High").count()
    action_req = db.query(EmailAnalysis).filter(EmailAnalysis.action_needed == True).count()
    categories = {}
    for cat in ["Work", "Meeting", "Action Required", "Notification", "Junk"]:
        categories[cat] = db.query(EmailAnalysis).filter(EmailAnalysis.category == cat).count()
    return {
        "total":           total,
        "unread":          unread,
        "high_priority":   high_prio,
        "action_required": action_req,
        "by_category":     categories
    }


@router.get("/{email_id}")
async def get_email(email_id: int, db: Session = Depends(get_db)):
    em = db.query(Email).filter(Email.id == email_id).first()
    if not em:
        raise HTTPException(status_code=404, detail="Email not found")
    return {
        "id":                 em.id,
        "subject":            em.subject,
        "sender_email":       em.sender_email,
        "sender_name":        em.sender_name,
        "received_at":        em.received_at,
        "body_full":          em.body_full,
        "is_read":            em.is_read,
        "has_attachments":    em.has_attachments,
        "summary":            em.analysis.summary            if em.analysis else None,
        "category":           em.analysis.category           if em.analysis else None,
        "priority":           em.analysis.priority           if em.analysis else None,
        "action_needed":      em.analysis.action_needed      if em.analysis else None,
        "action_description": em.analysis.action_description if em.analysis else None,
        "sentiment":          em.analysis.sentiment          if em.analysis else None,
        "key_topics":         em.analysis.key_topics.split(",") if em.analysis and em.analysis.key_topics else []
    }

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.database import init_db

# ============================================================
# Hermes - AI Email Organizer
# FastAPI Backend Entry Point
# ============================================================

app = FastAPI(
    title="Hermes",
    description="AI powered email organizer — named after the Greek messenger god",
    version="1.0.0"
)

# ------------------------------------------------------------
# CORS - Allow React frontend to talk to the backend
# ------------------------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],  # Vite default port
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ------------------------------------------------------------
# Startup Event - Initialize database on app start
# ------------------------------------------------------------
@app.on_event("startup")
async def startup_event():
    print("Starting Hermes...")
    init_db()
    # Pre-load semantic search embeddings into memory
    try:
        from backend.database import SessionLocal
        from backend.semantic_search import load_embeddings_from_db
        db = SessionLocal()
        load_embeddings_from_db(db)
        db.close()
    except Exception as e:
        print(f"Embedding preload skipped: {e}")

    # Auto-sync HxStore on startup in background
    import threading
    def _startup_sync():
        try:
            print("Auto-sync: checking HxStore for new emails...")
            from backend.hxstore_importer import fetch_emails, crack_hxstore
            from backend.database import SessionLocal
            from backend.models.email_models import Email
            from backend.folder_rules import apply_folder_rules
            import sqlalchemy.exc

            # Re-crack HxStore, then fetch only last 7 days
            crack_hxstore()
            emails = fetch_emails(limit=500, since_days=7)
            print(f'Auto-sync: found {len(emails)} emails from last 7 days')

            db = SessionLocal()
            new_count = 0
            skip_count = 0
            try:
                for email_data in emails:
                    existing = db.query(Email).filter(
                        Email.outlook_id == email_data["outlook_id"]
                    ).first()
                    if existing:
                        skip_count += 1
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
                            folder          = apply_folder_rules(
                                email_data["subject"],
                                email_data["sender_email"],
                                email_data["sender_name"]
                            )
                        )
                        db.add(email_obj)
                        db.flush()
                        new_count += 1
                    except Exception:
                        db.rollback()
                        skip_count += 1
                        continue
                db.commit()
                print(f"Auto-sync complete: {new_count} new, {skip_count} skipped")
            finally:
                db.close()
        except Exception as e:
            print(f"Auto-sync failed: {e}")

    sync_thread = threading.Thread(target=_startup_sync, daemon=True)
    sync_thread.start()
    print("Hermes is ready!")

# ------------------------------------------------------------
# Health Check
# ------------------------------------------------------------
@app.get("/")
async def root():
    return {
        "app": "Hermes",
        "status": "running",
        "description": "AI Email Organizer",
        "symbol": "Talaria - Winged Sandals of Hermes"
    }

@app.get("/health")
async def health_check():
    return {"status": "healthy"}

# ------------------------------------------------------------
# Routers
# ------------------------------------------------------------
from backend.routers import emails, auth, analysis, auth_google, agents
from backend.routers import search
app.include_router(auth.router,     prefix="/auth",     tags=["Authentication"])
app.include_router(emails.router,   prefix="/emails",   tags=["Emails"])
app.include_router(analysis.router, prefix="/analysis", tags=["Analysis"])
app.include_router(search.router,   prefix="/search",   tags=["Search"])
app.include_router(auth_google.router, prefix="/auth/google", tags=["Google Auth"])
app.include_router(agents.router,      prefix="/agents",       tags=["Agents"])
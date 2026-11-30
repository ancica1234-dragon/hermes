from sqlalchemy.orm import Session
from backend.models.email_models import Email, EmailAnalysis, Sender
from backend.email_fetcher import EmailFetcher
from backend.llm_pipeline import analyze_email
from datetime import datetime

# ============================================================
# Hermes - Email Organizer
# Orchestrates fetching, analyzing and organizing emails
# ============================================================


class EmailOrganizer:
    """
    The core organizer that ties everything together.
    Fetches emails, runs them through the LLM pipeline,
    saves results and organizes the inbox.
    """

    def __init__(self, db: Session, fetcher: EmailFetcher):
        self.db      = db
        self.fetcher = fetcher

    def sync_emails(self, folder: str = "inbox", limit: int = 50) -> dict:
        """
        Main sync function:
        1. Fetch emails from Outlook
        2. Save new emails to database
        3. Run LLM analysis on each new email
        4. Update sender importance scores
        Returns a summary of what was processed.
        """
        print(f"Syncing {limit} emails from {folder}...")

        # Step 1 - Fetch emails from Outlook
        raw_emails = self.fetcher.fetch_emails(folder=folder, limit=limit)
        print(f"Fetched {len(raw_emails)} emails from Outlook")

        new_count      = 0
        analyzed_count = 0
        skipped_count  = 0

        for raw in raw_emails:
            # Step 2 - Check if email already exists in DB
            existing = self.db.query(Email).filter(
                Email.outlook_id == raw["outlook_id"]
            ).first()

            if existing:
                skipped_count += 1
                continue

            # Step 3 - Save new email to database
            email = Email(
                outlook_id      = raw["outlook_id"],
                subject         = raw["subject"],
                sender_email    = raw["sender_email"],
                sender_name     = raw["sender_name"],
                received_at     = raw["received_at"],
                body_preview    = raw["body_preview"],
                body_full       = raw["body_full"],
                is_read         = raw["is_read"],
                has_attachments = raw["has_attachments"],
                folder          = raw["folder"]
            )
            self.db.add(email)
            self.db.flush()  # Get the ID without committing
            new_count += 1

            # Step 4 - Run LLM analysis
            print(f"Analyzing: {raw['subject']}...")
            analysis_result = analyze_email(
                subject = raw["subject"],
                sender  = raw["sender_email"],
                body    = raw["body_preview"]  # Use preview to save tokens
            )

            # Step 5 - Save analysis results
            analysis = EmailAnalysis(
                email_id           = email.id,
                summary            = analysis_result.get("summary"),
                category           = analysis_result.get("category"),
                priority           = analysis_result.get("priority"),
                action_needed      = analysis_result.get("action_needed", False),
                action_description = analysis_result.get("action_description"),
                sentiment          = analysis_result.get("sentiment"),
                key_topics         = ",".join(analysis_result.get("key_topics", [])),
                llm_model          = analysis_result.get("llm_model")
            )
            self.db.add(analysis)
            analyzed_count += 1

            # Step 6 - Update sender importance
            self._update_sender(raw["sender_email"], raw["sender_name"], raw["received_at"])

        self.db.commit()
        print(f"Sync complete: {new_count} new, {analyzed_count} analyzed, {skipped_count} skipped")

        return {
            "new":      new_count,
            "analyzed": analyzed_count,
            "skipped":  skipped_count,
            "total":    len(raw_emails)
        }

    def _update_sender(self, email: str, name: str, received_at: datetime):
        """
        Updates or creates a sender record.
        Increments email count and updates last email date.
        """
        sender = self.db.query(Sender).filter(Sender.email == email).first()

        if sender:
            sender.email_count  += 1
            sender.last_email_at = received_at
            # Slightly increase importance score with each email (max 1.0)
            sender.importance_score = min(1.0, sender.importance_score + 0.01)
        else:
            sender = Sender(
                email            = email,
                name             = name,
                email_count      = 1,
                last_email_at    = received_at,
                importance_score = 0.5
            )
            self.db.add(sender)

    def get_emails_by_category(self, category: str) -> list:
        """
        Returns all emails filtered by category.
        """
        return self.db.query(Email).join(EmailAnalysis).filter(
            EmailAnalysis.category == category
        ).order_by(Email.received_at.desc()).all()

    def get_high_priority_emails(self) -> list:
        """
        Returns all high priority emails.
        """
        return self.db.query(Email).join(EmailAnalysis).filter(
            EmailAnalysis.priority == "High"
        ).order_by(Email.received_at.desc()).all()

    def get_action_required_emails(self) -> list:
        """
        Returns all emails that need action.
        """
        return self.db.query(Email).join(EmailAnalysis).filter(
            EmailAnalysis.action_needed == True
        ).order_by(Email.received_at.desc()).all()
# ============================================================
# Hermes - Folder Rules Engine
# Automatically assigns emails to folders based on rules.
# Rules are checked in order — first match wins.
# ============================================================

FOLDER_RULES = [
    # JIRA — from atlasrv01@saic.com OR subject contains JIRA
    {
        "folder":  "JIRA",
        "match":   lambda subject, sender_email, sender_name: (
            sender_email.lower() == "atlasrv01@saic.com"
            or "jira" in subject.lower()
            or "[jira" in subject.lower()
        )
    },
    # AutoTest — from Leeroy Jenkins / noreply@its.navy
    {
        "folder":  "AutoTest",
        "match":   lambda subject, sender_email, sender_name: (
            sender_email.lower() == "noreply@its.navy"
            or "leeroy jenkins" in sender_name.lower()
        )
    },
    # GitLab — from GitLab or gitlab.apps.factory
    {
        "folder":  "GitLab",
        "match":   lambda subject, sender_email, sender_name: (
            sender_email.lower() == "gitlab@gitlab.com"
            or "gitlab" in sender_name.lower()
            or "gitlab.apps.factory" in sender_email.lower()
            or "gitlab" in sender_email.lower()
        )
    },
    # Confluence — AS2 Confluence or Confluence in subject or sender name
    {
        "folder":  "Confluence",
        "match":   lambda subject, sender_email, sender_name: (
            "confluence" in subject.lower()
            or "confluence" in sender_name.lower()
            or "as2 confluence" in subject.lower()
        )
    },
]


def apply_folder_rules(subject: str, sender_email: str, sender_name: str) -> str:
    """
    Applies folder rules to an email.
    Returns the folder name — defaults to 'inbox' if no rule matches.
    """
    subject      = subject      or ""
    sender_email = sender_email or ""
    sender_name  = sender_name  or ""

    for rule in FOLDER_RULES:
        try:
            if rule["match"](subject, sender_email, sender_name):
                return rule["folder"]
        except Exception:
            continue

    return "inbox"

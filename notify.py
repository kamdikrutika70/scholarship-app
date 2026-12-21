from email.message import EmailMessage
from email.utils import formataddr
import re
import smtplib
import ssl

SENDER_DISPLAY_NAME = "Scholarship Readiness System"
EMAIL_PATTERN = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")


def is_valid_email(email: str) -> bool:
    """Return True if the email string matches a standard user@domain.tld format."""
    return bool(EMAIL_PATTERN.match(email.strip()))


def build_reminder_message(
    recipient_email: str,
    sender_email: str,
    scheme_name: str,
    deadline: str | None,
    days_left: int | None,
    pending_docs: list[str],
) -> EmailMessage:
    """Create a plain-text scholarship reminder email message with no sensitive PII."""
    if not deadline:
        date_block = "Deadline: Deadline not announced yet - check the official portal\n"
    else:
        date_block = f"Deadline: {deadline}\n"
        if days_left is not None:
            days_text = f"{days_left} day(s)" if days_left >= 0 else "Deadline passed"
            date_block += f"Days left: {days_text}\n"

    if pending_docs:
        pending_lines = "\n".join(f"- {doc}" for doc in pending_docs)
        docs_section = f"Pending documents:\n{pending_lines}"
    else:
        docs_section = "Document status: All documents ready"

    body = (
        "Hello,\n\n"
        "Here is your scholarship application reminder:\n\n"
        f"Scheme: {scheme_name}\n"
        f"{date_block}\n"
        f"{docs_section}\n\n"
        "Please complete any pending documents before the deadline.\n\n"
        "---\n"
        "This is an automated reminder from Scholarship Readiness System.\n"
        "Please verify all scheme details, deadlines, and required documents on the official portal before applying.\n"
    )

    msg = EmailMessage()
    msg["Subject"] = f"Scholarship Reminder: {scheme_name}"
    msg["From"] = formataddr((SENDER_DISPLAY_NAME, sender_email))
    msg["To"] = recipient_email
    msg.set_content(body)
    return msg


def send_reminder(
    recipient_email: str,
    scheme_name: str,
    deadline: str | None,
    days_left: int | None,
    pending_docs: list[str],
    sender_email: str,
    app_password: str,
) -> tuple[bool, str]:
    """Send a reminder email via Gmail SMTP and return (ok, status_code)."""
    clean_recipient = recipient_email.strip()
    if not is_valid_email(clean_recipient):
        return False, "INVALID_RECIPIENT"

    if not sender_email or not app_password:
        return False, "MISSING_SECRETS"

    msg = build_reminder_message(
        recipient_email=clean_recipient,
        sender_email=sender_email,
        scheme_name=scheme_name,
        deadline=deadline,
        days_left=days_left,
        pending_docs=pending_docs,
    )

    context = ssl.create_default_context()
    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=20, context=context) as server:
            server.login(sender_email, app_password)
            server.send_message(msg)
        return True, "SENT"
    except smtplib.SMTPAuthenticationError:
        return False, "AUTH_FAILED"
    except (smtplib.SMTPException, OSError):
        return False, "SEND_FAILED"

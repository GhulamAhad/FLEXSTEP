import logging, smtplib
from email.message import EmailMessage
from utils import config

def send_email(to: str, subject: str, body: str) -> None:
    """Sends via SMTP when SMTP_HOST is set; otherwise logs the message (development)."""
    if not config.SMTP_HOST:
        logging.getLogger("uvicorn.error").warning("EMAIL (SMTP not configured) to=%s | %s\n%s", to, subject, body)
        return
    msg = EmailMessage(); msg["From"], msg["To"], msg["Subject"] = config.MAIL_FROM, to, subject; msg.set_content(body)
    try:
        with smtplib.SMTP(config.SMTP_HOST, config.SMTP_PORT, timeout=10) as s:
            s.starttls()
            if config.SMTP_USER: s.login(config.SMTP_USER, config.SMTP_PASSWORD)
            s.send_message(msg)
    except Exception:
        logging.exception("Failed to send email to %s", to)

"""
Sends the requested deck to the visitor's email via Gmail SMTP.

The deck is attached AND a download link is included in the body — so even if the
attachment is stripped by a strict mail server, the recipient can still get it.

Setup (one time): the Gmail account needs 2-Step Verification on, then generate a
16-character "App password" and use that as SMTP_PASSWORD (see the setup guide).
"""
import smtplib
from email.message import EmailMessage
from email.utils import formataddr

from flask import current_app

import storage


def send_deck_email(to_email, to_name, brand):
    """
    brand is a Brand model instance. Returns (ok: bool, message: str).
    """
    cfg = current_app.config
    smtp_user = cfg.get("SMTP_USER")
    smtp_pass = cfg.get("SMTP_PASSWORD")

    if not smtp_user or not smtp_pass:
        return False, "Email is not configured (SMTP_USER / SMTP_PASSWORD missing)."

    if not brand.deck_url:
        return False, f"No deck has been uploaded for {brand.name} yet."

    msg = EmailMessage()
    msg["Subject"] = f"Your requested deck — {brand.name}"
    msg["From"] = formataddr((cfg.get("FROM_NAME", "Litensity"), smtp_user))
    msg["To"] = formataddr((to_name, to_email))

    text_body = (
        f"Hi {to_name},\n\n"
        f"Thank you for your interest in {brand.name}.\n"
        f"Your deck is attached to this email. You can also download it here:\n"
        f"{brand.deck_url}\n\n"
        f"Warm regards,\n"
        f"{cfg.get('FROM_NAME', 'Litensity Foods & Beverages')}"
    )
    html_body = f"""\
    <div style="font-family:Arial,Helvetica,sans-serif;color:#1a1a1a;line-height:1.6">
      <p>Hi {to_name},</p>
      <p>Thank you for your interest in <strong>{brand.name}</strong>.</p>
      <p>Your deck is attached to this email. You can also
         <a href="{brand.deck_url}">download it here</a>.</p>
      <p>Warm regards,<br>{cfg.get('FROM_NAME', 'Litensity Foods &amp; Beverages')}</p>
    </div>
    """
    msg.set_content(text_body)
    msg.add_alternative(html_body, subtype="html")

    # attach the deck (downloaded from storage)
    try:
        data = storage.download_bytes(brand.deck_url)
        filename = brand.deck_filename or f"{brand.slug}-deck"
        # crude but effective content type by extension
        maintype, subtype = "application", "octet-stream"
        if filename.lower().endswith(".pdf"):
            maintype, subtype = "application", "pdf"
        elif filename.lower().endswith((".ppt", ".pptx")):
            maintype, subtype = "application", "vnd.ms-powerpoint"
        msg.add_attachment(data, maintype=maintype, subtype=subtype, filename=filename)
    except Exception as e:
        # Not fatal — the link in the body still works.
        current_app.logger.warning(f"Could not attach deck: {e}")

    try:
        with smtplib.SMTP(cfg["SMTP_HOST"], cfg["SMTP_PORT"]) as server:
            server.starttls()
            server.login(smtp_user, smtp_pass)
            server.send_message(msg)
        return True, "sent"
    except Exception as e:
        current_app.logger.error(f"Email send failed: {e}")
        return False, "We couldn't send the email right now. Please try again shortly."

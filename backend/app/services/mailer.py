import asyncio
import html
import logging
import smtplib
import ssl
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from app.core.config import settings

logger = logging.getLogger("cyberrange.mailer")


def _send_smtp_sync(to_email: str, subject: str, plain_body: str, html_body: str) -> bool:
    sender = (settings.GMAIL_USER or "").strip()
    app_password = (settings.GMAIL_APP_PASSWORD or "").strip().replace(" ", "")

    if not sender or not app_password or "YOUR_GMAIL" in sender or "YOUR_16_CHAR" in app_password:
        logger.warning(f"[Mailer Disabled] SMTP credentials not configured. Skipping email to {to_email}: {subject}")
        return False

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = f"{settings.ACADEMY_NAME} <{sender}>"
    msg["To"] = to_email

    msg.attach(MIMEText(plain_body, "plain", "utf-8"))
    msg.attach(MIMEText(html_body, "html", "utf-8"))

    context = ssl.create_default_context()
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, context=context, timeout=20) as server:
        server.login(sender, app_password)
        server.sendmail(sender, [to_email], msg.as_string())

    return True


async def send_email_async(to_email: str, subject: str, plain_body: str, html_body: str) -> bool:
    try:
        return await asyncio.to_thread(_send_smtp_sync, to_email, subject, plain_body, html_body)
    except Exception as exc:
        logger.error(f"[Mailer Error] Failed sending email to {to_email}: {exc}")
        return False


async def send_verification_email(to_email: str, full_name: str, verify_url: str, is_reissue: bool = False) -> bool:
    safe_name = html.escape(full_name or "Learner")
    subject = (
        f"Verify Your Email — {settings.ACADEMY_NAME}"
        if not is_reissue
        else f"Action Required: New Email Verification Link — {settings.ACADEMY_NAME}"
    )
    plain_body = (
        f"Hello {full_name or 'Learner'},\n\n"
        f"Please verify your email address for {settings.ACADEMY_NAME} to unlock official certificates and account recovery:\n"
        f"{verify_url}\n\n"
        f"This verification link expires in 24 hours.\n"
    )
    html_body = f"""
    <div style="font-family: Arial, Helvetica, sans-serif; max-width: 600px; margin: 0 auto; background: #0f172a; color: #f8fafc; border-radius: 14px; overflow: hidden; border: 1px solid #1e293b;">
      <div style="padding: 24px 28px; background: #020617; border-bottom: 1px solid #1e293b;">
        <div style="font-size: 12px; letter-spacing: 1.5px; text-transform: uppercase; color: #34d399; font-weight: bold;">
          {html.escape(settings.ACADEMY_NAME)}
        </div>
        <h2 style="margin: 6px 0 0; font-size: 20px; color: #ffffff;">Verify Your Student Email Address</h2>
      </div>
      <div style="padding: 28px; line-height: 1.6; font-size: 14px; color: #cbd5e1;">
        <p style="margin-top: 0;">Hello <strong style="color: #ffffff;">{safe_name}</strong>,</p>
        <p>
          You can start studying and launching labs immediately. To <strong style="color: #34d399;">unlock official downloadable certificates</strong> and enable self-service password recovery, please verify your email address below:
        </p>
        <div style="text-align: center; margin: 28px 0;">
          <a href="{verify_url}" style="display: inline-block; background: #10b981; color: #020617; font-weight: bold; text-decoration: none; padding: 13px 26px; border-radius: 10px; font-size: 14px;">
            Verify Email Address
          </a>
        </div>
        <p style="font-size: 12px; color: #94a3b8;">
          Or paste this link into your browser:<br/>
          <span style="color: #38bdf8; word-break: break-all;">{html.escape(verify_url)}</span>
        </p>
        <p style="font-size: 12px; color: #64748b; margin-bottom: 0;">
          This link is single-use and expires in 24 hours.
        </p>
      </div>
    </div>
    """
    return await send_email_async(to_email, subject, plain_body, html_body)


async def send_password_reset_email(to_email: str, full_name: str, reset_url: str) -> bool:
    safe_name = html.escape(full_name or "Learner")
    subject = f"Reset Your Password — {settings.ACADEMY_NAME}"
    plain_body = (
        f"Hello {full_name or 'Learner'},\n\n"
        f"We received a request to reset your {settings.ACADEMY_NAME} password.\n"
        f"Use the link below within 30 minutes to set a new password:\n"
        f"{reset_url}\n\n"
        f"If you did not request a password reset, please ignore this email.\n"
    )
    html_body = f"""
    <div style="font-family: Arial, Helvetica, sans-serif; max-width: 600px; margin: 0 auto; background: #0f172a; color: #f8fafc; border-radius: 14px; overflow: hidden; border: 1px solid #1e293b;">
      <div style="padding: 24px 28px; background: #020617; border-bottom: 1px solid #1e293b;">
        <div style="font-size: 12px; letter-spacing: 1.5px; text-transform: uppercase; color: #38bdf8; font-weight: bold;">
          {html.escape(settings.ACADEMY_NAME)} · Account Security
        </div>
        <h2 style="margin: 6px 0 0; font-size: 20px; color: #ffffff;">Password Reset Request</h2>
      </div>
      <div style="padding: 28px; line-height: 1.6; font-size: 14px; color: #cbd5e1;">
        <p style="margin-top: 0;">Hello <strong style="color: #ffffff;">{safe_name}</strong>,</p>
        <p>
          We received a request to reset the password for your verified account (<strong style="color: #ffffff;">{html.escape(to_email)}</strong>). Click the button below to choose a new password:
        </p>
        <div style="text-align: center; margin: 28px 0;">
          <a href="{reset_url}" style="display: inline-block; background: #38bdf8; color: #020617; font-weight: bold; text-decoration: none; padding: 13px 26px; border-radius: 10px; font-size: 14px;">
            Reset My Password
          </a>
        </div>
        <p style="font-size: 12px; color: #94a3b8;">
          Or paste this link into your browser:<br/>
          <span style="color: #38bdf8; word-break: break-all;">{html.escape(reset_url)}</span>
        </p>
        <p style="font-size: 12px; color: #64748b; margin-bottom: 0;">
          This link is single-use and expires in 30 minutes. Resetting your password will sign out any active sessions on other devices.
        </p>
      </div>
    </div>
    """
    return await send_email_async(to_email, subject, plain_body, html_body)

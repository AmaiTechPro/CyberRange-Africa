import asyncio
import html
import json
import logging
import os
import smtplib
import ssl
import urllib.request
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from app.core.config import settings

logger = logging.getLogger("cyberrange.mailer")


def _send_resend_sync(to_email: str, subject: str, plain_body: str, html_body: str, reply_to: str) -> bool:
    api_key = (os.getenv("RESEND_API_KEY") or "").strip()
    if not api_key or "YOUR_KEY" in api_key:
        return False

    from_addr = reply_to or "cyberrange-support@nexusproacademy.com"
    payload = {
        "from": f"{settings.ACADEMY_NAME} <{from_addr}>",
        "to": [to_email],
        "subject": subject,
        "text": plain_body,
        "html": html_body,
        "reply_to": from_addr,
    }
    req = urllib.request.Request(
        "https://api.resend.com/emails",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "User-Agent": "CyberRange-Mailer/1.0",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        if 200 <= resp.status < 300:
            return True
    return False


def _send_smtp_sync(to_email: str, subject: str, plain_body: str, html_body: str, reply_to: str = "cyberrange-support@nexusproacademy.com") -> bool:
    # Prefer Resend (verified nexusproacademy.com domain, zero @gmail.com shown)
    try:
        if _send_resend_sync(to_email, subject, plain_body, html_body, reply_to):
            return True
    except Exception as exc:
        logger.warning(f"[Mailer Resend Warning] Falling back to Gmail SMTP for {to_email}: {exc}")

    sender = (settings.GMAIL_USER or "").strip()
    app_password = (settings.GMAIL_APP_PASSWORD or "").strip().replace(" ", "")

    if not sender or not app_password or "YOUR_GMAIL" in sender or "YOUR_16_CHAR" in app_password:
        logger.warning(f"[Mailer Disabled] Neither Resend nor SMTP credentials configured. Skipping email to {to_email}: {subject}")
        return False

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = f"{settings.ACADEMY_NAME} <{sender}>"
    msg["To"] = to_email
    if reply_to:
        msg["Reply-To"] = reply_to

    msg.attach(MIMEText(plain_body, "plain", "utf-8"))
    msg.attach(MIMEText(html_body, "html", "utf-8"))

    context = ssl.create_default_context()
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, context=context, timeout=20) as server:
        server.login(sender, app_password)
        server.sendmail(sender, [to_email], msg.as_string())

    return True


async def send_email_async(to_email: str, subject: str, plain_body: str, html_body: str, reply_to: str = "cyberrange-support@nexusproacademy.com") -> bool:
    try:
        return await asyncio.to_thread(_send_smtp_sync, to_email, subject, plain_body, html_body, reply_to)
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
    return await send_email_async(to_email, subject, plain_body, html_body, reply_to="cyberrange-support@nexusproacademy.com")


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
    return await send_email_async(to_email, subject, plain_body, html_body, reply_to="cyberrange-support@nexusproacademy.com")


def _render_netacad_card(
    eyebrow: str,
    headline: str,
    greeting_name: str,
    personal_note: str,
    cta_label: str,
    cta_url: str,
    pricing_html: str = "",
    how_it_works_html: str = "",
    sub_note: str = "",
) -> str:
    safe_eyebrow = html.escape(eyebrow)
    safe_headline = html.escape(headline)
    safe_greeting = html.escape(greeting_name or "Learner")
    safe_note = html.escape(personal_note or "").replace("\n", "<br/>")
    safe_url = html.escape(cta_url)
    note_block = (
        f"""
        <div style="background:#f8fafc;border-left:4px solid #0b4f71;padding:14px 16px;margin:18px 0;border-radius:0 8px 8px 0;font-size:14px;color:#334155;line-height:1.55;">
          <div style="font-size:11px;font-weight:bold;text-transform:uppercase;letter-spacing:0.8px;color:#0b4f71;margin-bottom:6px;">Personal Note</div>
          {safe_note}
        </div>
        """
        if safe_note
        else ""
    )
    sub_block = f'<p style="font-size:12px;color:#64748b;margin:12px 0 0;">{html.escape(sub_note)}</p>' if sub_note else ""
    return f"""
    <div style="background:#f1f5f9;padding:24px 12px;font-family:Arial,Helvetica,sans-serif;">
      <div style="max-width:600px;margin:0 auto;background:#ffffff;border-radius:12px;overflow:hidden;border:1px solid #e2e8f0;">
        <div style="padding:20px 28px;border-bottom:1px solid #e2e8f0;background:#ffffff;">
          <div style="font-size:12px;font-weight:bold;letter-spacing:1.2px;text-transform:uppercase;color:#0b4f71;">{html.escape(settings.ACADEMY_NAME)}</div>
        </div>
        <div style="padding:28px;">
          <span style="display:inline-block;background:#e0f2fe;color:#0b4f71;font-size:11px;font-weight:bold;letter-spacing:0.8px;text-transform:uppercase;padding:4px 10px;border-radius:999px;">{safe_eyebrow}</span>
          <h1 style="margin:12px 0 10px;font-size:22px;line-height:1.3;color:#0f172a;">{safe_headline}</h1>
          <p style="margin:0 0 12px;font-size:14px;color:#334155;">Hello <strong>{safe_greeting}</strong>,</p>
          {note_block}
          {pricing_html}
          <div style="margin:24px 0;">
            <a href="{safe_url}" style="display:inline-block;background:#0b4f71;color:#ffffff;font-weight:bold;text-decoration:none;padding:13px 26px;border-radius:8px;font-size:14px;">{html.escape(cta_label)}</a>
          </div>
          {how_it_works_html}
          {sub_block}
          <p style="margin:20px 0 0;font-size:12px;color:#64748b;word-break:break-all;">
            Or copy and paste this link into your browser:<br/>
            <a href="{safe_url}" style="color:#0b4f71;">{safe_url}</a>
          </p>
        </div>
        <div style="background:#0b4f71;color:#e2e8f0;padding:18px 28px;font-size:12px;line-height:1.5;">
          <strong style="color:#ffffff;">{html.escape(settings.ACADEMY_NAME)}</strong> - Hands-On Cloud &amp; Cybersecurity Labs<br/>
          You received this email because you were invited to an active learning plan or cohort update.<br/>
          Questions? Reply to this email or contact <a href="mailto:cyberrange-support@nexusproacademy.com" style="color:#7dd3fc;">cyberrange-support@nexusproacademy.com</a>
        </div>
      </div>
    </div>
    """


async def send_paid_invite_email(
    to_email: str,
    full_name: str,
    subject: str,
    headline: str,
    personal_note: str,
    plan_name: str,
    original_price_label: str,
    final_price_label: str,
    discount_label: str,
    promo_code: str,
    checkout_url: str,
    featured_track: str = "",
) -> bool:
    greeting = full_name.strip() if full_name and full_name.strip() else "Learner"
    save_pill = (
        f'<span style="display:inline-block;background:#dcfce7;color:#166534;font-size:11px;font-weight:bold;padding:3px 8px;border-radius:999px;margin-left:8px;">SAVE {html.escape(discount_label)}</span>'
        if discount_label
        else ""
    )
    orig_strike = (
        f'<span style="text-decoration:line-through;color:#94a3b8;font-size:14px;margin-right:8px;">{html.escape(original_price_label)}</span>'
        if discount_label and original_price_label != final_price_label
        else ""
    )
    promo_line = (
        f'<div style="margin-top:8px;font-size:12px;color:#334155;">Promo code: <strong style="font-family:monospace;background:#e2e8f0;padding:2px 6px;border-radius:4px;">{html.escape(promo_code)}</strong></div>'
        if promo_code
        else ""
    )
    track_line = (
        f'<div style="font-size:12px;color:#0b4f71;font-weight:bold;margin-bottom:4px;">Featured Track: {html.escape(featured_track)}</div>'
        if featured_track
        else ""
    )
    pricing_html = f"""
    <div style="border:1px solid #cbd5e1;border-radius:10px;padding:16px 18px;margin:18px 0;background:#f8fafc;">
      {track_line}
      <div style="font-size:16px;font-weight:bold;color:#0f172a;">{html.escape(plan_name)}</div>
      <div style="margin-top:8px;">
        {orig_strike}
        <span style="font-size:22px;font-weight:bold;color:#0f172a;">{html.escape(final_price_label)}</span>
        {save_pill}
      </div>
      {promo_line}
    </div>
    """
    how_it_works_html = """
    <div style="border-top:1px solid #e2e8f0;padding-top:16px;margin-top:20px;">
      <div style="font-size:12px;font-weight:bold;text-transform:uppercase;letter-spacing:0.8px;color:#0f172a;margin-bottom:8px;">How It Works</div>
      <ol style="margin:0;padding-left:18px;font-size:13px;color:#334155;line-height:1.6;">
        <li>Click the button above - your invited plan and promo code load automatically.</li>
        <li>Confirm or edit your name and email address on the checkout screen.</li>
        <li>Complete checkout to unlock immediate lab access and track progress.</li>
      </ol>
    </div>
    """
    cta_label = "Claim Free Seat ->" if final_price_label.upper() in ("FREE", "KES 0", "$0") else f"Enroll Now - {final_price_label} ->"
    plain_body = (
        f"Hello {greeting},\n\n"
        f"{headline}\n"
        f"{personal_note}\n\n"
        f"Plan: {plan_name}\n"
        f"Price: {final_price_label}\n"
        + (f"Promo Code: {promo_code}\n" if promo_code else "")
        + f"\nContinue here: {checkout_url}\n"
    )
    html_body = _render_netacad_card(
        eyebrow="ENROLLMENT OPEN",
        headline=headline,
        greeting_name=greeting,
        personal_note=personal_note,
        cta_label=cta_label,
        cta_url=checkout_url,
        pricing_html=pricing_html,
        how_it_works_html=how_it_works_html,
    )
    return await send_email_async(to_email, subject, plain_body, html_body, reply_to="cyberrange-billing@nexusproacademy.com")


async def send_free_invite_email(
    to_email: str,
    full_name: str,
    subject: str,
    headline: str,
    personal_note: str,
    cta_url: str,
    featured_track: str = "",
) -> bool:
    greeting = full_name.strip() if full_name and full_name.strip() else "Learner"
    track_html = (
        f'<div style="border:1px solid #cbd5e1;border-radius:10px;padding:14px 16px;margin:16px 0;background:#f8fafc;font-size:14px;color:#0f172a;"><strong>Access Track:</strong> {html.escape(featured_track)}</div>'
        if featured_track
        else ""
    )
    how_it_works_html = """
    <div style="border-top:1px solid #e2e8f0;padding-top:16px;margin-top:20px;">
      <div style="font-size:12px;font-weight:bold;text-transform:uppercase;letter-spacing:0.8px;color:#0f172a;margin-bottom:8px;">How It Works</div>
      <ol style="margin:0;padding-left:18px;font-size:13px;color:#334155;line-height:1.6;">
        <li>Click the button above to open your direct access link.</li>
        <li>Sign in or complete your learner profile if prompted.</li>
        <li>Start launching your hands-on labs right away.</li>
      </ol>
    </div>
    """
    plain_body = f"Hello {greeting},\n\n{headline}\n{personal_note}\n\nOpen access link: {cta_url}\n"
    html_body = _render_netacad_card(
        eyebrow="DIRECT ACCESS",
        headline=headline,
        greeting_name=greeting,
        personal_note=personal_note,
        cta_label="Claim Free Seat ->",
        cta_url=cta_url,
        pricing_html=track_html,
        how_it_works_html=how_it_works_html,
    )
    return await send_email_async(to_email, subject, plain_body, html_body, reply_to="cyberrange-admissions@nexusproacademy.com")


async def send_announcement_email(
    to_email: str,
    full_name: str,
    subject: str,
    headline: str,
    message: str,
    cta_url: str,
    cta_label: str = "Open CyberRange ->",
) -> bool:
    greeting = full_name.strip() if full_name and full_name.strip() else "Learner"
    plain_body = f"Hello {greeting},\n\n{headline}\n{message}\n\n{cta_url}\n"
    html_body = _render_netacad_card(
        eyebrow="ANNOUNCEMENT",
        headline=headline,
        greeting_name=greeting,
        personal_note=message,
        cta_label=cta_label,
        cta_url=cta_url,
    )
    return await send_email_async(to_email, subject, plain_body, html_body, reply_to="cyberrange-info@nexusproacademy.com")

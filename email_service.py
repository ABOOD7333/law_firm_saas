"""
Email service module — LawSaaS
يقرأ إعدادات SMTP من متغيرات البيئة (.env)
يدعم إرسال رسائل التحقق (OTP)، إشعارات الفواتير، الجلسات، واشتراكات المنصة بشكل متزامن وغير متزامن.
"""
import smtplib
import os
import secrets
import hmac
import hashlib
import logging
import re
from html import escape
from email.utils import formataddr
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, timedelta
from typing import Optional
import asyncio

logger = logging.getLogger("law_firm.email")

# تحميل ملف .env
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

_EMAIL_LOCAL_RE = re.compile(r"^[A-Za-z0-9!#$%&'*+/=?^_`{|}~.-]+$")
_EMAIL_DOMAIN_LABEL_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?$")


def is_valid_email(value: str) -> bool:
    """Conservative validation for public account and mail recipient addresses."""
    if not isinstance(value, str) or not value or len(value) > 254 or value != value.strip():
        return False
    if any(ord(char) < 33 or ord(char) == 127 for char in value) or value.count("@") != 1:
        return False
    local, domain = value.rsplit("@", 1)
    if (not local or len(local) > 64 or local.startswith(".") or local.endswith(".")
            or ".." in local or not _EMAIL_LOCAL_RE.fullmatch(local)):
        return False
    try:
        ascii_domain = domain.encode("idna").decode("ascii")
    except (UnicodeError, AttributeError):
        return False
    if len(ascii_domain) > 253 or "." not in ascii_domain:
        return False
    labels = ascii_domain.split(".")
    return all(0 < len(label) <= 63 and _EMAIL_DOMAIN_LABEL_RE.fullmatch(label) for label in labels)


def _normalize_identifier(identifier: str) -> str:
    return str(identifier or "").strip().casefold()


def _otp_digest(identifier: str, purpose: str, code: str) -> str:
    # A six-digit OTP is easy to brute-force if only an ordinary hash is leaked.
    raw_key = os.getenv("OTP_HMAC_KEY", "").strip() or os.getenv("SECRET_KEY", "").strip()
    if raw_key.strip().lower().startswith(("change_me", "changeme", "your_secret", "secret_key")):
        raw_key = ""
    key = raw_key.encode("utf-8")
    if len(key) < 32:
        raise RuntimeError("OTP_HMAC_KEY or SECRET_KEY must contain at least 32 bytes")
    payload = f"{_normalize_identifier(identifier)}\0{purpose}\0{code}".encode("utf-8")
    return hmac.new(key, payload, hashlib.sha256).hexdigest()


def _load_smtp_config() -> dict:
    """
    يقرأ إعدادات SMTP من متغيرات البيئة أولاً (.env)
    """
    raw_password = os.getenv("SMTP_PASSWORD", "")
    # تنظيف المسافات من كلمة مرور تطبيقات جوجل (App Password)
    clean_password = raw_password.replace(" ", "") if raw_password else ""

    env_config = {
        "host":     os.getenv("SMTP_HOST", "smtp.gmail.com") or "smtp.gmail.com",
        "port":     int(os.getenv("SMTP_PORT", "587") or "587"),
        "username": os.getenv("SMTP_USERNAME", "").strip(),
        "password": clean_password,
        "sender":   os.getenv("SMTP_SENDER", "منصة وزيرك").strip() or "منصة وزيرك",
        "use_tls":  str(os.getenv("SMTP_USE_TLS", "true")).lower() in ("true", "1", "yes"),
    }

    return env_config


def send_email(to_email: str, subject: str, html_content: str, sender_name: Optional[str] = None) -> bool:
    """
    إرسال بريد إلكتروني حقيقي عبر SMTP بتنسيق HTML متكامل.
    """
    config = _load_smtp_config()
    username = config.get("username")
    password = config.get("password")

    if not username or not password:
        logger.error("SMTP credentials are not configured")
        return False
    if not is_valid_email(username):
        logger.error("SMTP sender address is invalid")
        return False

    if not is_valid_email(to_email):
        logger.warning("Refusing to send mail to an invalid address")
        return False

    display_name = str(sender_name or config.get("sender") or "منصة وزيرك")
    subject = str(subject or "")
    if any(char in display_name for char in "\r\n") or any(char in subject for char in "\r\n"):
        logger.warning("Refusing mail with invalid header characters")
        return False

    try:
        msg = MIMEMultipart("alternative")
        msg["From"] = formataddr((display_name, username))
        msg["To"] = to_email
        msg["Subject"] = subject
        msg.attach(MIMEText(html_content, "html", "utf-8"))

        host = config.get("host", "smtp.gmail.com")
        port = config.get("port", 587)

        with smtplib.SMTP(host, port, timeout=20) as server:
            server.ehlo()
            if config.get("use_tls"):
                server.starttls()
                server.ehlo()
            server.login(username, password)
            server.send_message(msg)

        logger.info("Email sent successfully")
        return True
    except Exception:
        logger.exception("Email delivery failed")
        return False


async def send_email_async(to_email: str, subject: str, html_content: str, sender_name: Optional[str] = None) -> bool:
    """
    إرسال بريد إلكتروني في الخلفية دون تعطيل استجابة الخادم (Non-blocking Asynchronous).
    """
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = asyncio.get_event_loop()

    return await loop.run_in_executor(None, send_email, to_email, subject, html_content, sender_name)


def generate_otp(length: int = 6) -> str:
    """يولد رمز OTP عشوائي من الأرقام."""
    if not 4 <= length <= 8:
        raise ValueError("OTP length must be between 4 and 8 digits")
    return f"{secrets.randbelow(10 ** length):0{length}d}"


def store_otp(identifier: str, code: str, ttl_minutes: int = 10, purpose: str = None, **kwargs):
    """Persist a purpose-bound OTP hash in the shared application database."""
    from database.database import SessionLocal
    from database.models import AuthOtpTokens

    normalized = _normalize_identifier(identifier)
    if not normalized or not purpose or len(str(purpose)) > 40:
        raise ValueError("OTP identifier and purpose are required")
    if not re.fullmatch(r"\d{4,8}", str(code)):
        raise ValueError("OTP must contain 4 to 8 digits")
    if ttl_minutes <= 0 or ttl_minutes > 60:
        raise ValueError("OTP TTL must be between 1 and 60 minutes")
    now = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
    expires = (datetime.utcnow() + timedelta(minutes=ttl_minutes)).strftime("%Y-%m-%d %H:%M:%S")
    digest = _otp_digest(normalized, purpose, str(code))
    db = SessionLocal()
    try:
        # Only one live token per identifier and purpose; old codes are invalidated.
        db.query(AuthOtpTokens).filter(
            AuthOtpTokens.identifier == normalized,
            AuthOtpTokens.purpose == purpose,
            AuthOtpTokens.consumed_at.is_(None),
        ).update({AuthOtpTokens.consumed_at: now}, synchronize_session=False)
        db.add(AuthOtpTokens(
            identifier=normalized,
            token_hash=digest,
            purpose=purpose,
            expires_at=expires,
            attempts=0,
        ))
        db.commit()
    except Exception:
        db.rollback()
        logger.exception("Could not persist OTP")
        raise
    finally:
        db.close()


def verify_otp(identifier: str, code: str, purpose: str = None, **kwargs) -> bool:
    """Verify and atomically consume a purpose-bound OTP stored in the database."""
    from database.database import SessionLocal
    from database.models import AuthOtpTokens

    normalized = _normalize_identifier(identifier)
    if not normalized or not purpose or not isinstance(code, str) or not re.fullmatch(r"\d{4,8}", code):
        return False
    now = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
    db = SessionLocal()
    try:
        entry = db.query(AuthOtpTokens).filter(
            AuthOtpTokens.identifier == normalized,
            AuthOtpTokens.purpose == purpose,
            AuthOtpTokens.consumed_at.is_(None),
            AuthOtpTokens.expires_at > now,
            AuthOtpTokens.attempts < 5,
        ).order_by(AuthOtpTokens.id.desc()).first()
        if entry is None:
            # Keep roughly similar work for missing identifiers without revealing a digest.
            hmac.compare_digest(_otp_digest(normalized, purpose, code), "0" * 64)
            return False

        candidate = _otp_digest(normalized, purpose, code)
        if hmac.compare_digest(entry.token_hash, candidate):
            updated = db.query(AuthOtpTokens).filter(
                AuthOtpTokens.id == entry.id,
                AuthOtpTokens.consumed_at.is_(None),
                AuthOtpTokens.expires_at > now,
                AuthOtpTokens.attempts < 5,
                AuthOtpTokens.token_hash == candidate,
            ).update({AuthOtpTokens.consumed_at: now}, synchronize_session=False)
            db.commit()
            return updated == 1

        from sqlalchemy import case
        db.query(AuthOtpTokens).filter(
            AuthOtpTokens.id == entry.id,
            AuthOtpTokens.consumed_at.is_(None),
            AuthOtpTokens.attempts < 5,
        ).update({
            AuthOtpTokens.attempts: AuthOtpTokens.attempts + 1,
            AuthOtpTokens.consumed_at: case(
                (AuthOtpTokens.attempts + 1 >= 5, now),
                else_=None,
            ),
        }, synchronize_session=False)
        db.commit()
        return False
    except Exception:
        db.rollback()
        logger.exception("OTP verification storage failure")
        return False
    finally:
        db.close()


def delete_otp(identifier: str, purpose: str) -> None:
    """Invalidate an OTP when delivery fails."""
    from database.database import SessionLocal
    from database.models import AuthOtpTokens

    db = SessionLocal()
    try:
        db.query(AuthOtpTokens).filter(
            AuthOtpTokens.identifier == _normalize_identifier(identifier),
            AuthOtpTokens.purpose == purpose,
            AuthOtpTokens.consumed_at.is_(None),
        ).update({AuthOtpTokens.consumed_at: datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")}, synchronize_session=False)
        db.commit()
    except Exception:
        db.rollback()
        logger.exception("Could not invalidate undelivered OTP")
    finally:
        db.close()


def cleanup_old_otp_records(older_than_hours: int = 24) -> None:
    """Remove consumed or expired OTP rows after a short retention period."""
    from database.database import SessionLocal
    from database.models import AuthOtpTokens
    from sqlalchemy import or_

    cutoff = (datetime.utcnow() - timedelta(hours=older_than_hours)).strftime("%Y-%m-%d %H:%M:%S")
    db = SessionLocal()
    try:
        db.query(AuthOtpTokens).filter(or_(
            AuthOtpTokens.expires_at < cutoff,
            AuthOtpTokens.consumed_at < cutoff,
        )).delete(synchronize_session=False)
        db.commit()
    except Exception:
        db.rollback()
        logger.exception("Could not clean expired OTP records")
    finally:
        db.close()


def send_otp_email(to_email: str, otp_code: str, purpose: str = "forgot_password") -> bool:
    """
    يرسل رمز OTP عبر البريد الإلكتروني.
    """
    if not is_valid_email(to_email) or not re.fullmatch(r"\d{4,8}", str(otp_code)):
        return False
    if purpose == "forgot_password":
        subject = "رمز استعادة كلمة المرور - منصة وزيرك"
        body_html = f"""
        <div dir="rtl" style="font-family: Arial, sans-serif; max-width: 500px; margin: auto; padding: 20px; background: #ffffff; border-radius: 12px; border: 1px solid #e2e8f0;">
            <h2 style="color: #0f172a; text-align: center;">🔐 استعادة كلمة المرور</h2>
            <p style="color: #334155; font-size: 15px;">مرحباً،</p>
            <p style="color: #334155; font-size: 15px;">تلقينا طلباً لاستعادة كلمة مرور حسابك في <strong>منصة وزيرك</strong>.</p>
            <div style="background: #eff6ff; border: 2px dashed #3b82f6; border-radius: 12px; padding: 18px; text-align: center; margin: 20px 0;">
                <span style="font-size: 32px; font-weight: bold; letter-spacing: 10px; color: #1d4ed8; font-family: monospace;">{otp_code}</span>
            </div>
            <p style="color: #64748b; font-size: 13px; text-align: center;">⏰ الرمز صالح لمدة <strong>10 دقائق</strong> فقط.</p>
            <hr style="border: none; border-top: 1px solid #e2e8f0; margin: 20px 0;">
            <p style="color: #94a3b8; font-size: 12px; text-align: center;">منصة وزيرك - نظام إدارة مكاتب المحاماة السحابي</p>
        </div>
        """
    elif purpose == "2fa":
        subject = "رمز التحقق الثنائي (2FA) - منصة وزيرك"
        body_html = f"""
        <div dir="rtl" style="font-family: Arial, sans-serif; max-width: 500px; margin: auto; padding: 20px; background: #ffffff; border-radius: 12px; border: 1px solid #e2e8f0;">
            <h2 style="color: #0f172a; text-align: center;">🔐 رمز التحقق الثنائي (2FA)</h2>
            <p style="color: #334155; font-size: 15px;">مرحباً،</p>
            <p style="color: #334155; font-size: 15px;">يرجى استخدام الرمز التالي لتأكيد الدخول إلى حسابك في <strong>منصة وزيرك</strong>:</p>
            <div style="background: #eff6ff; border: 2px dashed #3b82f6; border-radius: 12px; padding: 18px; text-align: center; margin: 20px 0;">
                <span style="font-size: 32px; font-weight: bold; letter-spacing: 10px; color: #1d4ed8; font-family: monospace;">{otp_code}</span>
            </div>
            <p style="color: #64748b; font-size: 13px; text-align: center;">⏰ صالح لمدة <strong>10 دقائق</strong> فقط.</p>
            <hr style="border: none; border-top: 1px solid #e2e8f0; margin: 20px 0;">
            <p style="color: #94a3b8; font-size: 12px; text-align: center;">منصة وزيرك - نظام إدارة مكاتب المحاماة السحابي</p>
        </div>
        """
    elif purpose == "register":
        subject = "تأكيد إنشاء حسابك - منصة وزيرك"
        body_html = f"""
        <div dir="rtl" style="font-family: Arial, sans-serif; max-width: 500px; margin: auto; padding: 20px; background: #ffffff; border-radius: 12px; border: 1px solid #e2e8f0;">
            <h2 style="color: #059669; text-align: center;">🎉 مرحباً بك في منصة وزيرك</h2>
            <p style="color: #334155; font-size: 15px;">شكراً لانضمامك! استخدم رمز التحقق التالي لتفعيل بريدك الإلكتروني:</p>
            <div style="background: #f0fdf4; border: 2px dashed #22c55e; border-radius: 12px; padding: 18px; text-align: center; margin: 20px 0;">
                <span style="font-size: 32px; font-weight: bold; letter-spacing: 10px; color: #15803d; font-family: monospace;">{otp_code}</span>
            </div>
            <p style="color: #64748b; font-size: 13px; text-align: center;">⏰ الرمز صالح لمدة <strong>10 دقائق</strong> فقط.</p>
            <hr style="border: none; border-top: 1px solid #e2e8f0; margin: 20px 0;">
            <p style="color: #94a3b8; font-size: 12px; text-align: center;">منصة وزيرك - نظام إدارة مكاتب المحاماة السحابي</p>
        </div>
        """

    else:
        logger.warning("Refusing OTP email for an unsupported purpose")
        return False
    return send_email(to_email, subject, body_html)


async def send_otp_email_async(to_email: str, otp_code: str, purpose: str = "forgot_password") -> bool:
    """Send OTP mail in the executor so SMTP latency does not block the event loop."""
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(None, send_otp_email, to_email, otp_code, purpose)


def build_subscription_confirmation_html(
    office_name: str,
    tier_name: str,
    end_date_str: str,
    note: str = "",
) -> str:
    """بناء قالب رسالة تأكيد تفعيل أو تجديد الاشتراك بهوية منصة وزيرك."""
    safe_office_name = escape(str(office_name or ""), quote=True)
    safe_tier_name = escape(str(tier_name or ""), quote=True)
    safe_end_date = escape(str(end_date_str or ""), quote=True)
    safe_note = escape(str(note or ""), quote=True)
    extra_note = f'<p style="color: #334155; font-size: 14px;">{safe_note}</p>' if safe_note else ""
    return f"""
    <div dir="rtl" style="font-family: Arial, sans-serif; max-width: 540px; margin: auto; padding: 24px; background: #ffffff; border-radius: 14px; border: 1px solid #e2e8f0;">
        <h2 style="color: #059669; text-align: center;">✅ تم تأكيد وتفعيل اشتراكك في منصة وزيرك</h2>
        <p style="color: #334155; font-size: 15px;">عزيزنا مشترك <strong>{safe_office_name}</strong>،</p>
        <p style="color: #334155; font-size: 15px;">تم تفعيل/تجديد باقتكم بنجاح: <strong style="color: #1d4ed8;">{safe_tier_name}</strong>.</p>
        {extra_note}
        <div style="background: #f0fdf4; border: 1px solid #bbf7d0; border-radius: 10px; padding: 14px; text-align: center; margin: 18px 0;">
            <span style="color: #166534; font-size: 15px;">تاريخ انتهاء الاشتراك: <strong>{safe_end_date}</strong></span>
        </div>
        <div style="text-align: center; margin: 18px 0;">
            <a href="https://waziruk.tech/dashboard" style="display: inline-block; background: #1d4ed8; color: #ffffff; text-decoration: none; padding: 10px 24px; border-radius: 8px; font-weight: bold;">الدخول إلى لوحة المكتب</a>
        </div>
        <hr style="border: none; border-top: 1px solid #e2e8f0; margin: 20px 0;">
        <p style="color: #94a3b8; font-size: 12px; text-align: center;">منصة وزيرك - نظام إدارة مكاتب المحاماة السحابي</p>
    </div>
    """

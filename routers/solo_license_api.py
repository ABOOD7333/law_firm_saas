"""Waziruk Solo Licensing API (/api/solo/v1).

Issues Ed25519-signed offline licenses for the standalone single-lawyer Android
app (`waziruk_solo`). All legal data stays locally encrypted on the device;
only account authentication, trial registration, and renewal requests touch
this router.
"""

from __future__ import annotations

import base64
import json
import os
import re
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy import func
from sqlalchemy.orm import Session

from core.security import hash_session_token, login_lockout_active, record_login_failure
from database.database import get_db
from database.models import (
    AccessProfiles,
    AppSettings,
    AuthSessions,
    LawOffices,
    PaymentRequest,
)
from routers.mobile_api import _hash_pin, _verify_pin

router = APIRouter(prefix="/api/solo/v1", tags=["Waziruk Solo Licensing"])

SOLO_APP_ID = "waziruk_solo"
_PRIV_KEY_SETTING = "solo_license_ed25519_private_key"
_DEFAULT_TRIAL_DAYS = 30
_DEFAULT_LICENSE_WINDOW_DAYS = 30


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode("ascii").rstrip("=")


def _load_signing_key(db: Session) -> Ed25519PrivateKey:
    """Load the Ed25519 private key from env var or AppSettings."""
    raw_b64 = os.getenv("SOLO_LICENSE_PRIVATE_KEY", "").strip()
    if raw_b64:
        seed = base64.b64decode(raw_b64)
        return Ed25519PrivateKey.from_private_bytes(seed)

    row = db.query(AppSettings).filter(AppSettings.setting_key == _PRIV_KEY_SETTING).first()
    if row and row.setting_value:
        seed = base64.b64decode(row.setting_value.strip())
        return Ed25519PrivateKey.from_private_bytes(seed)

    key = Ed25519PrivateKey.generate()
    raise RuntimeError(
        "SOLO_LICENSE_PRIVATE_KEY is not configured. Set it in environment or AppSettings."
    ) if os.getenv("APP_ENV", "").lower() == "production" else key


def _parse_iso_to_epoch(value: Optional[str]) -> Optional[int]:
    if not value:
        return None
    text = value.strip()
    if not text:
        return None
    for candidate in (text, text.replace("Z", "+00:00")):
        try:
            dt = datetime.fromisoformat(candidate)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return int(dt.timestamp())
        except ValueError:
            continue
    for fmt in ("%Y-%m-%d", "%Y-%m-%d %H:%M:%S"):
        try:
            dt = datetime.strptime(text[: len(fmt)], fmt).replace(tzinfo=timezone.utc)
            return int(dt.timestamp())
        except ValueError:
            continue
    return None


def _sign_license(
    db: Session,
    *,
    account_id: int,
    device_id: str,
    status: str,
    expires_at: int,
    server_time: int,
) -> str:
    payload = {
        "app_id": SOLO_APP_ID,
        "device_id": device_id,
        "account_id": int(account_id),
        "status": status,
        "server_time": int(server_time),
        "expires_at": int(expires_at),
    }
    payload_b64 = _b64url(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    key = _load_signing_key(db)
    signature = key.sign(payload_b64.encode("ascii"))
    return f"{payload_b64}.{_b64url(signature)}"


def _normalize_phone(phone: str) -> str:
    translated = phone.translate(str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789"))
    return re.sub(r"[\s\-()]+", "", translated.strip())


def _error(code: str, message: str, status_code: int = 400) -> JSONResponse:
    return JSONResponse(
        {"ok": False, "error_code": code, "message": message},
        status_code=status_code,
    )


class SoloLoginRequest(BaseModel):
    app_id: str = SOLO_APP_ID
    device_id: str
    phone: str
    password: str


class SoloRegisterRequest(BaseModel):
    app_id: str = SOLO_APP_ID
    device_id: str
    name: str
    shop: str
    phone: str
    password: str
    email: Optional[str] = None


class SoloRenewRequest(BaseModel):
    app_id: str = SOLO_APP_ID
    device_id: str
    token: str
    note: str = Field(default="")


@router.post("/login")
def solo_login(req: SoloLoginRequest, db: Session = Depends(get_db)):
    if req.app_id != SOLO_APP_ID:
        return _error("invalid_app", "معرّف التطبيق غير مدعوم.", 400)

    device_id = req.device_id.strip()
    if not device_id or device_id == "9774d56d682e549c":
        return _error("invalid_device", "معرّف الجهاز غير صالح.", 400)

    identifier = req.phone.strip()
    if not identifier or not req.password:
        return _error("missing_credentials", "أدخل رقم الهاتف/البريد الإلكتروني وكلمة المرور.", 400)

    lower_id = identifier.lower()
    norm_phone = _normalize_phone(identifier)

    user = (
        db.query(AccessProfiles)
        .filter(
            (func.lower(AccessProfiles.email) == lower_id)
            | (func.lower(AccessProfiles.username) == lower_id)
            | (AccessProfiles.phone == identifier)
            | (AccessProfiles.phone == norm_phone)
        )
        .first()
    )
    if not user or user.is_deleted == 1:
        return _error("invalid_credentials", "بيانات الدخول غير صحيحة.", 401)

    if login_lockout_active(user, db):
        return _error("account_locked", "تم قفل الحساب مؤقتاً بسبب كثرة المحاولات الفاشلة.", 429)

    if user.role == "موكل":
        return _error("forbidden_role", "هذا التطبيق مخصص لحسابات المحامين فقط.", 403)

    if not _verify_pin(req.password, user.access_pin_hash or ""):
        record_login_failure(user, db)
        return _error("invalid_credentials", "بيانات الدخول غير صحيحة.", 401)

    user.failed_attempts = 0
    user.locked_until = None

    now = datetime.now(timezone.utc)
    server_time = int(now.timestamp())

    if user.is_active == 0:
        status = "suspended"
        expires_at = server_time
    else:
        office = (
            db.query(LawOffices).filter(LawOffices.id == user.office_id).first()
            if user.office_id
            else None
        )
        if office and (office.is_active == 0 or office.is_deleted == 1):
            status = "suspended"
            expires_at = server_time
        else:
            sub_end = _parse_iso_to_epoch(office.subscription_end if office else None)
            if sub_end is None:
                expires_at = int((now + timedelta(days=_DEFAULT_LICENSE_WINDOW_DAYS)).timestamp())
                status = "active"
            elif sub_end > server_time:
                expires_at = sub_end
                status = "active"
            else:
                expires_at = sub_end
                status = "expired"

    # Issue a session token usable for renewal requests
    raw_token = secrets.token_urlsafe(32)
    session_expires = (now + timedelta(days=90)).strftime("%Y-%m-%d %H:%M:%S")
    db.add(
        AuthSessions(
            session_token=hash_session_token(raw_token),
            user_id=user.id,
            device_id=device_id,
            is_active=1,
            expires_at=session_expires,
        )
    )
    user.last_login_at = now.strftime("%Y-%m-%d %H:%M:%S")
    user.last_login_device = device_id
    db.commit()

    license_str = _sign_license(
        db,
        account_id=user.id,
        device_id=device_id,
        status=status,
        expires_at=expires_at,
        server_time=server_time,
    )

    return {
        "ok": True,
        "status": status,
        "token": raw_token,
        "license": license_str,
        "user": {
            "id": user.id,
            "name": user.name,
            "email": user.email,
            "phone": user.phone,
            "office_id": user.office_id,
        },
    }


@router.post("/register")
def solo_register(req: SoloRegisterRequest, db: Session = Depends(get_db)):
    if req.app_id != SOLO_APP_ID:
        return _error("invalid_app", "معرّف التطبيق غير مدعوم.", 400)

    name = req.name.strip()
    office_name = req.shop.strip()
    phone = _normalize_phone(req.phone)
    password = req.password

    if not name or not office_name or not phone:
        return _error("missing_fields", "يرجى تعبئة الاسم واسم المكتب ورقم الهاتف.", 400)
    if len(password) < 8:
        return _error("weak_password", "كلمة المرور يجب أن تكون 8 أحرف على الأقل.", 400)

    digits_only = re.sub(r"\D+", "", phone)
    if len(digits_only) < 7:
        return _error("invalid_phone", "رقم الهاتف غير صالح.", 400)

    email = (req.email or f"solo_{digits_only}@waziruk.tech").strip().lower()

    existing_phone = db.query(AccessProfiles).filter(AccessProfiles.phone == phone).first()
    if existing_phone:
        return _error("phone_exists", "رقم الهاتف مسجل بالفعل في منصة وزيرك.", 409)

    existing_email = (
        db.query(AccessProfiles).filter(func.lower(AccessProfiles.email) == email).first()
    )
    if existing_email:
        return _error("email_exists", "البريد الإلكتروني مسجل بالفعل في منصة وزيرك.", 409)

    now = datetime.now(timezone.utc)
    trial_end = (now + timedelta(days=_DEFAULT_TRIAL_DAYS)).strftime("%Y-%m-%d %H:%M:%S")

    office = LawOffices(
        name=office_name,
        status_key="active",
        subscription_plan="trial",
        subscription_end=trial_end,
        is_active=1,
        is_deleted=0,
    )
    db.add(office)
    db.flush()

    user = AccessProfiles(
        name=name,
        phone=phone,
        email=email,
        username=email,
        email_verified=1,
        state="active",
        role="محامي",
        is_active=1,
        is_deleted=0,
        can_view_all_cases=1,
        office_id=office.id,
        device_fingerprint=req.device_id.strip(),
        access_pin_hash=_hash_pin(password),
    )
    db.add(user)
    db.flush()

    office.owner_user_id = user.id
    db.commit()

    return {
        "ok": True,
        "status": "active",
        "message": "تم إنشاء حسابك وتفعيل الفترة التجريبية (30 يوماً). يمكنك تسجيل الدخول الآن.",
        "account_id": user.id,
        "office_id": office.id,
        "trial_ends_at": trial_end,
    }


@router.post("/renew")
def solo_renew(req: SoloRenewRequest, db: Session = Depends(get_db)):
    if req.app_id != SOLO_APP_ID:
        return _error("invalid_app", "معرّف التطبيق غير مدعوم.", 400)

    token_hash = hash_session_token(req.token.strip())
    session = (
        db.query(AuthSessions)
        .filter(AuthSessions.session_token == token_hash, AuthSessions.is_active == 1)
        .first()
    )
    if not session:
        return _error("unauthorized", "الجلسة غير صالحة. سجّل الدخول لإرسال طلب التجديد.", 401)

    user = db.query(AccessProfiles).filter(AccessProfiles.id == session.user_id).first()
    if not user or not user.office_id:
        return _error("account_not_found", "تعذر العثور على حساب المكتب المرتبط.", 404)

    payment = PaymentRequest(
        office_id=user.office_id,
        user_id=user.id,
        plan="solo_yearly",
        status="pending",
        admin_notes=(req.note or "طلب تجديد ترخيص وزيرك للمحامي الفردي (waziruk_solo)").strip(),
    )
    db.add(payment)
    db.commit()

    return {
        "ok": True,
        "message": "تم إرسال طلب التجديد لإدارة منصة وزيرك بنجاح.",
        "request_id": payment.id,
    }

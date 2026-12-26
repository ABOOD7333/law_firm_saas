"""Waziruk Solo Standalone Licensing & Update API (/api/solo/v1).

Manages the isolated 4th tier ("المحامي المستقل", $24.99/month) for the local
Android app `waziruk_solo`. All legal data stays locally encrypted on device.
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import secrets
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from fastapi import APIRouter, Depends, Request
from fastapi.responses import FileResponse, JSONResponse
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
    SoloAppRelease,
    SoloAppSubscriber,
    SoloRenewalRequest,
)
from routers.mobile_api import _hash_pin, _verify_pin

router = APIRouter(prefix="/api/solo/v1", tags=["Waziruk Solo Licensing"])

SOLO_APP_ID = "waziruk_solo"
SOLO_RELEASES_DIR = Path("private_uploads/solo_releases")
_PRIV_KEY_SETTING = "solo_license_ed25519_private_key"
_SESSION_PREFIX = "solo:"


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode("ascii").rstrip("=")


def _load_signing_key(db: Session) -> Ed25519PrivateKey:
    raw_b64 = os.getenv("SOLO_LICENSE_PRIVATE_KEY", "").strip()
    if raw_b64:
        return Ed25519PrivateKey.from_private_bytes(base64.b64decode(raw_b64))

    row = db.query(AppSettings).filter(AppSettings.setting_key == _PRIV_KEY_SETTING).first()
    if row and row.setting_value:
        return Ed25519PrivateKey.from_private_bytes(base64.b64decode(row.setting_value.strip()))

    if os.getenv("APP_ENV", "").lower() == "production":
        raise RuntimeError("SOLO_LICENSE_PRIVATE_KEY is not configured.")
    return Ed25519PrivateKey.generate()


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
    signature = _load_signing_key(db).sign(payload_b64.encode("ascii"))
    return f"{payload_b64}.{_b64url(signature)}"


def _normalize_phone(phone: str) -> str:
    translated = phone.translate(str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789"))
    return re.sub(r"[\s\-()]+", "", translated.strip())


def _error(code: str, message: str, status_code: int = 400) -> JSONResponse:
    return JSONResponse(
        {"ok": False, "error_code": code, "message": message},
        status_code=status_code,
    )


def _latest_release_payload(db: Session, request: Optional[Request] = None) -> Optional[dict]:
    rel = (
        db.query(SoloAppRelease)
        .filter(SoloAppRelease.is_latest == 1)
        .order_by(SoloAppRelease.version_code.desc(), SoloAppRelease.id.desc())
        .first()
    )
    if not rel:
        return None
    base = "https://waziruk.tech"
    if request is not None:
        host = (request.headers.get("x-forwarded-host") or request.headers.get("host") or "").split(",")[0].strip().lower()
        if host.startswith("www."):
            host = host[4:]
        if host and not host.startswith(("localhost", "127.0.0.1", "testserver")):
            base = f"https://{host}"
    return {
        "id": rel.id,
        "version_name": rel.version_name,
        "version_code": rel.version_code,
        "release_notes": rel.release_notes or "",
        "apk_filename": rel.apk_filename,
        "size_bytes": rel.apk_size_bytes or 0,
        "sha256": rel.sha256 or "",
        "download_url": f"{base}/api/solo/v1/download/{rel.apk_filename}",
        "created_at": rel.created_at,
    }


def _issue_session_token(subscriber_id: int, device_id: str) -> str:
    raw = secrets.token_urlsafe(24)
    return f"{_SESSION_PREFIX}{subscriber_id}:{hashlib.sha256((device_id + raw).encode()).hexdigest()[:12]}:{raw}"


def _parse_session_subscriber_id(token: str) -> Optional[int]:
    if not token or not token.startswith(_SESSION_PREFIX):
        return None
    parts = token.split(":")
    if len(parts) < 4:
        return None
    try:
        return int(parts[1])
    except ValueError:
        return None


def _compute_subscriber_status(sub: SoloAppSubscriber, server_time: int) -> tuple[str, int]:
    if sub.status in ("pending", "rejected", "suspended"):
        return sub.status, server_time
    exp = _parse_iso_to_epoch(sub.subscription_end)
    if exp is None:
        return "expired", server_time
    if exp <= server_time:
        return "expired", exp
    return "active", exp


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


class SoloCheckRequest(BaseModel):
    app_id: str = SOLO_APP_ID
    device_id: str
    token: str


class SoloRenewRequest(BaseModel):
    app_id: str = SOLO_APP_ID
    device_id: str
    token: str
    note: str = Field(default="")


@router.post("/register")
def solo_register(req: SoloRegisterRequest, db: Session = Depends(get_db)):
    if req.app_id != SOLO_APP_ID:
        return _error("invalid_app", "معرّف التطبيق غير مدعوم.", 400)

    device_id = req.device_id.strip()
    if not device_id or device_id == "9774d56d682e549c":
        return _error("invalid_device", "معرّف الجهاز غير صالح.", 400)

    name = req.name.strip()
    office_name = req.shop.strip()
    phone = _normalize_phone(req.phone)
    email = (req.email or "").strip().lower() or None
    password = req.password

    if not name or not office_name or not phone:
        return _error("missing_fields", "يرجى تعبئة الاسم واسم المكتب ورقم الهاتف.", 400)
    if len(password) < 8:
        return _error("weak_password", "كلمة المرور يجب أن تكون 8 أحرف على الأقل.", 400)

    if db.query(SoloAppSubscriber).filter(SoloAppSubscriber.phone == phone).first():
        return _error("phone_exists", "رقم الهاتف مسجل بالفعل في باقة المحامي المستقل.", 409)
    if email and db.query(SoloAppSubscriber).filter(func.lower(SoloAppSubscriber.email) == email).first():
        return _error("email_exists", "البريد الإلكتروني مسجل بالفعل.", 409)

    sub = SoloAppSubscriber(
        name=name,
        office_name=office_name,
        phone=phone,
        email=email,
        password_hash=_hash_pin(password),
        device_id=device_id,
        status="pending",
    )
    db.add(sub)
    db.commit()

    return {
        "ok": True,
        "status": "pending",
        "subscriber_id": sub.id,
        "message": "تم إرسال طلب الاشتراك الشهري ($24.99). سيتم تفعيل الحساب فور موافقة الإدارة.",
    }


@router.post("/login")
def solo_login(req: SoloLoginRequest, request: Request, db: Session = Depends(get_db)):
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
    now = datetime.now(timezone.utc)
    server_time = int(now.timestamp())

    # 1) Check dedicated SoloAppSubscriber table first (4th tier)
    sub = (
        db.query(SoloAppSubscriber)
        .filter(
            (SoloAppSubscriber.phone == identifier)
            | (SoloAppSubscriber.phone == norm_phone)
            | (func.lower(SoloAppSubscriber.email) == lower_id)
        )
        .first()
    )

    if sub:
        if not _verify_pin(req.password, sub.password_hash or ""):
            return _error("invalid_credentials", "بيانات الدخول غير صحيحة.", 401)
        if sub.device_id and sub.device_id != device_id:
            return _error(
                "device_mismatch",
                "هذا الحساب مرتبط بجهاز آخر. تواصل مع إدارة منصة وزيرك لإعادة ربط الجهاز.",
                403,
            )
        if not sub.device_id:
            sub.device_id = device_id

        status, expires_at = _compute_subscriber_status(sub, server_time)
        sub.last_check_at = now.strftime("%Y-%m-%d %H:%M:%S")
        db.commit()

        token = _issue_session_token(sub.id, device_id)
        if status == "pending":
            return JSONResponse(
                {
                    "ok": False,
                    "error_code": "pending_approval",
                    "status": "pending",
                    "message": "حسابك قيد المراجعة وبانتظار موافقة الإدارة لتفعيل الاشتراك.",
                },
                status_code=403,
            )
        if status == "rejected":
            return JSONResponse(
                {
                    "ok": False,
                    "error_code": "rejected",
                    "status": "rejected",
                    "message": sub.rejection_reason or "تم رفض طلب الاشتراك. تواصل مع الإدارة.",
                },
                status_code=403,
            )

        license_str = _sign_license(
            db,
            account_id=sub.id,
            device_id=device_id,
            status=status,
            expires_at=expires_at,
            server_time=server_time,
        )
        return {
            "ok": True,
            "status": status,
            "token": token,
            "license": license_str,
            "latest_release": _latest_release_payload(db, request),
            "user": {
                "id": sub.id,
                "name": sub.name,
                "email": sub.email or "",
                "phone": sub.phone,
                "office_name": sub.office_name,
            },
        }

    # 2) Fallback: allow existing Waziruk lawyer accounts (excluding clients)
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

    office = (
        db.query(LawOffices).filter(LawOffices.id == user.office_id).first()
        if user.office_id
        else None
    )
    if user.is_active == 0 or (office and (office.is_active == 0 or office.is_deleted == 1)):
        status = "suspended"
        expires_at = server_time
    else:
        sub_end = _parse_iso_to_epoch(office.subscription_end if office else None)
        if sub_end is None:
            expires_at = int((now + timedelta(days=30)).timestamp())
            status = "active"
        elif sub_end > server_time:
            expires_at = sub_end
            status = "active"
        else:
            expires_at = sub_end
            status = "expired"

    raw_token = secrets.token_urlsafe(32)
    db.add(
        AuthSessions(
            session_token=hash_session_token(raw_token),
            user_id=user.id,
            device_id=device_id,
            is_active=1,
            expires_at=(now + timedelta(days=90)).strftime("%Y-%m-%d %H:%M:%S"),
        )
    )
    user.last_login_at = now.strftime("%Y-%m-%d %H:%M:%S")
    user.last_login_device = device_id
    db.commit()

    license_str = _sign_license(
        db,
        account_id=1000000 + user.id,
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
        "latest_release": _latest_release_payload(db, request),
        "user": {
            "id": 1000000 + user.id,
            "name": user.name,
            "email": user.email,
            "phone": user.phone,
            "office_name": office.name if office else "",
        },
    }


@router.post("/check")
def solo_check_subscription(req: SoloCheckRequest, request: Request, db: Session = Depends(get_db)):
    if req.app_id != SOLO_APP_ID:
        return _error("invalid_app", "معرّف التطبيق غير مدعوم.", 400)

    device_id = req.device_id.strip()
    now = datetime.now(timezone.utc)
    server_time = int(now.timestamp())

    sub_id = _parse_session_subscriber_id(req.token)
    if sub_id is not None:
        sub = db.query(SoloAppSubscriber).filter(SoloAppSubscriber.id == sub_id).first()
        if not sub:
            return _error("account_not_found", "الحساب غير موجود.", 404)
        if sub.device_id and sub.device_id != device_id:
            return _error("device_mismatch", "هذا الحساب مرتبط بجهاز آخر.", 403)
        status, expires_at = _compute_subscriber_status(sub, server_time)
        sub.last_check_at = now.strftime("%Y-%m-%d %H:%M:%S")
        db.commit()
        license_str = _sign_license(
            db,
            account_id=sub.id,
            device_id=device_id,
            status=status,
            expires_at=expires_at,
            server_time=server_time,
        )
        return {
            "ok": True,
            "status": status,
            "license": license_str,
            "server_time": server_time,
            "expires_at": expires_at,
            "days_remaining": max(0, (expires_at - server_time) // 86400),
            "latest_release": _latest_release_payload(db, request),
        }

    # Check AuthSessions token for existing Waziruk lawyer accounts
    sess = (
        db.query(AuthSessions)
        .filter(
            AuthSessions.session_token == hash_session_token(req.token.strip()),
            AuthSessions.is_active == 1,
        )
        .first()
    )
    if not sess:
        return _error("unauthorized", "الجلسة غير صالحة.", 401)
    user = db.query(AccessProfiles).filter(AccessProfiles.id == sess.user_id).first()
    if not user:
        return _error("account_not_found", "الحساب غير موجود.", 404)
    office = (
        db.query(LawOffices).filter(LawOffices.id == user.office_id).first()
        if user.office_id
        else None
    )
    if user.is_active == 0 or (office and (office.is_active == 0 or office.is_deleted == 1)):
        status = "suspended"
        expires_at = server_time
    else:
        sub_end = _parse_iso_to_epoch(office.subscription_end if office else None)
        if sub_end is None:
            expires_at = int((now + timedelta(days=30)).timestamp())
            status = "active"
        elif sub_end > server_time:
            expires_at = sub_end
            status = "active"
        else:
            expires_at = sub_end
            status = "expired"

    license_str = _sign_license(
        db,
        account_id=1000000 + user.id,
        device_id=device_id,
        status=status,
        expires_at=expires_at,
        server_time=server_time,
    )
    return {
        "ok": True,
        "status": status,
        "license": license_str,
        "server_time": server_time,
        "expires_at": expires_at,
        "days_remaining": max(0, (expires_at - server_time) // 86400),
        "latest_release": _latest_release_payload(db, request),
    }


@router.post("/renew")
def solo_renew(req: SoloRenewRequest, db: Session = Depends(get_db)):
    if req.app_id != SOLO_APP_ID:
        return _error("invalid_app", "معرّف التطبيق غير مدعوم.", 400)

    sub_id = _parse_session_subscriber_id(req.token)
    if sub_id is None:
        return _error("unauthorized", "سجّل الدخول بحساب المحامي المستقل لإرسال طلب التجديد.", 401)

    sub = db.query(SoloAppSubscriber).filter(SoloAppSubscriber.id == sub_id).first()
    if not sub:
        return _error("account_not_found", "الحساب غير موجود.", 404)

    renewal = SoloRenewalRequest(
        subscriber_id=sub.id,
        status="pending",
        note=(req.note or "طلب تجديد اشتراك شهري ($24.99)").strip(),
    )
    db.add(renewal)
    db.commit()

    return {
        "ok": True,
        "message": "تم إرسال طلب التجديد لإدارة منصة وزيرك بنجاح.",
        "request_id": renewal.id,
    }


@router.get("/latest-release")
def solo_latest_release(request: Request, db: Session = Depends(get_db)):
    rel = _latest_release_payload(db, request)
    if not rel:
        return {"ok": True, "has_release": False, "release": None}
    return {"ok": True, "has_release": True, "release": rel}


@router.get("/download")
def solo_download_latest(db: Session = Depends(get_db)):
    rel = (
        db.query(SoloAppRelease)
        .filter(SoloAppRelease.is_latest == 1)
        .order_by(SoloAppRelease.version_code.desc(), SoloAppRelease.id.desc())
        .first()
    )
    if not rel:
        return _error("no_release", "لا يوجد ملف APK منشور حالياً.", 404)
    return _serve_release_file(rel.apk_filename)


@router.get("/download/{filename}")
def solo_download_by_name(filename: str):
    safe = os.path.basename(filename)
    if safe != filename or not safe.endswith(".apk"):
        return _error("invalid_filename", "اسم الملف غير صالح.", 400)
    return _serve_release_file(safe)


def _serve_release_file(filename: str):
    path = SOLO_RELEASES_DIR / os.path.basename(filename)
    if not path.is_file():
        return _error("file_not_found", "ملف التحديث غير موجود على الخادم.", 404)
    return FileResponse(
        path=str(path),
        media_type="application/vnd.android.package-archive",
        filename="المحامي-المستقل.apk",
    )

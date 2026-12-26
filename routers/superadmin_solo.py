"""SuperAdmin management panel for the 4th tier: Waziruk Solo Standalone App ($24.99/mo)."""

from __future__ import annotations

import hashlib
import os
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, Request, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from sqlalchemy.orm import Session

from database.database import get_db
from database.models import (
    AccessProfiles,
    SoloAppRelease,
    SoloAppSubscriber,
    SoloRenewalRequest,
)
from dependencies import get_current_user, templates
from routers.solo_license_api import SOLO_RELEASES_DIR

router = APIRouter(prefix="/superadmin/solo", tags=["SuperAdmin Solo"])


def _is_superadmin(user: Optional[AccessProfiles]) -> bool:
    return bool(user and getattr(user, "is_superadmin", 0) == 1)


def _now_str() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def _extend_from(current_end: Optional[str], days: int) -> str:
    now = datetime.now(timezone.utc)
    base = now
    if current_end:
        for candidate in (current_end.strip(), current_end.strip().replace("Z", "+00:00")):
            try:
                parsed = datetime.fromisoformat(candidate)
                if parsed.tzinfo is None:
                    parsed = parsed.replace(tzinfo=timezone.utc)
                if parsed > now:
                    base = parsed
                break
            except ValueError:
                continue
    return (base + timedelta(days=days)).strftime("%Y-%m-%d %H:%M:%S")


def _send_release_emails(subscribers: list[SoloAppSubscriber], release: SoloAppRelease, download_url: str) -> int:
    """Send release notification emails to active subscribers with email addresses."""
    sent = 0
    smtp_host = os.getenv("SMTP_HOST", "")
    smtp_user = os.getenv("SMTP_USER", "")
    smtp_pass = os.getenv("SMTP_PASS", "") or os.getenv("SMTP_PASSWORD", "")
    smtp_port = int(os.getenv("SMTP_PORT", "587"))
    from_email = os.getenv("SMTP_FROM", smtp_user or "no-reply@waziruk.tech")
    if not (smtp_host and smtp_user and smtp_pass):
        return 0

    import smtplib
    from email.mime.text import MIMEText

    subject = f"تحديث جديد لتطبيق المحامي المستقل - الإصدار {release.version_name}"
    body = (
        f"مرحباً،\n\n"
        f"يتوفر الآن إصدار جديد من تطبيق «وزيرك للمحامي المستقل» (الإصدار {release.version_name}).\n"
        f"التحسينات الجديدة:\n{release.release_notes or 'تحسينات عامة وإصلاحات أمنية.'}\n\n"
        f"يمكنك تحميل التحديث مباشرة وتثبيته فوق النسخة الحالية مع الحفاظ على جميع بياناتك المحلية:\n"
        f"{download_url}\n\n"
        f"مع تحيات منصة وزيرك"
    )
    try:
        with smtplib.SMTP(smtp_host, smtp_port, timeout=15) as server:
            server.starttls()
            server.login(smtp_user, smtp_pass)
            for sub in subscribers:
                if not sub.email:
                    continue
                try:
                    msg = MIMEText(body, "plain", "utf-8")
                    msg["Subject"] = subject
                    msg["From"] = from_email
                    msg["To"] = sub.email
                    server.sendmail(from_email, [sub.email], msg.as_string())
                    sent += 1
                except Exception:
                    continue
    except Exception:
        return sent
    return sent


@router.get("", response_class=HTMLResponse)
async def solo_admin_dashboard(
    request: Request,
    db: Session = Depends(get_db),
    user: AccessProfiles = Depends(get_current_user),
):
    if not _is_superadmin(user):
        return RedirectResponse(url="/dashboard", status_code=303)

    subscribers = db.query(SoloAppSubscriber).order_by(SoloAppSubscriber.id.desc()).all()
    renewals = (
        db.query(SoloRenewalRequest)
        .order_by(SoloRenewalRequest.id.desc())
        .all()
    )
    sub_map = {s.id: s for s in subscribers}
    releases = (
        db.query(SoloAppRelease)
        .order_by(SoloAppRelease.version_code.desc(), SoloAppRelease.id.desc())
        .all()
    )
    latest_release = next((r for r in releases if r.is_latest == 1), None)

    stats = {
        "total": len(subscribers),
        "active": sum(1 for s in subscribers if s.status == "active"),
        "pending": sum(1 for s in subscribers if s.status == "pending"),
        "suspended": sum(1 for s in subscribers if s.status == "suspended"),
        "pending_renewals": sum(1 for r in renewals if r.status == "pending"),
        "mrr_usd": round(sum(24.99 for s in subscribers if s.status == "active"), 2),
    }

    return templates.TemplateResponse(
        request=request,
        name="superadmin_solo.html",
        context={
            "user": user,
            "subscribers": subscribers,
            "renewals": renewals,
            "sub_map": sub_map,
            "releases": releases,
            "latest_release": latest_release,
            "stats": stats,
            "csrf_token": getattr(request.state, "csrf_token", ""),
        },
    )


@router.post("/subscribers/{sub_id}/approve")
async def approve_subscriber(
    sub_id: int,
    days: int = Form(30),
    db: Session = Depends(get_db),
    user: AccessProfiles = Depends(get_current_user),
):
    if not _is_superadmin(user):
        return JSONResponse({"ok": False, "error": "غير مصرح"}, status_code=403)
    sub = db.query(SoloAppSubscriber).filter(SoloAppSubscriber.id == sub_id).first()
    if not sub:
        return RedirectResponse(url="/superadmin/solo?msg=not_found", status_code=303)
    days = max(1, min(days, 3650))
    now_s = _now_str()
    sub.status = "active"
    sub.subscription_start = sub.subscription_start or now_s
    sub.subscription_end = _extend_from(sub.subscription_end, days)
    sub.rejection_reason = None
    sub.updated_at = now_s
    db.commit()
    return RedirectResponse(url="/superadmin/solo?msg=approved", status_code=303)


@router.post("/subscribers/{sub_id}/reject")
async def reject_subscriber(
    sub_id: int,
    reason: str = Form("لم تتم الموافقة على الطلب"),
    db: Session = Depends(get_db),
    user: AccessProfiles = Depends(get_current_user),
):
    if not _is_superadmin(user):
        return JSONResponse({"ok": False, "error": "غير مصرح"}, status_code=403)
    sub = db.query(SoloAppSubscriber).filter(SoloAppSubscriber.id == sub_id).first()
    if sub:
        sub.status = "rejected"
        sub.rejection_reason = reason.strip()
        sub.updated_at = _now_str()
        db.commit()
    return RedirectResponse(url="/superadmin/solo?msg=rejected", status_code=303)


@router.post("/subscribers/{sub_id}/suspend")
async def suspend_subscriber(
    sub_id: int,
    db: Session = Depends(get_db),
    user: AccessProfiles = Depends(get_current_user),
):
    if not _is_superadmin(user):
        return JSONResponse({"ok": False, "error": "غير مصرح"}, status_code=403)
    sub = db.query(SoloAppSubscriber).filter(SoloAppSubscriber.id == sub_id).first()
    if sub:
        sub.status = "suspended"
        sub.updated_at = _now_str()
        db.commit()
    return RedirectResponse(url="/superadmin/solo?msg=suspended", status_code=303)


@router.post("/subscribers/{sub_id}/reset-device")
async def reset_subscriber_device(
    sub_id: int,
    db: Session = Depends(get_db),
    user: AccessProfiles = Depends(get_current_user),
):
    if not _is_superadmin(user):
        return JSONResponse({"ok": False, "error": "غير مصرح"}, status_code=403)
    sub = db.query(SoloAppSubscriber).filter(SoloAppSubscriber.id == sub_id).first()
    if sub:
        sub.device_id = None
        sub.updated_at = _now_str()
        db.commit()
    return RedirectResponse(url="/superadmin/solo?msg=device_reset", status_code=303)


@router.post("/renewals/{req_id}/approve")
async def approve_renewal(
    req_id: int,
    days: int = Form(30),
    db: Session = Depends(get_db),
    user: AccessProfiles = Depends(get_current_user),
):
    if not _is_superadmin(user):
        return JSONResponse({"ok": False, "error": "غير مصرح"}, status_code=403)
    req = db.query(SoloRenewalRequest).filter(SoloRenewalRequest.id == req_id).first()
    if req:
        sub = db.query(SoloAppSubscriber).filter(SoloAppSubscriber.id == req.subscriber_id).first()
        now_s = _now_str()
        if sub:
            sub.status = "active"
            sub.subscription_end = _extend_from(sub.subscription_end, max(1, min(days, 3650)))
            sub.updated_at = now_s
        req.status = "approved"
        req.reviewed_at = now_s
        db.commit()
    return RedirectResponse(url="/superadmin/solo?msg=renewal_approved", status_code=303)


@router.post("/renewals/{req_id}/reject")
async def reject_renewal(
    req_id: int,
    db: Session = Depends(get_db),
    user: AccessProfiles = Depends(get_current_user),
):
    if not _is_superadmin(user):
        return JSONResponse({"ok": False, "error": "غير مصرح"}, status_code=403)
    req = db.query(SoloRenewalRequest).filter(SoloRenewalRequest.id == req_id).first()
    if req:
        req.status = "rejected"
        req.reviewed_at = _now_str()
        db.commit()
    return RedirectResponse(url="/superadmin/solo?msg=renewal_rejected", status_code=303)


@router.post("/releases/upload")
async def upload_release(
    request: Request,
    version_name: str = Form(...),
    version_code: int = Form(...),
    release_notes: str = Form(""),
    notify_email: Optional[str] = Form(None),
    apk_file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: AccessProfiles = Depends(get_current_user),
):
    if not _is_superadmin(user):
        return JSONResponse({"ok": False, "error": "غير مصرح"}, status_code=403)

    if not (apk_file.filename or "").lower().endswith(".apk"):
        return RedirectResponse(url="/superadmin/solo?msg=invalid_apk", status_code=303)

    SOLO_RELEASES_DIR.mkdir(parents=True, exist_ok=True)
    safe_ver = re.sub(r"[^0-9A-Za-z._-]+", "_", version_name.strip()) or str(version_code)
    filename = f"waziruk_solo_v{safe_ver}_{version_code}.apk"
    dest = SOLO_RELEASES_DIR / filename

    data = await apk_file.read()
    digest = hashlib.sha256(data).hexdigest()
    dest.write_bytes(data)

    db.query(SoloAppRelease).update({"is_latest": 0})
    rel = SoloAppRelease(
        version_name=version_name.strip(),
        version_code=int(version_code),
        release_notes=release_notes.strip(),
        apk_filename=filename,
        apk_size_bytes=len(data),
        sha256=digest,
        is_latest=1,
        email_notified=0,
    )
    db.add(rel)
    db.commit()
    db.refresh(rel)

    if notify_email:
        active_subs = db.query(SoloAppSubscriber).filter(SoloAppSubscriber.status == "active").all()
        download_url = f"https://waziruk.tech/api/solo/v1/download/{filename}"
        sent_count = _send_release_emails(active_subs, rel, download_url)
        if sent_count > 0:
            rel.email_notified = 1
            db.commit()

    return RedirectResponse(url="/superadmin/solo?msg=release_uploaded", status_code=303)

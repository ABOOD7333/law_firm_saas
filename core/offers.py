# -*- coding: utf-8 -*-
"""إدارة العروض والخصومات الترويجية على باقات الاشتراك وإشعار مديري المكاتب."""
import time
from datetime import datetime
from typing import Optional, Dict, Any, List
from sqlalchemy.orm import Session

from database.models import SubscriptionOffer, LawOffices, AccessProfiles, PaymentRequest
from database.biller_models import BillerInvoices

_CACHE_TTL_SECONDS = 30
_offer_cache: Dict[str, Any] = {"ts": 0.0, "data": None}

_OWNER_ROLES = {"مدير", "مدير المكتب", "صاحب المكتب", "صاحب مكتب", "مدير مكتب", "مدير النظام"}


def invalidate_offer_cache() -> None:
    _offer_cache["ts"] = 0.0
    _offer_cache["data"] = None


def _offer_to_dict(offer: SubscriptionOffer) -> Dict[str, Any]:
    return {
        "id": offer.id,
        "title": offer.title,
        "description": offer.description,
        "banner_cta": offer.banner_cta or "جدد اشتراكك",
        "discount_percent": int(offer.discount_percent or 0),
        "bonus_days": int(offer.bonus_days or 0),
        "first_payment_only": bool(offer.first_payment_only),
        "applies_to_plans": [p.strip() for p in (offer.applies_to_plans or "solo,pro,enterprise").split(",") if p.strip()],
        "starts_at": offer.starts_at or "",
        "ends_at": offer.ends_at or "",
        "is_active": int(offer.is_active or 0),
        "emails_sent_count": int(offer.emails_sent_count or 0),
        "redemptions_count": int(offer.redemptions_count or 0),
        "created_at": offer.created_at or "",
    }


def _is_within_dates(offer: SubscriptionOffer, now_str: str) -> bool:
    if offer.starts_at and offer.starts_at.strip() and now_str < offer.starts_at.strip()[:10]:
        return False
    if offer.ends_at and offer.ends_at.strip() and now_str > offer.ends_at.strip()[:10]:
        return False
    return True


def get_active_offer(db: Session, use_cache: bool = True) -> Optional[Dict[str, Any]]:
    """إرجاع العرض الترويجي النشط حالياً (إن وُجد)."""
    now_ts = time.time()
    if use_cache and (now_ts - _offer_cache["ts"]) < _CACHE_TTL_SECONDS:
        return _offer_cache["data"]

    today_str = datetime.utcnow().strftime("%Y-%m-%d")
    offers = (
        db.query(SubscriptionOffer)
        .filter(SubscriptionOffer.is_active == 1)
        .order_by(SubscriptionOffer.id.desc())
        .all()
    )
    selected = None
    for off in offers:
        if _is_within_dates(off, today_str):
            selected = _offer_to_dict(off)
            break

    if use_cache:
        _offer_cache["ts"] = now_ts
        _offer_cache["data"] = selected
    return selected


def has_office_paid_before(db: Session, office_id: int) -> bool:
    """التحقق هل سبق للمكتب سداد اشتراك من قبل (سند معتمد أو فاتورة مدفوعة)."""
    if not office_id:
        return False
    approved_req = (
        db.query(PaymentRequest.id)
        .filter(
            PaymentRequest.office_id == office_id,
            PaymentRequest.status == "approved",
        )
        .first()
    )
    if approved_req:
        return True

    paid_bill = (
        db.query(BillerInvoices.id)
        .filter(
            BillerInvoices.office_id == office_id,
            BillerInvoices.invoice_type == "subscription_renewal",
            BillerInvoices.status == "paid",
        )
        .first()
    )
    return paid_bill is not None


def is_office_eligible_for_offer(db: Session, office_id: Optional[int], offer: Optional[Dict[str, Any]]) -> bool:
    if not offer or not office_id:
        return False
    if offer.get("first_payment_only"):
        return not has_office_paid_before(db, office_id)
    return True


def apply_offer_to_usd(base_usd: float, offer: Optional[Dict[str, Any]], plan_id: str = "") -> float:
    if not offer:
        return round(float(base_usd), 2)
    allowed = offer.get("applies_to_plans") or ["solo", "pro", "enterprise"]
    if plan_id and plan_id not in allowed:
        return round(float(base_usd), 2)
    pct = max(0, min(95, int(offer.get("discount_percent") or 0)))
    discounted = float(base_usd) * (100 - pct) / 100.0
    return round(max(0.0, discounted), 2)


def get_office_owner_emails(db: Session) -> List[str]:
    """
    جلب البريدات الإلكترونية لمنشئي ومديري مكاتب المحاماة فقط
    (لا يشمل الموكلين أو المحامين الفرعيين).
    """
    emails_set = set()

    # 1) أصحاب المكاتب المربوطون عبر owner_user_id
    owners = (
        db.query(AccessProfiles.email)
        .join(LawOffices, LawOffices.owner_user_id == AccessProfiles.id)
        .filter(
            LawOffices.is_deleted == 0,
            AccessProfiles.is_active == 1,
            AccessProfiles.is_superadmin != 1,
            AccessProfiles.role != "موكل",
            AccessProfiles.email.isnot(None),
        )
        .all()
    )
    for (em,) in owners:
        if em and "@" in em and not em.endswith(".local"):
            emails_set.add(em.strip().lower())

    # 2) مديرو المكاتب (في حال كان owner_user_id غير مضبوط لمكتب قديم)
    managers = (
        db.query(AccessProfiles.email)
        .filter(
            AccessProfiles.is_active == 1,
            AccessProfiles.is_superadmin != 1,
            AccessProfiles.role.in_(_OWNER_ROLES),
            AccessProfiles.email.isnot(None),
        )
        .all()
    )
    for (em,) in managers:
        if em and "@" in em and not em.endswith(".local"):
            emails_set.add(em.strip().lower())

    return sorted(emails_set)


def send_offer_emails_sync(offer_id: int) -> int:
    """إرسال إشعار العرض بالبريد الإلكتروني إلى منشئي ومديري المكاتب فقط."""
    from database.database import SessionLocal
    from email_service import send_email

    db = SessionLocal()
    try:
        offer = db.query(SubscriptionOffer).filter(SubscriptionOffer.id == offer_id).first()
        if not offer:
            return 0
        recipients = get_office_owner_emails(db)
        if not recipients:
            return 0

        badges = []
        if offer.discount_percent and offer.discount_percent > 0:
            badges.append(f"خصم {offer.discount_percent}%")
        if offer.bonus_days and offer.bonus_days > 0:
            badges.append(f"+ {offer.bonus_days} يوماً مجاناً")
        badge_text = " و ".join(badges) if badges else "عرض خاص"

        subject = f"🎁 {offer.title} ({badge_text}) - منصة وزيرك"
        html_body = f"""
        <div dir="rtl" style="font-family: Arial, sans-serif; max-width: 560px; margin: auto; padding: 24px; background: #ffffff; border-radius: 14px; border: 1px solid #e2e8f0;">
            <div style="text-align: center; margin-bottom: 16px;">
                <span style="display: inline-block; background: linear-gradient(135deg, #f59e0b, #d97706); color: #ffffff; padding: 6px 16px; border-radius: 999px; font-weight: bold; font-size: 13px;">
                    🎁 عرض حصري من منصة وزيرك — {badge_text}
                </span>
            </div>
            <h2 style="color: #0f172a; text-align: center; margin-bottom: 12px;">{offer.title}</h2>
            <p style="color: #334155; font-size: 15px; line-height: 1.8; text-align: center; background: #f8fafc; padding: 16px; border-radius: 10px; border: 1px solid #e2e8f0;">
                {offer.description}
            </p>
            <p style="color: #475569; font-size: 14px; text-align: center; margin-top: 14px;">
                يشمل الباقات الثلاث: <strong>المحامي المستقل • المكتب الاحترافي • الشركات الكبرى</strong>
            </p>
            <div style="text-align: center; margin: 24px 0;">
                <a href="https://waziruk.tech/subscription" style="display: inline-block; background: #1d4ed8; color: #ffffff; text-decoration: none; padding: 12px 28px; border-radius: 10px; font-weight: bold; font-size: 15px;">
                    {offer.banner_cta or 'جدد اشتراكك الآن'} ⬅️
                </a>
            </div>
            <hr style="border: none; border-top: 1px solid #e2e8f0; margin: 20px 0;">
            <p style="color: #94a3b8; font-size: 12px; text-align: center;">منصة وزيرك - نظام إدارة مكاتب المحاماة السحابي</p>
        </div>
        """

        sent = 0
        for email_addr in recipients:
            if send_email(email_addr, subject, html_body, sender_name="منصة وزيرك"):
                sent += 1

        offer.emails_sent_count = int(offer.emails_sent_count or 0) + sent
        db.commit()
        invalidate_offer_cache()
        return sent
    finally:
        db.close()

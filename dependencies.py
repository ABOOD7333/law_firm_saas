"""
Shared dependencies module - imported by routers to avoid circular imports.
This module provides get_current_user and templates without importing from main.
"""
from fastapi import Request, Depends, HTTPException
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from database.database import get_db
from database.models import AccessProfiles, AuthSessions, LawOffices
from core.security import hash_session_token

templates = Jinja2Templates(directory="templates")

# Universal backward-compatibility wrapper for Starlette 0.38+ TemplateResponse
_orig_template_response = templates.TemplateResponse

def _safe_template_response(*args, **kwargs):
    # Support both old signature (name, context, ...) and new Starlette signature (request, name, context, ...)
    # as well as keyword-only calls.
    request = kwargs.get("request")
    name = kwargs.get("name")
    context = kwargs.get("context", {})

    if len(args) >= 1:
        if isinstance(args[0], str):
            name = args[0]
            if len(args) > 1 and isinstance(args[1], dict):
                context = args[1]
        else:
            request = args[0]
            if len(args) > 1:
                name = args[1]
            if len(args) > 2 and isinstance(args[2], dict):
                context = args[2]

    if not request and isinstance(context, dict):
        request = context.get("request")

    if isinstance(context, dict) and request:
        if not context.get("csrf_token"):
            context["csrf_token"] = getattr(request.state, "csrf_token", None) or getattr(request, "cookies", {}).get("csrf_token", "")

    clean_kwargs = {k: v for k, v in kwargs.items() if k not in ("request", "name", "context")}
    return _orig_template_response(request=request, name=name, context=context, **clean_kwargs)

templates.TemplateResponse = _safe_template_response
templates.env.globals["get_csrf_token"] = lambda req: (getattr(req.state, "csrf_token", None) or req.cookies.get("csrf_token", "")) if req else ""
templates.env.globals["getattr"] = getattr

_AR_LABELS = {
    "none": "غير محدد",
    "null": "غير محدد",
    "open": "مفتوحة",
    "new": "جديدة",
    "draft": "مسودة",
    "active": "نشطة",
    "in_progress": "قيد العمل",
    "pending": "قيد الانتظار",
    "closed": "منتهية",
    "completed": "مكتملة",
    "archived": "مؤرشفة",
    "cancelled": "ملغاة",
    "commercial": "تجارية",
    "civil": "مدنية",
    "criminal": "جنائية",
    "labor": "عمالية",
    "personal": "أحوال شخصية",
    "administrative": "إدارية",
    "general": "عامة",
    "real_estate": "عقارية",
}

def ar_label(value, fallback: str = "غير محدد") -> str:
    if value is None:
        return fallback
    text = str(value).strip()
    if not text or text.lower() in ("none", "null"):
        return fallback
    return _AR_LABELS.get(text.lower(), text)

templates.env.filters["ar_label"] = ar_label

# ==============================================================================
# سجل الصلاحيات الموحد لكافة واجهات النظام (Central System Permissions Registry)
# ==============================================================================
SYSTEM_PERM_MODULES = [
    ("cases", "إدارة القضايا"),
    ("incoming_cases", "القضايا الواردة"),
    ("matters", "المسائل والاستشارات"),
    ("parties", "الأطراف والمتقاضون"),
    ("clients", "الموكلون"),
    ("hearings", "محاضر الجلسات"),
    ("documents", "المستندات والأرشفة"),
    ("pleadings", "المرافعات والمذكرات"),
    ("judgments", "الأحكام والقرارات"),
    ("notes", "الملاحظات والاتصالات"),
    ("correspondences", "المراسلات الرسمية"),
    ("tasks", "المهام والمتابعة"),
    ("finance", "الحسابات والمالية"),
    ("expenses", "مصاريف القضية"),
    ("timesheet", "سجل الساعات"),
    ("execution", "إجراءات التنفيذ"),
    ("power_of_attorney", "الوكالات الرسمية"),
    ("conflict_check", "فحص تضارب المصالح"),
    ("trust_accounts", "حسابات الأمانات"),
    ("calendar", "التقويم القضائي والمواعيد"),
    ("intake", "استقبال واستمارة العملاء"),
    ("reports", "التقارير"),
    ("team", "الفريق والصلاحيات"),
    ("legal_references", "المراجع القانونية"),
    ("limitations", "تنبيهات التقادم"),
    ("advanced_operations", "العمليات المتقدمة"),
]
templates.env.globals["SYSTEM_PERM_MODULES"] = SYSTEM_PERM_MODULES


def check_user_permission(user, module: str, action: str = "view") -> bool:
    if not user:
        return False
    # جلسات الدعم الفني بالنيابة وحسابات المشرف العام تتجاوز كافة قيود الصلاحيات
    if getattr(user, 'is_support_session', False) or getattr(user, 'is_superadmin', 0) == 1:
        return True
    # Owner and Office Manager bypass all checks — covers all role name variants
    _ADMIN_ROLES = {
        "صاحب المكتب", "صاحب مكتب",
        "مدير المكتب", "مدير مكتب",
        "مدير", "مدير النظام",
        "admin", "owner",
    }
    if user.role in _ADMIN_ROLES:
        return True
    
    if not getattr(user, 'permissions_json', None):
        if user.role in {"محامي", "محامٍ"}:
            return True
        return False
        
    try:
        import json
        perms = json.loads(user.permissions_json)
        if module in perms:
            allowed_actions = perms[module]
            if not isinstance(allowed_actions, (list, tuple, set)):
                return False
            return action in allowed_actions
        elif user.role in {"محامي", "محامٍ"}:
            return True
    except Exception:
        pass
    if user.role in {"محامي", "محامٍ"}:
        return True
    return False


def require_user_permission(user, module: str, action: str = "view") -> None:
    """Enforce an RBAC permission at the request handler boundary."""
    if not user:
        raise HTTPException(status_code=401, detail="غير مصرح")
    if not user.office_id or not check_user_permission(user, module, action):
        raise HTTPException(status_code=403, detail="لا تملك الصلاحية المطلوبة")


def user_can_access_case(db: Session, user, case_id: int) -> bool:
    """Return whether a user may access a live case within their own office."""
    from database.models import LawCases

    if not user or not user.office_id or user.role == "موكل":
        return False
    query = db.query(LawCases.id).filter(
        LawCases.id == case_id,
        LawCases.office_id == user.office_id,
        LawCases.is_deleted == 0,
    )
    if user.role in {"محامي", "محامٍ"} and not getattr(user, "can_view_all_cases", 0):
        query = query.filter(LawCases.lead_lawyer_id == user.id)
    return query.first() is not None

templates.env.globals['has_perm'] = check_user_permission


def is_module_enabled(user, module_key: str) -> bool:
    """Check if an office has access to a specific module (Feature Flagging)."""
    if not user:
        return False
    if getattr(user, 'is_superadmin', 0) == 1:
        return True
    disabled_list = getattr(user, 'disabled_modules', []) or []
    return module_key not in disabled_list


templates.env.globals['is_module_enabled'] = is_module_enabled



def get_current_user(request: Request, db: Session = Depends(get_db)):
    token = request.cookies.get("session_token")
    if not token:
        auth_header = request.headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            token = auth_header.split(" ")[1]
            
    if not token:
        return None

    from datetime import datetime, timezone
    
    now_str = datetime.now(timezone.utc).replace(tzinfo=None).strftime("%Y-%m-%d %H:%M:%S")
    
    token_hash = hash_session_token(token)
    session_record = db.query(AuthSessions).filter(
        AuthSessions.session_token.in_([token, token_hash]),
        AuthSessions.is_active == 1,
        AuthSessions.expires_at > now_str
    ).first()

    if not session_record:
        return None
    # Upgrade legacy plaintext tokens at rest the first time an old session is used.
    if session_record.session_token == token:
        session_record.session_token = token_hash
        db.commit()

    user = db.query(AccessProfiles).filter(
        AccessProfiles.id == session_record.user_id
    ).first()
    
    if user:
        if user.is_active == 0:
            return None
            
        # Check if this is an impersonated technical support session
        is_support_session = False
        
        # 1. Direct database-backed check via device_id on the session record
        if getattr(session_record, 'device_id', None) and str(session_record.device_id).startswith("impersonated_by_admin"):
            is_support_session = True
            
        # 2. Token-backed check via superadmin_session_token cookie
        if not is_support_session:
            superadmin_token = request.cookies.get("superadmin_session_token")
            if superadmin_token:
                superadmin_token_hash = hash_session_token(superadmin_token)
                admin_session = db.query(AuthSessions).filter(
                    AuthSessions.session_token.in_([superadmin_token, superadmin_token_hash]),
                    AuthSessions.is_active == 1
                ).first()
                if admin_session:
                    admin_user = db.query(AccessProfiles).filter(
                        AccessProfiles.id == admin_session.user_id,
                        AccessProfiles.is_active == 1
                    ).first()
                    if admin_user and getattr(admin_user, 'is_superadmin', 0) == 1:
                        is_support_session = True
                        
        user.is_support_session = is_support_session

        # Superadmins bypass office blocks
        if getattr(user, 'is_superadmin', 0) == 1:
            return user

        # Tenant-scoped routes must never substitute a missing office with office 1.
        if not user.office_id:
            return None
            
        if user.office_id:
            office = db.query(LawOffices).filter(LawOffices.id == user.office_id).first()
            if office and office.is_active == 0 and not is_support_session:
                return None
            if office:
                user.subscription_plan = getattr(office, 'subscription_plan', 'trial')
                sub_end_str = getattr(office, 'subscription_end', None)
                user.subscription_expired = False
                user.trial_days_left = 0
                if sub_end_str and user.subscription_plan != 'lifetime':
                    try:
                        sub_end = datetime.strptime(sub_end_str, "%Y-%m-%d %H:%M:%S")
                        now_dt = datetime.strptime(now_str, "%Y-%m-%d %H:%M:%S")
                        diff = (sub_end - now_dt).days
                        if diff < 0:
                            user.subscription_expired = True
                        elif user.subscription_plan == 'trial':
                            user.trial_days_left = diff
                    except:
                        pass
                
                # تحميل الموديولات المقفلة على هذا المكتب (Feature Flagging)
                import json
                raw_disabled = getattr(office, 'disabled_modules_json', '[]') or '[]'
                try:
                    user.disabled_modules = json.loads(raw_disabled)
                except Exception:
                    user.disabled_modules = []
                
        # ── حماية أمنية وتوزيع الصلاحيات (RBAC) ──
        path = request.url.path
        
        from fastapi.exceptions import HTTPException
        from fastapi import status

        # جلسات الدعم الفني بالنيابة وحسابات الإدارة تعبر دون قفل انتهاء الاشتراك أو حظر الأدوار لتتمكن من فحص وتجربة النظام
        if is_support_session or getattr(user, 'is_superadmin', 0) == 1:
            user.subscription_expired = False
            return user

        # Subscription Lock Check
        is_api = path.startswith('/api/')
        allowed_sub_paths = ['/subscription', '/logout', '/api/subscription/checkout']
        if getattr(user, 'subscription_expired', False) and not any(path == p for p in allowed_sub_paths) and not path.startswith('/static'):
            if is_api:
                raise HTTPException(status_code=403, detail="Subscription Expired")
            else:
                raise HTTPException(status_code=status.HTTP_303_SEE_OTHER, headers={"Location": "/subscription"})

        # ── التحقق من الواجهات المقفلة على هذا المكتب (Tenant Module Restriction) ──
        # خريطة المسارات التابعة لكل موديول
        _MODULE_PATH_MAP = {
            "accounting": ["/accounting", "/api/accounting"],
            "finance": ["/finance", "/api/finance"],
            "expenses": ["/expenses", "/api/expenses"],
            "timesheet": ["/timesheet", "/api/timesheets"],
            "kanban": ["/kanban", "/api/kanban"],
            "intake": ["/intake", "/api/intake"],
            "automation": ["/automation", "/api/automation", "/api/workflows", "/api/conflict-check", "/api/case", "/api/templates", "/api/doc-generator"],
            "timeline": ["/timeline", "/api/timeline", "/api/case"],
            "execution": ["/execution", "/api/execution"],
            "power_of_attorney": ["/power_of_attorney", "/api/poa"],
            "advanced_operations": ["/advanced_operations", "/api/advanced"],
            "client_portal": ["/client-portal"]
        }

        disabled_mods = getattr(user, 'disabled_modules', []) or []
        if disabled_mods and getattr(user, 'is_superadmin', 0) != 1:
            for mod_key in disabled_mods:
                prefixes = _MODULE_PATH_MAP.get(mod_key, [])
                if any(path == p or path.startswith(p + '/') for p in prefixes):
                    if is_api:
                        raise HTTPException(status_code=403, detail="هذه الواجهة غير مفعلة لمكتبكم من قبل إدارة المنصة")
                    raise HTTPException(status_code=status.HTTP_303_SEE_OTHER, headers={"Location": "/dashboard?msg=module_disabled"})
        
        # 1. الموكل (Client)
        if user.role == 'موكل':
            allowed = ['/', '/dashboard', '/logout']
            if not any(path == p for p in allowed) and not path.startswith(('/static/', '/api/mobile/', '/client-portal/')) and path != '/client-portal':
                if path.startswith('/api/'):
                    raise HTTPException(status_code=403, detail="غير مصرح للموكلين بالوصول")
                raise HTTPException(status_code=status.HTTP_303_SEE_OTHER, headers={"Location": "/dashboard"})
                
        # 2. المحاسب (Accountant)
        elif user.role == 'محاسب':
            allowed_exact = {'/', '/logout'}
            allowed_prefixes = ('/dashboard', '/finance', '/expenses', '/timesheet', '/reports', '/clients', '/static', '/api/finance', '/api/expenses', '/api/timesheets')
            is_allowed = path in allowed_exact or any(
                path == prefix or path.startswith(prefix + '/')
                for prefix in allowed_prefixes
            )
            if not is_allowed:
                if path.startswith('/api/'):
                    raise HTTPException(status_code=403, detail="غير مصرح للمحاسبين بالوصول")
                raise HTTPException(status_code=status.HTTP_303_SEE_OTHER, headers={"Location": "/dashboard"})
 
        # 3. السكرتير والمحامي (Secretary & Lawyer)
        elif user.role in ['سكرتير', 'محامي', 'محامٍ']:
            forbidden_prefixes = ('/team', '/settings', '/finance', '/expenses', '/login_log', '/activity', '/api/team', '/api/settings', '/api/finance', '/api/expenses', '/advanced_operations', '/reports', '/api/advanced')
            if path.startswith(forbidden_prefixes):
                if path.startswith('/api/'):
                    raise HTTPException(status_code=403, detail="غير مصرح لك بالقيام بهذا الإجراء")
                raise HTTPException(status_code=status.HTTP_303_SEE_OTHER, headers={"Location": "/dashboard"})
                
    return user

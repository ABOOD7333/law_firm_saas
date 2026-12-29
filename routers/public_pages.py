"""Public pages for visitor trust, international reviewers, and live demo preview."""

from __future__ import annotations

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from dependencies import templates

router = APIRouter(tags=["Public Pages"])

_LEGAL_PAGES = {
    "privacy": {
        "title": "سياسة الخصوصية",
        "title_en": "Privacy Policy",
        "icon": "🔒",
        "sections": [
            ("جمع البيانات", "تجمع منصة وزيرك فقط البيانات اللازمة لإنشاء الحساب وإدارة اشتراك المكتب أو المحامي المستقل، مثل الاسم والبريد الإلكتروني ورقم الهاتف."),
            ("عزل وتشفير البيانات", "تُعزل بيانات كل مكتب قانوني منطقياً عبر office_id مع حماية متعددة الطبقات تشمل تشفير الحقول الحساسة (AES-256-GCM)، والمصادقة الثنائية (2FA)، وصلاحيات الوصول حسب الدور (RBAC)."),
            ("تطبيق المحامي المستقل", "في باقة المحامي المستقل (waziruk_solo)، تُحفظ جميع القضايا والموكلين والجلسات والمستندات محلياً ومشفّرة على هاتف المحامي (SQLCipher) ولا تُرفع إلى الخادم."),
            ("عدم بيع البيانات", "لا تبيع منصة وزيرك بيانات المستخدمين أو الموكلين ولا تشاركها مع أي طرف ثالث لأغراض إعلانية."),
        ],
    },
    "terms": {
        "title": "شروط الاستخدام",
        "title_en": "Terms of Service",
        "icon": "📜",
        "sections": [
            ("نطاق الخدمة", "توفر منصة وزيرك نظاماً سحابياً لإدارة مكاتب المحاماة (الباقات السحابية الثلاث) بالإضافة إلى تطبيق محلي مستقل لنظام Android (الباقة الرابعة)."),
            ("مسؤولية المستخدم", "يتحمل المحامي أو المكتب القانوني مسؤولية دقة البيانات المدخلة وحفظ سرية بيانات الدخول وأجهزة الوصول."),
            ("الالتزام المهني", "منصة وزيرك أداة تقنية لتنظيم العمل القانوني ولا تُعد بديلاً عن الرأي القانوني المتخصص أو المراجعة المهنية للقضايا والمواعيد."),
        ],
    },
    "data-deletion": {
        "title": "سياسة حذف البيانات",
        "title_en": "Data Deletion Policy",
        "icon": "🗑️",
        "sections": [
            ("طلب حذف الحساب", "يمكن لصاحب المكتب أو المحامي المستقل طلب حذف حسابه وبياناته المرتبطة نهائياً عبر صفحة الدعم الفني أو البريد الرسمي."),
            ("مدة التنفيذ", "يتم تنفيذ طلبات حذف الحساب خلال مدة أقصاها 7 أيام عمل بعد التحقق من هوية صاحب الحساب."),
            ("البيانات المحلية", "في تطبيق المحامي المستقل، يمكن للمستخدم حذف بياناته المحلية فوراً من جهازه مع الاحتفاظ بحقه في تصدير نسخة احتياطية مشفّرة قبل الحذف."),
        ],
    },
    "refund-policy": {
        "title": "سياسة استرداد الاشتراكات",
        "title_en": "Refund Policy",
        "icon": "💳",
        "sections": [
            ("الفترة التجريبية", "تتيح المنصة فترة تجريبية للتأكد من ملاءمة النظام لاحتياجات المكتب قبل إتمام الدفع."),
            ("الاسترداد خلال 7 أيام", "يمكن طلب استرداد كامل للاشتراك الأول خلال 7 أيام من تاريخ التفعيل في حال وجود خلل تقني يمنع استخدام الخدمة ولم تتم معالجته."),
            ("إلغاء التجديد", "يمكن للمشترك إيقاف تجديد الاشتراك الشهري في أي وقت قبل تاريخ التجديد القادم دون رسوم إضافية."),
        ],
    },
    "about": {
        "title": "عن منصة وزيرك والمؤسس",
        "title_en": "About Waziruk & Founder",
        "icon": "⚖️",
        "sections": [
            ("رؤية المشروع", "وزيرك (Waziruk / LawSaaS) منصة تقنية قانونية عربية صُمّمت لتنظيم عمل مكاتب المحاماة والمحامين المستقلين عبر منظومة تجمع بين إدارة القضايا، الجلسات، الموكلين، الأتعاب، الأمانات، والمستندات."),
            ("البنية التقنية", "يعتمد المشروع على FastAPI وSQLAlchemy وPostgreSQL/SQLite في الواجهة الخلفية، مع تطبيق Android مبني بـ Flutter وSQLCipher للعمل المحلي دون إنترنت."),
            ("المؤسس والتطوير", "تم تصميم وتطوير منصة وزيرك كمبادرة تقنية متخصصة لخدمة المحامين العرب، مع تركيز خاص على سهولة الاستخدام وحماية البيانات متعددة الطبقات."),
        ],
    },
    "support": {
        "title": "الدعم الفني والتواصل المباشر",
        "title_en": "Direct Support & Contact",
        "icon": "🛟",
        "sections": [
            ("قنوات التواصل", "للاستفسارات التقنية أو طلبات التفعيل والتجديد أو حذف البيانات، يمكنك التواصل معنا مباشرةً عبر البريد الإلكتروني: support@waziruk.tech"),
            ("أوقات الاستجابة", "فريق الدعم يرد على طلبات المشتركين خلال 24 ساعة عمل، مع أولوية قصوى لمشتركي الباقات الاحترافية والمؤسسية."),
            ("الإبلاغ عن ثغرات أو أخطاء", "نرحّب بأي ملاحظات تقنية أو أمنية لتحسين استقرار المنصة وجودة التجربة."),
        ],
    },
}


@router.get("/demo", response_class=HTMLResponse)
async def public_demo_page(request: Request):
    return templates.TemplateResponse(request=request, name="demo.html", context={})


@router.get("/en", response_class=HTMLResponse)
async def english_landing_page(request: Request):
    return templates.TemplateResponse(request=request, name="landing_en.html", context={})


@router.get("/privacy", response_class=HTMLResponse)
async def privacy_page(request: Request):
    return templates.TemplateResponse(request=request, name="legal_page.html", context={"page": _LEGAL_PAGES["privacy"], "slug": "privacy"})


@router.get("/terms", response_class=HTMLResponse)
async def terms_page(request: Request):
    return templates.TemplateResponse(request=request, name="legal_page.html", context={"page": _LEGAL_PAGES["terms"], "slug": "terms"})


@router.get("/data-deletion", response_class=HTMLResponse)
async def data_deletion_page(request: Request):
    return templates.TemplateResponse(request=request, name="legal_page.html", context={"page": _LEGAL_PAGES["data-deletion"], "slug": "data-deletion"})


@router.get("/refund-policy", response_class=HTMLResponse)
async def refund_policy_page(request: Request):
    return templates.TemplateResponse(request=request, name="legal_page.html", context={"page": _LEGAL_PAGES["refund-policy"], "slug": "refund-policy"})


@router.get("/about", response_class=HTMLResponse)
async def about_page(request: Request):
    return templates.TemplateResponse(request=request, name="legal_page.html", context={"page": _LEGAL_PAGES["about"], "slug": "about"})


@router.get("/support", response_class=HTMLResponse)
async def support_page(request: Request):
    return templates.TemplateResponse(request=request, name="legal_page.html", context={"page": _LEGAL_PAGES["support"], "slug": "support"})

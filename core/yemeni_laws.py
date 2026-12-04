"""Helpers and approved categories for the Yemeni laws archive."""

import io
from typing import Optional


LEGAL_CATEGORIES = {
    "constitution": "الدستور اليمني",
    "civil_law": "القانون المدني",
    "criminal_law": "قانون الجرائم والعقوبات",
    "procedures_law": "قانون المرافعات والتنفيذ",
    "commercial_law": "القانون التجاري",
    "companies_law": "قانون الشركات",
    "labor_law": "قانون العمل",
    "family_law": "قانون الأحوال الشخصية",
    "investment_law": "قوانين الاستثمار والضرائب",
    "real_estate_law": "قوانين الأراضي والعقارات",
    "regulations": "اللوائح والقرارات التنفيذية",
    "other_yemeni_law": "قوانين ولوائح يمنية أخرى",
}

COUNTRY_CATEGORIES = {
    "YE": LEGAL_CATEGORIES,
    "SA": {
        "constitution": "النظام الأساسي للحكم",
        "civil_law": "نظام المعاملات المدنية",
        "criminal_law": "الأنظمة الجزائية والإجراءات الجزائية",
        "procedures_law": "نظام المرافعات الشرعية والتنفيذ",
        "commercial_law": "الأنظمة التجارية",
        "companies_law": "نظام الشركات",
        "labor_law": "نظام العمل السعودي",
        "family_law": "نظام الأحوال الشخصية",
        "investment_law": "الأنظمة الاستثمارية والزكوية والضريبية",
        "real_estate_law": "أنظمة العقار والأراضي والأوقاف",
        "regulations": "اللوائح التنفيذية والقرارات الوزارية",
        "other_yemeni_law": "أنظمة ولوائح سعودية أخرى",
    },
    "EG": {
        "constitution": "الدستور المصري",
        "civil_law": "القانون المدني المصري",
        "criminal_law": "قانون العقوبات والإجراءات الجنائية",
        "procedures_law": "قانون المرافعات المدنية والتجارية",
        "commercial_law": "قانون التجارة المصري",
        "companies_law": "قانون الشركات",
        "labor_law": "قانون العمل والتأمينات",
        "family_law": "قوانين الأحوال الشخصية",
        "investment_law": "قوانين الاستثمار والضرائب والجمارك",
        "real_estate_law": "الشهر العقاري والأراضي والعقارات",
        "regulations": "اللوائح والقرارات التنفيذية",
        "other_yemeni_law": "قوانين ولوائح مصرية أخرى",
    },
    "AE": {
        "constitution": "الدستور الإماراتي الاتحادي",
        "civil_law": "قانون المعاملات المدنية",
        "criminal_law": "قانون الجرائم والعقوبات والإجراءات الجزائية",
        "procedures_law": "قانون الإجراءات المدنية",
        "commercial_law": "قانون المعاملات التجارية",
        "companies_law": "قانون الشركات التجارية",
        "labor_law": "قانون تنظيم علاقات العمل",
        "family_law": "قانون الأحوال الشخصية",
        "investment_law": "قوانين الاستثمار والضرائب",
        "real_estate_law": "قوانين التسجيل العقاري والأراضي",
        "regulations": "اللوائح والقرارات الوزارية",
        "other_yemeni_law": "قوانين ومراسيم إماراتية أخرى",
    },
    "KW": {
        "constitution": "الدستور الكويتي",
        "civil_law": "القانون المدني الكويتي",
        "criminal_law": "قانون الجزاء والإجراءات الجزائية",
        "procedures_law": "قانون المرافعات المدنية والتجارية",
        "commercial_law": "قانون التجارة الكويتي",
        "companies_law": "قانون الشركات",
        "labor_law": "قانون العمل في القطاع الأهلي",
        "family_law": "قانون الأحوال الشخصية",
        "investment_law": "قوانين الاستثمار والضرائب",
        "real_estate_law": "قوانين التسجيل العقاري والأراضي",
        "regulations": "اللوائح والقرارات التنفيذية",
        "other_yemeni_law": "قوانين ومراسيم كويتية أخرى",
    },
    "QA": {
        "constitution": "الدستور الدائم لدولة قطر",
        "civil_law": "القانون المدني القطري",
        "criminal_law": "قانون العقوبات والإجراءات الجنائية",
        "procedures_law": "قانون المرافعات المدنية والتجارية",
        "commercial_law": "قانون التجارة القطري",
        "companies_law": "قانون الشركات التجارية",
        "labor_law": "قانون العمل القطري",
        "family_law": "قانون الأسرة",
        "investment_law": "قوانين الاستثمار والضرائب",
        "real_estate_law": "قوانين التسجيل العقاري والأراضي",
        "regulations": "اللوائح والقرارات التنفيذية",
        "other_yemeni_law": "قوانين ومراسيم قطرية أخرى",
    },
    "BH": {
        "constitution": "دستور مملكة البحرين",
        "civil_law": "القانون المدني البحريني",
        "criminal_law": "قانون العقوبات والإجراءات الجنائية",
        "procedures_law": "قانون المرافعات المدنية والتجارية",
        "commercial_law": "قانون التجارة البحريني",
        "companies_law": "قانون الشركات التجارية",
        "labor_law": "قانون العمل في القطاع الأهلي",
        "family_law": "قانون الأسرة",
        "investment_law": "قوانين الاستثمار والضرائب",
        "real_estate_law": "قوانين التسجيل العقاري والأراضي",
        "regulations": "اللوائح والقرارات التنفيذية",
        "other_yemeni_law": "قوانين ومراسيم بحرينية أخرى",
    },
    "OM": {
        "constitution": "النظام الأساسي للدولة",
        "civil_law": "قانون المعاملات المدنية",
        "criminal_law": "قانون الجزاء والإجراءات الجزائية",
        "procedures_law": "قانون الإجراءات المدنية والتجارية",
        "commercial_law": "قانون التجارة العماني",
        "companies_law": "قانون الشركات التجارية",
        "labor_law": "قانون العمل العماني",
        "family_law": "قانون الأحوال الشخصية",
        "investment_law": "قوانين الاستثمار والضرائب",
        "real_estate_law": "قوانين السجل العقاري والأراضي",
        "regulations": "اللوائح والقرارات الوزارية",
        "other_yemeni_law": "قوانين ومراسيم سلطانية أخرى",
    },
    "JO": {
        "constitution": "الدستور الأردني",
        "civil_law": "القانون المدني الأردني",
        "criminal_law": "قانون العقوبات وأصول المحاكمات الجزائية",
        "procedures_law": "قانون أصول المحاكمات المدنية والتنفيذ",
        "commercial_law": "قانون التجارة الأردني",
        "companies_law": "قانون الشركات",
        "labor_law": "قانون العمل الأردني",
        "family_law": "قانون الأحوال الشخصية",
        "investment_law": "قوانين الاستثمار وضريبة الدخل",
        "real_estate_law": "قوانين الملكية العقارية والأراضي",
        "regulations": "الأنظمة والتعليمات التنفيذية",
        "other_yemeni_law": "قوانين وأنظمة أردنية أخرى",
    },
    "PS": {
        "constitution": "القانون الأساسي الفلسطيني",
        "civil_law": "القانون المدني",
        "criminal_law": "قانون العقوبات والإجراءات الجزائية",
        "procedures_law": "قانون أصول المحاكمات المدنية والتجارية",
        "commercial_law": "القانون التجاري",
        "companies_law": "قانون الشركات",
        "labor_law": "قانون العمل الفلسطيني",
        "family_law": "قانون الأحوال الشخصية",
        "investment_law": "قوانين الاستثمار والضرائب",
        "real_estate_law": "قوانين تسوية الأراضي والعقار",
        "regulations": "اللوائح والقرارات التنفيذية",
        "other_yemeni_law": "قوانين وقرارات فلسطينية أخرى",
    },
    "SY": {
        "constitution": "الدستور السوري",
        "civil_law": "القانون المدني السوري",
        "criminal_law": "قانون العقوبات وأصول المحاكمات الجزائية",
        "procedures_law": "قانون أصول المحاكمات المدنية",
        "commercial_law": "قانون التجارة السوري",
        "companies_law": "قانون الشركات",
        "labor_law": "قانون العمل السوري",
        "family_law": "قانون الأحوال الشخصية",
        "investment_law": "قوانين الاستثمار والضرائب",
        "real_estate_law": "قوانين السجل العقاري والأراضي",
        "regulations": "اللوائح والقرارات التنفيذية",
        "other_yemeni_law": "قوانين ومراسيم سورية أخرى",
    },
    "LB": {
        "constitution": "الدستور اللبناني",
        "civil_law": "قانون الموجبات والعقود",
        "criminal_law": "قانون العقوبات وأصول المحاكمات الجزائية",
        "procedures_law": "قانون أصول المحاكمات المدنية",
        "commercial_law": "قانون التجارة اللبناني",
        "companies_law": "قانون الشركات التجارية",
        "labor_law": "قانون العمل اللبناني",
        "family_law": "قوانين الأحوال الشخصية",
        "investment_law": "قوانين الاستثمار والضرائب",
        "real_estate_law": "قوانين السجل العقاري والأملاك",
        "regulations": "المراسيم والقرارات التنظيمية",
        "other_yemeni_law": "قوانين ومراسيم لبنانية أخرى",
    },
    "IQ": {
        "constitution": "الدستور العراقي",
        "civil_law": "القانون المدني العراقي",
        "criminal_law": "قانون العقوبات وأصول المحاكمات الجزائية",
        "procedures_law": "قانون المرافعات المدنية والتنفيذ",
        "commercial_law": "قانون التجارة العراقي",
        "companies_law": "قانون الشركات",
        "labor_law": "قانون العمل العراقي",
        "family_law": "قانون الأحوال الشخصية",
        "investment_law": "قوانين الاستثمار والضرائب",
        "real_estate_law": "قوانين التسجيل العقاري والأراضي",
        "regulations": "الأنظمة والتعليمات التنفيذية",
        "other_yemeni_law": "قوانين وتشريعات عراقية أخرى",
    },
    "SD": {
        "constitution": "الوثيقة الدستورية السودانية",
        "civil_law": "قانون المعاملات المدنية",
        "criminal_law": "القانون الجنائي والإجراءات الجنائية",
        "procedures_law": "قانون الإجراءات المدنية",
        "commercial_law": "قانون المعاملات التجارية",
        "companies_law": "قانون الشركات السوداني",
        "labor_law": "قانون العمل السوداني",
        "family_law": "قانون الأحوال الشخصية",
        "investment_law": "قوانين الاستثمار والضرائب",
        "real_estate_law": "قوانين تسوية الأراضي والتسجيل العقاري",
        "regulations": "اللوائح والأوامر التنفيذية",
        "other_yemeni_law": "قوانين ولوائح سودانية أخرى",
    },
    "MA": {
        "constitution": "الدستور المغربي",
        "civil_law": "قانون الالتزامات والعقود",
        "criminal_law": "القانون الجنائي والمسطرة الجنائية",
        "procedures_law": "قانون المسطرة المدنية",
        "commercial_law": "مدونة التجارة",
        "companies_law": "قوانين الشركات التجارية",
        "labor_law": "مدونة الشغل",
        "family_law": "مدونة الأسرة",
        "investment_law": "ميثاق الاستثمار والمدونة العامة للضرائب",
        "real_estate_law": "مدونة الحقوق العينية والتحفيظ العقاري",
        "regulations": "المراسيم والقرارات التنظيمية",
        "other_yemeni_law": "ظهائر ونصوص مغربية أخرى",
    },
    "DZ": {
        "constitution": "الدستور الجزائري",
        "civil_law": "القانون المدني الجزائري",
        "criminal_law": "قانون العقوبات والإجراءات الجزائية",
        "procedures_law": "قانون الإجراءات المدنية والإدارية",
        "commercial_law": "القانون التجاري الجزائري",
        "companies_law": "قانون الشركات",
        "labor_law": "قانون علاقات العمل",
        "family_law": "قانون الأسرة",
        "investment_law": "قوانين الاستثمار والضرائب",
        "real_estate_law": "قوانين التوجيه العقاري والأراضي",
        "regulations": "المراسيم التنظيمية والتنفيذية",
        "other_yemeni_law": "قوانين وأوامر جزائرية أخرى",
    },
    "TN": {
        "constitution": "الدستور التونسي",
        "civil_law": "مجلة الالتزامات والعقود",
        "criminal_law": "المجلة الجزائية ومجلة الإجراءات الجزائية",
        "procedures_law": "مجلة المرافعات المدنية والتجارية",
        "commercial_law": "المجلة التجارية",
        "companies_law": "مجلة الشركات التجارية",
        "labor_law": "مجلة الشغل",
        "family_law": "مجلة الأحوال الشخصية",
        "investment_law": "قانون الاستثمار والجبائية",
        "real_estate_law": "مجلة الحقوق العينية والعقار",
        "regulations": "الأوامر والقرارات الترتيبية",
        "other_yemeni_law": "مجلات ونصوص تونسية أخرى",
    },
    "LY": {
        "constitution": "الإعلان الدستوري الليبي",
        "civil_law": "القانون المدني الليبي",
        "criminal_law": "قانون العقوبات والإجراءات الجنائية",
        "procedures_law": "قانون المرافعات المدنية والتجارية",
        "commercial_law": "القانون التجاري الليبي",
        "companies_law": "قانون الشركات",
        "labor_law": "قانون علاقات العمل",
        "family_law": "قانون الأحوال الشخصية",
        "investment_law": "قوانين الاستثمار والضرائب",
        "real_estate_law": "قوانين التسجيل العقاري والأراضي",
        "regulations": "اللوائح والقرارات التنفيذية",
        "other_yemeni_law": "قوانين ولوائح ليبية أخرى",
    },
}


def get_categories_for_country(country_code: Optional[str]) -> dict:
    cc = (country_code or "YE").strip().upper()
    return COUNTRY_CATEGORIES.get(cc, LEGAL_CATEGORIES)

ALLOWED_LAW_TYPES = {"law", "regulation"}
LAW_STATUSES = {
    "active": "ساري المفعول",
    "amended": "معدّل",
    "repealed": "ملغى",
}
ALLOWED_FILE_EXTENSIONS = {".pdf", ".docx", ".txt"}
MAX_DOCUMENT_BYTES = 25 * 1024 * 1024
MAX_PDF_PAGES = 500
MAX_DOCX_ENTRIES = 2000
MAX_DOCX_EXPANDED_BYTES = 100 * 1024 * 1024
MAX_EXTRACTED_CHARS = 5_000_000


def extract_legal_text(data: bytes, extension: str) -> str:
    """Extract searchable text from common legal document formats, without AI."""
    extension = extension.lower()
    if extension == ".txt":
        result = data.decode("utf-8-sig", errors="replace").strip()
        if len(result) > MAX_EXTRACTED_CHARS:
            raise ValueError("النص المستخرج يتجاوز الحد المسموح")
        return result
    if extension == ".pdf":
        import pdfplumber

        with pdfplumber.open(io.BytesIO(data)) as pdf:
            if len(pdf.pages) > MAX_PDF_PAGES:
                raise ValueError("المستند يتجاوز الحد الأقصى لعدد الصفحات")
            parts = []
            size = 0
            for page in pdf.pages:
                part = page.extract_text() or ""
                size += len(part)
                if size > MAX_EXTRACTED_CHARS:
                    raise ValueError("النص المستخرج يتجاوز الحد المسموح")
                parts.append(part)
            return "\n".join(parts).strip()
    if extension == ".docx":
        import zipfile
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            members = archive.infolist()
            if len(members) > MAX_DOCX_ENTRIES or sum(item.file_size for item in members) > MAX_DOCX_EXPANDED_BYTES:
                raise ValueError("محتوى مستند Word يتجاوز الحدود الآمنة")
            if any(item.compress_size and item.file_size / item.compress_size > 200 for item in members):
                raise ValueError("نسبة ضغط غير آمنة داخل مستند Word")
        from docx import Document

        document = Document(io.BytesIO(data))
        paragraphs = [p.text for p in document.paragraphs if p.text.strip()]
        for table in document.tables:
            paragraphs.extend(" | ".join(cell.text for cell in row.cells) for row in table.rows)
        result = "\n".join(paragraphs).strip()
        if len(result) > MAX_EXTRACTED_CHARS:
            raise ValueError("النص المستخرج يتجاوز الحد المسموح")
        return result
    return ""


def law_excerpt(text: Optional[str], query: str, limit: int = 360) -> str:
    text = (text or "").strip()
    if not text:
        return ""
    lowered = text.casefold()
    position = lowered.find(query.casefold()) if query else -1
    start = max(0, position - limit // 3) if position >= 0 else 0
    excerpt = text[start:start + limit]
    return ("…" if start else "") + excerpt + ("…" if start + limit < len(text) else "")

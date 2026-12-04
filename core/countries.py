# -*- coding: utf-8 -*-
"""قائمة الدول العربية المعتمدة وربط مفاتيح الهواتف بدول المكاتب ومكتبة القوانين."""
from typing import Dict, List, Optional

ARAB_COUNTRIES: List[Dict[str, object]] = [
    {"code": "YE", "name": "اليمن", "adj": "اليمنية", "flag": "🇾🇪", "dial_code": "+967", "length": 9},
    {"code": "SA", "name": "السعودية", "adj": "السعودية", "flag": "🇸🇦", "dial_code": "+966", "length": 9},
    {"code": "EG", "name": "مصر", "adj": "المصرية", "flag": "🇪🇬", "dial_code": "+20", "length": 10},
    {"code": "AE", "name": "الإمارات", "adj": "الإماراتية", "flag": "🇦🇪", "dial_code": "+971", "length": 9},
    {"code": "KW", "name": "الكويت", "adj": "الكويتية", "flag": "🇰🇼", "dial_code": "+965", "length": 8},
    {"code": "QA", "name": "قطر", "adj": "القطرية", "flag": "🇶🇦", "dial_code": "+974", "length": 8},
    {"code": "BH", "name": "البحرين", "adj": "البحرينية", "flag": "🇧🇭", "dial_code": "+973", "length": 8},
    {"code": "OM", "name": "عمان", "adj": "العمانية", "flag": "🇴🇲", "dial_code": "+968", "length": 8},
    {"code": "JO", "name": "الأردن", "adj": "الأردنية", "flag": "🇯🇴", "dial_code": "+962", "length": 9},
    {"code": "PS", "name": "فلسطين", "adj": "الفلسطينية", "flag": "🇵🇸", "dial_code": "+970", "length": 9},
    {"code": "SY", "name": "سوريا", "adj": "السورية", "flag": "🇸🇾", "dial_code": "+963", "length": 9},
    {"code": "LB", "name": "لبنان", "adj": "اللبنانية", "flag": "🇱🇧", "dial_code": "+961", "length": 8},
    {"code": "IQ", "name": "العراق", "adj": "العراقية", "flag": "🇮🇶", "dial_code": "+964", "length": 10},
    {"code": "SD", "name": "السودان", "adj": "السودانية", "flag": "🇸🇩", "dial_code": "+249", "length": 9},
    {"code": "MA", "name": "المغرب", "adj": "المغربية", "flag": "🇲🇦", "dial_code": "+212", "length": 9},
    {"code": "DZ", "name": "الجزائر", "adj": "الجزائرية", "flag": "🇩🇿", "dial_code": "+213", "length": 9},
    {"code": "TN", "name": "تونس", "adj": "التونسية", "flag": "🇹🇳", "dial_code": "+216", "length": 8},
    {"code": "LY", "name": "ليبيا", "adj": "الليبية", "flag": "🇱🇾", "dial_code": "+218", "length": 9},
]

COUNTRIES_BY_CODE: Dict[str, Dict[str, object]] = {str(c["code"]): c for c in ARAB_COUNTRIES}
ALLOWED_COUNTRY_CODES = set(COUNTRIES_BY_CODE.keys())


def get_country_info(code: Optional[str]) -> Dict[str, object]:
    c = (code or "YE").strip().upper()
    return COUNTRIES_BY_CODE.get(c, COUNTRIES_BY_CODE["YE"])


def detect_country_from_phone(phone: Optional[str]) -> str:
    """استخراج كود الدولة (مثل YE, SA, SD) من رقم الهاتف ومفتاح الدولة."""
    if not phone:
        return "YE"
    cleaned = "".join(ch for ch in str(phone).strip() if ch.isdigit() or ch == "+")
    if cleaned.startswith("00"):
        cleaned = "+" + cleaned[2:]
    if not cleaned.startswith("+"):
        # التحقق مما إذا كان يبدأ بمفتاح دولي بدون + (بحد أدنى 10 أرقام)
        if len(cleaned) >= 10:
            for c in sorted(ARAB_COUNTRIES, key=lambda x: len(str(x["dial_code"])), reverse=True):
                dial_digits = str(c["dial_code"]).lstrip("+")
                if cleaned.startswith(dial_digits):
                    return str(c["code"])
        return "YE"

    for c in sorted(ARAB_COUNTRIES, key=lambda x: len(str(x["dial_code"])), reverse=True):
        if cleaned.startswith(str(c["dial_code"])):
            return str(c["code"])
    return "YE"

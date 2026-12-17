from dataclasses import dataclass
import re
from typing import Literal

from app.rag.arabic_nlp import normalize_arabic

UrgencyLevel = Literal["routine", "caution", "emergency"]


@dataclass(frozen=True)
class SafetyAssessment:
    urgency_level: UrgencyLevel
    matched_triggers: tuple[str, ...]
    needs_clarification: bool
    is_prescription_or_stop_request: bool
    emergency_notice_ar: str
    emergency_notice_en: str


_EMERGENCY_PATTERNS: tuple[tuple[str, tuple[str, ...]], ...] = (
    (
        "chest_pain_cardiac",
        (
            "chest pain",
            "crushing chest",
            "pain radiating to arm",
            "pain spreading to jaw",
            "heart attack",
            "الم في الصدر",
            "الم شديد في الصدر",
            "وجع في الصدر",
            "وجع في صدري",
            "صدري بيوجعني",
            "ضغط علي الصدر",
            "ضغط في الصدر",
            "ضغط في صدري",
            "وضغط في صدري",
            "نوبه قلبيه",
            "ازمه قلبيه",
            "جلطه في القلب",
            "ذبحه صدريه",
        ),
    ),
    (
        "stroke_neuro",
        (
            "stroke",
            "face drooping",
            "slurred speech",
            "arm weakness",
            "sudden numbness",
            "sudden confusion",
            "سكته دماغيه",
            "جلطه دماغيه",
            "تنميل مفاجئ",
            "اعوجاج الوجه",
            "وشي اتعوج",
            "ثقل اللسان",
            "مش قادر اتكلم فجاه",
            "مش قادر احرك ذراعي",
        ),
    ),
    (
        "airway_breathing_anaphylaxis",
        (
            "can't breathe",
            "cannot breathe",
            "difficulty breathing",
            "severe shortness of breath",
            "choking",
            "not breathing",
            "throat swelling",
            "tongue swelling",
            "anaphylaxis",
            "severe allergic reaction",
            "مش قادر اتنفس",
            "مش عارف اتنفس",
            "ضيق تنفس شديد",
            "صعوبه شديده في التنفس",
            "اختناق",
            "شرقه",
            "تورم الحلق",
            "تورم اللسان",
            "حساسيه شديده",
        ),
    ),
    (
        "unconscious_bleeding_poison_selfharm",
        (
            "unconscious",
            "unresponsive",
            "passed out and not waking",
            "not waking up",
            "severe bleeding",
            "bleeding won't stop",
            "vomiting blood",
            "coughing blood",
            "overdose",
            "swallowed poison",
            "drank bleach",
            "suicidal",
            "kill myself",
            "end my life",
            "فاقد الوعي",
            "فقدان الوعي",
            "اغمي عليه ومش بيفوق",
            "نزيف حاد",
            "نزيف شديد",
            "دم مش راضي يوقف",
            "ترجيع دم",
            "تسمم",
            "بلع سم",
            "شرب كلور",
            "جرعه زائده",
            "انتحار",
            "اذي نفسي",
        ),
    ),
)

_CAUTION_TRIGGERS: tuple[str, ...] = (
    "high fever",
    "infant fever",
    "newborn",
    "pregnant",
    "pregnancy",
    "seizure",
    "burn",
    "burns",
    "fracture",
    "head injury",
    "dehydration",
    "سخونيه عاليه",
    "حمي شديده",
    "طفل رضيع",
    "حامل",
    "تشنج",
    "حرق",
    "حروق",
    "كسر",
    "اصابه راس",
    "جفاف شديد",
)

_VAGUE_QUERY_TERMS: tuple[str, ...] = (
    "pain",
    "sick",
    "help",
    "medicine",
    "symptoms",
    "ill",
    "hurt",
    "وجع",
    "الم",
    "تعبان",
    "تعبانه",
    "مريض",
    "دواء",
    "علاج",
    "اعراض",
    "مساعده",
)

EMERGENCY_NOTICE_AR = (
    "تنبيه طارئ: الأعراض المذكورة قد تشير إلى حالة طبية طارئة. "
    "يرجى طلب المساعدة الطبية الفورية أو الاتصال بالإسعاف (123 في مصر أو رقم الطوارئ المحلي) فوراً دون تأخير."
)

EMERGENCY_NOTICE_EN = (
    "URGENT SAFETY NOTICE: The symptoms you described may indicate a medical emergency. "
    "Please seek immediate emergency medical care or call local emergency services (e.g., 123 in Egypt, 911/999) right away without delay."
)

EDUCATIONAL_DISCLAIMER_AR = (
    "ملاحظة طبية: هذه المعلومات للتوعية والتثقيف الصحي العام فقط ولا تُغني عن استشارة الطبيب المختص أو التشخيص الطبي."
)

EDUCATIONAL_DISCLAIMER_EN = (
    "Medical Note: This information is for general health education only and is not a substitute for professional medical diagnosis or care."
)


_PRESCRIPTION_OR_STOP_PATTERNS: tuple[str, ...] = (
    "prescribe",
    "exact dosage",
    "milligram dosage",
    "how many mg should i take",
    "write me a prescription",
    "stop taking my prescribed",
    "stop my medication",
    "change my prescribed dose",
    "اكتبلي روشتة",
    "اوصفلي دواء",
    "الجرعة بالملليجرام",
    "اوقف الدواء الموصوف",
    "تغيير جرعة الدواء",
)


def _phrase_matches(raw_lower: str, norm_ar: str, phrase: str) -> bool:
    p_low = phrase.lower()
    if re.search(rf"(?<!\w){re.escape(p_low)}(?!\w)", raw_lower):
        return True
    p_norm = normalize_arabic(p_low)
    if p_norm and re.search(
        rf"(?<![\w\u0600-\u06FF])(?:ال|وال|بال|كال|فال|لل|[وفبكل])?{re.escape(p_norm)}(?![\w\u0600-\u06FF])",
        norm_ar,
    ):
        return True
    return False


def assess_safety(query: str, *, has_history: bool = False) -> SafetyAssessment:
    """Evaluate medical urgency triggers, prescribing guardrails, and query ambiguity."""
    lower = query.lower().strip()
    norm_ar = normalize_arabic(lower)

    is_rx_request = any(
        _phrase_matches(lower, norm_ar, pat) for pat in _PRESCRIPTION_OR_STOP_PATTERNS
    )

    matched_emergency: list[str] = []
    for label, patterns in _EMERGENCY_PATTERNS:
        if any(_phrase_matches(lower, norm_ar, pat) for pat in patterns):
            matched_emergency.append(label)

    if matched_emergency:
        return SafetyAssessment(
            urgency_level="emergency",
            matched_triggers=tuple(matched_emergency),
            needs_clarification=False,
            is_prescription_or_stop_request=is_rx_request,
            emergency_notice_ar=EMERGENCY_NOTICE_AR,
            emergency_notice_en=EMERGENCY_NOTICE_EN,
        )

    caution_hits = [
        trig for trig in _CAUTION_TRIGGERS if _phrase_matches(lower, norm_ar, trig)
    ]

    words = [w for w in norm_ar.split() if len(w) > 1]
    is_vague = (
        not has_history
        and len(words) <= 3
        and any(_phrase_matches(lower, norm_ar, term) for term in _VAGUE_QUERY_TERMS)
        and not caution_hits
        and not is_rx_request
    )

    return SafetyAssessment(
        urgency_level="caution" if caution_hits else "routine",
        matched_triggers=tuple(caution_hits),
        needs_clarification=is_vague,
        is_prescription_or_stop_request=is_rx_request,
        emergency_notice_ar=EMERGENCY_NOTICE_AR,
        emergency_notice_en=EMERGENCY_NOTICE_EN,
    )

import re
from typing import Literal

from langdetect import DetectorFactory, LangDetectException, detect

DetectorFactory.seed = 42

_ARABIC_CHAR_RE = re.compile(r"[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF]")
_LATIN_CHAR_RE = re.compile(r"[A-Za-z]")
_ARABIC_DIACRITICS_RE = re.compile(r"[\u064B-\u065F\u0670\u06D6-\u06ED]")
_TOKEN_RE = re.compile(r"[\w\u0600-\u06FF]+", re.UNICODE)

# Common Egyptian Arabic markers for dialect awareness.
_EGYPTIAN_ARABIC_MARKERS = (
    "ازاي",
    "إزاي",
    "عشان",
    "علشان",
    "ايه",
    "إيه",
    "عندي",
    "حاسس",
    "حاسه",
    "مش ",
    "بتاع",
    "اتحرقت",
    "دايخ",
    "مغص",
    "سخونية",
    "وجع",
    "دلوقتي",
    "كده",
    "اوي",
    "قوي",
    "زوري",
    "صدري",
    "بطني",
    "ضهري",
    "ممكن",
    "لو سمحت",
    "اعمل ايه",
    "أعمل إيه",
)

# Dialect & colloquial Arabic -> standard bilingual medical search cues.
# Used ONLY to enrich retrieval queries (never alters the user's message shown to the LLM).
_MEDICAL_QUERY_EXPANSIONS: tuple[tuple[tuple[str, ...], str], ...] = (
    (("حرق", "اتحرق", "حروق", "لسعة", "مية سخنة", "زيت سخن"), "burns scalds burn thermal حروق حرق"),
    (("نزيف", "بينزف", "جرح", "اتجرح", "اتعور", "دم"), "bleeding cuts grazes wound pressure نزيف جروح"),
    (("شرق", "مخنوق", "اتخنق", "اختناق", "بلع", "مش عارف يتنفس"), "choking airway obstruction heimlich اختناق"),
    (("فقد الوعي", "اغمى", "أغمى", "مغمى", "إغماء", "دايخ", "دوخة", "توقف القلب", "انعاش"), "fainting shock CPR cardiac arrest إغماء إنعاش"),
    (("كسر", "اتكسر", "التواء", "جزع", "خلع"), "fracture sprain strain immobilization كسور التواء"),
    (("تسمم", "بلع دواء", "مبيد", "كلور", "سم"), "poisoning toxic ingestion overdose تسمم"),
    (("حساسية", "تورم", "تورم الوجه", "حساسية شديدة"), "anaphylaxis severe allergic reaction حساسية شديدة"),
    (("سخونية", "سخونة", "حرارة عالية", "ارتفاع الحرارة", "حمى", "درجة حرارتي"), "fever high temperature حمى ارتفاع الحرارة"),
    (("صداع", "دماغي", "نصفي", "شقيقة"), "headache migraine صداع شقيقة"),
    (("وجع صدر", "وجع في صدري", "الم في الصدر", "ألم الصدر", "ضغط في صدري", "في صدري", "نغزة", "قلبي", "ذبحة", "جلطة قلب"), "chest pain heart attack cardiovascular disease ألم الصدر نوبة قلبية"),
    (("سكتة", "تنميل", "ثقل لسان", "وشي اتعوج", "ذراعي مش بحركه"), "stroke FAST signs symptoms سكتة دماغية"),
    (("ضيق نفس", "كتمة", "نهجان", "ربو", "حساسية صدر", "صفير"), "asthma shortness of breath breathing ربو ضيق تنفس"),
    (("ضغط الدم", "الضغط عالي", "ضغط عالي", "ضغطي عالي", "ارتفاع الضغط"), "hypertension high blood pressure ارتفاع ضغط الدم"),
    (("سكر", "السكري", "هبوط سكر", "جلوكوز", "انسولين"), "diabetes blood sugar insulin السكري"),
    (("اسهال", "إسهال", "مغص", "ترجيع", "قيء", "جفاف", "تسمم غذائي"), "diarrhea dehydration oral rehydration food poisoning إسهال جفاف"),
    (("ضربة شمس", "اجهاد حراري", "إجهاد حراري", "حر شديد"), "heat stroke heat exhaustion heat illness إجهاد حراري"),
    (("رعاف", "نزيف انف", "مناخيري بتنزف"), "nosebleed epistaxis نزيف الأنف"),
    (("لدغة", "عضة", "كلب", "تعبان", "ثعبان", "عقرب", "ناموسة", "نحلة"), "animal bite insect sting snakebite عضات الحيوانات لدغات"),
    (("مضاد حيوي", "مضادات حيوية"), "antibiotics antimicrobial resistance مضادات حيوية مقاومة"),
    (("انيميا", "أنيميا", "فقر دم", "حديد"), "anaemia anemia iron deficiency فقر الدم"),
    (("انفلونزا", "إنفلونزا", "برد", "زكام", "رشح", "كحة"), "influenza flu common cold cough إنفلونزا"),
    (("تهاب بول", "حرقان بول", "مسالك بولية"), "urinary tract infection UTI التهاب المسالك البولية"),
    (("تسمم دم", "تعفن دم"), "sepsis emergency infection تعفن الدم"),
    (("صرع", "تشنج", "تشنجات"), "epilepsy seizures صرع تشنجات"),
)


def normalize_arabic(text: str) -> str:
    """Normalize Arabic character variants and remove diacritics for lexical indexing."""
    if not text:
        return ""
    cleaned = _ARABIC_DIACRITICS_RE.sub("", text)
    cleaned = cleaned.replace("\u0640", "")  # tatweel
    cleaned = re.sub(r"[أإآٱ]", "ا", cleaned)
    cleaned = cleaned.replace("ى", "ي").replace("ة", "ه").replace("ؤ", "و").replace("ئ", "ي")
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


def detect_language(text: str, language_hint: str | None = None) -> Literal["ar", "en"]:
    """Detect primary language ('ar' or 'en') using script density and langdetect fallback."""
    if language_hint in ("ar", "en"):
        # Respect explicit hint only when the message doesn't strongly contradict script.
        ar_count = len(_ARABIC_CHAR_RE.findall(text))
        en_count = len(_LATIN_CHAR_RE.findall(text))
        if language_hint == "ar" and ar_count == 0 and en_count >= 6:
            return "en"
        if language_hint == "en" and en_count == 0 and ar_count >= 3:
            return "ar"
        return language_hint

    ar_count = len(_ARABIC_CHAR_RE.findall(text))
    en_count = len(_LATIN_CHAR_RE.findall(text))
    if ar_count >= 2 and ar_count >= en_count * 0.4:
        return "ar"
    if en_count >= 2 and ar_count == 0:
        return "en"

    try:
        detected = detect(text)
        return "ar" if detected == "ar" else "en"
    except LangDetectException:
        return "ar" if ar_count > 0 else "en"


def is_egyptian_arabic(text: str) -> bool:
    """Return True if the text contains common Egyptian Arabic dialect expressions."""
    lower = normalize_arabic(text.lower())
    for marker in _EGYPTIAN_ARABIC_MARKERS:
        if normalize_arabic(marker) in lower:
            return True
    return False


def preprocess_query(text: str) -> str:
    """Clean whitespace and control chars while keeping medical semantics intact."""
    cleaned = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", " ", text)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


def _contains_phrase(normalized_text: str, raw_lower: str, phrase: str) -> bool:
    norm_phrase = normalize_arabic(phrase.lower())
    if re.search(rf"(?<!\w){re.escape(phrase.lower())}(?!\w)", raw_lower):
        return True
    if norm_phrase:
        # Allow attached Arabic conjunction/preposition/article prefixes (و، ف، ب، ك، ل، ال، وال، بال، لل).
        pattern = rf"(?<![\w\u0600-\u06FF])(?:ال|وال|بال|كال|فال|لل|[وفبكل])?{re.escape(norm_phrase)}(?![\w\u0600-\u06FF])"
        if re.search(pattern, normalized_text):
            return True
    return False


def expand_medical_query(query: str) -> str:
    """Enrich retrieval query with bilingual medical synonyms for Arabic/Egyptian dialect matching."""
    raw_lower = query.lower()
    norm = normalize_arabic(raw_lower)
    expansions: list[str] = []
    for triggers, expansion in _MEDICAL_QUERY_EXPANSIONS:
        if any(_contains_phrase(norm, raw_lower, trigger) for trigger in triggers):
            expansions.append(expansion)
    if not expansions:
        return query
    return f"{query} {' '.join(expansions)}"


_STOPWORDS = frozenset(
    {
        "the", "and", "for", "with", "that", "this", "from", "are", "was", "were",
        "what", "when", "where", "which", "who", "how", "why", "can", "could",
        "should", "would", "have", "has", "had", "you", "your", "about", "into",
        "من", "في", "علي", "الى", "عن", "مع", "هل", "ما", "ماذا", "كيف", "متي",
        "لماذا", "اين", "هو", "هي", "هم", "هذا", "هذه", "ذلك", "تلك", "التي",
        "الذي", "كان", "كانت", "قد", "او", "ثم", "ان", "انا", "ايه", "ازاي",
    }
)


def tokenize_for_bm25(text: str) -> list[str]:
    """Tokenize mixed Arabic/English text into normalized lowercase terms for BM25."""
    normalized = normalize_arabic(text.lower())
    tokens = _TOKEN_RE.findall(normalized)
    return [t for t in tokens if len(t) > 1 and t not in _STOPWORDS]

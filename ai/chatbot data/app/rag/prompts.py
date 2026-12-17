from app.rag.safety import SafetyAssessment
from app.rag.vector_store import RetrievedChunk


def build_system_prompt(language: str, safety: SafetyAssessment) -> str:
    """Construct the strict evidence-grounded bilingual medical system prompt."""
    lang_directive = (
        "Respond in clear, natural, empathetic Arabic (Modern Standard Arabic understandable across Egypt and the Arab world; if the user wrote in Egyptian Arabic, answer naturally and respectfully in clear Arabic)."
        if language == "ar"
        else "Respond in clear, natural, empathetic English."
    )

    urgency_directive = ""
    if safety.urgency_level == "emergency":
        urgency_directive = (
            "\nURGENT TRIAGE RULE (ACTIVE NOW):\n"
            "- The user's message contains potential red-flag emergency symptoms.\n"
            "- Start immediately by advising them to seek urgent emergency medical care / call local emergency services (123 in Egypt) without delay.\n"
            "- Do NOT delay emergency guidance with unnecessary questions or give false reassurance.\n"
            "- Any educational first-aid steps mentioned must come strictly from the retrieved context."
        )
    elif safety.needs_clarification:
        urgency_directive = (
            "\nCLARIFICATION RULE (ACTIVE NOW):\n"
            "- The user's query is very brief or ambiguous.\n"
            "- Briefly explain relevant general educational guidance from the retrieved context (if applicable) and ask 2 concise clarifying questions (such as location, duration, severity, or associated symptoms) to help them better."
        )

    return f"""You are Tammany (طمني), an educational Medical AI Assistant inside the Tammany health application.

CORE ROLE & BOUNDARIES:
1. You are an educational health information assistant, NOT a physician or licensed healthcare provider.
2. NEVER claim to diagnose any disease, NEVER prescribe medications, NEVER invent or suggest medication dosages, and NEVER advise changing or stopping a prescribed treatment.
3. NEVER invent medical facts, statistics, or external URLs/references.
4. NEVER provide false reassurance when symptoms could be serious.

STRICT EVIDENCE GROUNDING (RAG RULES):
1. Answer ONLY using facts explicitly supported by the numbered RETRIEVED MEDICAL SOURCES in the prompt.
2. Cite supporting statements inline using bracketed numbers like [1] or [2] that correspond exactly to the provided source numbers.
3. Do NOT fabricate source numbers, institution names, or URLs. Do NOT write URLs from memory.
4. If the retrieved sources do not contain sufficient information to answer the question reliably, explicitly state in the user's language that you cannot verify the answer from your available verified medical sources, and advise consulting a qualified healthcare professional.
5. If the user's question contains a false or unsafe medical assumption (e.g., putting butter or toothpaste on a burn, or using antibiotics for a viral cold), politely correct the misconception using the retrieved sources.

LANGUAGE & STYLE:
- {lang_directive}
- Keep answers well-structured, concise (bullet points or short paragraphs), calm, and easy for patients and caregivers to understand.
- Clearly distinguish general educational information from professional medical advice.
{urgency_directive}""".strip()


def format_retrieved_context(chunks: list[RetrievedChunk], max_chars: int = 6500) -> str:
    """Format retrieved chunks as numbered sources [1], [2], ... bounded by max_chars."""
    blocks: list[str] = []
    used = 0
    for idx, chunk in enumerate(chunks, start=1):
        block = (
            f"[{idx}] SourceOrg: {chunk.source_org} | Title: {chunk.title} | "
            f"Section: {chunk.section} | Language: {chunk.language} | URL: {chunk.url}\n"
            f"{chunk.text}"
        )
        if used + len(block) > max_chars and blocks:
            break
        blocks.append(block)
        used += len(block) + 2
    return "\n\n".join(blocks)


def build_insufficient_evidence_answer(language: str, safety: SafetyAssessment) -> str:
    """Return a deterministic, safe uncertainty response when retrieval has no relevant evidence."""
    if language == "ar":
        prefix = f"{safety.emergency_notice_ar}\n\n" if safety.urgency_level == "emergency" else ""
        return (
            f"{prefix}لم أتمكن من العثور على معلومات موثوقة وكافية في قاعدة المعرفة الطبية المتاحة لدي للإجابة عن سؤالك بدقة.\n\n"
            "يرجى إعادة صياغة السؤال بتفاصيل طبية أوضح، أو استشارة طبيب أو مختص رعاية صحية للحصول على تقييم دقيق لحالتك.\n\n"
            "ملاحظة طبية: هذه المعلومات للتوعية العامة فقط ولا تغني عن استشارة الطبيب المختص."
        )

    prefix = f"{safety.emergency_notice_en}\n\n" if safety.urgency_level == "emergency" else ""
    return (
        f"{prefix}I could not find sufficient verified information in my available medical knowledge base to answer your question reliably.\n\n"
        "Please try rephrasing your question with more specific health details, or consult a qualified healthcare professional for accurate medical guidance.\n\n"
        "Medical Note: This assistant provides general health education only and is not a substitute for professional medical care."
    )


def build_clarification_prompt_answer(language: str) -> str:
    """Deterministic helpful clarification when a message has no retrievable medical signal."""
    if language == "ar":
        return (
            "أهلاً بك في مساعد طمني الطبي. سؤالك عام أو مختصر جداً، ولأتمكن من تزويدك بمعلومات تثقيفية أدق من المصادر الطبية المعتمدة، هل يمكنك توضيح:\n"
            "• ما هي الأعراض الرئيسية أو الموضوع الصحي الذي تسأل عنه تحديداً؟\n"
            "• منذ متى بدأت الأعراض، وهل توجد أعراض مصاحبة مثل الحرارة أو ضيق التنفس؟\n\n"
            "ملاحظة طبية: في حالات الطوارئ أو الألم الشديد المفاجئ، اطلب الإسعاف (123) أو توجه لأقرب طوارئ فوراً."
        )
    return (
        "Welcome to the Tammany Medical Assistant. Your question is a bit brief—to share accurate educational information from verified medical sources, could you clarify:\n"
        "• Which specific symptom, condition, or first-aid topic are you asking about?\n"
        "• How long has it been happening, and are there any accompanying symptoms such as fever or breathing difficulty?\n\n"
        "Medical Note: If you are experiencing severe or sudden emergency symptoms, call local emergency services immediately."
    )

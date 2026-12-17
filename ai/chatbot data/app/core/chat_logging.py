import logging

logger = logging.getLogger("tammany.chat")
if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s"))
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    logger.propagate = False


def log_chat_event(
    *,
    request_id: str,
    conversation_id: str,
    actor_type: str,
    language: str,
    urgency_level: str,
    retrieved_count: int,
    insufficient_evidence: bool,
    model_used: str,
    latency_ms: int,
) -> None:
    """Log operational telemetry without exposing any user message text, symptoms, or PII."""
    logger.info(
        "chat_turn request_id=%s conversation_id=%s actor=%s lang=%s urgency=%s retrieved=%d insufficient=%s model=%s latency_ms=%d",
        request_id,
        conversation_id,
        actor_type,
        language,
        urgency_level,
        retrieved_count,
        insufficient_evidence,
        model_used,
        latency_ms,
    )

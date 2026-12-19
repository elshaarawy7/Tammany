from app.core.config import Settings


def test_gemini_chat_model_normalizes_legacy_name(monkeypatch):
    monkeypatch.setenv("GEMINI_CHAT_MODEL", " GEMINI-3.8-FLASH ")
    settings = Settings(_env_file=None)

    assert settings.GEMINI_CHAT_MODEL == "gemini-2.5-flash"


def test_gemini_chat_model_preserves_other_names():
    settings = Settings(_env_file=None, GEMINI_CHAT_MODEL="gemini-2.0-flash")

    assert settings.GEMINI_CHAT_MODEL == "gemini-2.0-flash"

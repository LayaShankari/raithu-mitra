"""Public audio transcription API for the frontend integration contract."""


def transcribe(audio_path: str, lang: str = "te") -> str:
    from backend.src.audio import transcribe as _transcribe

    return _transcribe(audio_path, lang=lang)


__all__ = ["transcribe"]

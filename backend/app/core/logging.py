from __future__ import annotations

import logging
import re

_SECRET_PATTERNS = (
    re.compile(r"(AIza[0-9A-Za-z\-_]{10,})"),
    re.compile(r"(Bearer\s+)[A-Za-z0-9\-._~+/]+=*", re.IGNORECASE),
    re.compile(r"([?&]key=)[^&\s]+", re.IGNORECASE),
)


class SecretMaskingFilter(logging.Filter):
    """Che API key va Bearer token truoc khi ghi log."""

    def __init__(self, extra_secrets: tuple[str, ...] = ()) -> None:
        super().__init__()
        self._extra_secrets = tuple(s for s in extra_secrets if s and len(s) >= 8)

    def _mask(self, text: str) -> str:
        masked = text
        for secret in self._extra_secrets:
            if secret in masked:
                masked = masked.replace(secret, "[REDACTED]")
        masked = _SECRET_PATTERNS[0].sub("[REDACTED_API_KEY]", masked)
        masked = _SECRET_PATTERNS[1].sub(r"\1[REDACTED_TOKEN]", masked)
        masked = _SECRET_PATTERNS[2].sub(r"\1[REDACTED]", masked)
        return masked

    def filter(self, record: logging.LogRecord) -> bool:
        try:
            message = record.getMessage()
        except Exception:
            return True
        masked = self._mask(message)
        if masked != message:
            record.msg = masked
            record.args = ()
        return True


def configure_logging(level: str = "INFO", extra_secrets: tuple[str, ...] = ()) -> None:
    log_level = getattr(logging, level.upper(), logging.INFO)
    handler = logging.StreamHandler()
    handler.setFormatter(
        logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s")
    )
    handler.addFilter(SecretMaskingFilter(extra_secrets=extra_secrets))

    root = logging.getLogger()
    root.setLevel(log_level)
    root.handlers.clear()
    root.addHandler(handler)

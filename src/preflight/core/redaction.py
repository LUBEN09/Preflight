# Secret redaction applied to snippets, messages and error text before they leave the adapter.

from __future__ import annotations

import re

REDACTED = "[REDACTED]"


_PRIVATE_KEY = re.compile(
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?(?:-----END [A-Z ]*PRIVATE KEY-----|$)"
)

_AWS_KEY = re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")

_KEY_VALUE = re.compile(
    r"(?i)\b(password|passwd|pwd|secret|token|api[_-]?key|access[_-]?key|auth)\b(\s*[:=]\s*)(\S+)"
)

_PROVIDER_TOKEN = re.compile(
    r"\b(?:ghp|gho|ghs|ghu|github_pat|xox[baprs]|sk|pk|rk)[-_][A-Za-z0-9_\-]{16,}"
)

_LONG_TOKEN = re.compile(r"[A-Za-z0-9+/_\-=]{32,}")


def redact_secrets(text: str, *, aggressive: bool = False) -> str:

    result = _PRIVATE_KEY.sub(REDACTED, text)

    result = _AWS_KEY.sub(REDACTED, result)

    result = _KEY_VALUE.sub(lambda m: f"{m.group(1)}{m.group(2)}{REDACTED}", result)

    result = _PROVIDER_TOKEN.sub(REDACTED, result)

    if aggressive:
        result = _LONG_TOKEN.sub(REDACTED, result)

    return result

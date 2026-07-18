"""Exceptions shared across content_studio.

Kept flat and specific (one class per failure category) so callers -- CLI
and tests alike -- can catch exactly what they mean to handle instead of a
bare ``Exception``.
"""

from __future__ import annotations


class ContentStudioError(Exception):
    """Base class for every error this package raises on purpose."""


class PackageLoadError(ContentStudioError):
    """The content-package on disk is missing, malformed, or references a
    chapter/visual/claim that doesn't exist."""


class LLMError(ContentStudioError):
    """The configured LLM backend failed to answer at all (connection,
    timeout, non-200 response, ...). See ``LLMOutputError`` for the case
    where it answered but the answer was unusable."""


class LLMConnectionError(LLMError):
    """Could not reach the LLM backend (e.g. Ollama not running)."""


class LLMOutputError(ContentStudioError):
    """The LLM responded, but the response could not be turned into the
    structure the caller needed (not valid YAML/JSON after fence-stripping,
    or missing required keys)."""


class ValidationError(ContentStudioError):
    """Base class for input/output validation failures. Carries the full
    list of problems found, not just the first one, so the CLI can show the
    user everything wrong in one pass."""

    def __init__(self, message: str, issues: list[str] | None = None) -> None:
        self.issues = issues or ([message] if message else [])
        super().__init__(message)


class InputValidationError(ValidationError):
    """The content-package failed input validation (see validator.py)."""


class OutputValidationError(ValidationError):
    """A generated script/storyboard failed output validation (see
    validator.py) -- duplicate scene ids, dangling references, etc."""

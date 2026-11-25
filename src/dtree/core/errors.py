"""Typed exception hierarchy for dtree exit code mapping."""

from __future__ import annotations


class DtreeError(Exception):
    """Base error carrying exit code, stable error code, and i18n message key."""

    exit_code: int = 2

    def __init__(
        self,
        code: str,
        msg_key: str,
        *,
        exit_code: int | None = None,
        **params: object,
    ) -> None:
        self.code = code
        self.msg_key = msg_key
        self.params = params
        if exit_code is not None:
            self.exit_code = exit_code
        super().__init__(f"{code}: {msg_key}")


class BusinessError(DtreeError):
    """Business rule or gate failure (exit code 1)."""

    exit_code = 1


class UsageError(DtreeError):
    """CLI argument or environment precondition failure (exit code 2)."""

    exit_code = 2

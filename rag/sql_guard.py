"""
BizIntel AI — SQL Guard
Validates LLM-generated SQL before execution.
Only SELECT statements are permitted; all DML/DDL is blocked.
"""

from __future__ import annotations
import re

# ─── Blocklist ────────────────────────────────────────────────────────────────

_FORBIDDEN_KEYWORDS = [
    r"\bINSERT\b", r"\bUPDATE\b", r"\bDELETE\b", r"\bDROP\b",
    r"\bTRUNCATE\b", r"\bALTER\b", r"\bCREATE\b", r"\bREPLACE\b",
    r"\bEXEC\b", r"\bEXECUTE\b", r"\bXP_\w+",
    r"\bGRANT\b", r"\bREVOKE\b", r"\bCOPY\b",
    r"--",          # single-line SQL comment injection
    r"/\*",         # block comment injection
    r";\s*\w",      # multiple statements (semicolon + next token)
]

# Allowed PostgreSQL schemas for AI-generated queries
ALLOWED_SCHEMAS = {"ecommerce", "pharma", "synthetic", "analytics"}

# Forbidden schema / table patterns that expose system internals
_FORBIDDEN_SCHEMA_ACCESS = [
    r"\bpg_catalog\b", r"\binformation_schema\b",
    r"\bsystem_log\b",  r"\bsystem\b\.",
    r"\bpg_user\b",     r"\bpg_shadow\b",
]

_QUERY_MAX_CHARS = 4000
_MAX_RESULT_ROWS = 1000


class SQLGuardError(ValueError):
    """Raised when a query fails safety validation."""


def validate(sql: str) -> str:
    """
    Validate and normalise a SQL query.
    Returns the cleaned query if safe; raises SQLGuardError otherwise.
    """
    if not sql or not sql.strip():
        raise SQLGuardError("Empty query")

    if len(sql) > _QUERY_MAX_CHARS:
        raise SQLGuardError(f"Query too long ({len(sql)} chars, max {_QUERY_MAX_CHARS})")

    # Normalise whitespace, preserve content
    cleaned = " ".join(sql.split())

    upper = cleaned.upper()

    # Must start with SELECT (after optional WITH for CTEs)
    if not re.match(r"^\s*(WITH\s+\w|SELECT\b)", cleaned, re.IGNORECASE):
        raise SQLGuardError("Only SELECT queries are permitted")

    # Check forbidden DML/DDL keywords
    for pattern in _FORBIDDEN_KEYWORDS:
        if re.search(pattern, upper):
            raise SQLGuardError(f"Forbidden SQL pattern detected: {pattern}")

    # Check forbidden schema access
    lower = cleaned.lower()
    for pattern in _FORBIDDEN_SCHEMA_ACCESS:
        if re.search(pattern, lower):
            raise SQLGuardError(f"Access to restricted schema denied: {pattern}")

    # Inject LIMIT if none present (prevents unbounded result sets)
    if not re.search(r"\bLIMIT\b", upper):
        cleaned = cleaned.rstrip(";") + f" LIMIT {_MAX_RESULT_ROWS}"

    return cleaned


def is_safe(sql: str) -> tuple[bool, str]:
    """Return (True, cleaned_sql) or (False, error_message)."""
    try:
        return True, validate(sql)
    except SQLGuardError as e:
        return False, str(e)

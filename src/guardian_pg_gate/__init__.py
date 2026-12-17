"""PostgreSQL-enforced, single-use authorization permit reference implementation.

This package demonstrates a database authorization primitive. It is not a
complete policy engine, identity system, signature verifier, or action runner.
"""
from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from datetime import datetime, timezone
from importlib.resources import files
from uuid import UUID, uuid4

import psycopg

__all__ = [
    "PermitInputError",
    "install_schema",
    "issue_permit",
    "consume_permit",
    "revoke_permit",
    "parameters_json",
    "parameters_sha256",
]

class PermitInputError(ValueError):
    """Raised when permit input is malformed or ambiguous."""


def _required_text(value: str, field: str) -> str:
    if not isinstance(value, str) or not value or value.strip() != value:
        raise PermitInputError(f"{field} must be a non-empty string without surrounding whitespace")
    return value


def parameters_json(parameters: Mapping[str, object]) -> str:
    """Return the exact deterministic JSON text used for parameter binding.

    Keys are sorted, separators are compact, UTF-8 characters remain unescaped,
    and NaN/Infinity or non-JSON values are rejected. This is a Python-specific
    canonical form, not RFC 8785 and not automatically cross-language compatible.
    """
    if not isinstance(parameters, Mapping):
        raise PermitInputError("parameters must be a mapping")
    try:
        return json.dumps(
            parameters,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            allow_nan=False,
        )
    except (TypeError, ValueError) as exc:
        raise PermitInputError(f"parameters must contain JSON-compatible values: {exc}") from exc


def parameters_sha256(parameters: Mapping[str, object]) -> str:
    """Return the SHA-256 digest of parameters_json(parameters)."""
    return hashlib.sha256(parameters_json(parameters).encode("utf-8")).hexdigest()


def install_schema(conn: psycopg.Connection) -> None:
    """Install the reference schema using a database administrator connection.

    The caller owns the transaction. Commit after this call succeeds; rollback
    if it raises. The migration creates four NOLOGIN group roles:
    guardian_gate_table_owner, guardian_gate_function_owner, and
    guardian_gate_issuer / guardian_gate_executor. Login roles should be
    provisioned separately and granted membership in the appropriate group.
    """
    sql = files("guardian_pg_gate").joinpath("sql/install.sql").read_text(encoding="utf-8")
    conn.execute(sql, prepare=False)


def issue_permit(
    conn: psycopg.Connection,
    *,
    action: str,
    target: str,
    parameters: Mapping[str, object],
    expires_at: datetime,
    permit_id: UUID | None = None,
) -> UUID:
    """Insert a permit using a connection authorized for the issuer role.

    This function does not commit. The caller controls the transaction.
    """
    action = _required_text(action, "action")
    target = _required_text(target, "target")
    if not isinstance(expires_at, datetime) or expires_at.tzinfo is None or expires_at.utcoffset() is None:
        raise PermitInputError("expires_at must be a timezone-aware datetime")
    if expires_at <= datetime.now(timezone.utc):
        raise PermitInputError("expires_at must be in the future")
    permit_id = permit_id or uuid4()
    digest = parameters_sha256(parameters)
    conn.execute(
        """
        INSERT INTO guardian_gate.permits
            (permit_id, action, target, params_sha256, expires_at)
        VALUES (%s, %s, %s, %s, %s)
        """,
        (permit_id, action, target, digest, expires_at),
    )
    return permit_id


def consume_permit(
    conn: psycopg.Connection,
    *,
    permit_id: UUID,
    action: str,
    target: str,
    parameters: Mapping[str, object],
) -> bool:
    """Consume a matching permit through the restricted database function.

    Returns True only for the first valid consumption. Returns False for a
    replay, expired permit, unknown permit, or any binding mismatch.

    IMPORTANT: This function does not commit. Use the same connection and
    transaction for the protected PostgreSQL side effect when that effect can
    be performed in the same database. Do not treat this as atomic with an
    external API, payment provider, message broker, or other remote system.
    """
    try:
        permit_id = permit_id if isinstance(permit_id, UUID) else UUID(str(permit_id))
    except (TypeError, ValueError, AttributeError) as exc:
        raise PermitInputError("permit_id must be a UUID") from exc
    action = _required_text(action, "action")
    target = _required_text(target, "target")
    digest = parameters_sha256(parameters)
    row = conn.execute(
        """
        SELECT guardian_gate.consume_permit(%s, %s, %s, %s)
        """,
        (permit_id, action, target, digest),
    ).fetchone()
    return bool(row and row[0])



def revoke_permit(conn: psycopg.Connection, *, permit_id: UUID) -> bool:
    """Revoke an unconsumed permit using a connection authorized for issuer role.

    Returns True only when an unconsumed, unrevoked permit was changed.
    This operation does not commit; the caller controls the transaction.
    """
    try:
        permit_id = permit_id if isinstance(permit_id, UUID) else UUID(str(permit_id))
    except (TypeError, ValueError, AttributeError) as exc:
        raise PermitInputError("permit_id must be a UUID") from exc
    row = conn.execute(
        """
        UPDATE guardian_gate.permits
           SET revoked_at = clock_timestamp()
         WHERE permit_id = %s
           AND consumed_at IS NULL
           AND revoked_at IS NULL
        RETURNING permit_id
        """,
        (permit_id,),
    ).fetchone()
    return row is not None


__version__ = "0.1.0"

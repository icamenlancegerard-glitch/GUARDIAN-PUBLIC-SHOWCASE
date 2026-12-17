-- Guardian PostgreSQL Permit Gate v0.1.0
-- Run only against a dedicated database using a database administrator.
-- This migration creates NOLOGIN group roles. Provision LOGIN roles separately.
-- The installer is intentionally not a production-hardening script.

DO $roles$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'guardian_gate_table_owner') THEN
        EXECUTE 'CREATE ROLE guardian_gate_table_owner NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOREPLICATION NOBYPASSRLS';
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'guardian_gate_function_owner') THEN
        EXECUTE 'CREATE ROLE guardian_gate_function_owner NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOREPLICATION NOBYPASSRLS';
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'guardian_gate_issuer') THEN
        EXECUTE 'CREATE ROLE guardian_gate_issuer NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOREPLICATION NOBYPASSRLS';
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'guardian_gate_executor') THEN
        EXECUTE 'CREATE ROLE guardian_gate_executor NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOREPLICATION NOBYPASSRLS';
    END IF;
END
$roles$;

ALTER ROLE guardian_gate_table_owner NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOREPLICATION NOBYPASSRLS;
ALTER ROLE guardian_gate_function_owner NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOREPLICATION NOBYPASSRLS;
ALTER ROLE guardian_gate_issuer NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOREPLICATION NOBYPASSRLS;
ALTER ROLE guardian_gate_executor NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOREPLICATION NOBYPASSRLS;

CREATE SCHEMA IF NOT EXISTS guardian_gate AUTHORIZATION guardian_gate_table_owner;
ALTER SCHEMA guardian_gate OWNER TO guardian_gate_table_owner;
SET ROLE guardian_gate_table_owner;
CREATE TABLE IF NOT EXISTS guardian_gate.permits (
    permit_id UUID PRIMARY KEY,
    action TEXT NOT NULL CHECK (length(action) > 0),
    target TEXT NOT NULL CHECK (length(target) > 0),
    params_sha256 TEXT NOT NULL CHECK (params_sha256 ~ '^[0-9a-f]{64}$'),
    issued_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    expires_at TIMESTAMPTZ NOT NULL,
    consumed_at TIMESTAMPTZ,
    revoked_at TIMESTAMPTZ
);
ALTER TABLE guardian_gate.permits ADD COLUMN IF NOT EXISTS revoked_at TIMESTAMPTZ;
-- Expiry is enforced by the consume predicate using the database clock.
-- Do not use a time-dependent CHECK constraint: it cannot model expiry over time.
ALTER TABLE guardian_gate.permits DROP CONSTRAINT IF EXISTS permits_check;
RESET ROLE;

ALTER SCHEMA guardian_gate OWNER TO guardian_gate_table_owner;
REVOKE ALL ON SCHEMA guardian_gate FROM PUBLIC;
GRANT USAGE ON SCHEMA guardian_gate TO guardian_gate_function_owner, guardian_gate_issuer, guardian_gate_executor;
GRANT INSERT (permit_id, action, target, params_sha256, expires_at),
      UPDATE (revoked_at),
      SELECT (permit_id, consumed_at, revoked_at)
    ON guardian_gate.permits TO guardian_gate_issuer;
GRANT SELECT (permit_id, action, target, params_sha256, expires_at, consumed_at, revoked_at),
      UPDATE (consumed_at)
    ON guardian_gate.permits TO guardian_gate_function_owner;
REVOKE ALL ON guardian_gate.permits FROM PUBLIC, guardian_gate_executor;

GRANT CREATE ON SCHEMA guardian_gate TO guardian_gate_function_owner;
ALTER DEFAULT PRIVILEGES FOR ROLE guardian_gate_function_owner IN SCHEMA guardian_gate
    REVOKE EXECUTE ON FUNCTIONS FROM PUBLIC;

SET ROLE guardian_gate_function_owner;
CREATE OR REPLACE FUNCTION guardian_gate.consume_permit(
    p_permit_id UUID,
    p_action TEXT,
    p_target TEXT,
    p_params_sha256 TEXT
)
RETURNS BOOLEAN
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, pg_temp
AS $function$
BEGIN
    UPDATE guardian_gate.permits
       SET consumed_at = clock_timestamp()
     WHERE permit_id = p_permit_id
       AND action = p_action
       AND target = p_target
       AND params_sha256 = p_params_sha256
       AND expires_at > clock_timestamp()
       AND consumed_at IS NULL
       AND revoked_at IS NULL;
    RETURN FOUND;
END;
$function$;
RESET ROLE;

REVOKE CREATE ON SCHEMA guardian_gate FROM guardian_gate_function_owner;
REVOKE ALL ON FUNCTION guardian_gate.consume_permit(uuid, text, text, text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION guardian_gate.consume_permit(uuid, text, text, text)
    TO guardian_gate_function_owner;

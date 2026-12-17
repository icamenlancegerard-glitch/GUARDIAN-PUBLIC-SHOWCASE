-- Run once as a database administrator after guardian-pg-gate install.
-- The executor receives EXECUTE on one protected action function only.
-- It receives no direct INSERT, UPDATE, SELECT, or DELETE privilege on the ledger.
CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE SCHEMA IF NOT EXISTS guardian_gate_demo AUTHORIZATION guardian_gate_table_owner;
ALTER SCHEMA guardian_gate_demo OWNER TO guardian_gate_table_owner;

SET ROLE guardian_gate_table_owner;
CREATE TABLE IF NOT EXISTS guardian_gate_demo.ledger_entries (
    reference TEXT PRIMARY KEY,
    account TEXT NOT NULL,
    amount_minor BIGINT NOT NULL CHECK (amount_minor > 0),
    currency TEXT NOT NULL CHECK (currency ~ '^[A-Z]{3}$')
);
RESET ROLE;

REVOKE ALL ON SCHEMA guardian_gate_demo FROM PUBLIC;
GRANT USAGE ON SCHEMA guardian_gate_demo TO guardian_gate_function_owner;
GRANT INSERT ON guardian_gate_demo.ledger_entries TO guardian_gate_function_owner;
GRANT EXECUTE ON FUNCTION guardian_gate.consume_permit(uuid, text, text, text)
    TO guardian_gate_function_owner;
GRANT CREATE ON SCHEMA guardian_gate TO guardian_gate_function_owner;

SET ROLE guardian_gate_function_owner;
CREATE OR REPLACE FUNCTION guardian_gate.apply_demo_credit(
    p_permit_id UUID,
    p_target TEXT,
    p_parameters_json TEXT,
    p_params_sha256 TEXT
)
RETURNS BOOLEAN
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, pg_temp
AS $function$
DECLARE
    v_parameters JSONB;
    v_actual_sha256 TEXT;
BEGIN
    v_actual_sha256 := encode(public.digest(p_parameters_json, 'sha256'), 'hex');
    IF v_actual_sha256 <> p_params_sha256 THEN
        RETURN FALSE;
    END IF;

    BEGIN
        v_parameters := p_parameters_json::jsonb;
    EXCEPTION WHEN invalid_text_representation THEN
        RETURN FALSE;
    END;

    IF jsonb_typeof(v_parameters) <> 'object'
       OR NOT (v_parameters ? 'amount_minor')
       OR NOT (v_parameters ? 'currency')
       OR NOT (v_parameters ? 'reference') THEN
        RETURN FALSE;
    END IF;

    -- The action is fixed by this protected resource function; the caller
    -- cannot substitute a different action name and reuse the permit.
    IF NOT guardian_gate.consume_permit(
        p_permit_id,
        'ledger.credit',
        p_target,
        p_params_sha256
    ) THEN
        RETURN FALSE;
    END IF;

    INSERT INTO guardian_gate_demo.ledger_entries
        (reference, account, amount_minor, currency)
    VALUES (
        v_parameters ->> 'reference',
        p_target,
        (v_parameters ->> 'amount_minor')::BIGINT,
        v_parameters ->> 'currency'
    );

    RETURN TRUE;
END;
$function$;
RESET ROLE;

REVOKE CREATE ON SCHEMA guardian_gate FROM guardian_gate_function_owner;
REVOKE ALL ON FUNCTION guardian_gate.apply_demo_credit(uuid, text, text, text)
    FROM PUBLIC;
GRANT EXECUTE ON FUNCTION guardian_gate.apply_demo_credit(uuid, text, text, text)
    TO guardian_gate_executor;
REVOKE ALL ON guardian_gate_demo.ledger_entries
    FROM PUBLIC, guardian_gate_issuer, guardian_gate_executor;

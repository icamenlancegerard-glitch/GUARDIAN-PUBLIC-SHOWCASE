-- Run once as a database administrator after guardian-pg-gate install.
-- The executor group receives INSERT only; it cannot read or alter the table.
CREATE TABLE IF NOT EXISTS public.guardian_gate_demo_ledger (
    reference TEXT PRIMARY KEY,
    account TEXT NOT NULL,
    amount_minor BIGINT NOT NULL CHECK (amount_minor > 0),
    currency TEXT NOT NULL
);

GRANT INSERT ON public.guardian_gate_demo_ledger TO guardian_gate_executor;

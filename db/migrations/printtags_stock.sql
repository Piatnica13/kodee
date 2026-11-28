BEGIN;

CREATE TABLE IF NOT EXISTS printtags_batch (
    id uuid PRIMARY KEY,
    payload jsonb NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    confirmed_at timestamptz
);

CREATE TABLE IF NOT EXISTS printtags_receipt (
    batch_id uuid PRIMARY KEY REFERENCES printtags_batch(id),
    received_at timestamptz NOT NULL DEFAULT now()
);

COMMIT;

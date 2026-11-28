BEGIN;

CREATE TABLE IF NOT EXISTS printtags_item (
    serial varchar(64) PRIMARY KEY,
    batch_id uuid NOT NULL REFERENCES printtags_batch(id),
    product_id integer REFERENCES product(id) ON DELETE SET NULL,
    material varchar(6) NOT NULL,
    sold_at timestamptz,
    sale_id integer UNIQUE REFERENCES sale(id) ON DELETE SET NULL,
    CONSTRAINT ck_printtags_item_material CHECK (material IN ('gold', 'silver'))
);

CREATE INDEX IF NOT EXISTS ix_printtags_item_stock ON printtags_item (product_id, material, sold_at);
CREATE INDEX IF NOT EXISTS ix_printtags_item_batch ON printtags_item (batch_id);

COMMIT;

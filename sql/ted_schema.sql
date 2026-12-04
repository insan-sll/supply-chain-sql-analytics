-- Public EU procurement awards (TED), one row per contract award notice.
-- Real data, kept apart from the simulated ERP warehouse in schema.sql.
CREATE TABLE ted_public_awards (
    notice_number    VARCHAR PRIMARY KEY,   -- TED publication number, e.g. 841705-2026
    publication_date DATE NOT NULL,
    buyer            VARCHAR NOT NULL,      -- contracting authority as published
    title            VARCHAR,
    cpv              VARCHAR,               -- main CPV code
    cpv_division     VARCHAR CHECK (cpv_division IN ('31', '34', '42')),
    winners          VARCHAR,               -- winning suppliers, " | "-separated
    awarded_value    DECIMAL(14, 2) CHECK (awarded_value > 1),  -- NULL when unpublished; TED placeholders (0, 0.01, 1, -1) never stored
    value_basis      VARCHAR CHECK (value_basis IN ('total-value', 'tender-value')),
    currency         VARCHAR,
    url              VARCHAR NOT NULL,
    CHECK ((awarded_value IS NULL) = (value_basis IS NULL))
);

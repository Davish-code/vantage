CREATE EXTENSION IF NOT EXISTS postgis;

-- Raw charger records exactly as received (one row per source record)
CREATE TABLE IF NOT EXISTS chargers_raw (
  id SERIAL PRIMARY KEY, source TEXT NOT NULL, source_id TEXT, name TEXT, operator TEXT,
  lat DOUBLE PRECISION, lon DOUBLE PRECISION, connectors JSONB, power_kw DOUBLE PRECISION,
  points INT, status TEXT, last_seen DATE, licence TEXT, geom GEOMETRY(Point,4326)
);

-- Verified National Registry (after entity resolution)
CREATE TABLE IF NOT EXISTS registry (
  station_id TEXT PRIMARY KEY, name TEXT, operator TEXT, lat DOUBLE PRECISION, lon DOUBLE PRECISION,
  h3_res8 TEXT, class TEXT, connectors JSONB, power_kw DOUBLE PRECISION, points INT, status TEXT,
  sources TEXT[], verification_score REAL, last_seen DATE, is_synthetic BOOLEAN DEFAULT FALSE,
  geom GEOMETRY(Point,4326)
);

-- Demand and adequacy per H3 cell and vehicle class
CREATE TABLE IF NOT EXISTS cell_demand (
  h3 TEXT, vclass TEXT, ev_stock DOUBLE PRECISION, arrivals_peak DOUBLE PRECISION, erlangs DOUBLE PRECISION,
  PRIMARY KEY (h3, vclass)
);
CREATE TABLE IF NOT EXISTS cell_adequacy (
  h3 TEXT, vclass TEXT, cai REAL, confidence REAL, is_synthetic BOOLEAN DEFAULT FALSE,
  PRIMARY KEY (h3, vclass)
);
CREATE TABLE IF NOT EXISTS ledger (
  as_of DATE, scope TEXT, stations INT, points INT, kw DOUBLE PRECISION, source TEXT
);

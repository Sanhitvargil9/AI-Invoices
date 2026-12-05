CREATE SCHEMA IF NOT EXISTS staging;
CREATE TABLE IF NOT EXISTS staging.invoices (filename text PRIMARY KEY, payload jsonb NOT NULL);
CREATE TABLE IF NOT EXISTS staging.risk (filename text PRIMARY KEY, payload jsonb NOT NULL);

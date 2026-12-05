CREATE SCHEMA IF NOT EXISTS warehouse;
CREATE TABLE IF NOT EXISTS warehouse.dim_vendor (vendor_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, seller_name text UNIQUE NOT NULL);
CREATE TABLE IF NOT EXISTS warehouse.fact_invoice (filename text PRIMARY KEY, vendor_id bigint REFERENCES warehouse.dim_vendor, invoice_number text, invoice_date date, client_name text, net_amount numeric, tax_amount numeric, gross_amount numeric, risk_level text);

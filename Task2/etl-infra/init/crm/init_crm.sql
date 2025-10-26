-- init_crm.sql
\set ON_ERROR_STOP off

-- Создаем базу данных если не существует
SELECT 'Creating database bionicpro_crm...' as info;
CREATE DATABASE bionicpro_crm;

\c bionicpro_crm;

-- Маркетинговые кампании
CREATE TABLE IF NOT EXISTS marketing_campaigns (
    campaign_id SERIAL PRIMARY KEY,
    campaign_name VARCHAR(200) NOT NULL,
    status VARCHAR(20) DEFAULT 'active'
);

-- Лиды
CREATE TABLE IF NOT EXISTS leads (
    lead_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    campaign_id INTEGER REFERENCES marketing_campaigns(campaign_id),
    lead_source VARCHAR(100) NOT NULL,
    lead_status VARCHAR(50) DEFAULT 'new',
    region_code VARCHAR(10) NOT NULL
);

-- Взаимодействия с клиентами
CREATE TABLE IF NOT EXISTS customer_interactions (
    interaction_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    external_user_id VARCHAR(100),
    interaction_type VARCHAR(50) NOT NULL,
    satisfaction_score INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Продукты
CREATE TABLE IF NOT EXISTS products_services (
    product_id SERIAL PRIMARY KEY,
    product_name VARCHAR(200) NOT NULL,
    product_type VARCHAR(50) NOT NULL,
    price DECIMAL(10,2) NOT NULL
);

-- Продажи
CREATE TABLE IF NOT EXISTS sales (
    sale_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    external_user_id VARCHAR(100),
    product_id INTEGER REFERENCES products_services(product_id),
    sale_date DATE NOT NULL,
    total_amount DECIMAL(10,2) NOT NULL,
    region_code VARCHAR(10) NOT NULL
);

-- Индексы
CREATE INDEX IF NOT EXISTS idx_sales_user_id ON sales(external_user_id);
CREATE INDEX IF NOT EXISTS idx_interactions_user_id ON customer_interactions(external_user_id);

SELECT 'CRM database initialized successfully' as status;
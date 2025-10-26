-- init_oltp.sql
\set ON_ERROR_STOP off

-- Создаем базу данных если не существует
SELECT 'Creating database bionicpro_oltp...' as info;
CREATE DATABASE bionicpro_oltp;

\c bionicpro_oltp;

-- Регионы
CREATE TABLE IF NOT EXISTS regions (
    region_id SERIAL PRIMARY KEY,
    region_code VARCHAR(10) UNIQUE NOT NULL,
    region_name VARCHAR(100) NOT NULL
);

-- Пользователи
CREATE TABLE IF NOT EXISTS users (
    user_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    external_user_id VARCHAR(100) UNIQUE NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    first_name VARCHAR(100) NOT NULL,
    last_name VARCHAR(100) NOT NULL,
    region_id INTEGER REFERENCES regions(region_id),
    registration_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    is_active BOOLEAN DEFAULT true
);

-- Протезы
CREATE TABLE IF NOT EXISTS prostheses (
    prosthesis_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    serial_number VARCHAR(100) UNIQUE NOT NULL,
    user_id UUID REFERENCES users(user_id),
    type_name VARCHAR(100) NOT NULL,
    manufacture_date DATE NOT NULL,
    warranty_end_date DATE NOT NULL,
    status VARCHAR(20) DEFAULT 'active'
);

-- Сессии использования
CREATE TABLE IF NOT EXISTS usage_sessions (
    session_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    prosthesis_id UUID REFERENCES prostheses(prosthesis_id),
    start_time TIMESTAMP NOT NULL,
    end_time TIMESTAMP,
    duration_minutes INTEGER,
    battery_start_level INTEGER,
    battery_end_level INTEGER,
    movements_count INTEGER DEFAULT 0,
    avg_response_time_ms DECIMAL(10,2)
);

-- Индексы
CREATE INDEX IF NOT EXISTS idx_prostheses_user_id ON prostheses(user_id);
CREATE INDEX IF NOT EXISTS idx_usage_sessions_prosthesis_id ON usage_sessions(prosthesis_id);
CREATE INDEX IF NOT EXISTS idx_usage_sessions_start_time ON usage_sessions(start_time);

SELECT 'OLTP database initialized successfully' as status;
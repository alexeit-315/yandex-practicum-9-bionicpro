-- Создаем основную таблицу витрины (соответствующую реальной структуре из БД)
CREATE TABLE IF NOT EXISTS user_reports_mart (
    user_id TEXT,
    external_user_id TEXT,
    report_date DATE,
    region_code TEXT,
    first_name TEXT,
    last_name TEXT,
    prosthesis_type TEXT,
    total_usage_minutes BIGINT,
    avg_response_time_ms DOUBLE PRECISION,
    movements_count BIGINT,
    error_count BIGINT,
    battery_health DOUBLE PRECISION,
    total_spent DOUBLE PRECISION,
    satisfaction_score_avg DOUBLE PRECISION,
    last_service_date DATE,
    health_risk_score DOUBLE PRECISION,
    maintenance_priority TEXT
);

-- Индексы для производительности
CREATE INDEX IF NOT EXISTS idx_user_reports_mart_region_date ON user_reports_mart(region_code, report_date);
CREATE INDEX IF NOT EXISTS idx_user_reports_mart_user_id ON user_reports_mart(user_id);
CREATE INDEX IF NOT EXISTS idx_user_reports_mart_external_user ON user_reports_mart(external_user_id);
CREATE INDEX IF NOT EXISTS idx_user_reports_mart_report_date ON user_reports_mart(report_date);

SELECT 'PostgreSQL Data Mart schema created successfully' as status;
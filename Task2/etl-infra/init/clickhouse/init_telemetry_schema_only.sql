-- init_telemetry_schema_only.sql
-- ТОЛЬКО создание схемы, БЕЗ данных

CREATE DATABASE IF NOT EXISTS bionicpro_telemetry;

-- Сырые данные телеметрии
CREATE TABLE IF NOT EXISTS bionicpro_telemetry.raw_telemetry (
    device_id UUID,
    user_id UUID,
    timestamp DateTime64(3),
    region_code LowCardinality(String),
    battery_level UInt8,
    response_time_ms Float32,
    movement_detected UInt8,
    movement_type LowCardinality(String),
    error_code String,
    device_status LowCardinality(String),
    _inserted_at DateTime DEFAULT now()
) ENGINE = MergeTree()
PARTITION BY toYYYYMM(timestamp)
ORDER BY (region_code, device_id, timestamp)
SETTINGS index_granularity = 8192;

-- Ежедневные агрегаты по устройствам
CREATE TABLE IF NOT EXISTS bionicpro_telemetry.daily_device_metrics (
    device_id UUID,
    user_id UUID,
    region_code LowCardinality(String),
    date Date,
    total_usage_minutes UInt32,
    sessions_count UInt16,
    avg_response_time_ms Float32,
    movements_count UInt32,
    avg_battery_consumption Float32,
    error_count UInt16,
    _processed_at DateTime DEFAULT now()
) ENGINE = MergeTree()
PARTITION BY date
ORDER BY (region_code, user_id, device_id, date)
SETTINGS index_granularity = 8192;

SELECT 'Telemetry schema created successfully' as status;
class SQLQueries:
    """Класс для хранения SQL запросов"""

    # Запросы для извлечения данных из CRM
    CRM_CUSTOMER_DATA = """
    SELECT
        s.external_user_id,
        s.region_code,
        SUM(s.total_amount) as total_spent,
        AVG(ci.satisfaction_score) as satisfaction_score_avg,
        COUNT(DISTINCT s.sale_id) as purchase_count,
        MAX(s.sale_date) as last_purchase_date
    FROM sales s
    LEFT JOIN customer_interactions ci ON s.external_user_id = ci.external_user_id
    GROUP BY s.external_user_id, s.region_code
    """

    # Запросы для извлечения данных из OLTP
    OLTP_USER_PROSTHESIS_DATA = """
    SELECT
        u.external_user_id,
        u.first_name,
        u.last_name,
        r.region_code,
        p.type_name as prosthesis_type,
        p.manufacture_date,
        p.warranty_end_date,
        MAX(us.start_time) as last_usage_date
    FROM users u
    JOIN regions r ON u.region_id = r.region_id
    JOIN prostheses p ON u.user_id = p.user_id
    LEFT JOIN usage_sessions us ON p.prosthesis_id = us.prosthesis_id
    WHERE u.is_active = true
    GROUP BY u.external_user_id, u.first_name, u.last_name, r.region_code,
             p.type_name, p.manufacture_date, p.warranty_end_date
    """

    # Запросы для телеметрии (остаются для ClickHouse)
    TELEMETRY_DAILY_METRICS = """
    SELECT
        user_id,
        region_code,
        date as report_date,
        total_usage_minutes,
        avg_response_time_ms,
        movements_count,
        error_count,
        avg_battery_consumption as battery_health
    FROM bionicpro_telemetry.daily_device_metrics
    WHERE date = today() - 1
    """

    # CHANGED: Валидационный запрос для PostgreSQL
    VALIDATION_QUERY = """
    SELECT
        COUNT(*) as total_records,
        COUNT(DISTINCT user_id) as unique_users,
        SUM(CASE WHEN total_usage_minutes IS NULL THEN 1 ELSE 0 END) as null_usage_count,
        SUM(CASE WHEN battery_health < 0 OR battery_health > 100 THEN 1 ELSE 0 END) as invalid_battery_count
    FROM user_reports_mart
    WHERE report_date = CURRENT_DATE - INTERVAL '1 day'
    """
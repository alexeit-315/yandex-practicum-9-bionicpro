import logging
import psycopg2.extras
from datetime import datetime, timedelta, date
from typing import Dict, Any
from app.db.database import get_db_connection

logging.basicConfig(level=logging.DEBUG, format="%(asctime)s [%(levelname)s] %(message)s")

class ReportService:
    def __init__(self):
        self.db_conn = get_db_connection()

    def _serialize_dates(self, data):
        """Рекурсивно преобразует все объекты date/datetime в ISO строки"""
        if isinstance(data, list):
            return [self._serialize_dates(item) for item in data]
        elif isinstance(data, dict):
            return {k: self._serialize_dates(v) for k, v in data.items()}
        elif isinstance(data, (datetime, date)):
            return data.isoformat()
        else:
            return data

    def get_user_report(self, user_id: str) -> Dict[str, Any]:
        """Generate user report for the last 7 days"""
        logging.debug(f"🔹 Генерация отчёта для пользователя: {user_id}")

        end_date = datetime.now().date()
        start_date = end_date - timedelta(days=7)

        query = """
        SELECT
            user_id,
            external_user_id,
            report_date,
            region_code,
            first_name,
            last_name,
            prosthesis_type,
            total_usage_minutes,
            avg_response_time_ms,
            movements_count,
            error_count,
            battery_health,
            total_spent,
            satisfaction_score_avg,
            last_service_date,
            health_risk_score,
            maintenance_priority
        FROM user_reports_daily_mv
        WHERE external_user_id = %s
          AND report_date BETWEEN %s AND %s
        ORDER BY report_date DESC
        """

        logging.debug(f"SQL запрос: {query.strip()}")
        logging.debug(f"Параметры: user_id={user_id}, start={start_date}, end={end_date}")

        try:
            with self.db_conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cursor:
                cursor.execute(query, (user_id, start_date, end_date))
                results = cursor.fetchall()

                report_data = [dict(row) for row in results]
                summary = self._calculate_summary(report_data)

                # Сериализация дат перед возвратом
                report_data = self._serialize_dates(report_data)
                summary = self._serialize_dates(summary)

                logging.debug(f"✅ Отчёт сформирован: {len(report_data)} строк, "
                              f"период {start_date} — {end_date}")

                return {
                    "user_id": user_id,
                    "report_period": {
                        "start_date": start_date.isoformat(),
                        "end_date": end_date.isoformat()
                    },
                    "summary": summary,
                    "daily_data": report_data,
                    "generated_at": datetime.now().isoformat()
                }

        except Exception as e:
            logging.error(f"❌ Ошибка при формировании отчета: {e}")
            raise Exception(f"Database error: {str(e)}")

    def _calculate_summary(self, daily_data: list) -> Dict[str, Any]:
        """Calculate summary statistics from daily data"""
        if not daily_data:
            return {}

        total_usage = sum(day.get('total_usage_minutes', 0) for day in daily_data)
        avg_response = sum(day.get('avg_response_time_ms', 0) for day in daily_data) / len(daily_data)
        total_movements = sum(day.get('movements_count', 0) for day in daily_data)
        total_errors = sum(day.get('error_count', 0) for day in daily_data)
        avg_battery = sum(day.get('battery_health', 0) for day in daily_data) / len(daily_data)

        return {
            "total_usage_minutes": total_usage,
            "avg_response_time_ms": round(avg_response, 2),
            "total_movements": total_movements,
            "total_errors": total_errors,
            "avg_battery_health": round(avg_battery, 2),
            "days_analyzed": len(daily_data)
        }

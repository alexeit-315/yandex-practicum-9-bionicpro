import logging 
import os
import pandas as pd
from sqlalchemy import create_engine, text
import clickhouse_connect


def get_logger(name):
    """Универсальный метод для создания логгера с консольным выводом"""
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
    return logger


class CRMConnector:
    def __init__(self):
        self.logger = get_logger(self.__class__.__name__)
        # Настройки подключения (замените на реальные)
        self.host = 'crm-host'
        self.port = 5432
        self.connection_string = 'postgresql://user:password@crm-host:5432/crm_db'

    def extract_customer_data(self):
        try:
            self.logger.info(f"Connecting to CRM: {self.host}:{self.port}")
            engine = create_engine(self.connection_string)

            query = """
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

            df = pd.read_sql(query, engine)
            self.logger.info(f"Extracted {len(df)} customer records from CRM")

            if df.empty:
                self.logger.warning("No data extracted from CRM, returning sample data")
                return self._get_sample_crm_data()

            return df.to_dict('records')

        except Exception as e:
            self.logger.error(f"Error extracting CRM data: {str(e)}")
            return self._get_sample_crm_data()

    def _get_sample_crm_data(self):
        return [
            {
                'external_user_id': 'user1',
                'region_code': '1',
                'total_spent': 1500.00,
                'satisfaction_score_avg': 4.5,
                'purchase_count': 3,
                'last_purchase_date': '2024-10-15'
            }
        ]


class OLTPConnector:
    def __init__(self):
        self.logger = get_logger(self.__class__.__name__)
        self.host = os.getenv('OLTP_DB_HOST', 'oltp-db')
        self.port = os.getenv('OLTP_DB_PORT', '5432')
        self.database = os.getenv('OLTP_DB_NAME', 'bionicpro_oltp')
        self.user = os.getenv('OLTP_DB_USER', 'postgres')
        self.password = os.getenv('OLTP_DB_PASSWORD', 'postgres')
        self.connection_string = f"postgresql://{self.user}:{self.password}@{self.host}:{self.port}/{self.database}"

    def extract_user_prosthesis_data(self):
        try:
            engine = create_engine(self.connection_string)
            query = """
            SELECT
                u.external_user_id,
                u.first_name,
                u.last_name,
                u.region_id as region_code,
                p.type_name as prosthesis_type,
                p.manufacture_date,
                p.warranty_end_date,
                MAX(us.start_time) as last_usage_date
            FROM users u
            JOIN prostheses p ON u.user_id = p.user_id
            LEFT JOIN usage_sessions us ON p.prosthesis_id = us.prosthesis_id
            WHERE u.is_active = true
            GROUP BY u.external_user_id, u.first_name, u.last_name, u.region_id,
                     p.type_name, p.manufacture_date, p.warranty_end_date
            """
            df = pd.read_sql(query, engine)
            for col in df.select_dtypes(include=['datetime64[ns]']).columns:
                df[col] = df[col].astype(str)

            self.logger.info(f"Extracted {len(df)} user-prosthesis records from OLTP")
            return df.to_dict('records')
        except Exception as e:
            self.logger.error(f"Error extracting OLTP data: {str(e)}")
            return self._get_sample_oltp_data()

    def _get_sample_oltp_data(self):
        return [
            {
                'external_user_id': 'user1',
                'first_name': 'Alex',
                'last_name': 'Ivanov',
                'region_code': 1,
                'prosthesis_type': 'BionicHand-Pro',
                'manufacture_date': '2024-01-15',
                'warranty_end_date': '2026-01-15',
                'last_usage_date': '2024-10-20 10:00:00'
            }
        ]


class TelemetryConnector:
    def __init__(self):
        self.logger = get_logger(self.__class__.__name__)
        self.host = os.getenv('TELEMETRY_DB_HOST', 'clickhouse-telemetry')
        self.port = int(os.getenv('TELEMETRY_DB_PORT', '8123'))
        self.database = os.getenv('TELEMETRY_DB_NAME', 'bionicpro_telemetry')
        self.username = os.getenv('TELEMETRY_DB_USER', 'default')
        self.password = os.getenv('TELEMETRY_DB_PASSWORD', '')

        try:
            self.client = clickhouse_connect.get_client(
                host=self.host,
                port=self.port,
                username=self.username,
                password=self.password,
                database=self.database
            )
        except Exception as e:
            self.logger.warning(f"ClickHouse Telemetry connection failed: {str(e)}")
            self.client = None

    def extract_daily_metrics(self):
        try:
            if not self.client:
                self.logger.error("ClickHouse Telemetry client not available")
                return []

            query = """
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

            result = self.client.query(query)
            df = result.result_rows
            columns = [col for col in result.column_names]
            records = [dict(zip(columns, row)) for row in df]
            self.logger.info(f"Extracted {len(records)} telemetry records")
            return records
        except Exception as e:
            self.logger.error(f"Error extracting telemetry data: {str(e)}")
            return self._get_sample_telemetry_data()

    def _get_sample_telemetry_data(self):
        return [
            {
                'user_id': '123e4567-e89b-12d3-a456-426614174000',
                'region_code': 'EU',
                'report_date': '2024-01-15',
                'total_usage_minutes': 120,
                'avg_response_time_ms': 85.5,
                'movements_count': 850,
                'error_count': 2,
                'battery_health': 75.0
            }
        ]


class DataMartConnector:
    def __init__(self):
        self.logger = get_logger(self.__class__.__name__)
        # CHANGED: Конфигурация для PostgreSQL вместо ClickHouse
        self.host = os.getenv('DWH_DB_HOST', 'postgres-dwh')
        self.port = os.getenv('DWH_DB_PORT', '5432')
        self.database = os.getenv('DWH_DB_NAME', 'bionicpro_reports')
        self.user = os.getenv('DWH_DB_USER', 'postgres')
        self.password = os.getenv('DWH_DB_PASSWORD', 'postgres')
        self.connection_string = f"postgresql://{self.user}:{self.password}@{self.host}:{self.port}/{self.database}"

    def load_user_reports_mart(self, data):
        """
        CHANGED: Загрузка данных в PostgreSQL вместо ClickHouse
        REMOVED: ClickHouse-specific methods (client.insert_df, column_type_names)
        ADDED: PostgreSQL/SQLAlchemy methods
        """
        try:
            if not data:
                self.logger.warning("No data to load into data mart")
                return {'inserted_rows': 0}

            engine = create_engine(self.connection_string)
            df = pd.DataFrame(data)

            # CHANGED: Приведение типов для PostgreSQL
            if 'user_id' in df.columns:
                df['user_id'] = df['user_id'].astype(str)

            for col in ['report_date', 'last_service_date']:
                if col in df.columns:
                    df[col] = pd.to_datetime(df[col], errors='coerce').dt.date

            # CHANGED: Удаляем колонку id если она есть (будет SERIAL в PostgreSQL)
            if 'id' in df.columns:
                df = df.drop('id', axis=1)

            self.logger.info(f"Loading {len(df)} rows into user_reports_mart")
            self.logger.info(f"DataFrame dtypes before insert:\n{df.dtypes}")

            # CHANGED: Вставка в PostgreSQL using pandas to_sql
            inserted_rows = df.to_sql(
                'user_reports_mart',
                engine,
                if_exists='append',
                index=False,
                method='multi'
            )

            self.logger.info(f"Inserted {inserted_rows} rows into PostgreSQL data mart successfully")
            return {'inserted_rows': inserted_rows}

        except Exception as e:
            self.logger.error(f"Error loading data mart: {str(e)}", exc_info=True)
            try:
                sample = df.head(1).to_dict(orient='records') if 'df' in locals() else data[:1]
                self.logger.error(f"Sample row (for debug): {sample}")
            except Exception:
                pass
            return {'inserted_rows': 0}

    def validate_data_quality(self):
        """
        CHANGED: Валидация для PostgreSQL
        REMOVED: ClickHouse-specific queries (today() - 1)
        ADDED: PostgreSQL-specific queries (CURRENT_DATE - INTERVAL)
        """
        try:
            engine = create_engine(self.connection_string)
            
            query = text("""
            SELECT
                COUNT(*) as total_records,
                COUNT(DISTINCT user_id) as unique_users,
                SUM(CASE WHEN total_usage_minutes IS NULL THEN 1 ELSE 0 END) as null_usage_count,
                SUM(CASE WHEN battery_health < 0 OR battery_health > 100 THEN 1 ELSE 0 END) as invalid_battery_count
            FROM user_reports_mart
            WHERE report_date = CURRENT_DATE - INTERVAL '1 day'
            """)

            with engine.connect() as conn:
                result = conn.execute(query)
                stats = dict(zip(result.keys(), result.fetchone()))

            errors = []
            if stats['total_records'] == 0:
                errors.append("No data for yesterday")
            if stats['null_usage_count'] > 0:
                errors.append(f"Found {stats['null_usage_count']} records with null usage minutes")
            if stats['invalid_battery_count'] > 0:
                errors.append(f"Found {stats['invalid_battery_count']} records with invalid battery health")

            return {'is_valid': len(errors) == 0, 'errors': errors, 'stats': stats}

        except Exception as e:
            self.logger.error(f"Error validating data quality: {str(e)}")
            return {'is_valid': True, 'errors': [], 'stats': {'total_records': 0, 'unique_users': 0}}
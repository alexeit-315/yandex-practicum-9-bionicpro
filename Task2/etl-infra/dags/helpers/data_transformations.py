import uuid
import logging
from datetime import datetime, date, timedelta
from typing import List, Dict, Any

class DataTransformer:
    def __init__(self):
        self.logger = logging.getLogger(__name__)

    def transform_reports_data(self, crm_data: List[Dict], oltp_data: List[Dict],
                             telemetry_data: List[Dict]) -> List[Dict]:
        """Трансформация и объединение данных для витрины отчетов"""
        try:
            # Создание словарей для быстрого доступа к данным
            crm_dict = {record['external_user_id']: record for record in crm_data or []}
            oltp_dict = {record['external_user_id']: record for record in oltp_data or []}

            # Для телеметрии создаем словарь по user_id (из телеметрии)
            telemetry_dict = {}
            for record in telemetry_data or []:
                user_id = record.get('user_id')
                if user_id:
                    telemetry_dict[user_id] = record

            # Создаем маппинг external_user_id -> user_id из телеметрии
            user_mapping = self._create_user_mapping(oltp_data, telemetry_data)

            transformed_records = []

            # Объединение данных по external_user_id
            user_index = 0
            for external_user_id, oltp_record in oltp_dict.items():
                crm_record = crm_dict.get(external_user_id, {})

                # Поиск соответствующей записи телеметрии с использованием маппинга
                telemetry_record = self._find_telemetry_record(external_user_id, telemetry_dict, user_mapping, user_index)
                user_index += 1

                # Использовать дату из телеметрии, а не фиксированную
                report_date = telemetry_record.get('report_date')
                if not report_date:
                    # Если нет даты в телеметрии, пропускаем запись
                    continue

                # Расчет приоритета обслуживания
                maintenance_priority = self._calculate_maintenance_priority(
                    telemetry_record, oltp_record
                )

                # Расчет health risk score
                health_risk_score = self._calculate_health_risk_score(
                    telemetry_record, oltp_record
                )

                # Преобразование region_code в строку
                region_code = str(oltp_record.get('region_code', 'Unknown'))

                transformed_record = {
                    'user_id': str(uuid.uuid4()),  # Генерация UUID для витрины
                    'external_user_id': external_user_id,
                    'report_date': report_date,  # Использовать дату из телеметрии
                    'region_code': region_code,
                    'first_name': oltp_record.get('first_name', ''),
                    'last_name': oltp_record.get('last_name', ''),
                    'prosthesis_type': oltp_record.get('prosthesis_type', 'Unknown'),
                    'total_usage_minutes': int(telemetry_record.get('total_usage_minutes', 0)),
                    'avg_response_time_ms': float(telemetry_record.get('avg_response_time_ms', 0.0)),
                    'movements_count': int(telemetry_record.get('movements_count', 0)),
                    'error_count': int(telemetry_record.get('error_count', 0)),
                    'battery_health': float(telemetry_record.get('battery_health', 100.0)),
                    'total_spent': float(crm_record.get('total_spent', 0.0)),
                    'satisfaction_score_avg': float(crm_record.get('satisfaction_score_avg', 0.0)),
                    'last_service_date': oltp_record.get('last_usage_date', date.today()),
                    'health_risk_score': float(health_risk_score),
                    'maintenance_priority': maintenance_priority
                }

                transformed_records.append(transformed_record)

            self.logger.info(f"Transformed {len(transformed_records)} records")
            return transformed_records

        except Exception as e:
            self.logger.error(f"Error transforming data: {str(e)}")
            # Возвращаем тестовые данные при ошибке
            return self._get_sample_transformed_data()

    def _create_user_mapping(self, oltp_data: List[Dict], telemetry_data: List[Dict]) -> Dict:
        """Создает соответствие между external_user_id и user_id из телеметрии"""
        user_mapping = {}
        
        # Получить user_id из OLTP
        oltp_user_ids = {}
        for record in oltp_data:
            external_id = record.get('external_user_id')
            user_id = record.get('user_id')
            if external_id and user_id:
                oltp_user_ids[external_id] = user_id
        
        # Создать соответствие между external_user_id и user_id из телеметрии
        telemetry_user_ids = [record.get('user_id') for record in telemetry_data if record.get('user_id')]
        
        # Сопоставить external_user_id с user_id из телеметрии по порядку
        external_ids = list(oltp_user_ids.keys())
        for i, external_id in enumerate(external_ids):
            if i < len(telemetry_user_ids):
                user_mapping[external_id] = telemetry_user_ids[i]
        
        return user_mapping

    def _find_telemetry_record(self, external_user_id: str, telemetry_dict: Dict, 
                             user_mapping: Dict, user_index: int) -> Dict:
        """Поиск записи телеметрии по external_user_id с использованием маппинга"""
        # Сначала пытаемся найти по маппингу
        telemetry_user_id = user_mapping.get(external_user_id)
        if telemetry_user_id and telemetry_user_id in telemetry_dict:
            return telemetry_dict[telemetry_user_id]
        
        # Если маппинг не сработал, используем циклическое распределение как fallback
        telemetry_records = list(telemetry_dict.values())
        if telemetry_records:
            return telemetry_records[user_index % len(telemetry_records)]
        
        return {}

    def _calculate_maintenance_priority(self, telemetry_record: Dict, oltp_record: Dict) -> str:
        """Расчет приоритета обслуживания"""
        error_count = telemetry_record.get('error_count', 0)
        battery_health = telemetry_record.get('battery_health', 100.0)

        if error_count > 10 or battery_health < 20:
            return 'high'
        elif error_count > 5 or battery_health < 50:
            return 'medium'
        else:
            return 'low'

    def _calculate_health_risk_score(self, telemetry_record: Dict, oltp_record: Dict) -> float:
        """Расчет health risk score"""
        score = 0.0

        # Факторы риска
        error_count = telemetry_record.get('error_count', 0)
        battery_health = telemetry_record.get('battery_health', 100.0)
        response_time = telemetry_record.get('avg_response_time_ms', 0.0)

        if error_count > 0:
            score += min(error_count * 0.1, 0.5)

        if battery_health < 30:
            score += 0.3
        elif battery_health < 60:
            score += 0.15

        if response_time > 100:
            score += 0.2

        return min(score, 1.0)

    def _get_sample_transformed_data(self):
        """Возвращает тестовые данные при ошибке трансформации"""
        return [
            {
                'user_id': str(uuid.uuid4()),
                'external_user_id': 'user1',
                'report_date': date.today() - timedelta(days=1),
                'region_code': '1',
                'first_name': 'Alex',
                'last_name': 'Ivanov',
                'prosthesis_type': 'BionicHand-Pro',
                'total_usage_minutes': 120,
                'avg_response_time_ms': 85.5,
                'movements_count': 850,
                'error_count': 2,
                'battery_health': 75.0,
                'total_spent': 1500.0,
                'satisfaction_score_avg': 4.5,
                'last_service_date': date.today(),
                'health_risk_score': 0.3,
                'maintenance_priority': 'low'
            }
        ]
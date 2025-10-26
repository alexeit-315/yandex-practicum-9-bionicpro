from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.operators.dummy import DummyOperator
from airflow.utils.dates import days_ago
import logging

from helpers.database_connectors import (
    CRMConnector,
    OLTPConnector,
    TelemetryConnector,
    DataMartConnector
)
from helpers.data_transformations import DataTransformer

# Настройки DAG
default_args = {
    'owner': 'bionicpro-reports',
    'depends_on_past': False,
    'start_date': days_ago(1),
    'email_on_failure': False,
    'email_on_retry': False,
    'retries': 1,
    'retry_delay': timedelta(minutes=5),
}

dag = DAG(
    'etl_reports_dag',
    default_args=default_args,
    description='ETL Pipeline for BionicPro Reports Data Mart',
    schedule_interval='0 2 * * *',  # Ежедневно в 2:00
    catchup=False,
    tags=['bionicpro', 'reports', 'etl']
)

def extract_crm_data(**context):
    """Извлечение данных из CRM системы"""
    logger = logging.getLogger(__name__)
    try:
        # Заглушка для отправки логов в Message Queue
        # message_queue.send_log('Starting CRM data extraction')

        crm_connector = CRMConnector()
        crm_data = crm_connector.extract_customer_data()

        context['ti'].xcom_push(key='crm_data', value=crm_data)
        logger.info(f"Extracted {len(crm_data)} records from CRM")

        # Заглушка для отправки логов в Message Queue
        # message_queue.send_log('CRM data extraction completed')

        return f"Extracted {len(crm_data)} CRM records"
    except Exception as e:
        logger.error(f"Error extracting CRM data: {str(e)}")
        # message_queue.send_log(f'CRM extraction error: {str(e)}')
        raise

def extract_oltp_data(**context):
    """Извлечение данных из OLTP системы"""
    logger = logging.getLogger(__name__)
    try:
        # message_queue.send_log('Starting OLTP data extraction')

        oltp_connector = OLTPConnector()
        oltp_data = oltp_connector.extract_user_prosthesis_data()

        context['ti'].xcom_push(key='oltp_data', value=oltp_data)
        logger.info(f"Extracted {len(oltp_data)} records from OLTP")

        # message_queue.send_log('OLTP data extraction completed')

        return f"Extracted {len(oltp_data)} OLTP records"
    except Exception as e:
        logger.error(f"Error extracting OLTP data: {str(e)}")
        # message_queue.send_log(f'OLTP extraction error: {str(e)}')
        raise

def extract_telemetry_data(**context):
    """Извлечение данных телеметрии"""
    import uuid
    import json
    import datetime
    import logging

    logger = logging.getLogger(__name__)

    try:
        telemetry_connector = TelemetryConnector()
        telemetry_data = telemetry_connector.extract_daily_metrics()

        # Универсальная сериализация для UUID, datetime, date
        def serialize_objects(obj):
            if isinstance(obj, uuid.UUID):
                return str(obj)
            elif isinstance(obj, (datetime.datetime, datetime.date)):
                return obj.isoformat()
            return str(obj)

        telemetry_data_serializable = json.loads(json.dumps(telemetry_data, default=serialize_objects))

        context['ti'].xcom_push(key='telemetry_data', value=telemetry_data_serializable)
        logger.info(f"Extracted {len(telemetry_data_serializable)} telemetry records")

        return f"Extracted {len(telemetry_data_serializable)} telemetry records"

    except Exception as e:
        logger.error(f"Error extracting telemetry data: {str(e)}")
        raise

def transform_data(**context):
    """Трансформация и объединение данных"""
    logger = logging.getLogger(__name__)
    try:
        # message_queue.send_log('Starting data transformation')

        # Получение данных из предыдущих задач
        ti = context['ti']
        crm_data = ti.xcom_pull(task_ids='extract_crm_data', key='crm_data')
        oltp_data = ti.xcom_pull(task_ids='extract_oltp_data', key='oltp_data')
        telemetry_data = ti.xcom_pull(task_ids='extract_telemetry_data', key='telemetry_data')

        # Трансформация данных
        transformer = DataTransformer()
        transformed_data = transformer.transform_reports_data(
            crm_data, oltp_data, telemetry_data
        )

        context['ti'].xcom_push(key='transformed_data', value=transformed_data)
        logger.info(f"Transformed {len(transformed_data)} records for data mart")

        # message_queue.send_log('Data transformation completed')

        return f"Transformed {len(transformed_data)} records"
    except Exception as e:
        logger.error(f"Error transforming data: {str(e)}")
        # message_queue.send_log(f'Data transformation error: {str(e)}')
        raise

def load_data_mart(**context):
    """Загрузка данных в витрину отчетов"""
    logger = logging.getLogger(__name__)
    try:
        # message_queue.send_log('Starting data mart loading')

        # Получение трансформированных данных
        ti = context['ti']
        transformed_data = ti.xcom_pull(task_ids='transform_data', key='transformed_data')

        # Загрузка в Data Mart
        datamart_connector = DataMartConnector()
        load_result = datamart_connector.load_user_reports_mart(transformed_data)

        logger.info(f"Loaded {load_result['inserted_rows']} rows into data mart")

        # message_queue.send_log('Data mart loading completed')

        return f"Loaded {load_result['inserted_rows']} rows into data mart"
    except Exception as e:
        logger.error(f"Error loading data mart: {str(e)}")
        # message_queue.send_log(f'Data mart loading error: {str(e)}')
        raise

def validate_data_mart(**context):
    """Валидация данных в витрине"""
    logger = logging.getLogger(__name__)
    try:
        # message_queue.send_log('Starting data validation')

        datamart_connector = DataMartConnector()
        validation_result = datamart_connector.validate_data_quality()

        if validation_result['is_valid']:
            logger.info("Data mart validation passed")
            # message_queue.send_log('Data validation passed')
            return "Data mart validation passed"
        else:
            error_msg = f"Data validation failed: {validation_result['errors']}"
            logger.error(error_msg)
            # message_queue.send_log(f'Data validation failed: {validation_result["errors"]}')
            raise Exception(error_msg)

    except Exception as e:
        logger.error(f"Error validating data mart: {str(e)}")
        # message_queue.send_log(f'Data validation error: {str(e)}')
        raise

# Определение задач DAG
start_task = DummyOperator(task_id='start_etl', dag=dag)
end_task = DummyOperator(task_id='end_etl', dag=dag)

extract_crm_task = PythonOperator(
    task_id='extract_crm_data',
    python_callable=extract_crm_data,
    provide_context=True,
    dag=dag
)

extract_oltp_task = PythonOperator(
    task_id='extract_oltp_data',
    python_callable=extract_oltp_data,
    provide_context=True,
    dag=dag
)

extract_telemetry_task = PythonOperator(
    task_id='extract_telemetry_data',
    python_callable=extract_telemetry_data,
    provide_context=True,
    dag=dag
)

transform_task = PythonOperator(
    task_id='transform_data',
    python_callable=transform_data,
    provide_context=True,
    dag=dag
)

load_task = PythonOperator(
    task_id='load_data_mart',
    python_callable=load_data_mart,
    provide_context=True,
    dag=dag
)

validate_task = PythonOperator(
    task_id='validate_data_mart',
    python_callable=validate_data_mart,
    provide_context=True,
    dag=dag
)

# Определение зависимостей задач
start_task >> [extract_crm_task, extract_oltp_task, extract_telemetry_task] >> transform_task
transform_task >> load_task >> validate_task >> end_task
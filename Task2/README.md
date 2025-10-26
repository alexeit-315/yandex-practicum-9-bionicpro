
# Задание 2. Разработка сервиса отчётов

## Задача 1. Создание архитектуры решения для подготовки и получения отчётов
Для реализации задач по объединению данных из различных источников и формированию витрины отчётности в БД OLAP подготовлены диаграммы компонентов (согласно нотации C4) Data Orchestration и Reports Service.

## Задача 2. Разработка Airflow DAG
Реализован (с использованием Airflow) ETL-процесс, обеспечивающий извлечение данных из нескольких систем (CRM, OLTP, Телеметрия) и их запись в базу OLAP.

## Задача 3-5.
Подготовлена витрина в разрезе клиентов.

Настроено расписание выгрузки данных на ежедневный запуск в 1:00.

Разработан Reports Service, обеспечивающий предоставление пользователю отчета на основе заранее подготовленных данных из из OLAP-базы. Доступ предоставляется к собственным данным после аутентификации.

Для запуска приложения, проверки готовности и заполнения его тестовыми данными можно воспользоваться подготовленным скриптом:
```bash
python ./Task2/run_app.py
```

Для ручного заполнения БД Телеметрии можно воспользоваться скриптом:
```bash
python ./Task2/etl-infra/generate_telemetry.py
```

Для ручного запуска DAG:
```bash
docker-compose exec airflow-webserver airflow dags trigger etl_reports_dag
```

Для просмотра состояния задания DAG:
```bash
winpty docker-compose exec airflow-scheduler airflow dags list-runs -d etl_reports_dag
```
Для просмотра данных в БД DWH после выгрузки данных:
```bash
docker exec -it bionicpro_postgres_dwh psql -U postgres -d bionicpro_reports -c "SELECT user_id, external_user_id, report_date, region_code, first_name, last_name, prosthesis_type, total_usage_minutes, avg_response_time_ms, movements_count, error_count, battery_health, total_spent, satisfaction_score_avg, last_service_date, health_risk_score, maintenance_priority, NOW() as query_time FROM user_reports_mart ORDER BY report_date DESC, external_user_id LIMIT 50;"
docker exec bionicpro_postgres_dwh psql -U postgres -d bionicpro_reports -c "SELECT 'user_reports_mart' as table_name, COUNT(*) as record_count FROM user_reports_mart     UNION ALL
SELECT 'user_reports_daily_mv' as table_name, COUNT(*) as record_count FROM user_reports_daily_mv;"
```

Для получения отчета необходимо обратиться к **сервису Frontend** по [ссылке](http://localhost:3000/)

Также для проверки доступности сервисов можно обращаться по ссылкам:
- [Frontend](http://localhost:3000)
- [Keycloak](http://localhost:8080)
- [Reports API](http://localhost:8000)
- [Airflow UI](http://localhost:8081)
- [ClickHouse Telemetry](http://localhost:8124)

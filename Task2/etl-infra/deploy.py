#!/usr/bin/env python3
"""
Script for deployment and verification of BionicPro ETL infrastructure
"""

import subprocess
import time
import sys
import os

def run_command(cmd, description):
    """Execute shell command with error handling"""
    print(f"\n🔧 {description}...")
    print(f"   Command: {cmd}")
    try:
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
        if result.returncode != 0:
            print(f"❌ Error: {result.stderr}")
            return False
        print(f"✅ Success: {result.stdout}")
        return True
    except Exception as e:
        print(f"❌ Exception: {e}")
        return False

def check_container_health(container_name, max_attempts=30, wait_seconds=5):
    """Check if container is healthy"""
    print(f"\n🔍 Checking health of {container_name}...")
    for attempt in range(max_attempts):
        cmd = f"docker inspect {container_name} --format='{{{{.State.Health.Status}}}}'"
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
        
        if result.returncode == 0 and "healthy" in result.stdout.lower():
            print(f"✅ {container_name} is healthy")
            return True
        
        print(f"   Attempt {attempt + 1}/{max_attempts}: {container_name} not ready yet...")
        time.sleep(wait_seconds)
    
    print(f"❌ {container_name} failed to become healthy")
    return False

def check_database_connection(db_type, connection_cmd):
    """Check database connectivity"""
    print(f"\n🔍 Checking {db_type} database connection...")
    result = subprocess.run(connection_cmd, shell=True, capture_output=True, text=True)
    
    if result.returncode == 0:
        print(f"✅ {db_type} database is accessible")
        return True
    else:
        print(f"❌ {db_type} database connection failed: {result.stderr}")
        return False

def cleanup_telemetry_data():
    """Clean up old telemetry data from ClickHouse before generating new data"""
    print(f"\n🧹 Cleaning up old telemetry data...")
    
    # Команды для очистки данных в ClickHouse
    cleanup_commands = [
        "TRUNCATE TABLE bionicpro_telemetry.raw_telemetry",
        "TRUNCATE TABLE bionicpro_telemetry.daily_device_metrics"
    ]
    
    for cleanup_cmd in cleanup_commands:
        cmd = f'docker exec bionicpro_clickhouse_telemetry clickhouse-client --query="{cleanup_cmd}"'
        if not run_command(cmd, f"Cleaning {cleanup_cmd.split('.')[-1]}"):
            print(f"⚠️  Could not clean {cleanup_cmd.split('.')[-1]}, continuing...")
    
    # Проверяем что таблицы пустые
    check_cmd = 'docker exec bionicpro_clickhouse_telemetry clickhouse-client --query="SELECT count() FROM bionicpro_telemetry.raw_telemetry UNION ALL SELECT count() FROM bionicpro_telemetry.daily_device_metrics"'
    result = subprocess.run(check_cmd, shell=True, capture_output=True, text=True)
    if result.returncode == 0 and "0" in result.stdout:
        print("✅ Telemetry data cleaned successfully")
        return True
    else:
        print("⚠️  Telemetry tables may still contain data")
        return True

def main():
    print("🚀 Starting BionicPro ETL Infrastructure Deployment")
    
    # 1. Stop containers
    if not run_command("docker-compose down -v", "Stopping containers and cleaning volumes"):
        sys.exit(1)
    
    # 2. Restart services
    if not run_command("docker-compose up -d", "Starting services"):
        sys.exit(1)
    
    # 3. Check container health
    containers_to_check = [
        "bionicpro_postgres_dwh",
        "bionicpro_clickhouse_telemetry", 
        "bionicpro_oltp",
        "bionicpro_crm",
        "bionicpro_airflow_webserver"
    ]
    
    for container in containers_to_check:
        if not check_container_health(container):
            sys.exit(1)
    
    # 4. Check database connectivity
    db_checks = [
        ("PostgreSQL DWH", "docker exec bionicpro_postgres_dwh pg_isready -U postgres -d bionicpro_reports"),
        ("ClickHouse Telemetry", "docker exec bionicpro_clickhouse_telemetry wget -q -O- http://localhost:8123/?query=SELECT%201"),
        ("PostgreSQL OLTP", "docker exec bionicpro_oltp pg_isready -U postgres -d bionicpro_oltp"),
        ("PostgreSQL CRM", "docker exec bionicpro_crm pg_isready -U postgres -d bionicpro_crm")
    ]
    
    for db_name, check_cmd in db_checks:
        if not check_database_connection(db_name, check_cmd):
            sys.exit(1)
    
    # 5. Clean up old telemetry data
    cleanup_telemetry_data()
    
    # 6. Generate telemetry data
    if not run_command("python generate_telemetry.py", "Generating telemetry data"):
        sys.exit(1)
    
    # 7. Create materialized view
    create_mv_cmd = """
    docker exec bionicpro_postgres_dwh psql -U postgres -d bionicpro_reports -c \
    "CREATE MATERIALIZED VIEW IF NOT EXISTS user_reports_daily_mv AS \
    SELECT user_id, external_user_id, report_date, region_code, first_name, last_name, prosthesis_type, \
    total_usage_minutes, avg_response_time_ms, movements_count, error_count, battery_health, \
    total_spent, satisfaction_score_avg, last_service_date, health_risk_score, maintenance_priority \
    FROM user_reports_mart;"
    """
    
    if not run_command(create_mv_cmd, "Creating materialized view"):
        print("⚠️  Materialized view might already exist, continuing...")
    
    # 8. Verify materialized view
    verify_mv_cmd = """
    docker exec bionicpro_postgres_dwh psql -U postgres -d bionicpro_reports -c \
    "SELECT 'user_reports_mart' as table_name, COUNT(*) as record_count FROM user_reports_mart \
    UNION ALL SELECT 'user_reports_daily_mv' as table_name, COUNT(*) as record_count FROM user_reports_daily_mv;"
    """
    
    if not run_command(verify_mv_cmd, "Verifying materialized view data"):
        sys.exit(1)
    
    print("\n🎉 Deployment completed successfully!")
    print("📊 Services available:")
    print("   - Airflow UI: http://localhost:8081")
    print("   - PostgreSQL DWH: localhost:5434")
    print("   - ClickHouse Telemetry: localhost:8124")

if __name__ == "__main__":
    main()
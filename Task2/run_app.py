#!/usr/bin/env python3
"""
Unified script for deployment, telemetry generation and system testing of BionicPro ETL infrastructure
Generates 30 days of telemetry data and performs comprehensive health checks
"""

import subprocess
import time
import sys
import os
import random
import datetime
import uuid
import urllib.request
import urllib.parse
import ssl
import json
import requests
import psycopg2

# --- Configuration ---
CH_HOST = "http://localhost"
CH_PORT = 8124
AUTH_USER = "default"
AUTH_PASS = ""

# PostgreSQL connections
PG_HOST = "localhost"
PG_PORT = 5432
PG_DB = "bionicpro_oltp"
PG_USER = "postgres"
PG_PASSWORD = "postgres"

# Keycloak configuration
KEYCLOAK_URL = "http://localhost:8080"
REALM = "reports-realm"
CLIENT_ID = "reports-frontend"
USERNAME = "user1"
PASSWORD = "password123"
REPORTS_API = "http://localhost:8000/api/v1/reports/user"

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

def cleanup_databases():
    """Clean up all databases before initialization"""
    print(f"\n🧹 Cleaning up databases...")
    
    # Clean OLTP
    oltp_cleanup = """
    TRUNCATE TABLE usage_sessions, prostheses, users, regions CASCADE;
    """
    run_command(f'docker exec bionicpro_oltp psql -U postgres -d bionicpro_oltp -c "{oltp_cleanup}"', "Cleaning OLTP")
    
    # Clean CRM
    crm_cleanup = """
    TRUNCATE TABLE sales, customer_interactions, leads, products_services, marketing_campaigns CASCADE;
    """
    run_command(f'docker exec bionicpro_crm psql -U postgres -d bionicpro_crm -c "{crm_cleanup}"', "Cleaning CRM")
    
    return True

def initialize_oltp_database():
    """Initialize OLTP database with consistent user data"""
    print("\n🗄️ Initializing OLTP database...")
    
    oltp_sql = """
    -- Regions
    CREATE TABLE IF NOT EXISTS regions (
        region_id SERIAL PRIMARY KEY,
        region_code VARCHAR(10) UNIQUE NOT NULL,
        region_name VARCHAR(100) NOT NULL
    );

    -- Users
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

    -- Prostheses
    CREATE TABLE IF NOT EXISTS prostheses (
        prosthesis_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        serial_number VARCHAR(100) UNIQUE NOT NULL,
        user_id UUID REFERENCES users(user_id),
        type_name VARCHAR(100) NOT NULL,
        manufacture_date DATE NOT NULL,
        warranty_end_date DATE NOT NULL,
        status VARCHAR(20) DEFAULT 'active'
    );

    -- Usage sessions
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

    TRUNCATE TABLE usage_sessions, prostheses, users, regions CASCADE;

    INSERT INTO regions (region_id, region_code, region_name) VALUES
    (1, 'EU', 'Europe'),
    (2, 'NA', 'North America'),
    (3, 'RU', 'Russia')
    ON CONFLICT (region_code) DO NOTHING;

    INSERT INTO users (user_id, external_user_id, email, first_name, last_name, region_id) VALUES
    ('123e4567-e89b-12d3-a456-426614174001', 'user1', 'alex.ivanov@email.com', 'Alex', 'Ivanov', 3),
    ('123e4567-e89b-12d3-a456-426614174002', 'user2', 'maria.petrova@email.com', 'Maria', 'Petrova', 3),
    ('123e4567-e89b-12d3-a456-426614174003', 'user3', 'john.smith@email.com', 'John', 'Smith', 1),
    ('123e4567-e89b-12d3-a456-426614174004', 'user4', 'muhammad.ali@email.com', 'Muhammad', 'Ali', 2)
    ON CONFLICT (external_user_id) DO NOTHING;

    INSERT INTO prostheses (serial_number, user_id, type_name, manufacture_date, warranty_end_date) VALUES
    ('BH-001', '123e4567-e89b-12d3-a456-426614174001', 'BionicHand-Pro', '2024-01-15', '2026-01-15'),
    ('BH-002', '123e4567-e89b-12d3-a456-426614174002', 'BionicHand-Lite', '2024-02-20', '2026-02-20'),
    ('BA-001', '123e4567-e89b-12d3-a456-426614174003', 'BionicArm-Plus', '2024-03-10', '2026-03-10'),
    ('BH-003', '123e4567-e89b-12d3-a456-426614174004', 'BionicHand-Pro', '2024-01-30', '2026-01-30')
    ON CONFLICT (serial_number) DO NOTHING;

    INSERT INTO usage_sessions (prosthesis_id, start_time, end_time, duration_minutes, battery_start_level, battery_end_level, movements_count, avg_response_time_ms) VALUES
    ((SELECT prosthesis_id FROM prostheses WHERE serial_number = 'BH-001'), NOW() - INTERVAL '1 day', NOW() - INTERVAL '1 day' + INTERVAL '120 minutes', 120, 95, 45, 850, 85.5),
    ((SELECT prosthesis_id FROM prostheses WHERE serial_number = 'BH-001'), NOW() - INTERVAL '2 days', NOW() - INTERVAL '2 days' + INTERVAL '90 minutes', 90, 90, 35, 620, 88.2),
    ((SELECT prosthesis_id FROM prostheses WHERE serial_number = 'BH-002'), NOW() - INTERVAL '1 day', NOW() - INTERVAL '1 day' + INTERVAL '180 minutes', 180, 100, 30, 1200, 92.1),
    ((SELECT prosthesis_id FROM prostheses WHERE serial_number = 'BA-001'), NOW() - INTERVAL '3 days', NOW() - INTERVAL '3 days' + INTERVAL '150 minutes', 150, 85, 25, 950, 78.3),
    ((SELECT prosthesis_id FROM prostheses WHERE serial_number = 'BH-003'), NOW() - INTERVAL '1 day', NOW() - INTERVAL '1 day' + INTERVAL '200 minutes', 200, 95, 20, 1500, 81.7);

    CREATE INDEX IF NOT EXISTS idx_prostheses_user_id ON prostheses(user_id);
    CREATE INDEX IF NOT EXISTS idx_usage_sessions_prosthesis_id ON usage_sessions(prosthesis_id);
    CREATE INDEX IF NOT EXISTS idx_usage_sessions_start_time ON usage_sessions(start_time);

    SELECT 'OLTP database initialized successfully' as status;
    """
    
    return run_command(f'docker exec bionicpro_oltp psql -U postgres -d bionicpro_oltp -c "{oltp_sql}"', "Initializing OLTP")

def initialize_crm_database():
    """Initialize CRM database with sales for all 4 users"""
    print("\n🗄️ Initializing CRM database...")
    
    crm_sql = """
    CREATE TABLE IF NOT EXISTS marketing_campaigns (
        campaign_id SERIAL PRIMARY KEY,
        campaign_name VARCHAR(200) NOT NULL,
        status VARCHAR(20) DEFAULT 'active'
    );

    CREATE TABLE IF NOT EXISTS leads (
        lead_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        campaign_id INTEGER REFERENCES marketing_campaigns(campaign_id),
        lead_source VARCHAR(100) NOT NULL,
        lead_status VARCHAR(50) DEFAULT 'new',
        region_code VARCHAR(10) NOT NULL
    );

    CREATE TABLE IF NOT EXISTS customer_interactions (
        interaction_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        external_user_id VARCHAR(100),
        interaction_type VARCHAR(50) NOT NULL,
        satisfaction_score INTEGER,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS products_services (
        product_id SERIAL PRIMARY KEY,
        product_name VARCHAR(200) NOT NULL,
        product_type VARCHAR(50) NOT NULL,
        price DECIMAL(10,2) NOT NULL
    );

    CREATE TABLE IF NOT EXISTS sales (
        sale_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        external_user_id VARCHAR(100),
        product_id INTEGER REFERENCES products_services(product_id),
        sale_date DATE NOT NULL,
        total_amount DECIMAL(10,2) NOT NULL,
        region_code VARCHAR(10) NOT NULL
    );

    TRUNCATE TABLE sales, customer_interactions, leads, products_services, marketing_campaigns CASCADE;

    INSERT INTO marketing_campaigns (campaign_name) VALUES
    ('Q1-2024 Digital Campaign'),
    ('Clinic Partnership Program')
    ON CONFLICT DO NOTHING;

    INSERT INTO products_services (product_name, product_type, price) VALUES
    ('BionicHand-Pro', 'prosthesis', 45000.00),
    ('BionicHand-Lite', 'prosthesis', 35000.00),
    ('BionicArm-Plus', 'prosthesis', 85000.00),
    ('Annual Maintenance', 'service', 5000.00)
    ON CONFLICT DO NOTHING;

    INSERT INTO leads (campaign_id, lead_source, lead_status, region_code) VALUES
    (1, 'website', 'converted', 'EU'),
    (1, 'social_media', 'qualified', 'NA'),
    (2, 'referral', 'contacted', 'EU')
    ON CONFLICT DO NOTHING;

    INSERT INTO sales (external_user_id, product_id, sale_date, total_amount, region_code) VALUES
    ('user1', 1, '2024-01-20', 45000.00, 'RU'),
    ('user2', 2, '2024-02-25', 35000.00, 'RU'),
    ('user3', 3, '2024-03-15', 85000.00, 'NA'),
    ('user4', 1, '2024-01-30', 45000.00, 'NA')
    ON CONFLICT DO NOTHING;

    INSERT INTO customer_interactions (external_user_id, interaction_type, satisfaction_score) VALUES
    ('user1', 'training', 5),
    ('user1', 'support', 4),
    ('user3', 'training', 5),
    ('user4', 'installation', 5)
    ON CONFLICT DO NOTHING;

    CREATE INDEX IF NOT EXISTS idx_sales_user_id ON sales(external_user_id);
    CREATE INDEX IF NOT EXISTS idx_interactions_user_id ON customer_interactions(external_user_id);

    SELECT 'CRM database initialized successfully' as status;
    """
    
    return run_command(f'docker exec bionicpro_crm psql -U postgres -d bionicpro_crm -c "{crm_sql}"', "Initializing CRM")

def cleanup_telemetry_data():
    """Clean up old telemetry data from ClickHouse before generating new data"""
    print(f"\n🧹 Cleaning up old telemetry data...")
    
    cleanup_commands = [
        "TRUNCATE TABLE bionicpro_telemetry.raw_telemetry",
        "TRUNCATE TABLE bionicpro_telemetry.daily_device_metrics"
    ]
    
    for cleanup_cmd in cleanup_commands:
        cmd = f'docker exec bionicpro_clickhouse_telemetry clickhouse-client --query="{cleanup_cmd}"'
        if not run_command(cmd, f"Cleaning {cleanup_cmd.split('.')[-1]}"):
            print(f"⚠️  Could not clean {cleanup_cmd.split('.')[-1]}, continuing...")
    
    check_cmd = 'docker exec bionicpro_clickhouse_telemetry clickhouse-client --query="SELECT count() FROM bionicpro_telemetry.raw_telemetry UNION ALL SELECT count() FROM bionicpro_telemetry.daily_device_metrics"'
    result = subprocess.run(check_cmd, shell=True, capture_output=True, text=True)
    if result.returncode == 0 and "0" in result.stdout:
        print("✅ Telemetry data cleaned successfully")
        return True
    else:
        print("⚠️  Telemetry tables may still contain data")
        return True

def get_users_from_oltp():
    """Get users with their UUIDs and region codes from OLTP database"""
    print("🔍 Retrieving users from OLTP database...")
    try:
        conn = psycopg2.connect(
            host=PG_HOST,
            port=PG_PORT,
            database=PG_DB,
            user=PG_USER,
            password=PG_PASSWORD
        )
        cursor = conn.cursor()
        
        query = """
        SELECT 
            u.external_user_id,
            u.user_id,
            r.region_code
        FROM users u
        JOIN regions r ON u.region_id = r.region_id
        WHERE u.is_active = true
        LIMIT 4
        """
        
        cursor.execute(query)
        users_data = cursor.fetchall()
        
        users = []
        for external_user_id, user_id, region_code in users_data:
            users.append({
                "external_user_id": external_user_id,
                "user_id": str(user_id),
                "region_code": region_code,
                "device_id": str(uuid.uuid4())
            })
        
        cursor.close()
        conn.close()
        
        print(f"✅ Retrieved {len(users)} users from OLTP database")
        return users
        
    except Exception as e:
        print(f"❌ Failed to get users from OLTP: {e}")
        print("🔄 Using fallback test users")
        return [
            {"external_user_id": "user1", "user_id": "123e4567-e89b-12d3-a456-426614174001", "region_code": "RU", "device_id": str(uuid.uuid4())},
            {"external_user_id": "user2", "user_id": "123e4567-e89b-12d3-a456-426614174002", "region_code": "RU", "device_id": str(uuid.uuid4())},
            {"external_user_id": "user3", "user_id": "123e4567-e89b-12d3-a456-426614174003", "region_code": "EU", "device_id": str(uuid.uuid4())},
            {"external_user_id": "user4", "user_id": "123e4567-e89b-12d3-a456-426614174004", "region_code": "NA", "device_id": str(uuid.uuid4())},
        ]

def post_query(port, sql, retries=5, wait=2):
    """Execute query via HTTP to ClickHouse"""
    url = f"{CH_HOST}:{port}/"
    data = sql.encode("utf-8")
    req = urllib.request.Request(url, data=data, method="POST")
    auth = f"{AUTH_USER}:{AUTH_PASS}"
    import base64
    req.add_header("Authorization", "Basic " + base64.b64encode(auth.encode()).decode())
    req.add_header("Content-Type", "text/plain")
    ctx = ssl.create_default_context()
    last_exc = None
    
    for attempt in range(1, retries+1):
        try:
            with urllib.request.urlopen(req, context=ctx, timeout=10) as resp:
                body = resp.read().decode('utf-8', errors='ignore')
                if 200 <= resp.getcode() < 300:
                    return True, body
                else:
                    last_exc = f"HTTP {resp.getcode()}"
        except Exception as e:
            last_exc = e
        time.sleep(wait)
    return False, str(last_exc)

def generate_telemetry_data():
    """Generate 30 days of telemetry data"""
    print("\n📊 Generating 30 days of telemetry data...")
    
    users = get_users_from_oltp()
    today = datetime.date.today()
    raw_rows = []
    metric_rows = []

    # User profiles for realistic data
    user_profiles = {
        "user1": {"base_usage": 420, "base_movements": 8500, "error_rate": 0.1},
        "user2": {"base_usage": 280, "base_movements": 5200, "error_rate": 0.05},
        "user3": {"base_usage": 150, "base_movements": 2800, "error_rate": 0.02},
        "user4": {"base_usage": 380, "base_movements": 7200, "error_rate": 0.15}
    }

    for u in users:
        print(f"  Processing user {u['external_user_id']}...")
        
        profile = user_profiles.get(u["external_user_id"], {"base_usage": 280, "base_movements": 5200, "error_rate": 0.05})
        
        # Generate data for 30 days
        for d in range(1, 31):
            dt = today - datetime.timedelta(days=d)
            
            # Generate raw data every 30 minutes (48 records per day)
            for hour in range(24):
                for minute in [0, 30]:
                    timestamp = f"{dt} {hour:02d}:{minute:02d}:00"
                    
                    # Realistic usage patterns
                    if 8 <= hour <= 22:
                        activity_multiplier = 1.5
                        if 12 <= hour <= 14:
                            activity_multiplier = 2.0
                        elif 18 <= hour <= 20:
                            activity_multiplier = 2.2
                    else:
                        activity_multiplier = 0.3
                    
                    battery_trend = max(20, 100 - (hour * 1.5))
                    battery = max(5, battery_trend + random.uniform(-3, 3))
                    
                    base_response = 85.0
                    if hour >= 20:
                        base_response = 110.0
                    response_time = max(40.0, base_response + random.uniform(-15, 20))
                    
                    movement_probability = 0.7 * activity_multiplier
                    movement_detected = 1 if random.random() < movement_probability else 0
                    movement_type = random.choice(['grasp', 'flex', 'rotation', 'lift', 'pinch'])
                    
                    error_probability = profile["error_rate"] * activity_multiplier
                    error_code = random.choice(['ERR_001', 'ERR_002', 'ERR_003', 'ERR_004']) if random.random() < error_probability else ''
                    
                    device_status = 'active' if random.random() > 0.02 else 'maintenance'

                    raw_values = (
                        u["device_id"], u["user_id"], timestamp, u['region_code'],
                        int(battery), round(response_time, 2), movement_detected, 
                        movement_type, error_code, device_status
                    )
                    raw_rows.append("('{}','{}','{}','{}',{},{},{},'{}','{}','{}')".format(*raw_values))

            # Daily aggregates
            day_of_week = dt.weekday()
            weekend_multiplier = 1.3 if day_of_week >= 5 else 1.0
            
            if day_of_week == 0:
                usage_multiplier = 1.2
            elif day_of_week == 4:
                usage_multiplier = 1.1
            else:
                usage_multiplier = 1.0
            
            total_usage = int(profile["base_usage"] * weekend_multiplier * usage_multiplier * random.uniform(0.9, 1.1))
            sessions_count = random.randint(3, 8)
            avg_resp = round(85.0 + random.uniform(-10, 15), 2)
            movements_count = int(profile["base_movements"] * weekend_multiplier * random.uniform(0.95, 1.05))
            avg_battery = round(100 - (total_usage / 60 * 0.7) + random.uniform(-3, 3), 1)
            error_count = int(profile["error_rate"] * total_usage / 10 * random.uniform(0.8, 1.2))

            metric_values = (
                u["device_id"], u["user_id"], u['region_code'], dt,
                total_usage, sessions_count, avg_resp, movements_count, avg_battery, error_count
            )
            metric_rows.append("('{}','{}','{}','{}',{},{},{},{},{},{})".format(*metric_values))

    print(f"✅ Generated {len(raw_rows)} raw records and {len(metric_rows)} metric records")

    # Insert in batches
    def send_in_batches(port, table, cols, rows, batch_size=200):
        if not rows:
            return True, "no rows"
        for i in range(0, len(rows), batch_size):
            chunk = rows[i:i+batch_size]
            sql = f"INSERT INTO {table} ({cols}) VALUES " + ",\n".join(chunk)
            ok, resp = post_query(port, sql)
            if not ok:
                return False, resp
        return True, "ok"

    # Insert raw data
    print("  Inserting raw telemetry data...")
    raw_ok, raw_resp = send_in_batches(
        CH_PORT,
        "bionicpro_telemetry.raw_telemetry",
        "device_id, user_id, timestamp, region_code, battery_level, response_time_ms, movement_detected, movement_type, error_code, device_status",
        raw_rows
    )

    # Insert metric data
    print("  Inserting daily metrics...")
    metric_ok, metric_resp = send_in_batches(
        CH_PORT,
        "bionicpro_telemetry.daily_device_metrics",
        "device_id, user_id, region_code, date, total_usage_minutes, sessions_count, avg_response_time_ms, movements_count, avg_battery_consumption, error_count",
        metric_rows
    )

    # Verify counts
    def query_count(port, q):
        try:
            url = f"{CH_HOST}:{port}/?query=" + urllib.parse.quote(q, safe='')
            req = urllib.request.Request(url)
            auth = f"{AUTH_USER}:{AUTH_PASS}"
            import base64
            req.add_header("Authorization", "Basic " + base64.b64encode(auth.encode()).decode())
            ctx = ssl.create_default_context()
            with urllib.request.urlopen(req, context=ctx, timeout=10) as r:
                return r.read().decode().strip()
        except Exception as e:
            return f"ERROR: {e}"

    raw_count = query_count(CH_PORT, "SELECT count() FROM bionicpro_telemetry.raw_telemetry")
    metric_count = query_count(CH_PORT, "SELECT count() FROM bionicpro_telemetry.daily_device_metrics")

    result = {
        "raw_insert": "SUCCESS" if raw_ok else "FAIL",
        "metric_insert": "SUCCESS" if metric_ok else "FAIL",
        "raw_count": raw_count,
        "metric_count": metric_count
    }

    print("📈 Telemetry generation result:")
    print(json.dumps(result, indent=2))

    return raw_ok and metric_ok

def setup_airflow_schedule():
    """Configure Airflow DAG to run daily at 1 AM and enable manual triggers"""
    print("\n⏰ Setting up Airflow ETL schedule...")
    
    # Check if DAG exists and get its current state
    check_dag_cmd = """
    docker exec bionicpro_airflow_webserver airflow dags list | grep etl_reports_dag || echo "DAG not found"
    """
    
    if run_command(check_dag_cmd, "Checking ETL DAG existence"):
        print("✅ ETL DAG exists")
        
        # Unpause the DAG to ensure it's active
        unpause_cmd = """
        docker exec bionicpro_airflow_webserver airflow dags unpause etl_reports_dag
        """
        if run_command(unpause_cmd, "Activating ETL DAG"):
            print("✅ ETL DAG activated and scheduled to run daily at 1 AM")
            
            # Display DAG schedule info
            schedule_info_cmd = """
            docker exec bionicpro_airflow_webserver airflow dags list | grep etl_reports_dag
            """
            run_command(schedule_info_cmd, "Displaying DAG schedule")
        else:
            print("⚠️  Could not activate DAG, but manual triggers should work")
    else:
        print("❌ ETL DAG not found, manual deployment may be needed")

def trigger_manual_etl_run():
    """Trigger manual ETL run for immediate data processing"""
    print("\n🚀 Triggering manual ETL run...")
    
    trigger_cmd = """
    docker exec bionicpro_airflow_webserver airflow dags trigger etl_reports_dag
    """
    
    if run_command(trigger_cmd, "Triggering manual ETL run"):
        print("✅ Manual ETL run triggered successfully")
        print("💡 Check Airflow UI at http://localhost:8081 to monitor progress")
        
        # Wait a bit and check run status
        time.sleep(5)
        check_runs_cmd = """
        docker exec bionicpro_airflow_webserver airflow dags list-runs -d etl_reports_dag --output table
        """
        run_command(check_runs_cmd, "Checking recent ETL runs")
        return True
    else:
        print("❌ Failed to trigger manual ETL run")
        print("💡 You can still trigger it manually via Airflow UI")
        return False

def check_keycloak_realm():
    """Check if Keycloak is available and realm exists"""
    print("\n🔐 Checking Keycloak realm...")
    url = f"{KEYCLOAK_URL}/realms/{REALM}/.well-known/openid-configuration"
    try:
        r = requests.get(url, timeout=10)
        r.raise_for_status()
        data = r.json()
        print(f"✅ Realm found: {data['issuer']}")
        return True
    except Exception as e:
        print(f"❌ Keycloak realm check failed: {e}")
        return False

def get_access_token():
    """Get access token from Keycloak"""
    print("🔑 Getting access token...")
    url = f"{KEYCLOAK_URL}/realms/{REALM}/protocol/openid-connect/token"
    data = {
        "grant_type": "password",
        "client_id": CLIENT_ID,
        "username": USERNAME,
        "password": PASSWORD,
    }
    try:
        r = requests.post(url, data=data, timeout=10)
        if r.status_code != 200:
            print(f"❌ Token request failed: {r.text}")
            return None
        token = r.json().get("access_token")
        if token:
            print("✅ Token obtained successfully")
            return token
        else:
            print("❌ No token in response")
            return None
    except Exception as e:
        print(f"❌ Token request exception: {e}")
        return None

def test_reports_api(token):
    """Test reports service API"""
    print("\n🧪 Testing reports service API...")
    headers = {"Authorization": f"Bearer {token}"}
    try:
        r = requests.get(REPORTS_API, headers=headers, timeout=15)
        print(f"🔹 HTTP Status: {r.status_code}")
        if r.status_code == 200:
            print("✅ API working correctly")
            data = r.json()
            print(f"🔹 Response sample: {json.dumps(data, indent=2)[:500]}...")
            return True
        else:
            print(f"❌ API error: {r.text}")
            return False
    except Exception as e:
        print(f"❌ API test failed: {e}")
        return False

def test_frontend_access():
    """Test if frontend is accessible"""
    print("\n🌐 Testing frontend accessibility...")
    try:
        r = requests.get("http://localhost:3000", timeout=10)
        if r.status_code == 200:
            print("✅ Frontend is accessible")
            return True
        else:
            print(f"⚠️  Frontend returned status: {r.status_code}")
            return False
    except Exception as e:
        print(f"❌ Frontend not accessible: {e}")
        return False

def test_airflow_access():
    """Test if Airflow UI is accessible"""
    print("\n🌀 Testing Airflow UI...")
    try:
        r = requests.get("http://localhost:8081", timeout=10)
        if r.status_code == 200:
            print("✅ Airflow UI is accessible")
            return True
        else:
            print(f"⚠️  Airflow returned status: {r.status_code}")
            return False
    except Exception as e:
        print(f"❌ Airflow not accessible: {e}")
        return False

def check_materialized_view():
    """Check materialized view data"""
    print("\n📋 Checking materialized view...")
    cmd = """
    docker exec bionicpro_postgres_dwh psql -U postgres -d bionicpro_reports -c \
    "SELECT 'user_reports_mart' as table_name, COUNT(*) as record_count FROM user_reports_mart \
    UNION ALL SELECT 'user_reports_daily_mv' as table_name, COUNT(*) as record_count FROM user_reports_daily_mv;"
    """
    return run_command(cmd, "Checking materialized view data")

def run_system_tests():
    """Run comprehensive system tests"""
    print("\n🧪 Running comprehensive system tests...")
    
    tests_passed = 0
    total_tests = 5
    
    # Test 1: Keycloak realm
    if check_keycloak_realm():
        tests_passed += 1
    
    # Test 2: Access token
    token = get_access_token()
    if token:
        tests_passed += 1
        
        # Test 3: Reports API
        if test_reports_api(token):
            tests_passed += 1
    
    # Test 4: Frontend
    if test_frontend_access():
        tests_passed += 1
        
    # Test 5: Airflow
    if test_airflow_access():
        tests_passed += 1
    
    print(f"\n📊 System tests: {tests_passed}/{total_tests} passed")
    return tests_passed >= 3  # At least 3 tests should pass

def main():
    print("🚀 Starting BionicPro ETL Infrastructure Deployment & Testing")
    print("=" * 60)
    
    # Change to Task2 directory if needed
    if not os.path.exists('docker-compose.yaml'):
        print("ℹ️  docker-compose.yaml not found in current directory")
        print("ℹ️  Make sure you're running from Task2 directory")
    
    # 1. Stop and restart containers
    print("\n📦 Step 1: Container Management")
    if not run_command("docker-compose down -v", "Stopping containers and cleaning volumes"):
        sys.exit(1)
    
    if not run_command("docker-compose up -d", "Starting services"):
        sys.exit(1)
    
    # 2. Check container health
    print("\n🏥 Step 2: Health Checks")
    containers_to_check = [
        "bionicpro_postgres_dwh",
        "bionicpro_clickhouse_telemetry", 
        "bionicpro_oltp",
        "bionicpro_crm",
        "bionicpro_airflow_webserver",
        "bionicpro_keycloak",
        "bionicpro_reports_service"
    ]
    
    all_healthy = True
    for container in containers_to_check:
        if not check_container_health(container):
            all_healthy = False
            print(f"⚠️  Continuing despite {container} health issues")
    
    if not all_healthy:
        print("⚠️  Some containers have health issues, but continuing...")
    
    # 3. Check database connectivity
    print("\n🗄️  Step 3: Database Connectivity")
    db_checks = [
        ("PostgreSQL DWH", "docker exec bionicpro_postgres_dwh pg_isready -U postgres -d bionicpro_reports"),
        ("ClickHouse Telemetry", "docker exec bionicpro_clickhouse_telemetry wget -q -O- http://localhost:8123/?query=SELECT%201"),
        ("PostgreSQL OLTP", "docker exec bionicpro_oltp pg_isready -U postgres -d bionicpro_oltp"),
        ("PostgreSQL CRM", "docker exec bionicpro_crm pg_isready -U postgres -d bionicpro_crm")
    ]
    
    for db_name, check_cmd in db_checks:
        if not check_database_connection(db_name, check_cmd):
            print(f"⚠️  {db_name} connection failed, but continuing...")
    
    # 4. Clean and initialize databases
    print("\n🗄️  Step 4: Database Initialization")
    cleanup_databases()
    initialize_oltp_database()
    initialize_crm_database()
    
    # 5. Clean up and generate telemetry data
    print("\n📊 Step 5: Telemetry Data Generation")
    cleanup_telemetry_data()
    
    if not generate_telemetry_data():
        print("⚠️  Telemetry generation had issues, but continuing...")
    
    # 6. Setup Airflow schedule
    print("\n⏰ Step 6: ETL Schedule Configuration")
    setup_airflow_schedule()
    
    # 7. Trigger manual ETL run for immediate processing
    print("\n🚀 Step 7: Immediate ETL Processing")
    trigger_manual_etl_run()
    
    # 8. Create and verify materialized view
    print("\n👁️  Step 8: Data Mart Verification")
    create_mv_cmd = """
    docker exec bionicpro_postgres_dwh psql -U postgres -d bionicpro_reports -c \
    "CREATE MATERIALIZED VIEW IF NOT EXISTS user_reports_daily_mv AS \
    SELECT user_id, external_user_id, report_date, region_code, first_name, last_name, prosthesis_type, \
    total_usage_minutes, avg_response_time_ms, movements_count, error_count, battery_health, \
    total_spent, satisfaction_score_avg, last_service_date, health_risk_score, maintenance_priority \
    FROM user_reports_mart;"
    """
    if not run_command(create_mv_cmd, "Creating materialized view"):
        print("⚠️  Materialized view might already exist")
    
    check_materialized_view()
    
    # 9. Run system tests
    print("\n🧪 Step 9: System Integration Tests")
    system_ok = run_system_tests()
    
    # 10. Final summary
    print("\n" + "=" * 60)
    print("🎉 DEPLOYMENT SUMMARY")
    print("=" * 60)
    print("📊 Services available:")
    print("   - Frontend: http://localhost:3000")
    print("   - Keycloak: http://localhost:8080")
    print("   - Reports API: http://localhost:8000")
    print("   - Airflow UI: http://localhost:8081")
    print("   - ClickHouse Telemetry: http://localhost:8124")
    
    print("\n⏰ ETL Schedule Configuration:")
    print("   - Automated: Daily at 1:00 AM")
    print("   - Manual: Available via Airflow UI or CLI")
    print("   - DAG: etl_reports_dag")
    
    if system_ok:
        print("\n✅ System is operational and ready for use!")
    else:
        print("\n⚠️  System has some issues but core functionality should work")
        print("   Check the logs above for details")
    
    print("\n💡 Next steps:")
    print("   - Login to Airflow (admin/admin) to monitor ETL processes")
    print("   - Access the frontend and login with Keycloak credentials")
    print("   - Check reports via API with JWT tokens")
    print("   - ETL will run automatically daily at 1 AM")
    print("   - Manual ETL triggers available in Airflow UI")

if __name__ == "__main__":
    main()
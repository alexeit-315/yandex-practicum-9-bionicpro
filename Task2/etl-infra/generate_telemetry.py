#!/usr/bin/env python3
"""
Generate telemetry data for last 7 days and insert into ClickHouse via HTTP.
Works with stdlib only. Suitable for testing.
"""

import sys, random, datetime, uuid, urllib.request, urllib.parse, ssl, time
import psycopg2

# --- CONFIG ---
CH_HOST = "http://localhost"
CH_PORT = 8124            # port for telemetry ClickHouse
AUTH_USER = "default"
AUTH_PASS = ""

# PostgreSQL connection for OLTP data
PG_HOST = "localhost"
PG_PORT = 5432
PG_DB = "bionicpro_oltp"
PG_USER = "postgres"
PG_PASSWORD = "postgres"

def get_users_from_oltp():
    """Get users with their UUIDs and region codes from OLTP database"""
#    print("DEBUG: Connecting to OLTP database...")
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
                "device_id": str(uuid.uuid4())  # Случайный device_id для каждого устройства
            })
        
        cursor.close()
        conn.close()
        
#        print(f"DEBUG: Retrieved {len(users)} users from OLTP database")
        return users
        
    except Exception as e:
#        print(f"ERROR: Failed to get users from OLTP: {e}")
#        print("DEBUG: Using fallback test users")
        # Fallback to default users if OLTP is not available
        return [
            {"external_user_id": "user1", "user_id": "123e4567-e89b-12d3-a456-426614174001", "region_code": "RU", "device_id": str(uuid.uuid4())},
            {"external_user_id": "user2", "user_id": "123e4567-e89b-12d3-a456-426614174002", "region_code": "RU", "device_id": str(uuid.uuid4())},
            {"external_user_id": "user3", "user_id": "123e4567-e89b-12d3-a456-426614174003", "region_code": "EU", "device_id": str(uuid.uuid4())},
            {"external_user_id": "user4", "user_id": "123e4567-e89b-12d3-a456-426614174004", "region_code": "NA", "device_id": str(uuid.uuid4())},
        ]

# --- Get users from OLTP ---
users = get_users_from_oltp()
# print(f"DEBUG: Processing {len(users)} users")

# --- Helpers ---
def post_query(port, sql, retries=5, wait=2):
#    print(f"DEBUG: Executing query on port {port}")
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
#            print(f"DEBUG: Attempt {attempt}/{retries}")
            with urllib.request.urlopen(req, context=ctx, timeout=10) as resp:
                body = resp.read().decode('utf-8', errors='ignore')
                if 200 <= resp.getcode() < 300:
#                    print(f"DEBUG: Query successful")
                    return True, body
                else:
                    last_exc = f"HTTP {resp.getcode()}"
#                    print(f"DEBUG: HTTP error: {last_exc}")
        except Exception as e:
            last_exc = e
#            print(f"DEBUG: Exception: {e}")
        time.sleep(wait)
    return False, str(last_exc)

# --- Generate realistic data ---
today = datetime.date.today()
raw_rows = []
metric_rows = []

# print(f"DEBUG: Today is {today}")

# Профили пользователей для реалистичных данных
user_profiles = {
    "user1": {"base_usage": 420, "base_movements": 8500, "error_rate": 0.1},
    "user2": {"base_usage": 280, "base_movements": 5200, "error_rate": 0.05},
    "user3": {"base_usage": 150, "base_movements": 2800, "error_rate": 0.02},
    "user4": {"base_usage": 380, "base_movements": 7200, "error_rate": 0.15}
}

for u in users:
#    print(f"DEBUG: Processing user {u['external_user_id']}")
    
    # Используем профиль или средний профиль по умолчанию
    profile = user_profiles.get(u["external_user_id"], {"base_usage": 280, "base_movements": 5200, "error_rate": 0.05})
    
    for d in range(1, 8):  # 7 дней
        dt = today - datetime.timedelta(days=d)
#        print(f"DEBUG: Generating data for {dt}")
        
        # Генерируем raw данные с шагом 30 минут (48 записей в день)
        for hour in range(24):
            for minute in [0, 30]:  # Каждые 30 минут
                timestamp = f"{dt} {hour:02d}:{minute:02d}:00"
                
                # Реалистичные паттерны использования
                if 8 <= hour <= 22:  # Активные часы
                    activity_multiplier = 1.5
                    if 12 <= hour <= 14:  # Обеденный пик
                        activity_multiplier = 2.0
                    elif 18 <= hour <= 20:  # Вечерний пик
                        activity_multiplier = 2.2
                else:  # Ночные часы
                    activity_multiplier = 0.3
                
                # Батарея с трендом разряда
                battery_trend = max(20, 100 - (hour * 1.5))
                battery = max(5, battery_trend + random.uniform(-3, 3))
                
                # Response time с джиттером
                base_response = 85.0
                if hour >= 20:  # Вечером response time увеличивается
                    base_response = 110.0
                response_time = max(40.0, base_response + random.uniform(-15, 20))
                
                # Движения с реалистичными паттернами
                movement_probability = 0.7 * activity_multiplier
                movement_detected = 1 if random.random() < movement_probability else 0
                movement_type = random.choice(['grasp', 'flex', 'rotation', 'lift', 'pinch'])
                
                # Ошибки с реалистичной частотой
                error_probability = profile["error_rate"] * activity_multiplier
                error_code = random.choice(['ERR_001', 'ERR_002', 'ERR_003', 'ERR_004']) if random.random() < error_probability else ''
                
                device_status = 'active' if random.random() > 0.02 else 'maintenance'

                raw_values = (
                    u["device_id"], u["user_id"], timestamp, u['region_code'],
                    int(battery), round(response_time, 2), movement_detected, 
                    movement_type, error_code, device_status
                )
                raw_rows.append("('{}','{}','{}','{}',{},{},{},'{}','{}','{}')".format(*raw_values))

        # Ежедневные агрегаты с реалистичными трендами
        day_of_week = dt.weekday()
        weekend_multiplier = 1.3 if day_of_week >= 5 else 1.0
        
        # Тренд: больше использования в начале недели
        if day_of_week == 0:  # Понедельник
            usage_multiplier = 1.2
        elif day_of_week == 4:  # Пятница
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
#        print(f"DEBUG: Added daily metrics for {u['external_user_id']} on {dt}: {total_usage} min")

print(f"DEBUG: Total raw records: {len(raw_rows)}")
print(f"DEBUG: Total metric records: {len(metric_rows)}")

# --- Insert in batches ---
def send_in_batches(port, table, cols, rows, batch_size=200):
    if not rows:
        print(f"DEBUG: No rows to insert for {table}")
        return True, "no rows"
#    print(f"DEBUG: Inserting {len(rows)} rows into {table}")
    for i in range(0, len(rows), batch_size):
        chunk = rows[i:i+batch_size]
        sql = f"INSERT INTO {table} ({cols}) VALUES " + ",\n".join(chunk)
#        print(f"DEBUG: Batch {i//batch_size + 1}, {len(chunk)} rows")
        ok, resp = post_query(port, sql)
        if not ok:
#            print(f"DEBUG: Failed to insert batch: {resp}")
            return False, resp
    return True, "ok"

# print("=== INSERTING RAW DATA ===")
raw_ok, raw_resp = send_in_batches(
    CH_PORT,
    "bionicpro_telemetry.raw_telemetry",
    "device_id, user_id, timestamp, region_code, battery_level, response_time_ms, movement_detected, movement_type, error_code, device_status",
    raw_rows
)

# print("=== INSERTING METRIC DATA ===")
metric_ok, metric_resp = send_in_batches(
    CH_PORT,
    "bionicpro_telemetry.daily_device_metrics",
    "device_id, user_id, region_code, date, total_usage_minutes, sessions_count, avg_response_time_ms, movements_count, avg_battery_consumption, error_count",
    metric_rows
)

# --- Query counts for summary ---
def query_count(port, q):
    try:
        url = f"{CH_HOST}:{port}/?query=" + urllib.parse.quote(q, safe='')
        print(f"DEBUG: Querying: {q}")
        req = urllib.request.Request(url)
        auth = f"{AUTH_USER}:{AUTH_PASS}"
        import base64
        req.add_header("Authorization", "Basic " + base64.b64encode(auth.encode()).decode())
        ctx = ssl.create_default_context()
        with urllib.request.urlopen(req, context=ctx, timeout=10) as r:
            result = r.read().decode().strip()
#            print(f"DEBUG: Count result: {result}")
            return result
    except Exception as e:
        error_msg = f"ERROR: {e}"
        print(f"DEBUG: Count query failed: {error_msg}")
        return error_msg

# print("=== CHECKING COUNTS ===")
raw_count = query_count(CH_PORT, "SELECT count() FROM bionicpro_telemetry.raw_telemetry")
metric_count = query_count(CH_PORT, "SELECT count() FROM bionicpro_telemetry.daily_device_metrics")

# --- Output ---
import json
result = {
    "raw_insert": raw_resp if raw_ok else "FAIL",
    "metric_insert": metric_resp if metric_ok else "FAIL",
    "raw_count": raw_count,
    "metric_count": metric_count
}
print("=== FINAL RESULT ===")
print(json.dumps(result, indent=2))

# exit nonzero if both inserts failed
if not (raw_ok or metric_ok):
    print("ERROR: Both inserts failed, exiting with code 1")
    sys.exit(1)
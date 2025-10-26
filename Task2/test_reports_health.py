#!/usr/bin/env python3
import os
import sys
import json
import time
import requests

KEYCLOAK_URL = os.getenv("KEYCLOAK_URL", "http://localhost:8080")
REALM = os.getenv("KEYCLOAK_REALM", "reports-realm")
CLIENT_ID = os.getenv("KEYCLOAK_CLIENT_ID", "reports-frontend")
USERNAME = os.getenv("TEST_USERNAME", "user1")
PASSWORD = os.getenv("TEST_PASSWORD", "password123")

REPORTS_API = os.getenv("REPORTS_API", "http://localhost:8000/api/v1/reports/user")


def check_keycloak_realm():
    """Проверка, доступен ли Keycloak и отдает ли метаданные"""
    print("🔹 Проверка доступности Keycloak...")
    url = f"{KEYCLOAK_URL}/realms/{REALM}/.well-known/openid-configuration"
    r = requests.get(url, timeout=10)
    r.raise_for_status()
    data = r.json()
    print(f"✅ Realm найден: {data['issuer']}")
    print(f"🔹 token_endpoint: {data['token_endpoint']}")
    return data


def get_public_keys():
    """Проверка, отдает ли Keycloak публичные ключи"""
    print("🔹 Проверка JWKS (публичных ключей)...")
    url = f"{KEYCLOAK_URL}/realms/{REALM}/protocol/openid-connect/certs"
    r = requests.get(url, timeout=10)
    r.raise_for_status()
    data = r.json()
    print(f"✅ Ключей найдено: {len(data.get('keys', []))}")
    print(f"🔹 kid: {data['keys'][0]['kid']}")
    return data


def get_access_token():
    """Запрос токена у Keycloak"""
    print("🔹 Получение токена доступа...")
    url = f"{KEYCLOAK_URL}/realms/{REALM}/protocol/openid-connect/token"
    data = {
        "grant_type": "password",
        "client_id": CLIENT_ID,
        "username": USERNAME,
        "password": PASSWORD,
    }
    r = requests.post(url, data=data, timeout=10)
    if r.status_code != 200:
        print("❌ Ошибка при получении токена:", r.text)
        sys.exit(1)

    token = r.json().get("access_token")
    if not token:
        print("❌ Токен не найден в ответе:", r.text)
        sys.exit(1)

    print("✅ Токен успешно получен (первые 80 символов):", token[:80] + "...")
    return token


def test_reports_api(token):
    """Запрос к reports-service"""
    print("🔹 Проверка доступа к reports-service...")
    headers = {"Authorization": f"Bearer {token}"}
    r = requests.get(REPORTS_API, headers=headers, timeout=15)
    print(f"🔹 HTTP статус: {r.status_code}")

    if r.status_code == 200:
        print("✅ API работает корректно.")
        print("🔹 Пример данных ответа:", json.dumps(r.json(), indent=2)[:300])
    else:
        print("❌ Ошибка от сервиса:")
        print(r.text)
        sys.exit(2)


def main():
    print("🧪 Запуск комплексной проверки системы...\n")
    try:
        check_keycloak_realm()
        get_public_keys()
        token = get_access_token()
        test_reports_api(token)
        print("\n✅ Все проверки успешно пройдены.")
    except requests.exceptions.RequestException as e:
        print("❌ Ошибка сети или конфигурации:", e)
        sys.exit(3)
    except Exception as e:
        print("❌ Неожиданная ошибка:", e)
        sys.exit(4)


if __name__ == "__main__":
    main()

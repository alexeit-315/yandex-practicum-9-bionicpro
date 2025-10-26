# test_keycloak_token.py
import os
from keycloak import KeycloakOpenID
from jose import jwt, JWTError

# Настройки из окружения
KEYCLOAK_URL = os.environ.get("KEYCLOAK_URL", "http://keycloak:8080")
REALM = os.environ.get("KEYCLOAK_REALM", "reports-realm")
CLIENT_ID = os.environ.get("KEYCLOAK_CLIENT_ID", "reports-frontend")
CLIENT_SECRET = os.environ.get("KEYCLOAK_CLIENT_SECRET", "")

# Получаем токен из переменной окружения
token = os.environ.get("TEST_ACCESS_TOKEN")
if not token:
    print("❌ Укажите токен через переменную окружения TEST_ACCESS_TOKEN")
    exit(1)

# Инициализация Keycloak клиента
keycloak_openid = KeycloakOpenID(
    server_url=KEYCLOAK_URL,
    client_id=CLIENT_ID,
    client_secret_key=CLIENT_SECRET,
    realm_name=REALM,
)

try:
    # Получаем публичный ключ в формате PEM
    pem_key = "-----BEGIN PUBLIC KEY-----\n" + keycloak_openid.public_key() + "\n-----END PUBLIC KEY-----"
    # Декодируем JWT
    decoded = jwt.decode(token, pem_key, algorithms=["RS256"], options={"verify_aud": False})
    print("✅ Token decoded successfully!")
    print(decoded)
except JWTError as e:
    print("❌ Failed to decode token:", e)

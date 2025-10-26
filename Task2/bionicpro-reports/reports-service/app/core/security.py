# app/core/security.py

import logging
from fastapi import HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError, jwt
from keycloak import KeycloakOpenID
from app.core.config import settings
from textwrap import fill

logging.basicConfig(level=logging.DEBUG, format="%(asctime)s [%(levelname)s] %(message)s")

security = HTTPBearer()

# Инициализация клиента Keycloak
keycloak_openid = KeycloakOpenID(
    server_url=settings.KEYCLOAK_URL,
    client_id=settings.KEYCLOAK_CLIENT_ID,
    client_secret_key=settings.KEYCLOAK_CLIENT_SECRET,
    realm_name=settings.KEYCLOAK_REALM,
)

async def validate_token(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """
    Проверяет JWT-токен через Keycloak.
    Автоматически преобразует публичный ключ Keycloak в PEM формат.
    """
    token = credentials.credentials
    logging.debug(f"🔹 Начало проверки токена: первые 60 символов: {token[:60]}...")
    try:
        # Получаем публичный ключ из Keycloak и форматируем в PEM
        raw_key = keycloak_openid.public_key()
        pem_key = f"-----BEGIN PUBLIC KEY-----\n{fill(raw_key, 64)}\n-----END PUBLIC KEY-----"
        logging.debug(f"✅ Публичный ключ Keycloak получен (первые 50 символов): {raw_key[:50]}")

        # Декодируем токен
        decoded_token = jwt.decode(
            token,
            pem_key,
            algorithms=["RS256"],
            options={"verify_aud": False}  # отключаем проверку audience
        )
        logging.debug(f"✅ Токен успешно декодирован: sub={decoded_token.get('sub')}, "
                              f"preferred_username={decoded_token.get('preferred_username')}")
        return decoded_token
    except JWTError as e:
        logging.error(f"❌ Ошибка при декодировании JWT: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid authentication credentials: {str(e)}",
            headers={"WWW-Authenticate": "Bearer"},
        )

def get_user_id(token_data: dict = Depends(validate_token)) -> str:
    """
    Извлекает идентификатор пользователя из JWT-токена.
    Использует 'preferred_username', если есть, иначе 'sub'.
    """
    user_id = token_data.get("preferred_username") or token_data.get("sub")
    if not user_id:
        logging.error(f"❌ Ошибка при извлечении user_id из токена")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate user identity"
        )
    logging.debug(f"🔹 Извлечён user_id из токена: {user_id}")
    return user_id

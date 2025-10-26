import os

class Settings:
    # Database
    DWH_DB_HOST: str = os.getenv("DWH_DB_HOST", "postgres-dwh")
    DWH_DB_PORT: int = int(os.getenv("DWH_DB_PORT", "5432"))
    DWH_DB_NAME: str = os.getenv("DWH_DB_NAME", "bionicpro_reports")
    DWH_DB_USER: str = os.getenv("DWH_DB_USER", "postgres")
    DWH_DB_PASSWORD: str = os.getenv("DWH_DB_PASSWORD", "postgres")
    
    # Keycloak
    KEYCLOAK_URL: str = os.getenv("KEYCLOAK_URL", "http://keycloak:8080")
    KEYCLOAK_REALM: str = os.getenv("KEYCLOAK_REALM", "reports-realm")
    KEYCLOAK_CLIENT_ID: str = os.getenv("KEYCLOAK_CLIENT_ID", "reports-api")
    KEYCLOAK_CLIENT_SECRET: str = os.getenv("KEYCLOAK_CLIENT_SECRET", "oNwoLQdvJAvRcL89SydqCWCe5ry1jMgq")
    
    # API
    API_V1_STR: str = "/api/v1"

settings = Settings()
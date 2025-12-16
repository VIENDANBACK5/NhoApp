import os
from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict
from keycloak.keycloak_openid import KeycloakOpenID


BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../"))


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=os.path.join(BASE_DIR, ".env"),
        env_file_encoding='utf-8',
        extra='ignore'
    )
    
    PROJECT_NAME: str = "FASTAPI_BASE"
    SECRET_KEY: str
    API_PREFIX: str = "/api"
    API_VERSIONS: str = ""
    API_VERSION: str = "v1"
    BACKEND_CORS_ORIGINS: str = '["*"]'
    DEBUG: bool = False
    
    POSTGRES_USER: str = "postgres"
    POSTGRES_PASSWORD: str = "postgres"
    POSTGRES_HOST: str = "db"
    POSTGRES_PORT: int = 5432
    POSTGRES_DB: str = "postgres"
    
    ORACLE_USER: str = "APP_USER"
    ORACLE_PASSWORD: str = "MatKhauManh2025!!"
    ORACLE_DSN: str = "db1_high"
    ORACLE_WALLET_DIR: str = ""
    ORACLE_WALLET_PASSWORD: str = "MatKhauManh2025!!"
    
    ACCESS_TOKEN_EXPIRE_SECONDS: int = 60 * 60 * 24 * 7
    SECURITY_ALGORITHM: str = "HS256"
    LOGGING_CONFIG_FILE: str = os.path.join(BASE_DIR, "logging.ini")
    
    KEYCLOAK_SERVER_URL: Optional[str] = None
    KEYCLOAK_REALM: Optional[str] = None
    KEYCLOAK_CLIENT_ID: Optional[str] = None
    KEYCLOAK_CLIENT_SECRET: Optional[str] = None
    KEYCLOAK_VERIFY: bool = False
    
    GOOGLE_CLIENT_ID: Optional[str] = None
    
    R2_ACCOUNT_ID: str = ""
    R2_ACCESS_KEY_ID: str = ""
    R2_SECRET_ACCESS_KEY: str = ""
    R2_ENDPOINT_URL: str = ""
    R2_BUCKET_NAME: str = "nhoapp"
    R2_PUBLIC_URL: str = ""
    
    OPENAI_API_KEY: str = "your_openai_api_key_here"
    OPENAI_API_URL: str = "https://api.openai.com/v1/chat/completions"
    OPENAI_MODEL: str = "gpt-4o-mini"
    
    GROQ_API_KEY: Optional[str] = None
    GROQ_API_URL: str = "https://api.groq.com/openai/v1/chat/completions"
    GROQ_MODEL: str = "llama-3.3-70b-versatile"
    
    GEMINI_API_KEY: Optional[str] = None
    GEMINI_API_URL: str = "https://generativelanguage.googleapis.com/v1beta/models"
    GEMINI_MODEL: str = "gemini-1.5-flash"
    
    AI_PROVIDER: str = "groq"  # groq, gemini, openai
    AI_TEMPERATURE: float = 0.7
    AI_MAX_TOKENS: int = 1024
    
    OCR_ENGINE: str = "tesseract"  # openai hoặc tesseract
    TESSERACT_CMD: str = "/usr/bin/tesseract"
    
    @property
    def DATABASE_URL(self) -> str:
        return f"postgresql+psycopg2://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        
        # return (
        #     f"oracle+oracledb://{self.ORACLE_USER}:{self.ORACLE_PASSWORD}@{self.ORACLE_DSN}"
        #     f"?config_dir={self.ORACLE_WALLET_DIR}&wallet_location={self.ORACLE_WALLET_DIR}&wallet_password={self.ORACLE_WALLET_PASSWORD}"
        # )


settings = Settings()

if (
    settings.KEYCLOAK_SERVER_URL != None
    and settings.KEYCLOAK_REALM != None
    and settings.KEYCLOAK_CLIENT_ID != None
    and settings.KEYCLOAK_CLIENT_SECRET != None
    and settings.KEYCLOAK_VERIFY != None
):
    keycloak_openid = KeycloakOpenID(
        server_url=settings.KEYCLOAK_SERVER_URL,
        realm_name=settings.KEYCLOAK_REALM,
        client_id=settings.KEYCLOAK_CLIENT_ID,
        client_secret_key=settings.KEYCLOAK_CLIENT_SECRET,
        verify=settings.KEYCLOAK_VERIFY,
    )
else:
    keycloak_openid = None


def get_openid_config():
    if keycloak_openid == None:
        return {}
    return keycloak_openid.well_known()

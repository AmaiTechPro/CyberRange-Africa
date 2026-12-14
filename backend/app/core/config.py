from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    PROJECT_NAME: str = "CyberRange Learning Center"
    ACADEMY_NAME: str = "CyberRange Learning Center"
    ACADEMY_ISSUER_NAME: str = "Academic Director"
    ACADEMY_ISSUER_ROLE: str = "CyberRange Learning Center"
    API_V1_STR: str = "/api/v1"
    SECRET_KEY: str = "CHANGE_ME_IN_PRODUCTION_32_BYTE_HEX_KEY"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 120
    DATABASE_URL: str = "postgresql+asyncpg://cyberrange:cyberpass@postgres:5432/cyberrange"
    REDIS_URL: str = "redis://redis:6379/0"
    DOCKER_HOST: str = "unix:///var/run/docker.sock"
    LAB_RUNTIME: str = "runc"  # Set to "runsc" (gVisor) in hardened production
    MAX_CONCURRENT_LABS_PER_USER: int = 2
    INACTIVITY_TIMEOUT_SECONDS: int = 1800
    PAYSTACK_SECRET_KEY: str = ""
    PAYSTACK_PUBLIC_KEY: str = ""
    FRONTEND_PUBLIC_URL: str = "http://172.198.71.134"
    NEXUS_PROVISIONING_SECRET: str = "CHANGE_ME_NEXUS_HMAC_SECRET_2026"
    GMAIL_USER: str = ""
    GMAIL_APP_PASSWORD: str = ""

    class Config:
        env_file = ".env"

settings = Settings()
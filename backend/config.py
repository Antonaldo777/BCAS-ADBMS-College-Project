import os

from dotenv import load_dotenv
from sqlalchemy import URL

load_dotenv()


class Settings:
    db_host = os.getenv("DB_HOST", "127.0.0.1")
    db_port = int(os.getenv("DB_PORT", "3306"))
    db_name = os.getenv("DB_NAME", "BCAS_DB")
    db_user = os.getenv("DB_USER", "bcas_admin")
    db_password = os.getenv("DB_PASSWORD", "")
    app_secret_key = os.getenv("APP_SECRET_KEY", "")
    app_allowed_origins = [
        origin.strip()
        for origin in os.getenv(
            "APP_ALLOWED_ORIGINS",
            "http://localhost:5173,http://127.0.0.1:5173",
        ).split(",")
        if origin.strip()
    ]

    @property
    def database_url(self) -> URL:
        return URL.create(
            "mysql+pymysql",
            username=self.db_user,
            password=self.db_password,
            host=self.db_host,
            port=self.db_port,
            database=self.db_name,
            query={"charset": "utf8mb4"},
        )


settings = Settings()

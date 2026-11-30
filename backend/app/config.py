"""配置管理：全部从环境变量 / .env 读取，不硬编码密钥。"""
from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "AI-Kuaibao"
    app_version: str = "1.0.0"
    app_env: str = "dev"
    host: str = "0.0.0.0"
    port: int = 8000
    cors_origins: str = "http://localhost:8000,http://127.0.0.1:8000"
    log_level: str = "INFO"
    log_retention_days: int = 7
    admin_token: str = ""

    mysql_host: str = "127.0.0.1"
    mysql_port: int = 3306
    mysql_user: str = "root"
    mysql_password: str = ""
    mysql_db: str = "ai_express"
    db_pool_size: int = 10
    db_max_overflow: int = 20
    db_pool_recycle: int = 3600

    redis_url: str = "redis://127.0.0.1:6379/0"

    deepseek_api_key: str = ""
    deepseek_base_url: str = "https://api.deepseek.com"
    search_count: int = 20
    search_timeout: float = 15.0
    search_concurrency: int = 4
    search_min_rerank: float = 1.0
    search_min_authority: int = 1
    search_lookback_days: int = 2
    # 全量轮间隔（小时）。jab 确认：默认 3 小时。
    search_full_interval_hours: int = 3
    # 热点跟进。jab 确认：默认关闭。
    search_hot_enabled: bool = False

    small_model_api_key: str = ""
    small_model_base_url: str = "https://api.deepseek.com/v1"
    # 小模型：先用非思考模型 deepseek-chat（思考模型会把思考链漏进标题/摘要）
    small_model_name: str = "deepseek-chat"
    small_model_timeout: int = 30

    # Qdrant：事件质心（与 bge-small-zh-v1.5 同为 512 维）。本机可不长期起。
    qdrant_enabled: bool = True
    qdrant_url: str = "http://127.0.0.1:6333"
    qdrant_api_key: str = ""
    qdrant_timeout: float = 5.0

    # fastembed 模型缓存目录。留空用 fastembed 默认（%TEMP%\fastembed_cache，
    # 会被系统清理）；建议指到固定目录，否则重启后 bge 模型要重新下载。
    fastembed_cache_path: str = ""
    # HuggingFace 下载镜像；本机直连 huggingface.co 会被 429 限流，国内可用 https://hf-mirror.com
    hf_endpoint: str = ""

    alert_smtp_host: str = ""
    alert_smtp_port: int = 465
    alert_smtp_user: str = ""
    alert_smtp_password: str = ""
    alert_mail_from: str = ""
    alert_mail_to: str = ""

    @field_validator("cors_origins")
    @classmethod
    def _strip_quotes(cls, v: str) -> str:
        return v.strip().strip('"').strip("'")

    @property
    def cors_origin_list(self) -> List[str]:
        if self.cors_origins.strip() == "*":
            return ["*"]
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def database_url(self) -> str:
        return (
            f"mysql+aiomysql://{self.mysql_user}:{self.mysql_password}"
            f"@{self.mysql_host}:{self.mysql_port}/{self.mysql_db}?charset=utf8mb4"
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()

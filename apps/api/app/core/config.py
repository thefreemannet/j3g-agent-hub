from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "sqlite+pysqlite:///./var/dev.db"
    migrate_database_url: str = ""
    redis_url: str = "redis://localhost:6379/0"
    auto_create_schema: bool = True
    cookie_secure: bool = False
    cors_origins: str = "http://127.0.0.1:3000,http://localhost:3000"
    session_days: int = 14
    login_max_failures: int = 5
    login_lock_minutes: int = 15
    llm_provider: str = "mock"
    llm_fallback: str = ""
    ollama_base_url: str = "http://192.168.120.107:11434"
    ollama_model: str = ""
    ollama_max_concurrency: int = 1
    prune_enabled: bool = False
    prune_api_key: str = ""
    prune_base_url: str = "https://api.withprune.com/v1"
    prune_model: str = ""
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_from: str = ""
    encryption_key: str = ""
    agent_timeout_seconds: float = 30
    max_llm_calls_per_run: int = 3
    default_max_active_agents: int = 10
    default_min_interval_minutes: int = 60

    @property
    def origin_list(self) -> list[str]:
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]

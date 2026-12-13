"""集中配置：全部来自环境变量，密钥不写入代码或版本库。"""
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=("../.env", ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "Bambu 人员与访问管理"
    database_url: str = "sqlite:///./bambu.db"

    # 若留空，启动时随机生成并打印到控制台（仅开发便利，生产必须显式设置）
    secret_key: str = ""
    access_token_expire_minutes: int = 480

    admin_username: str = "admin"
    admin_password: str = ""
    admin_display_name: str = "系统管理员"

    # 只有直连客户端 IP 在此列表内，才解析 X-Forwarded-For
    trusted_proxies: str = ""

    protected_api_prefix: str = "/api"
    cors_origins: str = "http://localhost:3000"

    @property
    def trusted_proxy_list(self) -> List[str]:
        return [item.strip() for item in self.trusted_proxies.split(",") if item.strip()]

    @property
    def cors_origin_list(self) -> List[str]:
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]


settings = Settings()

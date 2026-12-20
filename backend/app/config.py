from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="WG_", env_file=Path(__file__).resolve().parents[1] / ".env",
        env_file_encoding="utf-8",
    )

    app_name: str = Field(default="WinterGuard AI", min_length=1)
    version: str = Field(default="0.1.0", min_length=1)
    frontend_port: Literal["5173"] = "5173"

    frontend_origin: str | None = Field(
        default=None,
        pattern=r"^https://[a-z0-9][a-z0-9-]*\.[a-z0-9]+\.amplifyapp\.com$",
    )

    @property
    def origins(self) -> list[str]:
        if self.frontend_origin:
            return [self.frontend_origin]
        return [f"http://{host}:{self.frontend_port}" for host in ("localhost", "127.0.0.1")]

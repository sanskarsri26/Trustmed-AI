"""Load the small, explicit MedlinePlus source configuration."""

from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, HttpUrl, field_validator


class MedlinePlusConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")
    enabled: bool = True
    urls: list[str] = Field(default_factory=list)
    source_type: Literal["authoritative_medical"] = "authoritative_medical"
    timeout: float = Field(default=20, gt=0, allow_inf_nan=False)
    delay: float = Field(default=1, ge=0, allow_inf_nan=False)

    @field_validator("urls")
    @classmethod
    def validate_urls(cls, urls: list[str]) -> list[str]:
        for url in urls:
            parsed = HttpUrl(url)
            if parsed.scheme != "https" or parsed.host != "medlineplus.gov":
                raise ValueError("URLs must use https://medlineplus.gov")
            if parsed.username or parsed.password:
                raise ValueError("Credentials in source URLs are not allowed")
        return urls


def load_sources(path: str | Path) -> MedlinePlusConfig:
    with Path(path).open(encoding="utf-8") as handle:
        data = yaml.safe_load(handle)
    if not isinstance(data, dict):
        raise ValueError("Expected a YAML mapping containing sources.medlineplus")
    try:
        return MedlinePlusConfig.model_validate(data["sources"]["medlineplus"])
    except (KeyError, TypeError) as exc:
        raise ValueError("Missing sources.medlineplus configuration") from exc

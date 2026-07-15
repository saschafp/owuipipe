from __future__ import annotations
import os
from dataclasses import dataclass
from dotenv import load_dotenv


@dataclass(frozen=True, slots=True)
class Config:
    base_url: str
    api_key: str | None
    timeout_seconds: float

    @classmethod
    def from_env(cls) -> Config:
        load_dotenv()

        base_url = os.getenv("OPENWEBUI_BASE_URL", "").strip().rstrip("/")
        api_key = os.getenv("OPENWEBUI_API_KEY", "").strip() or None
        timeout_raw = os.getenv("OPENWEBUI_TIMEOUT_SECONDS", "60").strip()

        if not base_url:
            raise ValueError("OPENWEBUI_BASE_URL is missing. Add it to your .env file.")

        try:
            timeout_seconds = float(timeout_raw)
        except ValueError as exc:
            raise ValueError(
                f"OPENWEBUI_TIMEOUT_SECONDS must be a number, got {timeout_raw!r}"
            ) from exc

        if timeout_seconds <= 0:
            raise ValueError(
                f"OPENWEBUI_TIMEOUT_SECONDS must be greater than zero, got {timeout_seconds!r}"
            )

        return cls(
            base_url=base_url,
            api_key=api_key,
            timeout_seconds=timeout_seconds,
        )

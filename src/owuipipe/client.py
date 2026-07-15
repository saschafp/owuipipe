from __future__ import annotations
import mimetypes
from pathlib import Path
import time
from typing import Any
import httpx
from owuipipe.config import Config
from owuipipe.entities import UploadedFile, Model


class OpenWebUIError(RuntimeError):
    pass


class OpenWebUIClient:
    def __init__(self, config: Config):
        self.config = config

        headers = {
            "Accept": "application/json",
        }

        if config.api_key:
            headers["Authorization"] = f"Bearer {config.api_key}"

        self._client = httpx.Client(
            base_url=config.base_url,
            headers=headers,
            timeout=config.timeout_seconds,
            follow_redirects=True,
        )

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> OpenWebUIClient:
        return self

    def __exit__(self, *args: object) -> None:
        self.close()

    def _request(self, method: str, endpoint: str, **kwargs: Any) -> dict[str, Any]:
        try:
            response = self._client.request(method, endpoint, **kwargs)
            response.raise_for_status()
            payload = response.json()
        except httpx.HTTPError as exc:
            raise OpenWebUIError(f"{method} {endpoint} failed: {exc}") from exc
        except ValueError as exc:
            raise OpenWebUIError(
                f"{method} {endpoint} returned invalid JSON: {exc}"
            ) from exc

        if not isinstance(payload, dict):
            raise OpenWebUIError(f"Unexpected response: {payload!r}")

        return payload

    def get_models(self) -> list[Model]:
        payload = self._request("GET", "/api/models")

        try:
            models = payload["data"]
        except KeyError as exc:
            raise OpenWebUIError(f"Unexpected models response: {payload!r}") from exc

        if not isinstance(models, list):
            raise OpenWebUIError(f"Models response is not a list: {payload!r}")

        return [Model(id=model["id"], name=model["name"]) for model in models]

    def chat(self, prompt: str, model: str) -> str:
        return self._chat(
            prompt=prompt,
            model=model,
        )

    def chat_with_file(
        self,
        uploaded_file: UploadedFile,
        prompt: str,
        model: str,
    ) -> str:
        return self._chat(
            prompt=prompt,
            model=model,
            files=[
                {
                    "type": "file",
                    "id": uploaded_file.id,
                }
            ],
        )

    def upload_file(self, path: str | Path) -> UploadedFile:
        file_path = Path(path)

        if not file_path.is_file():
            raise FileNotFoundError(file_path)

        mime_type, _ = mimetypes.guess_type(file_path.name)
        mime_type = mime_type or "application/octet-stream"

        with file_path.open("rb") as file_handle:
            payload = self._request(
                "POST",
                "/api/v1/files/",
                files={"file": (file_path.name, file_handle, mime_type)},
            )

        try:
            file_id = payload["id"]
            filename = payload["filename"]
        except KeyError as exc:
            raise OpenWebUIError(f"Unexpected upload response: {payload!r}") from exc

        if not isinstance(file_id, str) or not isinstance(filename, str):
            raise OpenWebUIError(f"Unexpected upload response: {payload!r}")

        return UploadedFile(id=file_id, filename=filename)

    def wait_for_file(
        self,
        uploaded_file: UploadedFile,
        timeout: float = 300,
        poll_interval: float = 2,
    ) -> None:
        if timeout <= 0:
            raise ValueError(f"timeout must be greater than zero, got {timeout!r}")
        if poll_interval <= 0:
            raise ValueError(
                f"poll_interval must be greater than zero, got {poll_interval!r}"
            )

        deadline = time.monotonic() + timeout

        while time.monotonic() < deadline:
            payload = self._request(
                "GET", f"/api/v1/files/{uploaded_file.id}/process/status"
            )
            status = payload.get("status")

            if status == "completed":
                return

            if status == "failed":
                error = payload.get("error", "Unknown error")
                raise OpenWebUIError(f"File processing failed: {error}")

            time.sleep(poll_interval)

        raise TimeoutError(
            f"File {uploaded_file.id} was not processed within {timeout} seconds."
        )

    def _chat(
        self,
        prompt: str,
        model: str,
        files: list[dict[str, str]] | None = None,
    ) -> str:
        if not prompt.strip():
            raise ValueError("prompt must not be empty")

        if not model.strip():
            raise ValueError("model must not be empty")

        request_body: dict[str, Any] = {
            "model": model,
            "messages": [
                {
                    "role": "user",
                    "content": prompt,
                }
            ],
        }

        if files is not None:
            request_body["files"] = files

        payload = self._request(
            "POST",
            "/api/chat/completions",
            json=request_body,
        )

        try:
            content = payload["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise OpenWebUIError(f"Unexpected chat response: {payload!r}") from exc

        if not isinstance(content, str):
            raise OpenWebUIError(f"Chat response is not a string: {payload!r}")

        return content

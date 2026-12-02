"""ASU Voyager transport for the shared grounded generation and verification prompts."""

import json
import os
import re
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from contextvars import ContextVar, copy_context
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from queue import LifoQueue
from time import perf_counter, sleep
from typing import Literal

import requests
from pydantic import Field, ValidationError

from trustmed.latency import observe, timed
from trustmed.orchestration.grounding import SYSTEM, GenerationError, QwenGrounding
from trustmed.schemas.common import Contract

BASE_URL = "https://openai.rc.asu.edu/v1"
RETRYABLE = {429, 502, 503, 504}
TARGET = re.compile(r"(?:qwen/)?qwen3[-_.]30b[-_.]a3b(?:[-_.]instruct(?:[-_.]2507)?)?", re.I)


class VoyagerSettings(Contract):
    base_url: Literal[BASE_URL] = BASE_URL
    model: str | None = None
    reasoning_effort: Literal["none", "low", "medium", "high"] = "none"
    timeout_seconds: float = Field(default=240, gt=0, le=900)
    max_retries: int = Field(default=2, ge=0, le=3)
    max_retry_delay: float = Field(default=60, ge=1, le=120)
    temperature: float = Field(default=0, ge=0, le=2)
    max_tokens: int = Field(default=640, ge=1, le=8192)

    @classmethod
    def from_env(cls):
        values = {}
        for key in cls.model_fields:
            value = os.getenv(f"TRUSTMED_VOYAGER_{key.upper()}", "").strip()
            if value:
                values[key] = value.rstrip("/") if key == "base_url" else value
        try:
            return cls.model_validate(values)
        except ValidationError:
            raise GenerationError("Invalid TrustMedAI Voyager configuration") from None


def _retry_after(value):
    if not value:
        return 0
    if value.isdecimal():
        return int(value)
    try:
        target = parsedate_to_datetime(value)
        return max(0, (target - datetime.now(UTC)).total_seconds())
    except (TypeError, ValueError, OverflowError):
        return 0


class VoyagerGroundedGenerator(QwenGrounding):
    def __init__(self, settings=None):
        self.settings = settings or VoyagerSettings.from_env()
        self._api_key = os.getenv("TRUSTMED_VOYAGER_API_KEY", "").strip()
        if not self._api_key:
            raise GenerationError("Set TRUSTMED_VOYAGER_API_KEY to use ASU Voyager")
        self._calls = ContextVar("voyager_calls", default=())
        self._sessions = LifoQueue(maxsize=3)
        for _ in range(self._sessions.maxsize):
            session = requests.Session()
            session.trust_env = False
            self._sessions.put(session)
        try:
            self._config = self._discover()
        except Exception:
            self.close()
            raise

    def close(self):
        while not self._sessions.empty():
            self._sessions.get_nowait().close()

    @contextmanager
    def _connection(self):
        session = self._sessions.get()
        try:
            yield session
        finally:
            session.cookies.clear()
            self._sessions.put(session)

    @timed("clinical.verification_wall")
    def verify_many(self, pairs):
        """Run independent single-passage checks. Restore audit order on the caller."""

        def check(pair):
            self.start_run()
            try:
                result = self.verify(*pair)
            except GenerationError as exc:
                result = exc
            return result, self._calls.get()

        if not pairs:
            return []
        if len(pairs) == 1:
            results = [copy_context().run(check, pairs[0])]
        else:
            with ThreadPoolExecutor(max_workers=min(len(pairs), self._sessions.maxsize)) as pool:
                futures = [pool.submit(copy_context().run, check, pair) for pair in pairs]
                results = [future.result() for future in futures]
        self._calls.set((*self._calls.get(), *(call for _, calls in results for call in calls)))
        return [result for result, _ in results]

    def start_run(self):
        self._calls.set(())

    @contextmanager
    def parallel_experience(self, operation):
        """Keep P verification isolated while the owning thread completes clinical work."""

        def run():
            self.start_run()
            value = operation()
            return value, self._calls.get()

        with ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(copy_context().run, run)

            def collect():
                value, calls = future.result()
                self._calls.set((*self._calls.get(), *calls))
                return value

            yield collect

    @property
    def metadata(self):
        return {**self._config, "requests": list(self._calls.get())}

    def _request(self, method, route, payload=None):
        with self._connection() as session:
            for attempt in range(self.settings.max_retries + 1):
                try:
                    response = session.request(
                        method,
                        f"{self.settings.base_url}/{route}",
                        json=payload,
                        headers={"Authorization": f"Bearer {self._api_key}"},
                        timeout=self.settings.timeout_seconds,
                        allow_redirects=False,
                    )
                except requests.Timeout:
                    raise GenerationError("ASU Voyager request timed out") from None
                except requests.RequestException:
                    raise GenerationError("ASU Voyager connection failed") from None
                status = response.status_code
                if hasattr(response, "elapsed"):
                    observe("voyager.to_headers", response.elapsed.total_seconds())
                if status == 200:
                    try:
                        return response.json(), response.headers
                    except ValueError:
                        raise GenerationError("ASU Voyager returned malformed JSON") from None
                if status == 401:
                    raise GenerationError("ASU Voyager authentication failed (HTTP 401)")
                if status not in RETRYABLE or attempt == self.settings.max_retries:
                    raise GenerationError(f"ASU Voyager returned HTTP {status}")
                delay = max(2**attempt, _retry_after(response.headers.get("Retry-After")))
                if delay > self.settings.max_retry_delay:
                    raise GenerationError(
                        f"ASU Voyager HTTP {status} retry delay exceeds the configured limit"
                    )
                sleep(delay)

    @timed("voyager.discover")
    def _discover(self):
        response, _ = self._request("GET", "models")
        if not isinstance(response, dict) or not isinstance(response.get("data"), list):
            raise GenerationError("ASU Voyager returned an invalid model catalog")
        chat = [
            row
            for row in response["data"]
            if isinstance(row, dict)
            and row.get("model_type") == "chat"
            and isinstance(row.get("id"), str)
        ]
        matches = [
            row
            for row in chat
            if TARGET.fullmatch(row["id"])
            and row.get("status") not in {"retired", "disabled", "unavailable"}
            and (not self.settings.model or row["id"] == self.settings.model)
        ]
        if len(matches) != 1:
            related = sorted(
                row["id"]
                for row in chat
                if "qwen" in row["id"].casefold()
                and re.fullmatch(r"[a-zA-Z0-9/._-]{1,128}", row["id"])
            )
            problem = "No matching" if not matches else "Multiple matching"
            raise GenerationError(
                f"{problem} Qwen3-30B-A3B chat models on Voyager. "
                f"Related Qwen IDs: {', '.join(related) or 'none'}. "
                "If multiple IDs match, configure the exact catalog ID."
            )
        row = matches[0]
        reasoning = row.get("reasoning") or {}
        effort = self.settings.reasoning_effort
        if reasoning.get("mode") in {None, "unsupported"}:
            if effort != "none":
                raise GenerationError("The Voyager model does not advertise reasoning control")
            effort = None
        else:
            levels = reasoning.get("levels") or (row.get("family") or {}).get("members")
            if levels and effort not in levels:
                raise GenerationError(
                    "The Voyager model does not advertise the requested reasoning effort"
                )
        return {
            "provider": "ASU_VOYAGER",
            "base_url": self.settings.base_url,
            "model": row["id"],
            "context_window": row.get("context_window"),
            "supports_response_schema": row.get("supports_response_schema") is True,
            "supports_function_calling": row.get("supports_function_calling") is True,
            "status": row.get("status"),
            "replacement": row.get("replacement"),
            "temperature": self.settings.temperature,
            "top_p": 1,
            "max_tokens": self.settings.max_tokens,
            "reasoning_effort": effort,
        }

    def _complete(self, instructions, data, schema, *, max_tokens):
        schema_definition = schema.model_json_schema()
        messages = [
            {"role": "system", "content": SYSTEM + " " + instructions},
            {"role": "user", "content": json.dumps(data, ensure_ascii=True)},
        ]
        effort = self._config["reasoning_effort"]
        if effort and effort != "none":
            max_tokens = max(max_tokens, 4096)
        payload = {
            "model": self._config["model"],
            "messages": messages,
            "temperature": self.settings.temperature,
            "top_p": 1,
            "max_tokens": max_tokens,
        }
        if effort is not None:
            payload["reasoning_effort"] = effort
        if self._config["supports_response_schema"]:
            schema_definition["required"] = list(schema_definition["properties"])
            for field in schema_definition["properties"].values():
                field.pop("default", None)
            payload["response_format"] = {
                "type": "json_schema",
                "json_schema": {
                    "name": schema.__name__,
                    "strict": True,
                    "schema": schema_definition,
                },
            }
        else:
            messages[0]["content"] += " Match this JSON schema: " + json.dumps(schema_definition)
        started = perf_counter()
        body, headers = self._request("POST", "chat/completions", payload)
        if not isinstance(body, dict):
            raise GenerationError("ASU Voyager returned malformed structured output")
        returned_model = body.get("model")
        usage = body.get("usage")
        audit = {
            "operation": {
                "GroundedDraft": "generation",
                "ExperienceDraft": "experience_summary",
            }.get(schema.__name__, "verification"),
            "response_model": returned_model,
            "request_id": headers.get("x-request-id") or body.get("id"),
            "reasoning_effort_served": headers.get("x-obleth-reasoning-effort"),
            "max_tokens": max_tokens,
            "usage": {
                key: usage[key]
                for key in ("prompt_tokens", "completion_tokens", "total_tokens")
                if isinstance(usage, dict) and type(usage.get(key)) is int
            },
            "latency_seconds": perf_counter() - started,
        }
        self._calls.set((*self._calls.get(), audit))
        if returned_model and (
            not isinstance(returned_model, str) or not TARGET.fullmatch(returned_model)
        ):
            raise GenerationError("ASU Voyager returned an unexpected model")
        try:
            choice = body["choices"][0]
            if choice["finish_reason"] not in {"stop", "length"}:
                raise GenerationError("ASU Voyager did not finish the structured response")
            return schema.model_validate_json(choice["message"]["content"])
        except (ValidationError, IndexError, KeyError, TypeError):
            raise GenerationError("ASU Voyager returned malformed structured output") from None

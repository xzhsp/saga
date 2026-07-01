from __future__ import annotations

import os


class OpenAIClient:
    """Thin wrapper around the official `openai` SDK.

    Credentials come from environment variables. We do not log the prompt
    or the response in this layer; observation belongs to the publishing
    runtime, not the brain.
    """

    def __init__(
        self,
        model: str | None = None,
        api_key: str | None = None,
        base_url: str | None = None,
    ) -> None:
        self._model = model or os.environ.get("SAGA_OPENAI_MODEL", "gpt-4o-mini")
        self._api_key = api_key or os.environ.get("OPENAI_API_KEY")
        self._base_url = base_url or os.environ.get("OPENAI_BASE_URL")
        if not self._api_key:
            raise RuntimeError("OPENAI_API_KEY is not set")
        self._client = self._build_client()

    def _build_client(self):
        from openai import OpenAI

        kwargs = {"api_key": self._api_key}
        if self._base_url:
            kwargs["base_url"] = self._base_url
        return OpenAI(**kwargs)

    def complete_json(self, prompt: str) -> str:
        response = self._client.chat.completions.create(
            model=self._model,
            messages=[
                {
                    "role": "system",
                    "content": "你只输出 JSON，不要输出解释和代码块。",
                },
                {"role": "user", "content": prompt},
            ],
            temperature=0.4,
            response_format={"type": "json_object"},
        )
        return response.choices[0].message.content or ""

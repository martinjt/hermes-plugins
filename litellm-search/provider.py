"""LiteLLM search proxy — Hermes web search provider.

Calls a LiteLLM proxy's ``/v1/search/{search_tool_name}`` endpoint instead of
calling a search API directly. Useful when the LiteLLM proxy is the only
egress-allowed search path (e.g. a firewalled agent host that can only reach
its own LiteLLM instance).

Provider-agnostic: LiteLLM's search endpoint normalizes every backend
(Brave, Tavily, Exa, ...) to the same Perplexity-style response shape, so
this plugin doesn't care which one the configured search tool actually
uses server-side.

Config key (config.yaml):

    web:
      search_backend: litellm-search

Auth env vars (set in ~/.hermes/.env):

    LITELLM_SEARCH_ENDPOINT   Full URL, e.g. https://your-litellm-host/v1/search/<search_tool_name>
    LITELLM_API_KEY           Bearer token for the Authorization header (falls back to
                              config.yaml's model.api_key if unset)

LiteLLM response shape (input):

    {
        "object": "search",
        "results": [
            {"title": str, "url": str, "snippet": str},
            ...
        ]
    }

Hermes expected response shape (output):

    {
        "success": True,
        "data": {
            "web": [
                {"title": str, "url": str, "description": str, "position": int},
                ...
            ]
        }
    }
"""

from __future__ import annotations

import logging
import os
from typing import Any, Dict

from agent.web_search_provider import WebSearchProvider

logger = logging.getLogger(__name__)


def _resolve_api_key() -> str:
    """Return LITELLM_API_KEY env var, or fall back to model.api_key from config.yaml."""
    key = os.getenv("LITELLM_API_KEY", "").strip()
    if key:
        return key
    try:
        from hermes_cli.config import load_config
        cfg = load_config()
        model_cfg = cfg.get("model") if isinstance(cfg, dict) else None
        if isinstance(model_cfg, dict):
            return str(model_cfg.get("api_key", "")).strip()
    except Exception as exc:
        logger.debug("Could not read model.api_key from config: %s", exc)
    return ""


class LiteLLMSearchProvider(WebSearchProvider):
    """Search-only provider that routes through a LiteLLM search proxy endpoint."""

    @property
    def name(self) -> str:
        return "litellm-search"

    @property
    def display_name(self) -> str:
        return "Web Search (via LiteLLM)"

    def is_available(self) -> bool:
        """True when an endpoint and API key are both resolvable."""
        return bool(_resolve_api_key()) and bool(os.getenv("LITELLM_SEARCH_ENDPOINT", "").strip())

    def supports_search(self) -> bool:
        return True

    def supports_extract(self) -> bool:
        return False

    def search(self, query: str, limit: int = 5) -> Dict[str, Any]:
        """POST to the LiteLLM search proxy and return Hermes-shaped results."""
        import httpx

        api_key = _resolve_api_key()
        if not api_key:
            return {"success": False, "error": "No API key: set LITELLM_API_KEY env var or model.api_key in config.yaml"}

        endpoint = os.getenv("LITELLM_SEARCH_ENDPOINT", "").strip()
        if not endpoint:
            return {"success": False, "error": "LITELLM_SEARCH_ENDPOINT is not set"}

        count = max(1, min(int(limit), 20))

        try:
            resp = httpx.post(
                endpoint,
                json={"query": query, "max_results": count},
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                    "Accept": "application/json",
                },
                timeout=15,
            )
            resp.raise_for_status()
        except httpx.HTTPStatusError as exc:
            logger.warning("LiteLLM Search HTTP error: %s", exc)
            return {
                "success": False,
                "error": f"LiteLLM Search returned HTTP {exc.response.status_code}",
            }
        except httpx.RequestError as exc:
            logger.warning("LiteLLM Search request error: %s", exc)
            return {"success": False, "error": f"Could not reach LiteLLM Search: {exc}"}

        try:
            data = resp.json()
        except Exception as exc:  # noqa: BLE001
            logger.warning("LiteLLM Search response parse error: %s", exc)
            return {"success": False, "error": "Could not parse LiteLLM Search response as JSON"}

        raw_results = data.get("results", []) or []
        truncated = raw_results[:limit]

        web_results = [
            {
                "title": str(r.get("title", "")),
                "url": str(r.get("url", "")),
                # LiteLLM returns "snippet"; Hermes expects "description"
                "description": str(r.get("snippet", r.get("description", ""))),
                "position": i + 1,
            }
            for i, r in enumerate(truncated)
        ]

        logger.info(
            "LiteLLM Search '%s': %d results (from %d raw, limit %d)",
            query,
            len(web_results),
            len(raw_results),
            limit,
        )

        return {"success": True, "data": {"web": web_results}}

    def get_setup_schema(self) -> Dict[str, Any]:
        return {
            "name": "Web Search (via LiteLLM)",
            "badge": "proxy",
            "tag": "Routes search through a LiteLLM proxy's /v1/search/{search_tool_name} endpoint instead of calling a search API directly.",
            "env_vars": [
                {
                    "key": "LITELLM_API_KEY",
                    "prompt": "LiteLLM API key (Bearer token)",
                    "url": "",
                },
                {
                    "key": "LITELLM_SEARCH_ENDPOINT",
                    "prompt": "LiteLLM search endpoint URL, e.g. https://your-litellm-host/v1/search/<search_tool_name>",
                    "url": "",
                },
            ],
        }

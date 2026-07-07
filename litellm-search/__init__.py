"""LiteLLM search proxy plugin for Hermes.

Registers a web search provider that routes through a LiteLLM proxy's
/v1/search/{search_tool_name} endpoint instead of calling a search API
directly. Provider-agnostic — works with whatever backend (Brave, Tavily,
Exa, ...) the LiteLLM search tool is configured with.

Enable in config.yaml:

    plugins:
      enabled:
        - litellm-search

    web:
      search_backend: litellm-search

Set in ~/.hermes/.env:

    LITELLM_API_KEY=sk-...
    LITELLM_SEARCH_ENDPOINT=https://your-litellm-host/v1/search/<search_tool_name>
"""

from __future__ import annotations

from .provider import LiteLLMSearchProvider


def register(ctx) -> None:
    """Register the LiteLLM Search provider with the plugin context."""
    ctx.register_web_search_provider(LiteLLMSearchProvider())

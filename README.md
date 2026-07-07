# hermes-plugins

Plugins for [Hermes Agent](https://github.com/NousResearch/hermes-agent), by martinjt.

Each top-level directory is a self-contained Hermes plugin (a `plugin.yaml` plus
its Python module). This repo is a plain collection, not a `hermes plugins
install` target — `hermes plugins install owner/repo` expects a repo whose
*root* is one plugin, which doesn't fit a multi-plugin collection like this
one.

## Install

Clone the repo somewhere, then symlink the plugin(s) you want into
`~/.hermes/plugins/`:

```bash
git clone https://github.com/martinjt/hermes-plugins.git ~/.hermes-plugins-src

# one plugin:
ln -s ~/.hermes-plugins-src/litellm-search ~/.hermes/plugins/litellm-search

# or all of them:
for d in ~/.hermes-plugins-src/*/; do
  name=$(basename "$d")
  ln -s "$d" ~/.hermes/plugins/"$name"
done
```

Then enable in `~/.hermes/config.yaml`:

```yaml
plugins:
  enabled:
    - litellm-search
```

Pull updates with `git -C ~/.hermes-plugins-src pull` — the symlinks pick up
changes immediately, no reinstall needed.

## Plugins

### litellm-search

Web search provider that routes through a LiteLLM proxy's
`/v1/search/{search_tool_name}` endpoint instead of calling a search API
directly. Handy when the agent's egress is firewalled down to just its own
LiteLLM instance. Provider-agnostic — LiteLLM normalizes every backend
(Brave, Tavily, Exa, ...) to the same response shape, so this plugin doesn't
care which one is actually configured server-side.

Config:

```yaml
web:
  search_backend: litellm-search
```

```bash
# ~/.hermes/.env
LITELLM_API_KEY=sk-...
LITELLM_SEARCH_ENDPOINT=https://your-litellm-host/v1/search/<search_tool_name>
```

See [litellm-search/provider.py](litellm-search/provider.py) for details.

## License

MIT

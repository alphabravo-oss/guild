Anyone editing a file under `plugins/forge/commands`, `plugins/forge/prompts` or `plugins/forge/agents` follows [plugins/forge/STYLE.md](plugins/forge/STYLE.md).

Run forge's tests with `cd plugins/forge && uv run --with pytest pytest -q`; to run a suite on every core, as `plugins/trowel` and `plugins/foundry/mcp-server` also allow, use `uv run --with pytest --with pytest-xdist pytest -q -n auto`, and keep each test to its own `tmp_path` so that stays safe.

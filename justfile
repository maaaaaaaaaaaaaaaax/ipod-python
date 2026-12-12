check:
    uv run ruff format --check
    uv run ruff check
    uv run ty check
    uv run lint-imports
    uv run pytest

fix:
    uv run ruff format
    uv run ruff check --fix

run *args:
    uv run python -m ipod {{args}}

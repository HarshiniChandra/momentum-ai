.PHONY: setup test check demo e2e
BE = cd backend && uv run

setup:
	cd backend && uv sync --frozen
	if [ -f frontend/package.json ]; then cd frontend && npm ci; fi

test:
	$(BE) pytest -q
	if [ -f frontend/package.json ]; then cd frontend && npm test; fi

check:
	$(BE) ruff check .
	$(BE) mypy
	$(MAKE) test
	if [ -f frontend/package.json ]; then cd frontend && npm run typecheck && npm run lint && npm run build; fi

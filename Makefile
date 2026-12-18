.PHONY: setup test check demo reset-demo
BE = cd backend && uv run

setup:
	cd backend && uv sync --frozen
	cd frontend && npm ci && npx playwright install chromium

test:
	$(BE) pytest -q
	cd frontend && npm test
	cd frontend && npm run e2e

check:
	$(BE) ruff check .
	$(BE) mypy
	$(MAKE) test
	cd frontend && npm run typecheck && npm run lint && npm run build

demo:
	sh scripts/demo.sh

# Removes only the demo database; it is re-seeded on the next `make demo`.
reset-demo:
	rm -f backend/momentum-demo.db

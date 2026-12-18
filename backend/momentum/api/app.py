import os
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware

from momentum.api.routes import router
from momentum.domain.clock import Clock, FixedClock, SystemClock
from momentum.reflection.live import DEFAULT_MODEL, LiveProvider, anthropic_send
from momentum.store.repo import Repo


def create_app(db_path: Path, clock: Clock, live: LiveProvider | None = None) -> FastAPI:
    app = FastAPI(title="Momentum AI (local demo)")
    app.state.repo = Repo(db_path)
    app.state.clock = clock
    app.state.live = live
    # No auth by design (one local profile), so refuse any non-local Host header.
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1"])

    @app.exception_handler(ValueError)
    def invalid(_: Request, exc: ValueError) -> JSONResponse:
        return JSONResponse({"detail": str(exc)}, status_code=422)

    @app.exception_handler(KeyError)
    def missing(_: Request, __: KeyError) -> JSONResponse:
        return JSONResponse({"detail": "Not found"}, status_code=404)

    app.include_router(router, prefix="/api")
    return app


def from_env() -> FastAPI:
    """uvicorn --factory entry point."""
    from datetime import datetime

    now = os.environ.get("MOMENTUM_NOW")
    clock: Clock = FixedClock(datetime.fromisoformat(now)) if now else SystemClock()
    key = os.environ.get("MOMENTUM_LLM_API_KEY")
    model = os.environ.get("MOMENTUM_LLM_MODEL") or DEFAULT_MODEL
    live = LiveProvider(anthropic_send(key), model) if key else None
    return create_app(Path(os.environ.get("MOMENTUM_DB", "momentum-demo.db")), clock, live)

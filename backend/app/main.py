import os
import secrets
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.store import ROOT, InvalidGraph, Store, parse_and_validate


class TurtleDocument(BaseModel):
    turtle: str = Field(max_length=1_048_576)


def create_app(data_path: Path | None = None, ingest_token: str | None = None):
    @asynccontextmanager
    async def lifespan(app):
        app.state.store = Store(
            data_path or Path(os.getenv("DATA_PATH", ROOT / "var/portfolio.ttl"))
        )
        yield

    app = FastAPI(title="Semantic Portfolio", version="0.1.0", lifespan=lifespan)
    token = ingest_token if ingest_token is not None else os.getenv("INGEST_TOKEN", "")

    def authorize(authorization: str = Header(default="")):
        if not token:
            raise HTTPException(503, "Ingestion desactivee : configurez INGEST_TOKEN.")
        if not secrets.compare_digest(authorization, f"Bearer {token}"):
            raise HTTPException(401, "Authentification requise.")

    @app.middleware("http")
    async def limit_body(request: Request, call_next):
        # Bound streaming requests as well as requests with Content-Length.
        if request.method in {"POST", "PUT"}:
            size = 0
            chunks = []
            async for chunk in request.stream():
                size += len(chunk)
                if size > 1_100_000:
                    from fastapi.responses import JSONResponse

                    return JSONResponse({"detail": "Requete trop volumineuse."}, status_code=413)
                chunks.append(chunk)
            request._body = b"".join(chunks)
        return await call_next(request)

    @app.get("/api/health")
    def health(request: Request):
        return {
            "status": "ok",
            "version": "0.1.0",
            "projects": len(request.app.state.store.projects()),
        }

    @app.get("/api/projects")
    def projects(request: Request, skill: str | None = None):
        items = request.app.state.store.projects()
        return [p for p in items if not skill or any(s["id"] == skill for s in p["skills"])]

    @app.get("/api/skills")
    def skills(request: Request):
        counts = {}
        for project in request.app.state.store.projects():
            for skill in project["skills"]:
                item = counts.setdefault(skill["id"], {**skill, "projects": 0})
                item["projects"] += 1
        return sorted(counts.values(), key=lambda s: s["label"])

    @app.get("/api/graph")
    def network(request: Request, skill: str | None = None):
        return request.app.state.store.network(skill)

    @app.post("/api/validate", dependencies=[Depends(authorize)])
    def validate_document(document: TurtleDocument):
        try:
            graph = parse_and_validate(document.turtle)
        except InvalidGraph as error:
            raise HTTPException(422, {"conforms": False, "violations": error.violations}) from None
        return {"conforms": True, "triples": len(graph)}

    @app.put("/api/portfolio", dependencies=[Depends(authorize)])
    def replace_portfolio(document: TurtleDocument, request: Request):
        try:
            triples = request.app.state.store.replace(document.turtle)
        except InvalidGraph as error:
            raise HTTPException(422, {"conforms": False, "violations": error.violations}) from None
        return {"conforms": True, "triples": triples}

    frontend = ROOT / "frontend/dist"
    if frontend.exists():
        app.mount("/assets", StaticFiles(directory=frontend / "assets"), name="assets")

        @app.get("/", include_in_schema=False)
        def index():
            return FileResponse(frontend / "index.html")

    return app


app = create_app()

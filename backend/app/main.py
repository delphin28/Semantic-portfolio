import os
import secrets
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.fuseki import FusekiStore
from app.store import ROOT, PortfolioView, StorageUnavailable, Store
from app.validation import InvalidGraph, validate_rdf


class TurtleDocument(BaseModel):
    turtle: str = Field(max_length=1_048_576)


def create_app(
    data_path: Path | None = None,
    ingest_token: str | None = None,
    *,
    storage: PortfolioView | None = None,
):
    @asynccontextmanager
    async def lifespan(app):
        if storage is not None:
            app.state.store = storage
        elif os.getenv("STORAGE_BACKEND", "file") == "fuseki":
            url = os.getenv("FUSEKI_DATASET_URL", "")
            if not url:
                raise ValueError("FUSEKI_DATASET_URL est obligatoire en mode Fuseki.")
            app.state.store = FusekiStore(
                url, username=os.getenv("FUSEKI_USER"), password=os.getenv("FUSEKI_PASSWORD")
            )
        elif os.getenv("STORAGE_BACKEND", "file") == "file":
            app.state.store = Store(
                data_path or Path(os.getenv("DATA_PATH", ROOT / "var/portfolio.ttl"))
            )
        else:
            raise ValueError("STORAGE_BACKEND doit etre file ou fuseki.")
        try:
            yield
        finally:
            app.state.store.close()

    app = FastAPI(title="Semantic Portfolio", version="0.2.0", lifespan=lifespan)

    @app.exception_handler(StorageUnavailable)
    async def storage_unavailable(request: Request, error: StorageUnavailable):
        return JSONResponse({"detail": str(error)}, status_code=503)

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
                    return JSONResponse({"detail": "Requete trop volumineuse."}, status_code=413)
                chunks.append(chunk)
            request._body = b"".join(chunks)
        return await call_next(request)

    @app.get("/api/health")
    def health(request: Request):
        return {
            "status": "ok",
            "version": "0.2.0",
            "storage": request.app.state.store.kind,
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
            result = validate_rdf(document.turtle)
        except InvalidGraph as error:
            raise HTTPException(422, error.detail()) from None
        return {
            "conforms": True,
            "stage": "shacl",
            "triples": len(result.graph),
            "reportTurtle": result.report.serialize(format="turtle"),
        }

    @app.post("/api/validate/report", dependencies=[Depends(authorize)])
    def validation_report(document: TurtleDocument):
        status = 200
        try:
            report = validate_rdf(document.turtle).report
        except InvalidGraph as error:
            if error.report is None:
                raise HTTPException(422, error.detail()) from None
            report = error.report
            status = 422
        return Response(
            report.serialize(format="turtle"),
            status_code=status,
            media_type="text/turtle",
            headers={"Content-Disposition": 'attachment; filename="validation-report.ttl"'},
        )

    @app.get("/api/portfolio", dependencies=[Depends(authorize)])
    def export_portfolio(request: Request):
        return Response(
            request.app.state.store.snapshot().serialize(format="turtle"),
            media_type="text/turtle",
            headers={"Content-Disposition": 'attachment; filename="portfolio.ttl"'},
        )

    @app.put("/api/portfolio", dependencies=[Depends(authorize)])
    def replace_portfolio(document: TurtleDocument, request: Request):
        try:
            triples = request.app.state.store.replace(document.turtle)
        except InvalidGraph as error:
            raise HTTPException(422, error.detail()) from None
        return {"conforms": True, "triples": triples}

    frontend = ROOT / "frontend/dist"
    if frontend.exists():
        app.mount("/assets", StaticFiles(directory=frontend / "assets"), name="assets")

        @app.get("/", include_in_schema=False)
        def index():
            return FileResponse(frontend / "index.html")

    return app


app = create_app()

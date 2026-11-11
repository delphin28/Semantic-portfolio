import json
import re
import runpy

import pytest
from app.main import create_app
from app.store import EX, ROOT, SCHEMA, Store
from app.validation import InvalidGraph, parse_and_validate
from fastapi.testclient import TestClient
from rdflib import Namespace, URIRef
from rdflib.compare import isomorphic
from rdflib.namespace import RDF

PROV = Namespace("http://www.w3.org/ns/prov#")
MANIFEST = json.loads((ROOT / "data/github-sources.json").read_text())
REAL = (ROOT / "data/portfolio.ttl").read_text()


def test_real_projects_have_public_sources_without_invented_dates_or_experience():
    graph = parse_and_validate(REAL)
    nodes = list(graph.subjects(RDF.type, EX.Project))
    assert len(nodes) == 4
    assert not list(graph.triples((None, EX.startDate, None)))
    assert not list(graph.triples((None, EX.endDate, None)))
    assert not list(graph.triples((None, EX.realizedFor, None)))
    assert not list(graph.subjects(RDF.type, EX.Company))
    for project in MANIFEST["projects"]:
        assert project["visibility"] == "public"
        assert project["projectStatus"] == "unknown"
        assert project["projectStartDate"] is None and project["projectEndDate"] is None
        assert re.fullmatch("[a-f0-9]{40}", project["commit"])
        node = next(graph.subjects(SCHEMA.codeRepository, URIRef(project["repository"])))
        assert graph.value(node, EX.isDemo).toPython() is False
        assert str(graph.value(node, EX.repositoryCreatedAt)).startswith(
            project["repositoryCreatedAt"][:10]
        )
        sources = list(graph.objects(node, PROV.wasDerivedFrom))
        assert sources
        assert all(f"/blob/{project['commit']}/" in str(source) for source in sources)
        for skill in project["skills"]:
            assert skill["evidence"]
            assert all(
                e["quote"].strip() and e["blobSha"] and e["startLine"] >= 1
                for e in skill["evidence"]
            )


def test_curated_manifest_and_published_rdf_cannot_drift():
    build = runpy.run_path(str(ROOT / "scripts/build_github_portfolio.py"))["build_portfolio"]
    assert isomorphic(build(MANIFEST), parse_and_validate(REAL))


def test_new_file_mode_uses_real_projects_and_keeps_existing_data(tmp_path):
    path = tmp_path / "portfolio.ttl"
    assert len(Store(path).projects()) == 4
    path.write_text((ROOT / "data/demo.ttl").read_text())
    assert len(Store(path).projects()) == 3
    assert not isomorphic(Store(path).snapshot(), parse_and_validate(REAL))


def test_api_exposes_provenance_and_unknown_values_without_inferring_progress(tmp_path):
    with TestClient(create_app(tmp_path / "portfolio.ttl", "test")) as client:
        projects = client.get("/api/projects").json()
        assert len(projects) == 4
        assert {p["projectKind"] for p in projects} == {"repository", "learning"}
        for project in projects:
            assert project["startDate"] == project["endDate"] == ""
            assert project["projectStatus"] == "unknown"
            assert project["repository"].startswith("https://github.com/delphin28/")
            assert project["sources"]
            assert not project["isDemo"]
        library = next(p for p in projects if "bibliotheque-app" in p["repository"])
        assert "Projet partiel" in library["scopeNote"]
        django = next(p for p in projects if "Django-polls" in p["repository"])
        assert django["projectKind"] == "learning"


def test_unknown_dates_are_allowed_but_invalid_statuses_are_rejected():
    parse_and_validate(REAL)
    with pytest.raises(InvalidGraph):
        parse_and_validate(REAL.replace('"unknown"', '"invented-status"'))

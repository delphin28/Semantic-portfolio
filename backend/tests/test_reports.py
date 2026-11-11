import pytest
from app.main import create_app
from app.store import ROOT
from fastapi.testclient import TestClient
from rdflib import Graph
from rdflib.namespace import RDF, SH

DEMO = (ROOT / "data/demo.ttl").read_text()
AUTH = {"Authorization": "Bearer test"}


@pytest.fixture
def client(tmp_path):
    (tmp_path / "data.ttl").write_text(DEMO, encoding="utf-8")
    with TestClient(create_app(tmp_path / "data.ttl", "test")) as client:
        yield client


@pytest.mark.parametrize("valid", [True, False])
def test_real_shacl_reports_are_downloadable_and_do_not_publish(client, valid):
    turtle = DEMO if valid else DEMO.replace('rdfs:label "Python"', 'rdfs:label ""')
    before = client.get("/api/projects").json()
    response = client.post("/api/validate/report", json={"turtle": turtle}, headers=AUTH)
    assert response.status_code == (200 if valid else 422)
    assert response.headers["content-type"].startswith("text/turtle")
    assert "attachment" in response.headers["content-disposition"]
    graph = Graph().parse(data=response.text, format="turtle")
    report = graph.value(predicate=RDF.type, object=SH.ValidationReport)
    assert report is not None
    assert graph.value(report, SH.conforms).toPython() is valid
    assert bool(list(graph.objects(report, SH.result))) is (not valid)
    assert client.get("/api/projects").json() == before


def test_json_report_contains_parseable_rdf(client):
    for turtle, expected_status, conforms in [
        (DEMO, 200, True),
        (DEMO.replace('rdfs:label "Python"', 'rdfs:label ""'), 422, False),
    ]:
        response = client.post("/api/validate", headers=AUTH, json={"turtle": turtle})
        assert response.status_code == expected_status
        body = response.json() if conforms else response.json()["detail"]
        assert body["stage"] == "shacl"
        graph = Graph().parse(data=body["reportTurtle"], format="turtle")
        report = graph.value(predicate=RDF.type, object=SH.ValidationReport)
        assert graph.value(report, SH.conforms).toPython() is conforms


@pytest.mark.parametrize("route", ["/api/validate", "/api/validate/report"])
@pytest.mark.parametrize("turtle,stage", [("invalid turtle", "syntax"), ("", "input")])
def test_pre_shacl_failures_are_not_mislabelled_as_shacl_reports(client, route, turtle, stage):
    response = client.post(route, headers=AUTH, json={"turtle": turtle})
    assert response.status_code == 422
    assert response.headers["content-type"].startswith("application/json")
    assert response.json()["detail"]["stage"] == stage
    assert response.json()["detail"]["reportTurtle"] is None


def test_report_and_export_are_private_and_export_matches_published_graph(client):
    assert client.get("/api/portfolio").status_code == 401
    assert client.post("/api/validate/report", json={"turtle": DEMO}).status_code == 401
    response = client.get("/api/portfolio", headers=AUTH)
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/turtle")
    from rdflib.compare import isomorphic

    assert isomorphic(Graph().parse(data=response.text), Graph().parse(data=DEMO))


def test_unknown_storage_backend_does_not_silently_fall_back(tmp_path, monkeypatch):
    monkeypatch.setenv("STORAGE_BACKEND", "typo")
    with pytest.raises(ValueError, match="STORAGE_BACKEND"):
        with TestClient(create_app(tmp_path / "data.ttl", "test")):
            pass


def test_missing_fuseki_configuration_fails_at_startup(monkeypatch):
    monkeypatch.setenv("STORAGE_BACKEND", "fuseki")
    monkeypatch.delenv("FUSEKI_DATASET_URL", raising=False)
    with pytest.raises(ValueError, match="FUSEKI_DATASET_URL"):
        with TestClient(create_app(ingest_token="test")):
            pass

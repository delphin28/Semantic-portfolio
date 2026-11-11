import pytest
from app.main import create_app
from app.store import EX, ROOT, InvalidGraph, Store, parse_and_validate
from fastapi.testclient import TestClient

DEMO = (ROOT / "data/demo.ttl").read_text()
TOKEN = "test-secret"
AUTH = {"Authorization": f"Bearer {TOKEN}"}


@pytest.fixture
def client(tmp_path):
    (tmp_path / "portfolio.ttl").write_text(DEMO, encoding="utf-8")
    with TestClient(create_app(tmp_path / "portfolio.ttl", TOKEN)) as client:
        yield client


def test_portfolio_is_consistent_and_filters_by_skill(client):
    assert client.get("/api/health").json()["projects"] == 3
    projects = client.get("/api/projects").json()
    skills = client.get("/api/skills").json()
    network = client.get("/api/graph").json()
    assert len(projects) == 3
    assert len(skills) == 5
    ids = {node["id"] for node in network["nodes"]}
    assert all(edge["source"] in ids and edge["target"] in ids for edge in network["edges"])
    selected = str(EX) + "skill/react"
    assert len(client.get("/api/projects", params={"skill": selected}).json()) == 1
    assert len(client.get("/api/graph", params={"skill": selected}).json()["edges"]) == 3
    assert client.get("/api/projects", params={"skill": "unknown"}).json() == []
    # Input is compared to RDF identifiers, never interpolated into a query.
    assert client.get("/api/projects", params={"skill": "' UNION { ?s ?p ?o }"}).json() == []


@pytest.mark.parametrize(
    "document",
    [
        "not turtle",
        "",
        DEMO.replace('rdfs:label "Python"', 'rdfs:label ""'),
        DEMO.replace('"2025-12-15"', '"2024-12-15"'),
        DEMO.replace('a ex:Skill ; rdfs:label "Python"', 'a ex:Unknown ; rdfs:label "Python"'),
        DEMO + '\n<https://example.org/orphan> a ex:Skill ; rdfs:label "Orphan" .',
    ],
)
def test_invalid_input_never_changes_published_graph(client, document):
    before = client.get("/api/projects").json()
    result = client.put("/api/portfolio", headers=AUTH, json={"turtle": document})
    assert result.status_code == 422
    assert result.json()["detail"]["conforms"] is False
    assert result.json()["detail"]["violations"]
    assert client.get("/api/projects").json() == before


def test_ingestion_requires_authentication(client):
    assert client.put("/api/portfolio", json={"turtle": DEMO}).status_code == 401
    assert client.post("/api/validate", json={"turtle": DEMO}).status_code == 401
    assert (
        client.put(
            "/api/portfolio", headers={"Authorization": "Bearer wrong"}, json={"turtle": DEMO}
        ).status_code
        == 401
    )


def test_ingestion_disabled_without_secret(tmp_path):
    with TestClient(create_app(tmp_path / "data.ttl", "")) as client:
        assert client.put("/api/portfolio", json={"turtle": DEMO}).status_code == 503
        assert client.get("/api/projects").status_code == 200


def test_validation_does_not_publish(client):
    changed = DEMO.replace('Semantic Portfolio"', 'Updated Portfolio"')
    result = client.post("/api/validate", headers=AUTH, json={"turtle": changed})
    assert result.status_code == 200
    assert result.json()["conforms"]
    assert "Updated Portfolio" not in str(client.get("/api/projects").json())


def test_valid_ingestion_survives_restart_and_invalid_write(tmp_path):
    path = tmp_path / "data.ttl"
    changed = DEMO.replace('Semantic Portfolio"', 'Updated Portfolio"')
    with TestClient(create_app(path, TOKEN)) as client:
        assert (
            client.put("/api/portfolio", headers=AUTH, json={"turtle": changed}).status_code == 200
        )
    assert path.exists()
    before = path.read_bytes()
    with TestClient(create_app(path, TOKEN)) as client:
        assert any(p["label"] == "Updated Portfolio" for p in client.get("/api/projects").json())
        assert client.put("/api/portfolio", headers=AUTH, json={"turtle": ""}).status_code == 422
    assert path.read_bytes() == before
    assert list(tmp_path.iterdir()) == [path]


def test_failed_disk_write_keeps_memory_unchanged(tmp_path, monkeypatch):
    store = Store(tmp_path / "data.ttl")
    before = store.projects()

    def fail(*args):
        raise OSError("Disk unavailable")

    monkeypatch.setattr("app.store.os.replace", fail)
    with pytest.raises(OSError):
        store.replace(DEMO.replace('Semantic Portfolio"', 'Changed"'))
    assert store.projects() == before
    assert not list(tmp_path.iterdir())


def test_large_payload_rejected(client):
    response = client.put("/api/portfolio", headers=AUTH, json={"turtle": " " * 1_100_001})
    assert response.status_code == 413


def test_limited_validation():
    with pytest.raises(InvalidGraph):
        parse_and_validate(" " * 1_048_577)

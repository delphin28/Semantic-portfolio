import httpx
import pytest
from app.fuseki import FusekiStore
from app.main import create_app
from app.store import ROOT, InvalidGraph, StorageUnavailable
from fastapi.testclient import TestClient

DEMO = (ROOT / "data/demo.ttl").read_text()


def test_empty_dataset_is_never_seeded_and_validation_precedes_network_write():
    calls = []

    def handler(request):
        calls.append(request.method)
        return httpx.Response(200, text="")

    store = FusekiStore("http://fuseki/portfolio", transport=httpx.MockTransport(handler))
    assert store.projects() == []
    with pytest.raises(InvalidGraph):
        store.replace("invalid turtle")
    assert "PUT" not in calls
    store.close()


@pytest.mark.parametrize("failure", ["timeout", "http", "malformed"])
def test_backend_errors_are_503_without_stale_fallback(failure):
    broken = False
    calls = []

    def handler(request):
        calls.append(request.method)
        if not broken:
            return httpx.Response(200, text=DEMO)
        if failure == "timeout":
            raise httpx.ReadTimeout("sensitive internal URL", request=request)
        return httpx.Response(500 if failure == "http" else 200, text="not turtle")

    store = FusekiStore("http://fuseki/portfolio", transport=httpx.MockTransport(handler))
    with TestClient(create_app(ingest_token="test", storage=store)) as client:
        assert len(client.get("/api/projects").json()) == 3
        broken = True
        for route in ["/api/health", "/api/projects", "/api/skills", "/api/graph"]:
            response = client.get(route)
            assert response.status_code == 503
            assert "sensitive" not in response.text
        assert calls.count("PUT") == 0


def test_ambiguous_write_is_not_retried_and_next_read_uses_server_state():
    writes = 0
    current = DEMO

    def handler(request):
        nonlocal writes, current
        if request.method == "PUT":
            writes += 1
            current = request.content.decode()
            raise httpx.ReadTimeout("Response lost after commit", request=request)
        return httpx.Response(200, text=current)

    store = FusekiStore("http://fuseki/portfolio", transport=httpx.MockTransport(handler))
    with TestClient(create_app(ingest_token="test", storage=store)) as client:
        response = client.put(
            "/api/portfolio",
            headers={"Authorization": "Bearer test"},
            json={"turtle": DEMO.replace('Semantic Portfolio"', 'Changed"')},
        )
        assert response.status_code == 503
        assert "non confirmee" in response.json()["detail"]
        assert writes == 1
        assert any(p["label"] == "Changed" for p in client.get("/api/projects").json())


def test_unavailable_dataset_fails_at_startup():
    with pytest.raises(StorageUnavailable):
        FusekiStore(
            "http://fuseki/missing",
            transport=httpx.MockTransport(lambda request: httpx.Response(404)),
        )


@pytest.mark.parametrize(
    "url",
    [
        "file:///tmp/db",
        "http://user:secret@fuseki/db",
        "http://fuseki/db?graph=other",
        "http://fuseki/db#fragment",
    ],
)
def test_invalid_dataset_urls_are_rejected(url):
    with pytest.raises(ValueError):
        FusekiStore(url)


def test_partial_credentials_are_rejected():
    with pytest.raises(ValueError):
        FusekiStore("http://fuseki/portfolio", username="user")


def test_semantically_invalid_remote_data_is_not_replaced_by_demo():
    invalid = DEMO.replace('rdfs:label "Python"', 'rdfs:label ""')
    writes = []

    def handler(request):
        if request.method == "PUT":
            writes.append(request)
        return httpx.Response(200, text=invalid)

    with pytest.raises(InvalidGraph):
        FusekiStore("http://fuseki/portfolio", transport=httpx.MockTransport(handler))
    assert writes == []


def test_parallel_api_reads_return_consistent_results():
    from concurrent.futures import ThreadPoolExecutor

    store = FusekiStore(
        "http://fuseki/portfolio",
        transport=httpx.MockTransport(lambda request: httpx.Response(200, text=DEMO)),
    )
    with TestClient(create_app(ingest_token="test", storage=store)) as client:
        routes = ["/api/projects", "/api/skills", "/api/graph"] * 8
        with ThreadPoolExecutor(max_workers=6) as pool:
            responses = list(pool.map(client.get, routes))
        assert all(response.status_code == 200 for response in responses)
        for route, response in zip(routes, responses, strict=True):
            payload = response.json()
            if route == "/api/projects":
                assert len(payload) == 3
            elif route == "/api/skills":
                assert len(payload) == 5
            else:
                assert len(payload["nodes"]) == 8
                assert len(payload["edges"]) == 8

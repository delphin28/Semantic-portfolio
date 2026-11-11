"""Tests overwrite the published graph in a DISPOSABLE Fuseki dataset only."""

import os
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import httpx
import pytest
from app.fuseki import PUBLISHED_GRAPH, FusekiStore
from app.main import create_app
from app.store import ROOT, InvalidGraph, StorageUnavailable
from fastapi.testclient import TestClient
from rdflib import Graph
from rdflib.compare import isomorphic

URL = os.environ.get("FUSEKI_TEST_URL", "")
DEMO = (ROOT / "data/demo.ttl").read_text()
pytestmark = pytest.mark.skipif(not URL, reason="FUSEKI_TEST_URL: disposable Fuseki not configured")


@pytest.fixture
def store():
    remote = FusekiStore(URL)
    remote.replace(DEMO)
    try:
        yield remote
    finally:
        remote.close()


def test_publication_is_shared_and_preserves_old_data_on_rejection(store):
    other_graph = "urn:test:" + uuid4().hex
    other_data = "<urn:s> <urn:p> <urn:o> ."
    with httpx.Client(trust_env=False) as http:
        http.put(
            URL + "/data",
            params={"graph": other_graph},
            content=other_data,
            headers={"Content-Type": "text/turtle"},
        ).raise_for_status()
        try:
            reader = FusekiStore(URL)
            with TestClient(create_app(ingest_token="test", storage=store)) as client:
                changed = DEMO.replace('Semantic Portfolio"', 'Live Fuseki Project"')
                response = client.put(
                    "/api/portfolio",
                    headers={"Authorization": "Bearer test"},
                    json={"turtle": changed},
                )
                assert response.status_code == 200
                assert any(p["label"] == "Live Fuseki Project" for p in reader.projects())
                before = reader.snapshot()
                invalid = changed.replace('rdfs:label "Python"', 'rdfs:label ""')
                response = client.put(
                    "/api/portfolio",
                    headers={"Authorization": "Bearer test"},
                    json={"turtle": invalid},
                )
                assert response.status_code == 422
                assert response.json()["detail"]["stage"] == "shacl"
                response = http.put(
                    URL + "/data",
                    params={"graph": PUBLISHED_GRAPH},
                    content="invalid turtle",
                    headers={"Content-Type": "text/turtle"},
                )
                assert response.status_code == 400
                assert isomorphic(before, reader.snapshot())
                result = http.get(
                    URL + "/data", params={"graph": other_graph}, headers={"Accept": "text/turtle"}
                )
                result.raise_for_status()
                assert isomorphic(Graph().parse(data=result.text), Graph().parse(data=other_data))
            reader.close()
        finally:
            http.delete(URL + "/data", params={"graph": other_graph}).raise_for_status()


def test_concurrent_readers_observe_only_complete_graphs(store):
    texts = [DEMO, DEMO.replace('Semantic Portfolio"', 'Concurrent Project"')]
    expected = [Graph().parse(data=text) for text in texts]

    def writer(text):
        remote = FusekiStore(URL)
        try:
            for _ in range(4):
                remote.replace(text)
        finally:
            remote.close()

    def reader():
        remote = FusekiStore(URL)
        try:
            for _ in range(20):
                current = remote.snapshot()
                assert any(isomorphic(current, graph) for graph in expected)
        finally:
            remote.close()

    with ThreadPoolExecutor(max_workers=3) as pool:
        futures = [pool.submit(writer, text) for text in texts] + [pool.submit(reader)]
        for future in futures:
            future.result(timeout=60)
    with pytest.raises(InvalidGraph):
        store.replace("invalid turtle")


def test_data_survives_actual_fuseki_restart(store):
    container = os.environ.get("FUSEKI_RESTART_CONTAINER")
    if not container:
        pytest.skip("Set FUSEKI_RESTART_CONTAINER to test a real restart")
    store.replace(DEMO.replace('Semantic Portfolio"', 'Persisted after restart"'))
    expected = store.snapshot()
    subprocess.run(
        ["docker", "--host=unix:///var/run/docker.sock", "restart", container],
        check=True,
        timeout=40,
        capture_output=True,
        env={
            k: v
            for k, v in os.environ.items()
            if k
            not in {
                "DOCKER_HOST",
                "DOCKER_CONTEXT",
                "DOCKER_TLS",
                "DOCKER_TLS_VERIFY",
                "DOCKER_CERT_PATH",
            }
        },
    )
    deadline = time.monotonic() + 30
    while True:
        try:
            restarted = FusekiStore(URL)
            break
        except StorageUnavailable:
            if time.monotonic() >= deadline:
                raise
            time.sleep(0.5)
    try:
        assert isomorphic(expected, restarted.snapshot())
        assert any(p["label"] == "Persisted after restart" for p in restarted.projects())
    finally:
        restarted.close()

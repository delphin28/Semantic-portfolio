"""Fuseki Graph Store publication: one PUT is one TDB2 write transaction."""

from urllib.parse import urlsplit

import httpx
from rdflib import Graph
from rdflib.exceptions import ParserError
from rdflib.plugins.parsers.notation3 import BadSyntax

from app.store import PortfolioView, StorageUnavailable
from app.validation import parse_and_validate

PUBLISHED_GRAPH = "urn:semantic-portfolio:published"
SNAPSHOT_QUERY = """CONSTRUCT { ?s ?p ?o }
WHERE { GRAPH <urn:semantic-portfolio:published> { ?s ?p ?o } }"""


class FusekiStore(PortfolioView):
    kind = "fuseki"

    def __init__(self, dataset_url: str, *, username=None, password=None, transport=None):
        parts = urlsplit(dataset_url)
        if (
            parts.scheme not in {"http", "https"}
            or not parts.netloc
            or parts.query
            or parts.fragment
            or parts.username
            or parts.password
        ):
            raise ValueError(
                "FUSEKI_DATASET_URL doit designer un dataset HTTP(S), sans identifiants."
            )
        if bool(username) != bool(password):
            raise ValueError("Configurer FUSEKI_USER et FUSEKI_PASSWORD ensemble.")
        self.url = dataset_url.rstrip("/")
        # Fuseki is a private service; inherited outbound HTTP proxies must not intercept it.
        self.client = httpx.Client(
            timeout=15.0,
            trust_env=False,
            follow_redirects=False,
            auth=(username, password) if username else None,
            transport=transport,
        )
        try:
            current = self.snapshot()
            if len(current):
                parse_and_validate(current.serialize(format="turtle"))
        except BaseException:
            self.close()
            raise

    def snapshot(self):
        try:
            response = self.client.post(
                self.url + "/query",
                data={"query": SNAPSHOT_QUERY},
                headers={"Accept": "text/turtle"},
            )
            response.raise_for_status()
            graph = Graph()
            graph.parse(data=response.text, format="turtle")
            return graph
        except (httpx.HTTPError, BadSyntax, ParserError, ValueError):
            raise StorageUnavailable("Le stockage Fuseki est indisponible.") from None

    def replace(self, text: str):
        candidate = parse_and_validate(text)
        try:
            response = self.client.put(
                self.url + "/data",
                params={"graph": PUBLISHED_GRAPH},
                content=candidate.serialize(format="turtle").encode("utf-8"),
                headers={"Content-Type": "text/turtle; charset=utf-8"},
            )
            response.raise_for_status()
        except httpx.HTTPError:
            # Never retry an ambiguous write and never fall back to a stale local graph.
            raise StorageUnavailable(
                "Publication non confirmee. Verifiez le graphe avant de reessayer."
            ) from None
        return len(candidate)

    def close(self):
        self.client.close()

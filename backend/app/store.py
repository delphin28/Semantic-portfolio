"""Single-process RDF store. Validation precedes atomic file replacement."""

import os
import tempfile
from pathlib import Path
from threading import RLock

from rdflib import Graph, Literal, Namespace
from rdflib.namespace import RDFS
from rdflib.plugins.sparql import prepareQuery

EX = Namespace("https://example.org/portfolio/")
SCHEMA = Namespace("https://schema.org/")
ROOT = Path(os.getenv("PROJECT_ROOT", Path(__file__).resolve().parents[2]))
PROV = Namespace("http://www.w3.org/ns/prov#")


# Compatibility exports for callers of the v0.1 validation API.
from app.validation import InvalidGraph, parse_and_validate  # noqa: E402, F401

# Compile once at import: the RDFLib/pyparsing parser is not safe for concurrent parsing.
PROJECTS_QUERY = prepareQuery(
    """PREFIX ex: <https://example.org/portfolio/>
    PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
    SELECT ?project ?label WHERE {
      ?project a ex:Project ; rdfs:label ?label .
    } ORDER BY ?label"""
)


class StorageUnavailable(RuntimeError):
    """Storage failed; a timed-out write may already have committed."""


class PortfolioView:
    kind = "file"

    def snapshot(self) -> Graph:
        raise NotImplementedError

    def close(self):
        pass

    def projects(self):
        graph = self.snapshot()
        rows = graph.query(PROJECTS_QUERY)
        projects = []
        for node, label in rows:
            skills = sorted(
                [
                    {"id": str(skill), "label": str(graph.value(skill, RDFS.label))}
                    for skill in graph.objects(node, EX.usesSkill)
                ],
                key=lambda item: item["label"],
            )
            company = graph.value(node, EX.realizedFor)
            projects.append(
                {
                    "id": str(node),
                    "label": str(label),
                    "description": str(graph.value(node, SCHEMA.description) or ""),
                    "startDate": str(graph.value(node, EX.startDate) or ""),
                    "endDate": str(graph.value(node, EX.endDate) or ""),
                    "company": str(graph.value(company, RDFS.label)) if company else None,
                    "repository": str(graph.value(node, SCHEMA.codeRepository) or ""),
                    "sources": sorted(
                        str(source) for source in graph.objects(node, PROV.wasDerivedFrom)
                    ),
                    "sourceCommit": str(graph.value(node, EX.sourceCommit) or ""),
                    "repositoryCreatedAt": str(graph.value(node, EX.repositoryCreatedAt) or ""),
                    "projectKind": str(graph.value(node, EX.projectKind) or "repository"),
                    "projectStatus": str(graph.value(node, EX.projectStatus) or "unknown"),
                    "isDemo": graph.value(node, EX.isDemo) == Literal(True),
                    "scopeNote": str(graph.value(node, EX.scopeNote) or ""),
                    "skills": skills,
                }
            )
        return projects

    def network(self, skill=None):
        projects = self.projects()
        if skill:
            projects = [p for p in projects if any(s["id"] == skill for s in p["skills"])]
        nodes, edges = {}, []
        for project in projects:
            nodes[project["id"]] = {
                "id": project["id"],
                "label": project["label"],
                "kind": "project",
            }
            for item in project["skills"]:
                nodes[item["id"]] = {**item, "kind": "skill"}
                edges.append(
                    {
                        "id": f"{project['id']}::{item['id']}",
                        "source": project["id"],
                        "target": item["id"],
                    }
                )
        return {"nodes": list(nodes.values()), "edges": edges}


class Store(PortfolioView):
    def __init__(self, path: Path):
        self.path = path
        self.lock = RLock()
        source = path if path.exists() else ROOT / "data/portfolio.ttl"
        self.graph = parse_and_validate(source.read_text(encoding="utf-8"))

    def replace(self, text: str):
        candidate = parse_and_validate(text)
        with self.lock:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            descriptor, name = tempfile.mkstemp(dir=self.path.parent, suffix=".ttl")
            try:
                with os.fdopen(descriptor, "w", encoding="utf-8") as output:
                    output.write(candidate.serialize(format="turtle"))
                    output.flush()
                    os.fsync(output.fileno())
                os.replace(name, self.path)
            finally:
                if os.path.exists(name):
                    os.unlink(name)
            self.graph = candidate
        return len(candidate)

    def snapshot(self):
        with self.lock:
            return self.graph

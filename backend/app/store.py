"""Single-process RDF store. Validation precedes atomic file replacement."""

import os
import tempfile
from pathlib import Path
from threading import RLock

from pyshacl import validate
from rdflib import Graph, Namespace
from rdflib.exceptions import ParserError
from rdflib.namespace import RDF, RDFS, SH
from rdflib.plugins.parsers.notation3 import BadSyntax

EX = Namespace("https://example.org/portfolio/")
SCHEMA = Namespace("https://schema.org/")
ROOT = Path(os.getenv("PROJECT_ROOT", Path(__file__).resolve().parents[2]))
MAX_BYTES = 1_048_576


class InvalidGraph(ValueError):
    def __init__(self, violations):
        self.violations = violations
        super().__init__("Graphe invalide")


def parse_and_validate(text: str) -> Graph:
    if len(text.encode("utf-8")) > MAX_BYTES:
        raise InvalidGraph([{"message": "Document trop volumineux (1 Mio maximum)."}])
    graph = Graph()
    try:
        graph.parse(data=text, format="turtle")
    except (BadSyntax, ParserError, ValueError):
        raise InvalidGraph([{"message": "Syntaxe Turtle invalide."}]) from None
    if not list(graph.subjects(RDF.type, EX.Project)):
        raise InvalidGraph([{"message": "Le graphe doit contenir au moins un projet."}])
    conforms, report, _ = validate(graph, shacl_graph=str(ROOT / "data/shapes.ttl"))
    if not conforms:
        violations = []
        for result in report.subjects(RDF.type, SH.ValidationResult):
            violations.append(
                {
                    "focus": str(report.value(result, SH.focusNode) or ""),
                    "path": str(report.value(result, SH.resultPath) or ""),
                    "message": str(
                        report.value(result, SH.resultMessage) or "Contrainte non respectee"
                    ),
                }
            )
        raise InvalidGraph(violations)
    return graph


class Store:
    def __init__(self, path: Path):
        self.path = path
        self.lock = RLock()
        source = path if path.exists() else ROOT / "data/demo.ttl"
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

    def projects(self):
        with self.lock:
            rows = self.graph.query(
                """PREFIX ex: <https://example.org/portfolio/>
                PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
                SELECT ?project ?label WHERE {
                  ?project a ex:Project ; rdfs:label ?label .
                } ORDER BY ?label"""
            )
            projects = []
            for node, label in rows:
                skills = sorted(
                    [
                        {"id": str(skill), "label": str(self.graph.value(skill, RDFS.label))}
                        for skill in self.graph.objects(node, EX.usesSkill)
                    ],
                    key=lambda item: item["label"],
                )
                company = self.graph.value(node, EX.realizedFor)
                projects.append(
                    {
                        "id": str(node),
                        "label": str(label),
                        "description": str(self.graph.value(node, SCHEMA.description) or ""),
                        "startDate": str(self.graph.value(node, EX.startDate) or ""),
                        "endDate": str(self.graph.value(node, EX.endDate) or ""),
                        "company": str(self.graph.value(company, RDFS.label)) if company else None,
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

"""Turtle parsing and SHACL validation, with genuine RDF validation reports."""

import os
from dataclasses import dataclass
from pathlib import Path

from pyshacl import validate
from rdflib import Graph, Namespace
from rdflib.exceptions import ParserError
from rdflib.namespace import RDF, SH
from rdflib.plugins.parsers.notation3 import BadSyntax

ROOT = Path(os.getenv("PROJECT_ROOT", Path(__file__).resolve().parents[2]))
MAX_BYTES = 1_048_576
EX = Namespace("https://example.org/portfolio/")


class InvalidGraph(ValueError):
    def __init__(self, violations, *, stage="input", report=None):
        self.violations = violations
        self.stage = stage
        self.report = report
        super().__init__("Graphe invalide")

    def detail(self):
        return {
            "conforms": False,
            "stage": self.stage,
            "violations": self.violations,
            "reportTurtle": self.report.serialize(format="turtle")
            if self.report is not None
            else None,
        }


@dataclass
class ValidatedGraph:
    graph: Graph
    report: Graph


def validate_rdf(text: str) -> ValidatedGraph:
    if len(text.encode("utf-8")) > MAX_BYTES:
        raise InvalidGraph([{"message": "Document trop volumineux (1 Mio maximum)."}])
    graph = Graph()
    try:
        graph.parse(data=text, format="turtle")
    except (BadSyntax, ParserError, ValueError):
        raise InvalidGraph([{"message": "Syntaxe Turtle invalide."}], stage="syntax") from None
    # This is a portfolio-level requirement, not a SHACL result.
    if not next(graph.subjects(RDF.type, EX.Project), None):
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
        raise InvalidGraph(violations, stage="shacl", report=report)
    return ValidatedGraph(graph, report)


def parse_and_validate(text: str) -> Graph:
    return validate_rdf(text).graph

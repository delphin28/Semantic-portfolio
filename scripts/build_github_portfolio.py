"""Build the curated RDF portfolio from reviewed GitHub evidence; no network or LLM."""

import argparse
import json
from pathlib import Path

from app.validation import parse_and_validate
from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import RDF, RDFS, XSD

ROOT = Path(__file__).resolve().parents[1]
EX = Namespace("https://example.org/portfolio/")
SCHEMA = Namespace("https://schema.org/")
PROV = Namespace("http://www.w3.org/ns/prov#")


def build_portfolio(manifest):
    graph = Graph()
    for name, namespace in [("ex", EX), ("schema", SCHEMA), ("prov", PROV)]:
        graph.bind(name, namespace)
    for project in manifest["projects"]:
        if project["visibility"] != "public":
            raise ValueError("Only reviewed public projects belong in this portfolio.")
        node = URIRef(str(EX) + "project/" + project["repo"].split("/")[1].lower())
        graph.add((node, RDF.type, EX.Project))
        graph.add((node, RDFS.label, Literal(project["title"])))
        graph.add((node, SCHEMA.description, Literal(project["description"])))
        graph.add((node, SCHEMA.codeRepository, URIRef(project["repository"])))
        graph.add(
            (
                node,
                EX.repositoryCreatedAt,
                Literal(project["repositoryCreatedAt"], datatype=XSD.dateTime),
            )
        )
        graph.add((node, EX.sourceCommit, Literal(project["commit"])))
        graph.add((node, EX.projectKind, Literal(project["kind"])))
        graph.add((node, EX.projectStatus, Literal(project["projectStatus"])))
        graph.add((node, EX.isDemo, Literal(False)))
        graph.add((node, EX.scopeNote, Literal(project["limitations"])))
        for key, predicate in [("projectStartDate", EX.startDate), ("projectEndDate", EX.endDate)]:
            if project[key] is not None:
                graph.add((node, predicate, Literal(project[key], datatype=XSD.date)))
        evidence = list(project["evidence"])
        for skill in project["skills"]:
            skill_node = URIRef(str(EX) + "skill/" + skill["id"])
            graph.add((skill_node, RDF.type, EX.Skill))
            graph.add((skill_node, RDFS.label, Literal(skill["label"])))
            graph.add((node, EX.usesSkill, skill_node))
            evidence.extend(skill["evidence"])
        for item in evidence:
            graph.add((node, PROV.wasDerivedFrom, URIRef(item["url"])))
    # Validate before writing the versioned artifact.
    parse_and_validate(graph.serialize(format="turtle"))
    return graph


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "data/portfolio.ttl")
    args = parser.parse_args()
    manifest = json.loads((ROOT / "data/github-sources.json").read_text(encoding="utf-8"))
    graph = build_portfolio(manifest)
    args.output.write_text(graph.serialize(format="turtle").rstrip() + "\n", encoding="utf-8")
    print(f"Validated {len(manifest['projects'])} projects, {len(graph)} triples → {args.output}")


if __name__ == "__main__":
    main()

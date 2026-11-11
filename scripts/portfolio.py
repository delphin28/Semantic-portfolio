"""Publish, export or validate RDF using the authenticated portfolio API.

Read the bearer token from INGEST_TOKEN, never from a command-line argument.
"""

import argparse
import os
from pathlib import Path

import httpx


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["publish", "export", "report"])
    parser.add_argument("--url", default="http://localhost:8000")
    parser.add_argument("--file", type=Path, help="Input Turtle file for publish/report")
    parser.add_argument("--output", type=Path, help="New output file for export/report")
    args = parser.parse_args()
    token = os.environ.get("INGEST_TOKEN")
    if not token:
        parser.error("Set INGEST_TOKEN in the environment.")
    if args.action in {"publish", "report"} and args.file is None:
        parser.error("--file is required for publish/report")
    if args.action in {"export", "report"} and args.output is None:
        parser.error("--output is required for export/report")
    if args.output and args.output.exists():
        parser.error("Output file already exists; choose a new path.")
    if args.action == "export":
        method, route, payload = "GET", "/api/portfolio", None
    else:
        payload = {"turtle": args.file.read_text(encoding="utf-8")}
        method, route = (
            ("PUT", "/api/portfolio")
            if args.action == "publish"
            else ("POST", "/api/validate/report")
        )
    try:
        response = httpx.request(
            method,
            args.url.rstrip("/") + route,
            json=payload,
            headers={"Authorization": f"Bearer {token}"},
            timeout=30,
        )
    except httpx.HTTPError:
        parser.exit(1, "Request failed. After a publish timeout, verify data before retrying.\n")
    is_report = args.action == "report" and response.headers.get("content-type", "").startswith(
        "text/turtle"
    )
    if not response.is_success and not is_report:
        parser.exit(1, f"API returned HTTP {response.status_code}: {response.text}\n")
    if args.output:
        with args.output.open("x", encoding="utf-8") as output:
            output.write(response.text)
        print(f"Saved {args.output}")
    else:
        print(response.text)
    if response.status_code == 422:
        parser.exit(2, "SHACL violations found; see the saved report.\n")


if __name__ == "__main__":
    main()

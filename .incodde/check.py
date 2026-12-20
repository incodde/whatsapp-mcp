"""Validate Incodde project notes. --map builds a local code index only."""
import argparse
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / ".incodde"


def check():
    for name in ("ARCHITECTURE", "BUSINESS_RULES", "STATE", "DECISIONS"):
        path = DOCS / (name + ".md")
        body = path.read_text(encoding="utf-8")
        links = re.findall(r"\]\(([^)]+)\)", body)
        if not body.startswith("# ") or (name == "ARCHITECTURE" and not links):
            raise SystemExit(f"Invalid notes: {path.name}")
        for link in links:
            if "://" in link:
                continue
            target = (path.parent / link.split("#")[0]).resolve()
            if ROOT not in target.parents or not target.is_file():
                raise SystemExit(f"Broken local reference in {path.name}: {link}")
    for skill in ("incodde-change", "incodde-verify"):
        path = ROOT / ".agents" / "skills" / skill / "SKILL.md"
        if not path.read_text(encoding="utf-8").startswith(f"---\nname: {skill}\ndescription: "):
            raise SystemExit(f"Invalid skill: {skill}")
    if "Incodde v1" not in (ROOT / "AGENTS.md").read_text(encoding="utf-8"):
        raise SystemExit("Missing Incodde entry point")
    if "/graphify-out/" not in (ROOT / ".gitignore").read_text().splitlines():
        raise SystemExit("Local graph must be ignored")
    print("Incodde v1 OK")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--map", action="store_true", help="Requires graphifyy 0.9.131")
    args = parser.parse_args()
    check()
    if args.map:
        subprocess.run(["graphify", "extract", ".", "--code-only", "--no-cluster"],
                       cwd=ROOT, check=True)
        graph = json.loads((ROOT / "graphify-out/graph.json").read_text(encoding="utf-8"))
        if not graph["nodes"]:
            raise SystemExit("Empty index")
        print(len(graph["nodes"]), "nodes,", len(graph["edges"]), "edges")


if __name__ == "__main__":
    main()

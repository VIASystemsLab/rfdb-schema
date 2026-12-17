#!/usr/bin/env python3
"""Write, or check, schema/schema_no_recursion.ttl: the schema without its covered property-level sh:node.

Every link in schema/schema.ttl names the form of the linked record with
sh:node, self-links included, because the form generator reads the form from
it. For a validator those sh:node are recursive: SHACL leaves recursive
shapes undefined, engines differ, and pyshacl stops past a fixed depth and
reports one wrong record again on every record that reaches it.

A node's conformance to a shape depends only on the node, the shape and the
data graph. When the shape an sh:node names targets a class the link states
(rule W3 of lint_shacl.py), every linked node is already validated as a
focus node of that shape, so the sh:node repeats a check and can be dropped
without changing whether the data conforms. This script drops exactly those;
inheritance (sh:node on a NodeShape itself) and any uncovered link stay.

Forms read schema.ttl; validators load schema_no_recursion.ttl.

Run via: uv run --with-requirements scripts/requirements.txt scripts/derive_schema.py [--check]
Without --check it writes the file. With --check it writes nothing and exits
1 if the file is missing or does not hold the derivation of the schema;
layout differences do not count. --schema and --output change the paths.
"""

import argparse
import sys
from pathlib import Path

from rdflib import Graph, Namespace
from rdflib.compare import isomorphic

from lint_shacl import covered_links

SH = Namespace("http://www.w3.org/ns/shacl#")
ROOT = Path(__file__).resolve().parent.parent
SCHEMA = ROOT / "schema" / "schema.ttl"
OUTPUT = ROOT / "schema" / "schema_no_recursion.ttl"
HEADER = "# Generated from schema/schema.ttl by scripts/derive_schema.py. Do not edit.\n"
REGENERATE = "uv run --with-requirements scripts/requirements.txt scripts/derive_schema.py"


def derive(shapes: Graph) -> Graph:
    """A copy of `shapes` without the covered property-level sh:node triples."""
    dropped = {(prop, SH.node, named) for prop, named in covered_links(shapes)}
    out = Graph(bind_namespaces="none")
    for prefix, namespace in shapes.namespaces():
        out.bind(prefix, namespace, override=True, replace=True)
    for triple in shapes:
        if triple not in dropped:
            out.add(triple)
    return out


def render(derived: Graph) -> str:
    """Turtle text that the whitespace and line-ending hooks leave unchanged."""
    body = derived.serialize(format="turtle")
    lines = [line.rstrip() for line in body.replace("\r\n", "\n").split("\n")]
    return HEADER + "\n" + "\n".join(lines).strip("\n") + "\n"


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--schema", type=Path, default=SCHEMA)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--check", action="store_true", help="only check that the output is current")
    args = parser.parse_args(argv)

    # rdflib binds geo: and schema: to other namespaces by default, and would
    # rename the schema's own prefixes to geo1: and schema1: on parsing.
    derived = derive(Graph(bind_namespaces="none").parse(args.schema, format="turtle"))

    if not args.check:
        args.output.write_text(render(derived), encoding="utf-8", newline="\n")
        print(f"Wrote {args.output.name}")
        return 0

    print(f"--- Derived schema ({args.output.name}) ---")
    if not args.output.exists():
        print(f"{args.output.name} is missing; generate it with: {REGENERATE}")
        return 1
    if not isomorphic(Graph().parse(args.output, format="turtle"), derived):
        print(f"{args.output.name} is out of date with {args.schema.name}; regenerate it with: {REGENERATE}")
        return 1
    print(f"OK: {args.output.name} matches {args.schema.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

#!/usr/bin/env python3
"""Validate the rfdb SHACL schema and example data.

Three checks:
1. schema/schema.ttl and schema/schema_no_recursion.ttl are valid SHACL
   (meta-SHACL validation). Whether the schema follows this repository's
   own rules is checked by lint_shacl.py, and whether the derived file is
   current by derive_schema.py --check.
2. schema/schema.ttl declares its own metadata: exactly one owl:versionInfo
   on an owl:Ontology node, exactly one owl:versionIRI on it, equal to the
   ontology IRI followed by that version, and one sh:declare per @prefix line with the
   same namespace. @prefix lines are lost on parsing, so they are read from
   the file's text. SPARQL-style PREFIX lines are valid Turtle and count
   too, but the schema uses @prefix, so each one prints a warning.
   Every prefix of every Turtle file under data/ must also be declared
   there with the same namespace, so the map covers the data too. So must
   every prefix of schema/schema_no_recursion.ttl, so that the two schema
   files use the same prefix names.
3. data/examples/data.ttl conforms to schema/schema_no_recursion.ttl once
   loaded together with the shared vocabulary in data/vocab.ttl. The derived
   file has no recursive sh:node, so validation needs no depth limit, and it
   gives the same result as schema.ttl (see derive_schema.py). It must also
   conform under RDFS inference with the ontology snapshots in .external/,
   which must be fetched from Git LFS for this check.

Run via: uv run --with-requirements scripts/requirements.txt scripts/validate_shacl.py
"""

import re
import sys
from pathlib import Path

from pyshacl import validate
from pyshacl.errors import ReportableRuntimeError
from rdflib import OWL, Graph

ROOT = Path(__file__).resolve().parent.parent
SCHEMA = ROOT / "schema" / "schema.ttl"
SCHEMA_NO_RECURSION = ROOT / "schema" / "schema_no_recursion.ttl"
DATA = ROOT / "data"
VOCAB = DATA / "vocab.ttl"
EXAMPLE = DATA / "examples" / "data.ttl"
# The ontologies whose class hierarchies can change which shapes apply under
# inference. Glottolog is left out: it lists languages and defines no classes.
ONTOLOGIES = [
    ROOT / ".external" / name
    for name in ("lrmoo.ttl", "cidoc.ttl", "core.ttl", "mm.ttl", "source.ttl", "wgs84_pos.ttl")
]
LFS_POINTER = b"version https://git-lfs.github.com/spec/"

PREFIX_LINE = re.compile(r"^[ \t]*@prefix\s+([\w-]*):\s*<([^>]*)>\s*\.", re.MULTILINE)
SPARQL_PREFIX_LINE = re.compile(r"^[ \t]*PREFIX\s+([\w-]*):\s*<([^>]*)>", re.MULTILINE | re.IGNORECASE)


def load_graph(*paths: Path) -> Graph:
    graph = Graph()
    for path in paths:
        graph.parse(str(path), format="turtle")
    return graph


def check_meta_shacl() -> bool:
    ok = True
    for path in (SCHEMA, SCHEMA_NO_RECURSION):
        print(f"--- SHACL self-validation ({path.relative_to(ROOT)}) ---")
        shapes_graph = load_graph(path)
        # pyshacl raises, rather than returning a report, when the shapes
        # graph itself fails meta-SHACL; its message holds the report.
        try:
            conforms, _, report = validate(shapes_graph, shacl_graph=shapes_graph, meta_shacl=True)
        except ReportableRuntimeError as exc:
            conforms, report = False, str(exc)
        print(report)
        ok = ok and conforms
    return ok


def check_schema_metadata() -> bool:
    print(f"--- Schema metadata ({SCHEMA.relative_to(ROOT)}) ---")
    text = SCHEMA.read_text(encoding="utf-8")
    sparql_prefix_lines = SPARQL_PREFIX_LINE.findall(text)
    for p, ns in sparql_prefix_lines:
        print(f"Warning: PREFIX {p}: <{ns}> uses the SPARQL form; write it as @prefix {p}: <{ns}> .")
    prefix_lines = PREFIX_LINE.findall(text) + sparql_prefix_lines
    graph = load_graph(SCHEMA)
    ok = True

    versions = list(graph.query(
        "PREFIX owl: <http://www.w3.org/2002/07/owl#> "
        "SELECT ?o ?v WHERE { ?o a owl:Ontology ; owl:versionInfo ?v }"
    ))
    if len(versions) != 1:
        print(f"Expected exactly one owl:versionInfo on an owl:Ontology node, found {len(versions)}")
        ok = False
    else:
        ontology, version = versions[0]
        version_iris = [str(i) for i in graph.objects(ontology, OWL.versionIRI)]
        expected_iri = f"{ontology}{version}"
        if version_iris != [expected_iri]:
            print(f"Expected exactly one owl:versionIRI <{expected_iri}> on <{ontology}>, found {version_iris}")
            ok = False

    declared = [
        (str(p), str(ns))
        for p, ns in graph.query(
            "PREFIX sh: <http://www.w3.org/ns/shacl#> "
            "SELECT ?p ?ns WHERE { ?o sh:declare [ sh:prefix ?p ; sh:namespace ?ns ] }"
        )
    ]
    if len({p for p, _ in declared}) != len(declared):
        print("A prefix is declared more than once in sh:declare")
        ok = False
    if set(declared) != set(prefix_lines):
        for p, ns in sorted(set(prefix_lines) - set(declared)):
            print(f"@prefix {p}: <{ns}> has no matching sh:declare")
        for p, ns in sorted(set(declared) - set(prefix_lines)):
            print(f"sh:declare {p} <{ns}> has no matching @prefix line")
        ok = False

    declared_map = dict(declared)
    data_files = sorted(DATA.rglob("*.ttl"))
    for path in [SCHEMA_NO_RECURSION, *data_files]:
        text = path.read_text(encoding="utf-8")
        for p, ns in PREFIX_LINE.findall(text) + SPARQL_PREFIX_LINE.findall(text):
            if p not in declared_map:
                print(f"{path.relative_to(ROOT)}: prefix {p}: <{ns}> has no matching sh:declare")
                ok = False
            elif declared_map[p] != ns:
                print(f"{path.relative_to(ROOT)}: prefix {p}: <{ns}> is declared as <{declared_map[p]}>")
                ok = False

    if ok:
        print(
            f"OK: version {versions[0][1]}, {len(declared)} prefixes declared, "
            f"covering {len(data_files)} data files"
        )
    return ok


def check_example_data() -> bool:
    if not EXAMPLE.exists():
        print(f"--- Skipping example data check: {EXAMPLE} not found ---")
        return True

    print(
        f"--- Example data conformance ({VOCAB.relative_to(ROOT)} + {EXAMPLE.relative_to(ROOT)}"
        f" against {SCHEMA_NO_RECURSION.relative_to(ROOT)}) ---"
    )
    data_graph = load_graph(VOCAB, EXAMPLE)
    shacl_graph = load_graph(SCHEMA_NO_RECURSION)
    conforms, _, report = validate(data_graph, shacl_graph=shacl_graph)
    print(report)

    # Consumers may validate with RDFS inference over the ontologies the
    # schema uses. Inferred classes can bring records under shapes never
    # meant for them, so the data must conform that way too.
    names = ", ".join(path.name for path in ONTOLOGIES)
    print(f"--- Example data conformance under RDFS inference with {names} ---")
    pointers = [path for path in ONTOLOGIES if path.read_bytes().startswith(LFS_POINTER)]
    if pointers:
        print("These ontology snapshots are Git LFS pointers, not content. Fetch them with:")
        print('git lfs pull --include="' + ",".join(str(p.relative_to(ROOT)) for p in ONTOLOGIES) + '"')
        return False
    inferred_conforms, _, inferred_report = validate(
        data_graph, shacl_graph=shacl_graph, ont_graph=load_graph(*ONTOLOGIES), inference="rdfs"
    )
    print(inferred_report)
    return conforms and inferred_conforms


def main() -> int:
    meta_ok = check_meta_shacl()
    metadata_ok = check_schema_metadata()
    data_ok = check_example_data()
    return 0 if (meta_ok and metadata_ok and data_ok) else 1


if __name__ == "__main__":
    sys.exit(main())

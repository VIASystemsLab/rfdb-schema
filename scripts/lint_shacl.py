#!/usr/bin/env python3
"""Check that the rfdb SHACL schema is well formed, on the schema alone, before any data is validated.

Valid SHACL is not enough for this repository. Forms are generated from the
shapes, and validators load a copy without the property-level sh:node links
(schema/schema_no_recursion.ttl), which gives the same result only if the
schema follows these rules. Terms:

- A link is a property shape with sh:node, sh:class, or an sh:or with a
  member that states either. A property with only sh:nodeKind sh:IRI, such
  as owl:sameAs, points outside the database and is not a link.
- A parent is the shape named by an sh:node on a NodeShape itself. The child
  inherits the parent's property shapes.
- A standalone shape has an rdfs:label property shape, its own or inherited.
  Every other shape is a helper, created only from the form of a record
  that links to it.
- A type choice is an sh:xone or sh:or on a NodeShape itself whose every
  branch states exactly one sh:class. Forms offer it as a choice between
  those classes, labelled from the branches' rdfs:label. A label, or any
  other annotation, on a branch does not change what the branch is.

Rules, errors unless marked:

W1  A link states one or more sh:class, and no sh:or of classes. A
    polymorphic target carries an umbrella class instead, because the form's
    record picker searches one class.
W2  A link carries exactly one sh:node, naming a NodeShape of the schema:
    the form generator reads the linked record's form from it.
W3  Coverage: the shape a link's sh:node names targets at least one of the
    classes the link states, by exact match. The linked node then is always
    a focus node of that shape, so the sh:node adds nothing to validation.
W4  A shape has at most one parent, inheritance is acyclic, and the child
    states at shape level an sh:class that the parent targets.
W5  A path is declared once in a shape and its ancestors together, because
    forms key their fields by path. Skipped if W4 fails.
W6  A standalone shape's own rdfs:label property has sh:minCount 1 or more,
    and a helper shape is named by the sh:node of some link. Skipped if W4
    fails.
W7  Warning: every property shape has exactly one sh:name, and every
    NodeShape and every branch of a type choice exactly one rdfs:label, in
    each of English and Italian.

Paths are compared as RDF terms: the schema uses only IRI paths.

Run via: uv run --with-requirements scripts/requirements.txt scripts/lint_shacl.py [FILE]
FILE defaults to schema/schema.ttl. Exit status 1 on any error or a file that
does not parse, 0 otherwise, warnings included.
"""

import sys
from dataclasses import dataclass, field
from pathlib import Path

from rdflib import RDF, RDFS, Graph, Literal, Namespace
from rdflib.collection import Collection
from rdflib.term import Node

SH = Namespace("http://www.w3.org/ns/shacl#")
ROOT = Path(__file__).resolve().parent.parent
SCHEMA = ROOT / "schema" / "schema.ttl"

ERROR = "error"
WARNING = "warning"
LANGUAGES = ("en", "it")


@dataclass(frozen=True)
class Finding:
    rule: str
    level: str
    reason: str
    shape: Node
    path: Node | None
    message: str


@dataclass
class LintResult:
    findings: list[Finding] = field(default_factory=list)
    skipped: list[str] = field(default_factory=list)

    @property
    def errors(self) -> list[Finding]:
        return [f for f in self.findings if f.level == ERROR]

    @property
    def warnings(self) -> list[Finding]:
        return [f for f in self.findings if f.level == WARNING]


class Schema:
    """Read access to the parts of a shapes graph the rules talk about."""

    def __init__(self, graph: Graph):
        self.graph = graph
        self.shapes = sorted(set(graph.subjects(RDF.type, SH.NodeShape)), key=str)
        self.shape_set = set(self.shapes)

    def short(self, term: Node) -> str:
        """The term with the schema's own prefixes, as people read it in the file."""
        return term.n3(self.graph.namespace_manager)

    def properties(self, shape: Node) -> list[Node]:
        """The shape's own property shapes, in a stable order."""
        return sorted(self.graph.objects(shape, SH.property), key=lambda p: (str(self.path(p)), str(p)))

    def path(self, prop: Node) -> Node | None:
        return self.graph.value(prop, SH.path)

    def classes(self, node: Node) -> set[Node]:
        return set(self.graph.objects(node, SH["class"]))

    def nodes(self, node: Node) -> list[Node]:
        return sorted(self.graph.objects(node, SH.node), key=str)

    def targets(self, shape: Node) -> set[Node]:
        return set(self.graph.objects(shape, SH.targetClass))

    def or_states_class_or_node(self, prop: Node) -> bool:
        for head in self.graph.objects(prop, SH["or"]):
            for member in Collection(self.graph, head):
                if self.classes(member) or self.nodes(member):
                    return True
        return False

    def is_link(self, prop: Node) -> bool:
        return bool(self.classes(prop) or self.nodes(prop) or self.or_states_class_or_node(prop))

    def links(self) -> list[tuple[Node, Node]]:
        """Every (owning shape, property shape) pair that is a link."""
        return [(s, p) for s in self.shapes for p in self.properties(s) if self.is_link(p)]

    def ancestors(self, shape: Node) -> list[Node]:
        """Parent, grandparent and so on. Only meaningful once W4 passes."""
        out = []
        current = shape
        while (parents := self.nodes(current)) and parents[0] not in out and parents[0] != shape:
            current = parents[0]
            out.append(current)
        return out

    def merged_properties(self, shape: Node) -> list[Node]:
        return [p for s in [shape, *self.ancestors(shape)] for p in self.properties(s)]

    def is_standalone(self, shape: Node) -> bool:
        return any(self.path(p) == RDFS.label for p in self.merged_properties(shape))

    def type_choices(self, shape: Node) -> list[list[Node]]:
        """The branches of each type choice on the shape itself."""
        out = []
        for operator in (SH.xone, SH["or"]):
            for head in self.graph.objects(shape, operator):
                branches = list(Collection(self.graph, head))
                if branches and all(len(self.classes(b)) == 1 for b in branches):
                    out.append(branches)
        return out


def covered_links(graph: Graph) -> set[tuple[Node, Node]]:
    """Every (property shape, named shape) whose sh:node is covered by the named shape's targets (W3).

    derive_schema.py drops exactly these sh:node triples.
    """
    schema = Schema(graph)
    return {
        (prop, named)
        for _, prop in schema.links()
        for named in schema.nodes(prop)
        if named in schema.shape_set and schema.targets(named) & schema.classes(prop)
    }


def _w1(schema: Schema) -> list[Finding]:
    out = []
    for shape, prop in schema.links():
        path = schema.path(prop)
        if schema.or_states_class_or_node(prop):
            out.append(Finding("W1", ERROR, "or-on-link", shape, path,
                               "the link uses sh:or of classes; give the targets an umbrella class and state that"))
        if not schema.classes(prop):
            out.append(Finding("W1", ERROR, "no-class", shape, path,
                               "the link states no sh:class"))
    return out


def _w2(schema: Schema) -> list[Finding]:
    out = []
    for shape, prop in schema.links():
        path = schema.path(prop)
        nodes = schema.nodes(prop)
        if not nodes:
            out.append(Finding("W2", ERROR, "no-node", shape, path,
                               "the link has no sh:node, so the form generator cannot tell which form to use"))
        elif len(nodes) > 1:
            out.append(Finding("W2", ERROR, "several-nodes", shape, path,
                               f"the link names {len(nodes)} shapes with sh:node; it must name one"))
        unknown = [n for n in nodes if n not in schema.shape_set]
        if unknown:
            out.append(Finding("W2", ERROR, "unknown-shape", shape, path,
                               f"sh:node names {', '.join(map(schema.short, unknown))}, which is not a NodeShape of the schema"))
    return out


def _w3(schema: Schema) -> list[Finding]:
    out = []
    for shape, prop in schema.links():
        classes = schema.classes(prop)
        if not classes:
            continue
        for named in schema.nodes(prop):
            if named in schema.shape_set and not schema.targets(named) & classes:
                out.append(Finding("W3", ERROR, "uncovered", shape, schema.path(prop),
                                   f"{schema.short(named)} targets none of the classes the link states"))
    return out


def _w4(schema: Schema) -> list[Finding]:
    out = []
    edges = {s: schema.nodes(s) for s in schema.shapes}
    for shape in schema.shapes:
        parents = edges[shape]
        if len(parents) > 1:
            out.append(Finding("W4", ERROR, "several-parents", shape, None,
                               f"the shape has {len(parents)} parents (node-level sh:node); it may have one"))
            continue
        if not parents:
            continue
        parent = parents[0]
        if parent not in schema.shape_set:
            out.append(Finding("W4", ERROR, "unknown-parent", shape, None,
                               f"the parent {schema.short(parent)} is not a NodeShape of the schema"))
            continue
        if not schema.classes(shape) & schema.targets(parent):
            out.append(Finding("W4", ERROR, "class-not-parent-target", shape, None,
                               f"the shape states no sh:class that its parent {schema.short(parent)} targets"))
    for shape in schema.shapes:
        if _reaches(edges, shape, shape):
            out.append(Finding("W4", ERROR, "cycle", shape, None,
                               "the shape is its own ancestor"))
    return out


def _reaches(edges: dict[Node, list[Node]], start: Node, goal: Node) -> bool:
    seen: set[Node] = set()
    stack = list(edges.get(start, []))
    while stack:
        node = stack.pop()
        if node == goal:
            return True
        if node not in seen:
            seen.add(node)
            stack.extend(edges.get(node, []))
    return False


def _w5(schema: Schema) -> list[Finding]:
    out = []
    for shape in schema.shapes:
        own = [schema.path(p) for p in schema.properties(shape)]
        inherited = {schema.path(p) for a in schema.ancestors(shape) for p in schema.properties(a)}
        for path in sorted({p for p in own if own.count(p) > 1 or p in inherited}, key=str):
            out.append(Finding("W5", ERROR, "duplicate-path", shape, path,
                               "the path is declared more than once in the shape and its ancestors"))
    return out


def _w6(schema: Schema) -> list[Finding]:
    out = []
    for shape in schema.shapes:
        for prop in schema.properties(shape):
            if schema.path(prop) != RDFS.label:
                continue
            min_count = schema.graph.value(prop, SH.minCount)
            if min_count is None or int(min_count) < 1:
                out.append(Finding("W6", ERROR, "label-optional", shape, RDFS.label,
                                   "the rdfs:label property needs sh:minCount 1: pickers and lists show records by label"))
    linked = {n for _, prop in schema.links() for n in schema.nodes(prop)}
    for shape in schema.shapes:
        if not schema.is_standalone(shape) and shape not in linked:
            out.append(Finding("W6", ERROR, "helper-unlinked", shape, None,
                               "the shape has no rdfs:label field and no link names it, so no form can create it"))
    return out


def _counts_per_language(values: list[Node]) -> dict[str, int]:
    counts = dict.fromkeys(LANGUAGES, 0)
    for value in values:
        if isinstance(value, Literal) and value.language and value.language.lower() in counts:
            counts[value.language.lower()] += 1
    return counts


def _w7(schema: Schema) -> list[Finding]:
    out = []
    for shape in schema.shapes:
        counts = _counts_per_language(list(schema.graph.objects(shape, RDFS.label)))
        if any(n != 1 for n in counts.values()):
            out.append(Finding("W7", WARNING, "label-count", shape, None,
                               f"expected one rdfs:label per language, found {counts}"))
        for prop in schema.properties(shape):
            counts = _counts_per_language(list(schema.graph.objects(prop, SH.name)))
            if any(n != 1 for n in counts.values()):
                out.append(Finding("W7", WARNING, "name-count", shape, schema.path(prop),
                                   f"expected one sh:name per language, found {counts}"))
        for branches in schema.type_choices(shape):
            for branch in branches:
                counts = _counts_per_language(list(schema.graph.objects(branch, RDFS.label)))
                if any(n != 1 for n in counts.values()):
                    (cls,) = schema.classes(branch)
                    out.append(Finding("W7", WARNING, "choice-label-count", shape, None,
                                       f"the type choice {schema.short(cls)} needs one rdfs:label per language, found {counts}"))
    return out


def lint(shapes: Graph) -> LintResult:
    """Run W1 to W7 in order; W5 and W6 are skipped when W4 finds anything."""
    schema = Schema(shapes)
    result = LintResult()
    for rule in (_w1, _w2, _w3, _w4):
        result.findings.extend(rule(schema))
    if any(f.rule == "W4" for f in result.findings):
        result.skipped = ["W5", "W6"]
    else:
        result.findings.extend(_w5(schema))
        result.findings.extend(_w6(schema))
    result.findings.extend(_w7(schema))
    return result


def _display(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(ROOT))
    except ValueError:
        return str(path)


def main(argv: list[str]) -> int:
    if len(argv) > 1:
        print("usage: lint_shacl.py [FILE]", file=sys.stderr)
        return 2
    path = Path(argv[0]) if argv else SCHEMA
    print(f"--- SHACL lint ({_display(path)}) ---")
    graph = Graph()
    try:
        graph.parse(path, format="turtle")
    except Exception as exc:
        print(f"{path}: FAILED to parse\n  {exc}", file=sys.stderr)
        return 1

    result = lint(graph)

    def short(term: Node | None) -> str:
        return "-" if term is None else term.n3(graph.namespace_manager)

    for f in result.findings:
        print(f"{f.level.upper()} {f.rule} {short(f.shape)} {short(f.path)}: {f.message}")
    if result.skipped:
        print(f"Skipped {', '.join(result.skipped)}: W4 failed")
    status = "FAILED" if result.errors else "OK"
    print(f"{status}: {len(result.errors)} errors, {len(result.warnings)} warnings")
    return 1 if result.errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

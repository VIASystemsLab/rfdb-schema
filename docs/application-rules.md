# rfdb Schema: Rules for Consuming Applications

Rules any application that reads or writes data under the rfdb schema must follow. The
model itself is described in the [data model](data-model.md); where this document and
[`schema/schema.ttl`](../schema/schema.ttl) disagree, the schema wins.

---

## Model alignment policy

The model is SHACL-driven. Consequently, any consuming application should follow these
conventions:

- the schema in this repository is the single source of truth;
- consumers make no hard-coded ontology assumptions beyond what the schema declares;
- ontology-specific behavior stays isolated in schema-parsing and mapping code, not
  scattered through application logic;
- validation semantics in a consuming application stay consistent with the schema's
  extracted shape metadata.

---

## Class-targeted validation requires explicit `@type`

Shapes use `sh:targetClass`, so a shape's constraints only run against a node that
declares the matching RDF class. **Payloads must therefore carry explicit `@type`
values** — most importantly [bridge nodes](data-model.md#standalone-entities-vs-helperbridge-nodes), which the schema validates by class (an
`AgentRole` payload must include `core:AgentRole` in its `@type`). Omitting `@type` can
silently skip constraints.
A record carries every class its shape and the links to it require, not only the class its shape targets.
A donor, a place, and the work an Expression belongs to each take more than one: which classes, and why, is in decisions 3 to 5 of the [data model](data-model.md#intentional-modeling-decisions).
A bridge node carries only the properties its shape declares: bridge shapes are closed, and any other property fails validation ([why](data-model.md#standalone-entities-vs-helperbridge-nodes)).

---

## What a form writes beyond the fields

A form built from the shapes alone writes a complete record when it turns these SHACL features into triples, besides the values the user enters:

- **`sh:targetClass`** on the node shape: the record's class.
- **`sh:class`** on the node shape itself, not in a property shape: an additional class the record always carries.
  `rfdbs:SubjectShape`, `rfdbs:RoleShape` and `rfdbs:SourceTypeShape` state `skos:Concept`; `rfdbs:MusicalWorkShape` states `lrmoo:F1_Work`.
- **A type choice** (next section): the class the user picks.
- **`sh:hasValue`** in a property shape: a fixed value.
  The form writes it on every record of the shape, shows it read-only, and never offers it for editing.
  `skos:inScheme` on subjects, roles and source types is one: a subject is always in `rfdb:SubjectScheme`.
  So are `rdf:type core:AgentRole` on an Agent Role and the `application/pdf` format of a Digital Copy.

All of them are constraints, so validation enforces what the form writes, and a record missing any of them fails.
The schema states them as constraints rather than as hints that do not validate, such as `sh:defaultValue`: a hint can drift from the data unnoticed, and `sh:defaultValue` means a value the user may change, not one always written.
Documentation alone would leave every consumer to encode the rule by hand.

---

## Type choices

A type choice is an `sh:xone` or `sh:or` on a node shape itself, not in a property shape, whose every branch states exactly one `sh:class`.
A branch may also carry annotations, such as its label; they do not change what the branch is.
`rfdbs:PlaceShape` offers a place's level this way, and `rfdbs:DonorShape` Person or Organization.

- Offer it as a required choice: one class for `sh:xone`, one or more for `sh:or`.
- Write the chosen class beside the record's other classes.
- Label each alternative from its branch's `rdfs:label` in the interface language, for example `[ sh:class core:City ; rdfs:label "City"@en, "Città"@it ]`.
  Without a label in that language, show the English one; without any, show the class's prefixed name, such as `core:City`.

The labels sit on the branches, not on the classes, because the classes belong to other vocabularies.
Labels stated here about `core:City` would add to the ontology's own whenever both are loaded, and the ontologies are no substitute: Polifonia Core labels its classes in English only, and none of them is loaded with the schema.

---

## Inherited fields

A record's fields are the property shapes of its shape and of every shape that shape names with `sh:node` on the node shape itself, followed transitively.
An `sh:node` inside a property shape is different: it constrains the linked record, and adds no field.
`rfdbs:MusicalWorkShape` declares no property of its own: its fields, title included, come from `rfdbs:WorkShape`.
Build forms and decide whether a shape is a standalone entity from that merged set, not from the shape's own properties alone.

---

## Which schema file to load

Read `schema/schema.ttl` to build forms: the `sh:node` on each link names the form of the linked record.
Load `schema/schema_no_recursion.ttl` to validate data.
It gives the same result as `schema/schema.ttl`, needs no recursion depth limit, and reports each error once, on the record that has it.
Every release ships both; copy them together.

---

## Literal, language-tag, and date policies

These are **principles any consuming application must honor**; the exact per-field
datatype for any property lives in the schema.

- **Literal kinds are distinguished, not flattened.** A field is one of: plain string,
  language-tagged string (`rdf:langString`), full date, year-only date, year-month date,
  or IRI. Consumers should render and validate each accordingly.
- **Language tags are first-class.** Where a field is `rdf:langString`, the tag must be
  entered, validated, and preserved through any export format — and, where the schema
  sets `sh:uniqueLang true`, enforced as unique per language.
- **Date precision is preserved.** The schema permits `xsd:date`, `xsd:gYear`, and
  `xsd:gYearMonth`. A year-only value must **not** be silently promoted to a full date;
  the recorded precision is the datum.

---

## IRI policy

Every persisted resource has a stable subject IRI in the `rfdb:` (data) or `rfdbs:`
(shape) namespace. The rules:

- existing IRIs are never silently changed;
- new IRIs follow a consistent generation policy (helper/bridge IRIs are regular named
  nodes, not blank nodes, so they survive updates);
- both full and prefixed IRIs are accepted on input;
- invalid IRIs are rejected before persistence.

---

## Naming across layers

Keep three naming levels distinct in code, UI, and docs — conflating them loses either
readability or RDF precision:

- **User-facing labels** — "Musical Work", "Source", "Holding Organization".
- **SHACL shape names** — `rfdbs:MusicalWorkShape`, `rfdbs:SourceShape`.
- **RDF classes and predicates** — `mm:MusicEntity`, `lrmoo:F2_Expression`,
  `core:hasAgentRole`.

Each property shape carries its field's user-facing label as `sh:name`, in English and
Italian (e.g. "RISM ID" for `wdt:P5504`). Label form fields from it, not from the predicate.
Its help text is `sh:description`, also in English and Italian: pick it as for branch labels above.
The `rdfs:comment` on a shape is a note for modellers, not help text.
A vocabulary concept, such as a role or a document type, has its English name as `rdfs:label` and its Italian name as `skos:altLabel` tagged `@it`: pick the name as for branch labels above.

# rfdb-schema

Canonical SHACL schema, vocabulary, and optional example RDF data for the RossijskijFeatrDB (rfdb) project — a curated RDF knowledge base of Russian theatrical works and their libretti, modeled on IFLA LRM / LRMoo (WEMI) and CIDOC-CRM.

This repository is the single source of truth for the shared schema and vocabulary. Consumer repositories pin a tagged release and sync files from here rather than maintaining their own copies.

## Contents

- `schema/schema.ttl` — SHACL shapes constraining the data model (LRMoo + CIDOC-CRM alignment).
- `schema/schema_no_recursion.ttl` — generated from `schema/schema.ttl`, without the `sh:node` on links. Load this file to validate data; never edit it by hand. Why the two give the same result is in [docs/data-model.md](docs/data-model.md#intentional-modeling-decisions).
- `data/vocab.ttl` — shared controlled vocabulary/terms used by the schema. Concepts are defined only in `data/vocab.ttl`: the example data refers to them by IRI and never redefines them.
- `data/examples/data.ttl` — optional example data illustrating the model (a musical work, its libretto expressions and editions, performance, agents, roles, and sources). Consumers may skip this file entirely — it is not required for validation against the schema.
- `docs/data-model.md` — modeling principles and design decisions behind the schema: vocabularies used and for what, WEMI layering and link direction, the Agent Role bridge pattern.
- `docs/external-identifiers.md` — VIAF and RISM IDs: where each belongs and how links are built from them.
- `docs/application-rules.md` — rules for consuming applications: typing, literal/language/date, IRI and naming policies.
- `.external/` — snapshotted copies of the external vocabularies the schema references, stored via [Git LFS](#external-vocabularies). Reference-only; not validated.
- `CHANGELOG.md` — release history and SemVer rationale per version.

## Data Model

The model uses [LRMoo](https://cidoc-crm.org/lrmoo/) (rather than the older FRBR/FaBiO model) and draws on [LRMoo](https://cidoc-crm.org/lrmoo/), [CIDOC CRM](https://cidoc-crm.org/), the Polifonia [Core](https://github.com/polifonia-project/core-ontology) / [Music Meta](https://github.com/polifonia-project/music-meta-ontology) / [Source](https://github.com/polifonia-project/source-ontology) ontologies, [Dublin Core Terms](https://www.dublincore.org/specifications/dublin-core/dcmi-terms/), [PRISM](https://www.w3.org/submissions/prism/), [SKOS](https://www.w3.org/TR/skos-reference/), [FOAF](http://xmlns.com/foaf/spec/), [Schema.org](https://schema.org/), [Wikidata](https://www.wikidata.org/) direct properties, and RDF/RDFS/OWL/XSD.

LRMoo hierarchy: a **Musical Work** is the abstract work; an **Expression** is an intellectual realization (e.g. a libretto); a **Manifestation** is an edition or product type, or a unique manuscript; a **Source / Item** is a specific physical or documentary copy. Each level refines the one above it, from Work through Expression and Manifestation to Source/Item, and every WEMI link points from the more concrete record up to its parent — so create parents before children.

### Main SHACL Shapes

The schema includes these primary record types:

- `rfdbs:MusicalWorkShape`: musical work, targeting `mm:MusicEntity`, constrained as `lrmoo:F1_Work`, with the fields of `rfdbs:WorkShape`
- `rfdbs:WorkShape`: work of any kind, musical or not, targeting `lrmoo:F1_Work`
- `rfdbs:ExpressionShape`: expression, targeting `lrmoo:F2_Expression`
- `rfdbs:ManifestationShape`: manifestation, targeting `lrmoo:F3_Manifestation`
- `rfdbs:SourceShape`: source/item, targeting `source:Source` and `lrmoo:F5_Item`
- `rfdbs:DigitalCopyShape`: digital copy (e.g. PDF scan) of a source, targeting `schema:DigitalDocument`
- `rfdbs:PersonShape`: person, targeting `core:Person`
- `rfdbs:RoleShape`: role, targeting `core:Role`
- `rfdbs:AgentRoleShape`: agent-role assignment, targeting `core:AgentRole`
- `rfdbs:PlaceShape`: place, targeting `core:Place`
- `rfdbs:SubjectShape`: subject heading, targeting `source:Subject`, in the `rfdb:SubjectScheme` of `data/vocab.ttl`
- `rfdbs:SourceTypeShape`: source type, targeting `core:Type`
- `rfdbs:HoldingOrganizationShape`: holding organization, targeting `core:Organization`
- `rfdbs:DonorShape`: donor of a source's digital copy, targeting `foaf:Agent`
- `rfdbs:PerformanceShape`: staged performance, targeting `lrmoo:F31_Performance`
- `rfdbs:LanguageShape`: controlled-vocabulary language record, targeting `dcterms:LinguisticSystem` (seeded from [Glottolog](https://glottolog.org/))

A shape inherits the properties of the shapes it names with `sh:node`, as `rfdbs:MusicalWorkShape` inherits those of `rfdbs:WorkShape`.
Shapes with a `sh:property` on `rdfs:label`, their own or inherited, are standalone entities with their own identity and lifecycle; shapes without one are helper/bridge nodes meant to be handled inline wherever a parent shape references them (e.g. `rfdbs:AgentRoleShape`).

> Modeling principles and design decisions are in [docs/data-model.md](docs/data-model.md), external identifiers (VIAF, RISM) in [docs/external-identifiers.md](docs/external-identifiers.md), and the rules for consuming applications in [docs/application-rules.md](docs/application-rules.md). Per-shape fields and cardinalities live in the schema itself (`schema/schema.ttl`).

## External Vocabularies

`.external/` holds point-in-time snapshots of the external ontologies and vocabularies the schema references, kept for offline lookup and reference — not for validation:

| File | Vocabulary |
|---|---|
| `.external/lrmoo.ttl` | [LRMoo](https://cidoc-crm.org/lrmoo/) |
| `.external/cidoc.ttl` | [CIDOC CRM](https://cidoc-crm.org/) |
| `.external/core.ttl` | [Polifonia Core](https://github.com/polifonia-project/core-ontology) |
| `.external/mm.ttl` | [Polifonia Music Meta](https://github.com/polifonia-project/music-meta-ontology) |
| `.external/source.ttl` | [Polifonia Source](https://github.com/polifonia-project/source-ontology) |
| `.external/glottolog_language.ttl` | [Glottolog](https://glottolog.org/) language vocabulary |
| `.external/wgs84_pos.ttl` | [W3C Basic Geo (WGS84 lat/long)](https://www.w3.org/2003/01/geo/), converted to Turtle from the RDF/XML the namespace serves |

These are stored via [Git LFS](https://git-lfs.com/) — `glottolog_language.ttl` alone is tens of megabytes. [git-lfs](https://git-lfs.com/) must be installed for `git clone`/`git pull` to fetch the actual content; without it you get small LFS pointer files instead. They are not themselves validated (see `.pre-commit-config.yaml`'s top-level `exclude`) and are not required to consume `schema/schema.ttl`.
The canonical, up-to-date version of each vocabulary is at the linked URL above.

The validator reads all of them except Glottolog, to check the example data under RDFS inference, so fetch those before running the checks:

```sh
git lfs pull --include=".external/lrmoo.ttl,.external/cidoc.ttl,.external/core.ttl,.external/mm.ttl,.external/source.ttl,.external/wgs84_pos.ttl"
```

## Versioning

Releases are tagged `vX.Y.Z` following SemVer:

- **MAJOR** — breaking schema changes (removed classes/properties, stricter constraints that invalidate previously-valid data).
- **MINOR** — backward-compatible additions (new optional properties/classes, non-breaking vocabulary expansion).
- **PATCH** — corrections and non-breaking maintenance (typos, docs, examples, metadata).

`schema/schema.ttl` carries its own version and prefix map as data, on the `owl:Ontology` node `rfdbs:` right after the `@prefix` block, so a tool that loads the graph can read both without the Turtle directives. Three conventions keep them accurate:

- Every release bumps `owl:versionInfo` to the release's version, and the release is tagged with the same value (`"1.2.3"` is tagged `v1.2.3`).
  `owl:versionIRI` moves with it: the ontology IRI followed by the version, `<https://rosfeatr.eu/rdf/schema/1.2.3>`.
- Every new `@prefix` line gets a matching `sh:declare` with the same namespace, and a removed one loses it.
- The map covers the data files too: a prefix used by a Turtle file under `data/` gets an `@prefix` line and a `sh:declare` in the schema, with the same namespace.

`scripts/validate_shacl.py` fails if the `sh:declare` set differs from the schema's `@prefix` lines, if a prefix of a Turtle file under `data/` is missing from `sh:declare` or declared with another namespace, if there is not exactly one `owl:versionInfo`, or if `owl:versionIRI` is not exactly the ontology IRI followed by that version.

Every change is released: each version has its own section in `CHANGELOG.md`, and there is no unreleased section. Pushing a `vX.Y.Z` tag runs `.github/workflows/release.yml`, which validates the tree and publishes a GitHub Release with that version's changelog section as its notes. A published tag is never moved; a fix ships as the next version.

Each tag is an immutable, content-addressed snapshot of the full tree (schema, vocabulary, and examples together) — there is no separate release channel for examples; consumers that don't want them simply don't copy that path.

## Consuming this repo

Pin a tag and sync only the files you need, e.g.:

```bash
git clone --depth 1 --branch v3.1.1 https://github.com/VIASystemsLab/rfdb-schema.git /tmp/rfdb-schema
cp /tmp/rfdb-schema/schema/schema.ttl path/to/your/schema.ttl
cp /tmp/rfdb-schema/schema/schema_no_recursion.ttl path/to/your/schema_no_recursion.ttl
cp /tmp/rfdb-schema/data/vocab.ttl path/to/your/vocab.ttl
# optional:
cp /tmp/rfdb-schema/data/examples/data.ttl path/to/your/examples/data.ttl
```

Integrity is guaranteed by git's own content hashing of the tag — no separate checksum files are published.

Consumers only need `schema/`, `data/vocab.ttl`, and optionally `data/examples/data.ttl` — none of which are LFS-tracked. `.external/` is reference-only and safe to skip; set `GIT_LFS_SKIP_SMUDGE=1` before cloning to avoid fetching its LFS content entirely.

## Development

Changes are validated with [pre-commit](https://pre-commit.com/) via [uv](https://docs.astral.sh/uv/), in this order:

- Turtle syntax for every `.ttl` file (`scripts/validate_ttl.py`).
- The schema's own well-formedness rules, W1 to W7 (`scripts/lint_shacl.py`, whose docstring lists them).
- That `schema/schema_no_recursion.ttl` matches `schema/schema.ttl` (`scripts/derive_schema.py --check`).
- SHACL self-consistency of both schema files, the schema's version and prefix map, and conformance of `data/examples/data.ttl`, loaded together with `data/vocab.ttl`, against `schema/schema_no_recursion.ttl`, without inference and under RDFS inference with the ontology snapshots (`scripts/validate_shacl.py`).

The same checks run in CI on every push to `main` and every pull request (`.github/workflows/ci.yml`).

After changing `schema/schema.ttl`, regenerate the derived file and commit both:

```bash
uv run --with-requirements scripts/requirements.txt scripts/derive_schema.py
```

To enable the checks locally, install pre-commit as a uv tool, then install the git hook in your clone:

```bash
uv tool install pre-commit
pre-commit install
```

Install it as a tool rather than through `uvx pre-commit install`: the hook that command writes points into uv's cache, and once the cache is cleaned every commit fails with "`pre-commit` not found".

Check the setup in each new clone. Both commands must succeed:

```bash
pre-commit --version
ls "$(git rev-parse --git-path hooks)/pre-commit"
```

If either fails, your commits are not validated locally, and errors only surface in CI after you push.

To run them on demand without installing the git hook:

```bash
uvx pre-commit run --all-files
```

## License

Released under CC0 1.0 — see [LICENSE](LICENSE). You may use, modify, and redistribute the schema, vocabulary, and example data without restriction.

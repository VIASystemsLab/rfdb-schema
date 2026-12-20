# Changelog

All notable changes to this repository are documented here.
Versioning follows [SemVer](https://semver.org/): MAJOR for breaking schema changes, MINOR for backward-compatible additions, PATCH for non-breaking corrections.

## [3.1.1] - 2026-12-20

PATCH: wording, labels and documentation. Data valid under 3.1.0 still validates.

Changed:

- Every `sh:description` is form help text in English and Italian (`@en`, `@it`), as `sh:name` already was. Each says what to enter, with examples from the example data: which part of a VIAF or RISM page address to type, the Wikidata entity IRI rather than the wiki page address, the accepted date forms, and which field a value goes in instead. Notes for modellers, such as LRMoo and CIDOC CRM codes, move to `rdfs:comment` on the same shape.
- Every concept in `data/vocab.ttl` has its English name as `rdfs:label` and its Italian name as `skos:altLabel` tagged `@it`. Roles and two document types had them the other way round. An application that shows `rdfs:label` now gets English names, and should use `skos:altLabel` `@it` for Italian.
- `docs/application-rules.md` states both conventions, and that `rdfs:comment` on a shape is not help text.

Fixed:

- Descriptions that contradicted the shapes or the example data: a performance place may be the city when the venue is unknown; the organization VIAF example was a person's number; the download URL is a full address, not a backend-relative path.

Other:

- Example data: the role `rfdb:Cantante` follows the same label convention.
- `docs/external-identifiers.md` explains where a RISM source ID goes.

## [3.1.0] - 2026-12-17

MINOR, by the owner's decision: new labels and stated constraints. One constraint is stricter, so some data valid under 3.0.0 fails, as noted below.

Changed:

- `rfdbs:SubjectShape`, `rfdbs:RoleShape` and `rfdbs:SourceTypeShape` state what their records already were by the model: `sh:class skos:Concept`, and a fixed `skos:inScheme` (`sh:hasValue`) of `rfdb:SubjectScheme`, `rfdb:RoleTypeScheme` and `rfdb:DocumentTypeScheme`. A subject, role or source type without `skos:Concept` or its scheme passed under 3.0.0 and now fails. The roles and document types in `data/vocab.ttl` already carry both.

Added:

- Each branch of a type choice carries an English and Italian `rdfs:label`, the label a form shows for that alternative: the seven place levels on `rfdbs:PlaceShape`, Person and Organization on `rfdbs:DonorShape`. `scripts/lint_shacl.py` rule W7 warns when one is missing.
- `docs/application-rules.md` says which SHACL features a form writes as triples besides the user's values (node-level `sh:class`, type choices, `sh:hasValue`), and where a type choice's labels come from.

Fixed:

- `schema/schema_no_recursion.ttl` declares `geo:` and `schema:` instead of `geo1:` and `schema1:`, the same prefix names as `schema/schema.ttl`. The namespaces were always the same, so validation is unaffected. `scripts/validate_shacl.py` checks the derived file's prefixes against `sh:declare`.

Other:

- Example data: the role `rfdb:Cantante` carries `skos:Concept` and its scheme; the copy of `rfdb:Libretto` that `data/vocab.ttl` already defines is removed.

## [3.0.0] - 2026-12-17

MAJOR: renamed shape IRIs, inherited fields, and stricter constraints that some data valid under 2.2.2 fails.

Breaking:

- `rfdbs:ContributorShape` is now `rfdbs:DonorShape`, labelled "Donor" / "Donatore". The property stays `dcterms:contributor`. A consumer that names the shape by IRI, such as a form generator, must use the new one.
- A donor must be typed `foaf:Agent` and exactly one of `foaf:Person` or `foaf:Organization` (`sh:xone`).
- New `rfdbs:WorkShape` applies to every `lrmoo:F1_Work`. `rfdbs:MusicalWorkShape` inherits its fields through a node-level `sh:node` and keeps only what is specific to music. A consumer that reads only a shape's own `sh:property` shapes must also read those of the shape it inherits from. A Work without `mm:MusicEntity`, unconstrained before, now needs exactly one title.
- The Work an Expression belongs to (`cidoc:P148i_is_component_of`) and the Work a Performance performed (`lrmoo:R80_performed`) must be typed both `lrmoo:F1_Work` and `mm:MusicEntity`.
- Every place states exactly one level beside `core:Place`: `core:Country`, `core:Region`, `core:Province`, `core:City`, `core:District`, `core:Street` or `core:PhysicalSite`. Add the level to existing places; a venue is a `core:PhysicalSite`.
- `rfdbs:SubjectShape` targets `source:Subject` instead of `cidoc:E89_Propositional_Object`, and a Work's `cidoc:P129_is_about` link states `sh:class source:Subject`. Retype existing subjects as `source:Subject` and `skos:Concept`, in the new `rfdb:SubjectScheme`. Under RDFS inference with CIDOC CRM and LRMoo, the old target also caught every work, expression and digital copy.
- Validators load the new `schema/schema_no_recursion.ttl`, and forms keep reading `schema/schema.ttl`. Consumers copy both. See "Which schema file to load" in `docs/application-rules.md`.

Added:

- `owl:versionIRI` on the shapes graph: the ontology IRI followed by the version.
- An optional `dcterms:language` on Expression, from the Glottolog vocabulary, so a translation can be told from another derivation.
- `lrmoo:R2_is_derivative_of` and `lrmoo:R68_is_inspired_by` on Work, linking a Work to the Works it draws on, and the Author role in `data/vocab.ttl`.
- On Place: an optional `cidoc:P89_falls_within` to the larger place, and optional `geo:lat` / `geo:long` in decimal degrees.
- `schema/schema_no_recursion.ttl`, generated by `scripts/derive_schema.py`: `schema.ttl` without the `sh:node` links that the link's `sh:class` already covers. It validates the same data without recursive shapes.
- `scripts/lint_shacl.py` checks that the schema follows the well-formedness rules stated in its docstring. Pre-commit runs it, and fails when the derived file is stale.
- `rfdb:SubjectScheme` in `data/vocab.ttl`, the concept scheme of subject headings.
- `scripts/validate_shacl.py` also validates the example data under RDFS inference with the ontology snapshots in `.external/` (all but Glottolog). It fails when they are Git LFS pointers, and prints the command that fetches them.

Other:

- The validators run on pinned versions: Python 3.15 (`.python-version`), pyshacl 0.40 and rdflib 7.6.
- CI and the release workflow pin the runner image (`ubuntu-26.04`), the checkout and setup-uv actions by commit, uv 0.13.17 and pre-commit 4.7.0.
- CI and the release workflow fetch those ontology snapshots from Git LFS after checkout.
- `.external/wgs84_pos.ttl`: a reference snapshot of W3C Basic Geo, the vocabulary of `geo:lat` and `geo:long`.
- Example data: the Braidense's RISM siglum is corrected from I-Bc to I-Mb. The 1734 Milan performance points at the Teatro Regio Ducale (`wd:Q3277167`), within Milano. Places carry coordinates and levels.

## [2.2.2] - 2026-10-17

PATCH: documentation only. No shape or constraint changes, so data valid under 2.2.1 still validates.

- The documentation states that building an IRI or web address from a VIAF or RISM ID is left to consuming applications, and how Wikidata defines the link templates for P214 and P5504. The schema does not restate them as data.
- `docs/data-model.md` is split by topic: it keeps the model itself; `docs/external-identifiers.md` covers VIAF and RISM IDs; `docs/application-rules.md` covers the rules for consuming applications (typing, literal/language/date, IRI and naming policies).
- README brought up to date: the consuming example pins `v2.2.2` from `UniVR-DH/rfdb-schema`; the release practice (every change released, tag pushes publish a GitHub Release, published tags never move) is described; CI triggers are stated correctly. The README and `docs/data-model.md` say a Manifestation can also be a unique manuscript.

## [2.2.1] - 2026-10-17

PATCH: labels only. No constraint changes, so data valid under 2.2.0 still validates.

- Every property shape in `schema/schema.ttl` carries `sh:name` in English and Italian, the field's user-facing label, e.g. "RISM ID" / "Identificativo RISM" for `wdt:P5504`.
- The digital-copies property shape on `rfdbs:SourceShape` drops its `rdfs:label` in favour of `sh:name`. An application that read field labels from `rdfs:label` should read `sh:name`.

## [2.2.0] - 2026-10-17

MINOR: new optional properties, plus one tightened constraint released as MINOR by the owner's decision, because no existing data is affected.

- `wdt:P5504` (RISM ID) holds the ID as Wikidata stores it, the record type and number, one per record: `"people/<n>"` on `rfdbs:PersonShape`, `"institutions/<n>"` on `rfdbs:HoldingOrganizationShape`, `"sources/<n>"` on `rfdbs:ManifestationShape`. A RISM source record, print or manuscript, describes a manifestation.
- Tightened: on `rfdbs:SourceShape`, a `rdfs:seeAlso` link to rism.online must be a RISM exemplar (holding) IRI, exactly `https://rism.online/sources/<n>/holdings/<n>`. Any other rism.online link fails, with a message saying where it belongs.
- `docs/data-model.md` gains a RISM paragraph in "External authority links"; its VIAF example links use the formatter URL Wikidata declares for P214.

## [2.1.0] - 2026-10-16

MINOR: a relaxed constraint only, so data valid under 2.0.0 still validates.

- `core:text` (title-page transcription) on `rfdbs:SourceShape` may be repeated and no longer requires a language tag: it accepts `rdf:langString` or `xsd:string`, as `rdfs:label` does.

## [2.0.0] - 2026-10-16

MAJOR: a VIAF ID stored as a link on a Person or Holding Organization no longer validates.

- `wdt:P214` (VIAF) holds the bare ID text, as Wikidata stores it for an external identifier, e.g. `"100995617"` rather than `<https://viaf.org/viaf/100995617>`. It is `xsd:string` and must match Wikidata's VIAF ID format. Migrate existing values by keeping only the digits. The shape descriptions give the rule for building the link: `http://viaf.org/viaf/` followed by the ID.
- `rfdbs:MusicalWorkShape` and `rfdbs:ExpressionShape` gain the same optional `wdt:P214`, since VIAF clusters works and expressions too. VIAF no longer goes in a Work's `owl:sameAs`.
- `docs/data-model.md` gains an "External authority links" section: VIAF identifies agents, works and expressions, never manifestations or items.

## [1.1.1] - 2026-10-16

PATCH: metadata only. No shape or constraint changes, so data valid under 1.1.0 still validates.

- `schema/schema.ttl` declares `wd` (`http://www.wikidata.org/entity/`), used by `data/examples/data.ttl`, as a `@prefix` line with a matching `sh:declare`, so the prefix map covers the data files too.
- `scripts/validate_shacl.py` checks that every prefix of every Turtle file under `data/` appears in `sh:declare` with the same namespace. The pre-commit hook now runs on any `.ttl` file under `data/`.

## [1.1.0] - 2026-10-16

MINOR: new prefix declarations only. No shape or constraint changes, so data valid under 1.0.2 still validates.

- `schema/schema.ttl` declares the namespaces used by the integrated external vocabularies (Polifonia Core, Music Meta and Source; Glottolog): `dc`, `cc`, `vann`, `bibo`, `dctype`, `frbr`, `geo`, `gold`, `isbd`, `lexvo`, `vcard` and `void`, each as a `@prefix` line with a matching `sh:declare`.

## [1.0.2] - 2026-10-16

PATCH: metadata only. No shape or constraint changes, so data valid under 1.0.1 still validates.

- `schema/schema.ttl` declares its own version and prefix map as data: an `owl:Ontology` node `rfdbs:` with `owl:versionInfo` and one `sh:declare` per `@prefix` line.
- `scripts/validate_shacl.py` checks that the `sh:declare` set matches the `@prefix` lines and that exactly one `owl:versionInfo` is present.

## [1.0.1] - 2026-10-16

- Added Italian `skos:altLabel`s to `rfdb:DocumentTypeScheme`, `rfdb:RoleTypeScheme` and `rfdb:Libretto` in `data/vocab.ttl`.
- Removed stray redeclarations of `rfdb:Librettista`, `rfdb:Compositore`, `rfdb:Traduttore`, `rfdb:LibrettoManoscritto` and `rfdb:LibrettoStampa` from `data/examples/data.ttl`. They duplicated `data/vocab.ttl` with conflicting labels, so the two files loaded together failed SHACL validation (`sh:maxCount 1` on `rdfs:label`).
- Added `docs/data-model.md`: modeling principles and design decisions (vocabularies used, WEMI layering, the bridge-node pattern, literal/language/date/IRI policies). The README gains a Data Model section and the list of main SHACL shapes.
- Added pre-commit hooks and CI (`.pre-commit-config.yaml`, `.github/workflows/ci.yml`) that check Turtle syntax, the SHACL self-consistency of `schema/schema.ttl`, and the conformance of `data/examples/data.ttl` to the schema.
- Added `.external/`: Git LFS snapshots of the external vocabularies the schema references (LRMoo, CIDOC CRM, Polifonia Core/Music Meta/Source, Glottolog), for reference only and excluded from validation.

## [1.0.0] - 2026-08-13

- Initial release of `schema/schema.ttl`, `data/vocab.ttl`, and `data/examples/data.ttl`.
- SHACL shapes: `rfdbs:MusicalWorkShape`, `rfdbs:ExpressionShape`, `rfdbs:ManifestationShape`, `rfdbs:SourceShape`, `rfdbs:DigitalCopyShape`, `rfdbs:PersonShape`, `rfdbs:RoleShape`, `rfdbs:AgentRoleShape`, `rfdbs:PlaceShape`, `rfdbs:SubjectShape`, `rfdbs:SourceTypeShape`, `rfdbs:HoldingOrganizationShape`, `rfdbs:ContributorShape`, `rfdbs:PerformanceShape`, `rfdbs:LanguageShape`.

# rfdb Schema: Data Model

This document records the **design principles and modeling decisions** behind the rfdb
schema: which vocabularies are used and for what, how the WEMI layering and the bridge-node
pattern work, and which modeling choices are deliberate. Two companion documents cover the
rest:

- [External identifiers](external-identifiers.md): VIAF and RISM IDs, where each belongs,
  and how links are built from them.
- [Rules for consuming applications](application-rules.md): typing, literal, language,
  date, IRI and naming policies any application must honor.

The schema at [`schema/schema.ttl`](../schema/schema.ttl) is the single source of truth for
record types, fields, cardinalities, datatypes, and relations. This document explains the
reasoning behind it; where the two disagree, the schema wins.

---

## Vocabularies used, and for what

The model reuses established vocabularies rather than minting local terms wherever a
suitable one exists. Each is chosen for a specific category of thing; the "used for"
column is the durable contract, not an exhaustive property list.

| Prefix | Vocabulary | Used for |
|---|---|---|
| `rfdb:` / `rfdbs:` | rfdb local namespaces | `rfdb:` for instance data IRIs, `rfdbs:` for SHACL shapes. The schema defines **no custom predicates** — all properties are reused from the vocabularies below. |
| `lrmoo:` | [LRMoo](https://cidoc-crm.org/lrmoo/) | The WEMI spine: Work / Expression / Manifestation / Item classes and the links between levels (embodies, exemplifies), plus Performance. |
| `cidoc:` | [CIDOC CRM](https://cidoc-crm.org/) | Cultural-heritage relations LRMoo does not cover: subjects, ownership/custody, the Work↔Expression component link, performance-to-manifestation evidence, and a place falling within a larger one (`P89_falls_within`). |
| `core:` | [Polifonia Core](https://github.com/polifonia-project/core-ontology) | People, roles, places and their level (Country, Region, Province, City, District, Street, PhysicalSite), organizations, source/document types, and the Agent-Role bridge that binds an agent to a role. |
| `geo:` | [W3C Basic Geo (WGS84 lat/long)](https://www.w3.org/2003/01/geo/) | Place coordinates (`geo:lat`, `geo:long`) in decimal degrees. Not GeoSPARQL, which some tools also call `geo:`: see [Intentional modeling decisions](#intentional-modeling-decisions). |
| `mm:` | [Polifonia Music Meta](https://github.com/polifonia-project/music-meta-ontology) | The music-domain typing of a Musical Work (`mm:MusicEntity`). |
| `source:` | [Polifonia Source](https://github.com/polifonia-project/source-ontology) | The Source/Item as a physical or documentary copy held by an institution, and the class of subject headings (`source:Subject`). |
| `dcterms:` | [Dublin Core Terms](https://www.dublincore.org/specifications/dublin-core/dcmi-terms/) | Dates, language references, identifiers (shelfmarks), the Language controlled-vocabulary class, and the digital-copy donor link (`dcterms:contributor`). |
| `prism:` | [PRISM](https://www.w3.org/submissions/prism/) | Publication dates for Manifestations and Sources. |
| `foaf:` | [FOAF](http://xmlns.com/foaf/spec/) | Donor/provenance agents (Donor), kept deliberately distinct from `core:` creative agents — see [Intentional modeling decisions](#intentional-modeling-decisions). |
| `schema:` | [Schema.org](https://schema.org/) | Digital-copy (PDF scan) metadata: filename, MIME type, download URL, byte size, checksum, page count. |
| `glottolog:` | [Glottolog](https://glottolog.org/) | Stable language-identifier IRIs seeded as the Language controlled vocabulary. |
| `skos:` | [SKOS](https://www.w3.org/TR/skos-reference/) | Alternate and preferred labels. |
| `owl:` / `wdt:` / `rdfs:` | OWL / [Wikidata](https://www.wikidata.org/) direct props / RDFS | External authority links (`owl:sameAs`; `wdt:P214` VIAF and `wdt:P5504` RISM, see [External identifiers](external-identifiers.md)), `rdfs:seeAlso` references, and core `rdfs:label`/`rdfs:comment` annotations. |
| `rdf:` / `xsd:` / `sh:` | RDF / XSD / [SHACL](https://www.w3.org/TR/shacl12-core/) | Typing, datatypes, and the shape language itself. |

---

## WEMI layering and link direction

The core records follow a layered **Work → Expression → Manifestation → Item** (WEMI)
structure, each level more concrete than the one above:

- **Musical Work** — the abstract work.
- **Expression** — an intellectual realization (e.g. a libretto).
- **Manifestation** — an edition or product type, or a unique manuscript (LRMoo: "a unique
  form created directly on some material carrier").
- **Source / Item** — a specific physical or documentary copy.

**Design decision — links point child → parent.** Every WEMI link is asserted on the
more concrete record and points up to its parent (Expression → Work via
`cidoc:P148i_is_component_of`, Manifestation → Expression via `lrmoo:R4_embodies`,
Item → Manifestation via `lrmoo:R7_exemplifies`). The practical consequence is
**editorial order: create parents before children**, because a child record needs an
existing parent to reference. This one-directional convention keeps the graph acyclic
and the create/edit flow predictable, regardless of which application is doing the editing.

---

## Derivation

A record derived from another one points to it, stored on the derived record, the same child-to-parent direction as the WEMI links.

### A translation

A translated libretto is a new **Expression of the same Work**, not a new Work.
Create it with `cidoc:P148i_is_component_of` to that Work and `lrmoo:R76_is_derivative_of` to the Expression it was translated from.
Give each Expression its `dcterms:language`, so the language difference shows on the Expressions themselves and not only on their held copies.
`R76_is_derivative_of` covers any derivation between Expressions of one Work, such as a revision or an abridgement; the language difference is what marks a translation.

In the example data, `rfdb:Libretto_11` is derivative of `rfdb:Libretto_11d_expression`, the Italian libretto printed in Milan in 1734, and both are components of the Work `rfdb:T11`.

A free adaptation that changes the content, with new numbers or a new plot, is not a translation: it is a new Work, linked as the next subsection describes.

### A Work based on or inspired by another Work

A libretto based on a play or a novel, or an opera inspired by an earlier one, is a relation between Works.
Every Work, musical or not, conforms to `rfdbs:WorkShape`, so the play or novel gets a Work record of its own, with its author through `core:hasAgentRole` and the Author role (`rfdb:Autore`).
The derived Work points to the one it draws on, with one of two properties:

- `lrmoo:R2_is_derivative_of` ("è basato su"): the derived Work modifies the content of the other, as a libretto reworks a play.
- `lrmoo:R68_is_inspired_by` ("è ispirato a"): the other Work served as a source of ideas, without either being part of the other. It is the weaker claim; R2 is a sub-property of R68.

The basis is always a Work, never a particular Expression of it, such as one translation of the play.

What a Work is about, such as a story, a character or a historical event, stays a Subject (`cidoc:P129_is_about`).
A Work the content is drawn from is linked with R2 or R68, not entered as a Subject.
A Work can have both.

---

## Standalone entities vs. helper/bridge nodes

Shapes fall into two roles, and the distinction is **derived from the schema, never
hardcoded per class**:

- **Standalone entity** — a shape that declares an `rdfs:label` property, itself or
  through a shape it names with `sh:node`. It has its own
  identity and lifecycle and is created/searched as a top-level record (Work, Person,
  Place, Organization, …).
- **Helper/bridge node** — a shape with no `rdfs:label`. It only makes sense inline as
  part of a parent (e.g. `AgentRole`, which binds a Person to a Role). Consuming
  applications should render these inline and block top-level editing.

A shape inherits from another by naming it with `sh:node`: `rfdbs:MusicalWorkShape` names `rfdbs:WorkShape`, so a musical work has every field of a Work, and the musical shape holds only what is specific to music.
How applications build forms from this is in the [rules for consuming applications](application-rules.md#inherited-fields).

The canonical bridge is **Agent Role**: creative attribution (composer, librettist,
conductor, …) is not a direct property but a small `core:AgentRole` node linking a Person
to a Role, attached to a Work/Expression/Performance via `core:hasAgentRole`. This lets
one person hold different roles across records without collapsing identity into role.

A bridge node only joins two records, so its shape is closed (`sh:closed true`): any property it does not declare is an error.
A helper that is not a bridge, such as a source's Digital Copy with its file metadata, stays open.
Today Agent Role is the only bridge.

---

## Controlled vocabularies and reference data

Some records are reference data to browse and select rather than author:

- **Language** records target `dcterms:LinguisticSystem` and are seeded from Glottolog
  (e.g. `glottolog:russ1263`). Consuming applications typically treat these as read-only —
  they are external reference data, not editorial content.
- **Role** and **Source Type** are typically curated as small controlled sets
  (composer, librettist, translator; libretto, score, …), though the schema does not lock
  them by default.
- **Role**, **Source Type** and **Subject** records are SKOS concepts, each in its own scheme from `data/vocab.ttl`: `rfdb:RoleTypeScheme`, `rfdb:DocumentTypeScheme` and `rfdb:SubjectScheme`.
  Their shapes state both, `skos:Concept` as a class and the scheme as a fixed `skos:inScheme`, so a record without them fails validation.

---

## Intentional modeling decisions

These are fundamental choices of the model, each with the reasoning behind it.

1. **Performance → Manifestation uses two distinct properties, by evidentiary strength.**
   `cidoc:P19_was_intended_use_of` is the *strong* claim (the manifestation was created
   for this performance); `cidoc:P16_used_specific_object` is the *weak* claim (it was
   merely present or used). Do not merge them — they carry different evidence and
   different CIDOC-CRM domain/range fit.

2. **Digital-copy donors use `dcterms:contributor`, not ownership or agent-role.**
   This keeps donor/provider attribution separate from legal ownership
   (`cidoc:P51_has_former_or_current_owner`) and from the open creative-role vocabulary
   (`core:hasAgentRole`). CIDOC-CRM offers no simple donor shortcut short of a full
   acquisition event, so `dcterms:contributor` is the chosen reuse point.

3. **Donors are `foaf:*`, not `core:*`.** `rfdbs:DonorShape` constrains a
   donor to exactly one of `foaf:Person` or `foaf:Organization`, typed `foaf:Agent` as well, the class
   the source's link states. This is a schema-level guardrail
   keeping donor/provenance identities structurally separate from composers, librettists,
   and holding institutions.

4. **Every link names the linked record's shape with `sh:node`, self-links included.**
   The form generator reads the linked record's form from it, and never guesses.
   A link also states every class of its target, such as `lrmoo:F1_Work` and `mm:MusicEntity` for the work an Expression belongs to, because the form picker matches classes exactly and does not infer them from subclasses.
   The shape it names targets one of the classes the link states, so every linked record is already validated once, as a focus node of its own shape.
   On a link, `sh:node` therefore adds nothing to validation, only recursion, which SHACL leaves undefined, and the same error repeated on every record that reaches the wrong one.
   `schema/schema_no_recursion.ttl` is the schema without those `sh:node`, generated by `scripts/derive_schema.py`, and the file to validate data with: it gives the same result as `schema/schema.ttl`.
   `scripts/lint_shacl.py` checks the rules that keep the two equivalent.

5. **Places form a hierarchy of levels.**
   Every place is typed `core:Place` and exactly one level from Polifonia Core: `core:Country`, `core:Region`, `core:Province`, `core:City`, `core:District`, `core:Street` or `core:PhysicalSite`.
   A venue, such as a theatre, is a `core:PhysicalSite`.
   A place points to the larger place it lies within with `cidoc:P89_falls_within`, at most once: a theatre within its city, a city within its region or country.
   The link is stored on the smaller place, the same child-to-parent direction as the WEMI links.
   Nothing checks that the larger place is of a higher level.
   `core:Place` stays explicit beside the level because the form picker matches the class exactly.
   Addresses are not modelled yet.

   *Implementation note: coordinates and the `geo:` prefix.*
   Polifonia Core has no terms for coordinates, so a place takes them from W3C Basic Geo, the smallest vocabulary for a point in WGS84, the coordinate system of GPS.
   `geo:lat` and `geo:long` sit directly on the place, in decimal degrees, positive north and east.
   Basic Geo declares no datatype for them, so `xsd:decimal` and the ±90 and ±180 ranges are this schema's choice.
   Under RDFS inference a place with coordinates is also a `geo:SpatialThing`, the domain of both properties; no shape targets that class.

   The prefix `geo:` stands for the Basic Geo namespace, `http://www.w3.org/2003/01/geo/wgs84_pos#`.
   It is the prefix Basic Geo names for itself (its `rdfs:label`), and the one the Glottolog data in `.external/` uses for the same namespace.
   Other tools use `geo:` for a different vocabulary, GeoSPARQL (`http://www.opengis.net/ont/geosparql#`), and rdflib calls Basic Geo `wgs:` instead.
   This matters only when reading Turtle written elsewhere.
   A prefix is shorthand that each file defines for itself: our `geo:lat` is stored as the full IRI `http://www.w3.org/2003/01/geo/wgs84_pos#lat`.
   A file that writes `geo:lat` with `geo:` defined as GeoSPARQL means a different term, and one that writes `wgs:lat` may mean ours.
   To tell whether two files use the same term, look up what each file's `@prefix` line says the prefix stands for, and compare the full IRIs.
   If GeoSPARQL is ever added here, it gets the prefix `geosparql:`, and `geo:` keeps meaning Basic Geo.

6. **Musical works are kept apart from other works, and are the focus.**
   The project catalogues opera and libretti, so the WEMI chain is built for musical works: an Expression is a component of a musical work (`mm:MusicEntity`), and a Performance performs one.
   Other works, such as the play or novel a libretto is based on, are recorded only as Works (`rfdbs:WorkShape`), linked from a musical work with `lrmoo:R2_is_derivative_of` or `lrmoo:R68_is_inspired_by`.
   Currently they have no Expressions, Manifestations or Items here.
   `rfdbs:MusicalWorkShape` inherits every field of `rfdbs:WorkShape` through a node-level `sh:node`, so both kinds share one set of work fields, and the musical shape holds only what is specific to music.
   How applications read inherited fields is in the [rules for consuming applications](application-rules.md#inherited-fields).

7. **Subjects are headings in a concept scheme, like roles and types.**
   In CIDOC CRM, `cidoc:P129_is_about` runs from the work to whatever it is about, of any class: a story is a propositional object, a historical event an event, a tsar a person.
   A link here has one form, so the schema does not link a work to people, events and stories directly.
   It links to a subject heading instead, a concept typed `source:Subject` and `skos:Concept`, in `rfdb:SubjectScheme`, as roles are `core:Role` and `skos:Concept` in `rfdb:RoleTypeScheme`.
   `source:Subject` is Polifonia Source's class for what a source is about; this schema uses it for what a work is about.
   Subjects are not typed `cidoc:E89_Propositional_Object`: in CIDOC CRM that class is the side that is about something, and under RDFS inference with CIDOC CRM and LRMoo every work, expression and digital copy is one too.

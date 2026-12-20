# rfdb Schema: External Identifiers

How the schema records identifiers from external authority files, and at which level of the
WEMI layering described in the [data model](data-model.md) each one belongs. Where this
document and [`schema/schema.ttl`](../schema/schema.ttl) disagree, the schema wins.

---

## VIAF

[VIAF](https://viaf.org/) clusters authority records for agents (persons and corporate
bodies), for works, and for expressions such as translations. An expression cluster
points to its work cluster with `schema:exampleOfWork`: for instance
[*Arien und Gesänge aus Marquis Tulipano*](https://viaf.org/en/viaf/308534901), a German
version (1811) of Paisiello's *Matrimonio inaspettato*, points to the work cluster
[`293925180`](https://viaf.org/en/viaf/293925180). Both are typed `schema:CreativeWork`, so
that link, not the type, tells the two levels apart. VIAF is an authority file, not a
holdings catalogue: it issues no identifiers for manifestations (editions) or items
(copies).

A VIAF link therefore belongs only on records at those levels: Person, Holding
Organization, Musical Work, Expression. Never attach one to a Manifestation or a Source.
The ID goes in `wdt:P214` as bare text, the way Wikidata stores it, not as a link and not
in `owl:sameAs`; the shapes describe how to build the VIAF IRI from it.
Catalogue records for a specific copy go in the Source's `rdfs:seeAlso`.

## RISM

[RISM](https://rism.online/) identifies people, institutions and sources, each ID being the
record type and a number, e.g. `people/1874`. A RISM source record, print or manuscript,
describes a manifestation and lists its exemplars beneath it, each exemplar with its own
IRI: the 1736 print [`sources/990052516`](https://rism.online/sources/990052516) of
favourite songs from *Orfeo* has exemplars in several libraries, among them
[`sources/990052516/holdings/204680`](https://rism.online/sources/990052516/holdings/204680).
The RISM ID therefore goes in `wdt:P5504`, again as Wikidata stores it, on Person, Holding
Organization and Manifestation. An exemplar corresponds to a Source; its IRI goes in the
Source's `rdfs:seeAlso`, because Wikidata's RISM ID does not cover exemplars. That is the
only kind of RISM link a Source accepts.

To record a RISM source ID, record the Manifestation it describes, and link each Source to it with `lrmoo:R7_exemplifies`.
This holds for a manuscript too: in LRMoo a manuscript is a Manifestation, with a single Source.
The link is optional on a Source, but a Source without a Manifestation has no place for the RISM source ID.

Do not confuse the two, although both contain the same `sources/` number:

| | RISM source ID | RISM exemplar (holding) |
|---|---|---|
| What it is | the RISM record of the print or manuscript | one copy of it in one library |
| Form | the ID as text, e.g. `"sources/990052516"` | a full IRI, e.g. `<https://rism.online/sources/990052516/holdings/204680>` |
| Record | Manifestation | Source |
| Property | `wdt:P5504` | `rdfs:seeAlso` |

Validation catches the usual mix-ups: `wdt:P5504` on a Manifestation accepts only the text `sources/<number>`, never a URL, and a Source's `rdfs:seeAlso` accepts a holding IRI as its only rism.online link.
It does not catch a `wdt:P5504` written on a Source, which the Source's shape does not declare: put the ID on the Manifestation.

## Building links from IDs

The schema stores these IDs only. Turning one into an IRI or a web address is left to the
consuming application, and the schema does not restate the link templates as data.
Wikidata defines them on the properties themselves, with `$1` standing for the ID:

- [VIAF ID (P214)](https://www.wikidata.org/wiki/Property:P214): the IRI of the VIAF
  record is its "formatter URI for RDF resource" (P1921), `http://viaf.org/viaf/$1`; the
  web page is its "formatter URL" (P1630), `https://viaf.org/en/viaf/$1`.
- [RISM ID (P5504)](https://www.wikidata.org/wiki/Property:P5504): use its "formatter URL"
  (P1630), `https://rism.online/$1`, which is also the form of RISM's own record IRIs. Its
  P1921 value names an RDF file on an obsolete domain.

Where Wikidata changes these values, Wikidata wins.

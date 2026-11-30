#!/usr/bin/env python3
"""Generate informationCorpora/corpus-shapes.ttl — the derived half of CCTS's
data requirements — from the authored sources:

- ontology/ccts-ontology.ttl            the properties (domains, ranges);
- informationCorpora/information-corpora.ttl
                                        the corpora: members, subject class,
                                        answer form (iiplat:answerType);
- informationCorpora/property-value-shapes.ttl
                                        one value shape per member
                                        (<local>-value), the evidence shape a
                                        claim property needs (<local>-evidence),
                                        and cctsshp:judgement-value for every
                                        boolean review property;
- informationCorpora/corpus-constraints.ttl
                                        optional <Corpus>-constraints shapes.

For every corpus member it emits, in the cctsshp: namespace:

  <local>              the dereified wrapper: a sh:PropertyShape whose sh:path
                       is the property and whose value must conform to the
                       value shape — exactly one value. Applied to the subject
                       (or its site) once the projector has unwrapped the
                       owner's statements. Core members only.
  <local>-statement    the reified wrapper of an rdf:Statement answer: the node
                       the agent submits — rdf:subject an IRI, rdf:predicate the
                       property, rdf:object conforming to the value shape, and,
                       for a review property, an iiplat:motivation.
  <local>-claim        the reified wrapper of a claimont:Claim answer: as above
                       with claimont:hasSubject / hasPredicate / hasObject, and
                       claimont:isSupportedBy conforming to <local>-evidence.
  <local>-answered     for a review member: a sh:SPARQLConstraint that holds
                       when at least one rdf:Statement about the subject
                       carries the property, a boolean object and a
                       non-empty motivation. (A SHACL property path can only
                       be anonymous when it is not a plain predicate, and an
                       anonymous node cannot live in a named graph, so the
                       inverse-of-rdf:subject path is written as SPARQL.)

and for every corpus:

  <Corpus>-complete    the corpus completeness shape (iiplat:corpusShape): the
                       subject is of the corpus's class and every member is
                       answered — through the dereified wrappers for a core
                       corpus (site members through <Corpus>-site), through
                       the -answered constraints for a review corpus — and,
                       where authored, <Corpus>-constraints hold.
  <Corpus>-approved    for a review corpus: the SPARQL ASK test a review step
                       names as its completion test — the latest registered
                       deliverable statement per member predicate (by the
                       submission record's consensus timestamp, TS-0003 "What
                       the completion test reads") is true and motivated.

Every node carries an explicit IRI: Fluree accepts no anonymous node in a
named graph (ii-backend TS-0024 Addendum A, finding 6a). The output must
never be hand-edited; rerunning the generator on a clean tree is a no-op
(asserted by tests/test_corpus_shapes.py, --check)."""

import sys
from pathlib import Path

from rdflib import Graph, Namespace, RDF, RDFS

REPO_ROOT = Path(__file__).resolve().parent.parent
ONTOLOGY = REPO_ROOT / "ontology" / "ccts-ontology.ttl"
CORPORA = REPO_ROOT / "informationCorpora" / "information-corpora.ttl"
VALUE_SHAPES = REPO_ROOT / "informationCorpora" / "property-value-shapes.ttl"
CONSTRAINTS = REPO_ROOT / "informationCorpora" / "corpus-constraints.ttl"
OUTPUT = REPO_ROOT / "informationCorpora" / "corpus-shapes.ttl"

CCTS = Namespace("https://independentimpact.org/standards/ccts/")
CCTS_IC = Namespace("https://independentimpact.org/standards/ccts/informationCorpora/")
CCTSSHP = Namespace("https://independentimpact.org/ns/shapes/standards/ccts/")
IIPLAT = Namespace("https://independentimpact.org/ns/vocab/")
CLAIMONT = Namespace("https://w3id.org/claimont/")
DCTERMS = Namespace("http://purl.org/dc/terms/")
SH = Namespace("http://www.w3.org/ns/shacl#")
XSD = Namespace("http://www.w3.org/2001/XMLSchema#")

PREFIXES = {
    "ccts": str(CCTS), "ccts-ic": str(CCTS_IC), "cctsshp": str(CCTSSHP),
    "claimont": str(CLAIMONT), "dcterms": str(DCTERMS), "hgo": "https://hashgraphontology.xyz/core/",
    "iiplat": str(IIPLAT), "owl": "http://www.w3.org/2002/07/owl#", "rdf": str(RDF),
    "rdfs": str(RDFS), "sh": str(SH), "xsd": str(XSD),
}
SITE_CLASSES = {CCTS.Site, CCTS.PlantingSite, CCTS.CleanUpSite}
# Properties with no rdfs:domain (they serve both the site and evidence
# nodes) that are site members when a corpus lists them.
UNDOMAINED_SITE_MEMBERS = {CCTS.photoLatitude, CCTS.photoLongitude}


def qname(iri):
    s = str(iri)
    for prefix, ns in sorted(PREFIXES.items(), key=lambda kv: -len(kv[1])):
        if s.startswith(ns):
            return f"{prefix}:{s[len(ns):]}"
    return f"<{s}>"


def local(iri):
    return str(iri).rsplit("/", 1)[-1]


class Sources:
    def __init__(self):
        self.ont = Graph().parse(ONTOLOGY, format="turtle")
        self.cor = Graph().parse(CORPORA, format="turtle")
        self.val = Graph().parse(VALUE_SHAPES, format="turtle")
        self.con = Graph().parse(CONSTRAINTS, format="turtle")

    def corpora(self):
        return sorted(self.cor.subjects(RDF.type, IIPLAT.InformationCorpus), key=local)

    def members(self, corpus):
        return list(self.cor.objects(corpus, DCTERMS.hasPart))

    def answer_type(self, corpus):
        return self.cor.value(corpus, IIPLAT.answerType)

    def subject_class(self, corpus):
        return self.cor.value(corpus, IIPLAT.subjectClass)

    def is_review(self, corpus):
        return all(self.ont.value(p, RDFS.range) == XSD.boolean for p in self.members(corpus))

    def is_site_member(self, prop):
        domain = self.ont.value(prop, RDFS.domain)
        return domain in SITE_CLASSES or prop in UNDOMAINED_SITE_MEMBERS

    def value_shape(self, prop):
        candidate = CCTSSHP[f"{local(prop)}-value"]
        if (candidate, RDF.type, SH.NodeShape) in self.val:
            return candidate
        if self.ont.value(prop, RDFS.range) == XSD.boolean:
            return CCTSSHP["judgement-value"]
        raise SystemExit(f"no value shape for {prop}: define {qname(candidate)} in {VALUE_SHAPES.name}")

    def evidence_shape(self, prop):
        candidate = CCTSSHP[f"{local(prop)}-evidence"]
        if (candidate, RDF.type, SH.NodeShape) in self.val:
            return candidate
        raise SystemExit(f"no evidence shape for claim property {prop}: define {qname(candidate)} in {VALUE_SHAPES.name}")

    def constraints_shape(self, corpus):
        candidate = CCTSSHP[f"{local(corpus)}-constraints"]
        return candidate if (candidate, RDF.type, SH.NodeShape) in self.con else None

    def label(self, iri):
        value = self.ont.value(iri, RDFS.label) or self.cor.value(iri, RDFS.label)
        return str(value) if value is not None else local(iri)


def header():
    lines = [f"@prefix {p + ':':<9} <{ns}> ." for p, ns in PREFIXES.items()]
    lines.append("")
    lines.append('''cctsshp:CorpusShapes a owl:Ontology ;
    dcterms:title "Community Contribution Test Standard — Corpus Shapes (generated)"@en ;
    dcterms:description "The derived half of CCTS's data requirements, generated by tooling/generate_shapes.py from the ontology, the information corpora, the property value shapes and the corpus constraints. Do not hand-edit. For every corpus member: the dereified wrapper (<local>, a sh:PropertyShape whose sh:path is the property), the reified wrapper of the answer as submitted (<local>-statement or <local>-claim) and, for a review member, the -answered constraint; for every corpus: the completeness shape named by the corpus's iiplat:corpusShape (<Corpus>-complete) and, for a review corpus, the SPARQL ASK test its review step names as its completion test (<Corpus>-approved). Every node carries an explicit IRI."@en ;
    owl:imports <https://independentimpact.org/standards/ccts/> ,
        <https://independentimpact.org/standards/ccts/informationCorpora/> ,
        cctsshp:PropertyValueShapes , cctsshp:CorpusConstraints .
''')
    return "\n".join(lines)


def section(title):
    rule = "# " + "-" * 75
    return f"\n{rule}\n# {title}\n{rule}\n"


def dereified_wrapper(src, prop):
    l = local(prop)
    return f'''
cctsshp:{l} a sh:PropertyShape ;
    sh:path {qname(prop)} ;
    sh:node cctsshp:{local(src.value_shape(prop))} ;
    sh:minCount 1 ;
    sh:maxCount 1 ;
    sh:message "Exactly one {src.label(prop)} must be stated and conform to its value shape."@en .
'''


def statement_wrapper(src, prop, review):
    l = local(prop)
    props = [f"cctsshp:{l}-statement-subject", f"cctsshp:{l}-statement-predicate", f"cctsshp:{l}-statement-object"]
    if review:
        props.append(f"cctsshp:{l}-statement-motivation")
    suffix = ", with the reviewer's motivation" if review else ""
    out = f'''
cctsshp:{l}-statement a sh:NodeShape ;
    rdfs:comment "An rdf:Statement answering the {src.label(prop)} question{suffix}."@en ;
    sh:class rdf:Statement ;
    sh:property {" , ".join(props)} .

cctsshp:{l}-statement-subject a sh:PropertyShape ;
    sh:path rdf:subject ;
    sh:nodeKind sh:IRI ;
    sh:minCount 1 ; sh:maxCount 1 .

cctsshp:{l}-statement-predicate a sh:PropertyShape ;
    sh:path rdf:predicate ;
    sh:hasValue {qname(prop)} ;
    sh:minCount 1 ; sh:maxCount 1 .

cctsshp:{l}-statement-object a sh:PropertyShape ;
    sh:path rdf:object ;
    sh:node cctsshp:{local(src.value_shape(prop))} ;
    sh:minCount 1 ; sh:maxCount 1 .
'''
    if review:
        out += f'''
cctsshp:{l}-statement-motivation a sh:PropertyShape ;
    sh:path iiplat:motivation ;
    sh:datatype xsd:string ;
    sh:minLength 1 ;
    sh:minCount 1 ; sh:maxCount 1 ;
    sh:message "A review statement must carry the reviewer's motivation."@en .
'''
    return out


def claim_wrapper(src, prop):
    l = local(prop)
    return f'''
cctsshp:{l}-claim a sh:NodeShape ;
    rdfs:comment "A claimont:Claim answering the {src.label(prop)} question, supported by evidence."@en ;
    sh:class claimont:Claim ;
    sh:property cctsshp:{l}-claim-subject , cctsshp:{l}-claim-predicate , cctsshp:{l}-claim-object , cctsshp:{l}-claim-evidence .

cctsshp:{l}-claim-subject a sh:PropertyShape ;
    sh:path claimont:hasSubject ;
    sh:nodeKind sh:IRI ;
    sh:minCount 1 ; sh:maxCount 1 .

cctsshp:{l}-claim-predicate a sh:PropertyShape ;
    sh:path claimont:hasPredicate ;
    sh:hasValue {qname(prop)} ;
    sh:minCount 1 ; sh:maxCount 1 .

cctsshp:{l}-claim-object a sh:PropertyShape ;
    sh:path claimont:hasObject ;
    sh:node cctsshp:{local(src.value_shape(prop))} ;
    sh:minCount 1 ; sh:maxCount 1 .

cctsshp:{l}-claim-evidence a sh:PropertyShape ;
    sh:path claimont:isSupportedBy ;
    sh:node cctsshp:{local(src.evidence_shape(prop))} ;
    sh:minCount 1 ;
    sh:message "The claim must be supported by at least one piece of evidence of the required kind."@en .
'''


def answered_constraint(src, prop):
    l = local(prop)
    return f'''
cctsshp:{l}-answered a sh:SPARQLConstraint ;
    sh:message "The {src.label(prop)} question has not been answered by a well-formed review statement."@en ;
    sh:select """
        PREFIX rdf:    <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
        PREFIX xsd:    <http://www.w3.org/2001/XMLSchema#>
        PREFIX iiplat: <https://independentimpact.org/ns/vocab/>
        PREFIX ccts:   <https://independentimpact.org/standards/ccts/>
        SELECT $this WHERE {{
            FILTER NOT EXISTS {{
                ?statement a rdf:Statement ;
                           rdf:subject $this ;
                           rdf:predicate {qname(prop)} ;
                           rdf:object ?judgement ;
                           iiplat:motivation ?motivation .
                FILTER (DATATYPE(?judgement) = xsd:boolean && STRLEN(STR(?motivation)) > 0)
            }}
        }}
    """ .
'''


def complete_shape(src, corpus):
    name = local(corpus)
    cls = src.subject_class(corpus)
    review = src.is_review(corpus)
    members = src.members(corpus)
    constraints = src.constraints_shape(corpus)
    tail = " and the corpus's constraints hold" if constraints else ""
    out = f'''
cctsshp:{name}-complete a sh:NodeShape ;
    rdfs:comment "{src.label(corpus)} is complete for the subject: every member of ccts-ic:{name} is answered{tail}."@en ;
    sh:class {qname(cls)} ;
'''
    if review:
        refs = [f"cctsshp:{local(p)}-answered" for p in members]
        out += "    sh:sparql " + " ,\n        ".join(refs) + " "
    else:
        act = [p for p in members if not src.is_site_member(p)]
        site = [p for p in members if src.is_site_member(p)]
        refs = [f"cctsshp:{local(p)}" for p in act]
        if site:
            refs.append(f"cctsshp:{name}-site")
        out += "    sh:property " + " ,\n        ".join(refs) + " "
    if constraints:
        out += f";\n    sh:node cctsshp:{name}-constraints "
    out += ".\n"
    if not review:
        site = [p for p in members if src.is_site_member(p)]
        if site:
            out += f'''
cctsshp:{name}-site a sh:PropertyShape ;
    sh:path ccts:site ;
    sh:node cctsshp:{name}-site-complete ;
    sh:minCount 1 ; sh:maxCount 1 ;
    sh:message "The site must carry every site member of ccts-ic:{name}."@en .

cctsshp:{name}-site-complete a sh:NodeShape ;
    rdfs:comment "The site members of ccts-ic:{name}, on the site's node."@en ;
    sh:property {" , ".join(f"cctsshp:{local(p)}" for p in site)} .
'''
    return out


def approved_query(src, corpus):
    name = local(corpus)
    values = " ".join(qname(p) for p in src.members(corpus))
    return f'''
cctsshp:{name}-approved a iiplat:SparqlAskQuery ;
    rdfs:comment "The review step producing ccts-ic:{name} is complete: for every member predicate, the latest review statement about the subject — carried by a corpus deliverable of a review task (iibount:CorpusDeliverable, dcterms:hasPart) registered on its bounty's contract (iibount:submissionRecord) and ordered by the registration's consensus timestamp — is true and motivated. A false judgement leaves the step open until the owner has addressed it and a fresh review finds all true."@en ;
    iiplat:askQuery """
        PREFIX rdf:     <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
        PREFIX dcterms: <http://purl.org/dc/terms/>
        PREFIX hgo:     <https://hashgraphontology.xyz/core/>
        PREFIX iiplat:  <https://independentimpact.org/ns/vocab/>
        PREFIX iibount: <https://independentimpact.org/ns/vocab/bounties/>
        PREFIX ccts:    <https://independentimpact.org/standards/ccts/>
        ASK {{
          FILTER NOT EXISTS {{
            VALUES ?predicate {{ {values} }}
            FILTER NOT EXISTS {{
              ?delivery a iibount:CorpusDeliverable ;
                        iibount:submissionRecord ?record ;
                        dcterms:hasPart ?statement .
              ?record hgo:hasConsensusTimestamp ?registered .
              ?statement a rdf:Statement ;
                         rdf:subject $this ;
                         rdf:predicate ?predicate ;
                         rdf:object true ;
                         iiplat:motivation ?motivation .
              FILTER (STRLEN(STR(?motivation)) > 0)
              FILTER NOT EXISTS {{
                ?laterDelivery a iibount:CorpusDeliverable ;
                               iibount:submissionRecord ?laterRecord ;
                               dcterms:hasPart ?later .
                ?laterRecord hgo:hasConsensusTimestamp ?laterRegistered .
                ?later a rdf:Statement ;
                       rdf:subject $this ;
                       rdf:predicate ?predicate .
                FILTER (STR(?laterRegistered) > STR(?registered))
              }}
            }}
          }}
        }}
    """ .
'''


def generate():
    src = Sources()
    out = [header()]
    core_members, review_members, claim_members = [], [], []
    seen = set()
    for corpus in src.corpora():
        review = src.is_review(corpus)
        claim = src.answer_type(corpus) == CLAIMONT.Claim
        for p in src.members(corpus):
            if p in seen:
                continue
            seen.add(p)
            (review_members if review else core_members).append(p)
            if claim:
                claim_members.append(p)
    core_members.sort(key=local)
    review_members.sort(key=local)

    out.append(section("Dereified wrappers — core members, one sh:PropertyShape per property"))
    for p in core_members:
        out.append(dereified_wrapper(src, p))
    out.append(section("Reified wrappers — the answer as submitted: an rdf:Statement (design, review) or a claimont:Claim (implementation, monitoring)"))
    for p in core_members:
        out.append(claim_wrapper(src, p) if p in claim_members else statement_wrapper(src, p, review=False))
    for p in review_members:
        out.append(statement_wrapper(src, p, review=True))
    out.append(section("Answered constraints — one per review member"))
    for p in review_members:
        out.append(answered_constraint(src, p))
    out.append(section("Corpus completeness shapes — iiplat:corpusShape of each corpus"))
    for corpus in src.corpora():
        out.append(complete_shape(src, corpus))
    out.append(section("Review step completion tests — the latest judgement on every member is true"))
    for corpus in src.corpora():
        if src.is_review(corpus):
            out.append(approved_query(src, corpus))
    return "".join(out)


def main():
    rendered = generate()
    if "--check" in sys.argv[1:]:
        current = OUTPUT.read_text(encoding="utf-8") if OUTPUT.exists() else ""
        if current != rendered:
            sys.stderr.write(f"{OUTPUT.relative_to(REPO_ROOT)} is stale; rerun tooling/generate_shapes.py\n")
            sys.exit(1)
        return
    OUTPUT.write_text(rendered, encoding="utf-8", newline="\n")
    print(f"wrote {OUTPUT.relative_to(REPO_ROOT)}")


if __name__ == "__main__":
    main()

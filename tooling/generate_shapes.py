#!/usr/bin/env python3
"""Generate informationCorpora/corpus-shapes.ttl — the derived half of CCTS's
data requirements — from the authored sources:

- ontology/ccts-ontology.ttl            the properties (domains, ranges);
- informationCorpora/information-corpora.ttl
                                        the corpora: members, subject class,
                                        answer form (iiplat:answerType);
- actions/actions.ttl                   the information actions: which
                                        review-value action reviews which
                                        property under which review
                                        predicate, motivated by which finding
                                        (iiplat:ReviewValue, iiplat:forProperty,
                                        iiplat:reviewPredicate,
                                        iiplat:motivateWith); which supporting
                                        action a claim's action names
                                        (iiplat:supportWith) and which
                                        provide-resource actions it comprises
                                        (iiplat:comprisesAction), each naming
                                        the resource's shape
                                        (iiplat:outputValidityTest);
- informationCorpora/property-value-shapes.ttl
                                        one value shape per member
                                        (<local>-value), the resource shapes
                                        (cctsshp:Photograph,
                                        cctsshp:DisposalReceipt),
                                        cctsshp:review-finding-value for every
                                        -reviewFinding property and the
                                        outcome value shape of each review
                                        predicate;
- informationCorpora/corpus-constraints.ttl
                                        optional <Corpus>-constraints shapes.

For every corpus member it emits, in the cctsshp: namespace (<local> being
the member's local name — or <Corpus>-<local> for a corpus that has a value
shape of its own for the member, <Corpus>-<local>-value, where what CCTS
requires of a member two corpora share differs between them: the impact
corpora of the two activity types both list impactont's properties, and the
delta is a count of trees for one and an area for the other; which type's
actions are a corpus's is told by their iiplat:forSubjectClass, the corpus's
own; 2026-12-21):

  <local>              the dereified wrapper: a sh:PropertyShape whose sh:path
                       is the property and whose value must conform to the
                       value shape — exactly one value. Applied to the subject
                       (or, for a site corpus, to the site the activity acts
                       on) once the projector has unwrapped the owner's
                       statements. Core members only.
  <local>-statement    the reified wrapper of an rdf:Statement answer: the node
                       the agent submits — rdf:subject an IRI, rdf:predicate the
                       property, rdf:object conforming to the value shape. For
                       a design value, and for a reviewer's finding (whose
                       rdf:subject is the statement reviewed).
  <local>-claim        the reified wrapper of a claimont:Claim answer: as above
                       (a Claim is an rdf:Statement, reified with rdf:subject /
                       rdf:predicate / rdf:object), building on the platform's
                       iishape:ClaimSupported (a claimant, at least one
                       support), plus claimont:isSupportedBy holding the
                       resources the claim cites as its evidence (2026-12-27;
                       until then statements about the claim): one per
                       provide-resource action the claim's supporting action
                       comprises at least (iiplat:supportWith →
                       iiplat:comprisesAction; a claim may cite several
                       photographs), each conforming to its action's
                       resource shape (iiplat:outputValidityTest — a
                       photograph's node shape, a receipt's): named outright
                       (sh:node) where the claim cites one kind, and, where
                       it cites several, as the alternatives (sh:or) with
                       one SPARQL constraint per kind, <local>-claim-cites-
                       <action>, since SHACL Core cannot say "one of each"
                       without qualified shapes.

and for every reviewed property (every iiplat:ReviewValue action):

  <core>-review        the shape of a review of the property's value, the
                       iiplat:outputValidityTest of the review-value action
                       (actions/actions.ttl): an iiplat:Review whose
                       rdf:subject is an IRI (the statement reviewed), whose
                       rdf:predicate is the action's review predicate, whose
                       rdf:object conforms to that predicate's outcome value
                       shape, and whose one iiplat:motivation conforms to the
                       finding's -statement wrapper.
  <core>-reviewed      a sh:SPARQLConstraint on the activity: the owner's
                       latest statement (or claim) of the property for the
                       activity — or for the site it acts on, reached through
                       iiplat:impacts — has a registered review under the
                       predicate that names a finding. (A SHACL property
                       path can only be anonymous when it is not a plain
                       predicate, and an anonymous node cannot live in a named
                       graph, so what reaches through the reviewed statement is
                       written as SPARQL.)

and for every corpus:

  <Corpus>-complete    the corpus completeness shape (iiplat:corpusShape): the
                       subject is of the corpus's class and every member is
                       answered — through the dereified wrappers for a core
                       corpus, through the -reviewed constraints for a review
                       corpus — and, where authored, <Corpus>-constraints
                       hold. An impact corpus (iiplat:ImpactInformationCorpus,
                       subject class impact:Impact) builds on the platform's
                       iishape:ImpactComplete besides (ii-backend
                       platform-shapes.ttl), as the platform requires of one.
                       A SITE corpus — one whose subject class is a site
                       class (ccts:PlantingSite, ccts:CleanUpSite): the site
                       is a thing of its own, impact:Thing, with no workflows
                       of its own, and its corpus is compiled in a step of
                       the ACTIVITY's registration workflow (2026-12-23;
                       ii-backend TS-0003 "Things") — is evaluated for the
                       activity, the run's subject, and reaches the site
                       through <Corpus>-site: a sh:PropertyShape on
                       iiplat:impacts holding the one site to the corpus's
                       class and (for a core corpus) to <Corpus>-site-
                       complete, the site members' wrappers; its -reviewed
                       constraints and -approved query bind the site the
                       same way ($this iiplat:impacts ?about).
  <Corpus>-approved    for a review corpus: the SPARQL ASK test a review step
                       names as its completion test — for every reviewed
                       property, the owner's latest statement has a latest
                       registered review (by the submission record's consensus
                       timestamp, TS-0003 "What the completion test reads")
                       whose outcome is the accepted one and which names a
                       finding.
  <Corpus>-approved-of-provenance
                       for a review corpus whose subject is an activity: the
                       same test asked of the activity an impact is the impact
                       of ($this impact:hasProvenance ?activity) — what a step
                       of a workflow run for an impact names as its readiness
                       test when it requires the activity's review to have
                       been accepted (the monitoring step: the design is
                       validated); for a site corpus, asked of the site the
                       impact is a change in ($this impact:isStateDeltaOf
                       ?about). Emitted on demand: for the corpora whose
                       variant a step of workflows/*/*-process.ttl names,
                       since a test nothing names is not a test.

Every node carries an explicit IRI: Fluree accepts no anonymous node in a
named graph (ii-backend TS-0024 Addendum A, finding 6a). The output must
never be hand-edited; rerunning the generator on a clean tree is a no-op
(asserted by tests/test_corpus_shapes.py, --check)."""

import sys
import re
from pathlib import Path

from rdflib import Graph, Namespace, RDF, RDFS

REPO_ROOT = Path(__file__).resolve().parent.parent
ONTOLOGY = REPO_ROOT / "ontology" / "ccts-ontology.ttl"
CORPORA = REPO_ROOT / "informationCorpora" / "information-corpora.ttl"
ACTIONS = REPO_ROOT / "actions" / "actions.ttl"
VALUE_SHAPES = REPO_ROOT / "informationCorpora" / "property-value-shapes.ttl"
CONSTRAINTS = REPO_ROOT / "informationCorpora" / "corpus-constraints.ttl"
PROCESS_GRAPHS = sorted((REPO_ROOT / "workflows").glob("*/*-process.ttl"))
OUTPUT = REPO_ROOT / "informationCorpora" / "corpus-shapes.ttl"

CCTS = Namespace("https://independentimpact.org/standards/ccts/")
CCTS_CS = Namespace("https://independentimpact.org/standards/ccts/concepts/")
CCTS_IC = Namespace(
    "https://independentimpact.org/standards/ccts/informationCorpora/")
CCTS_ACT = Namespace("https://independentimpact.org/standards/ccts/actions/")
CCTSSHP = Namespace("https://independentimpact.org/ns/shapes/standards/ccts/")
IIPLAT = Namespace("https://independentimpact.org/ns/vocab/")
IIBOUNT = Namespace("https://independentimpact.org/ns/vocab/bounties/")
IISHAPE = Namespace("https://independentimpact.org/ns/shapes/")
IMPACT = Namespace("http://w3id.org/impactont#")
CLAIMONT = Namespace("http://w3id.org/claimont#")
DCTERMS = Namespace("http://purl.org/dc/terms/")
SH = Namespace("http://www.w3.org/ns/shacl#")
XSD = Namespace("http://www.w3.org/2001/XMLSchema#")

PREFIXES = {
    "ccts": str(CCTS), "ccts-cs": str(CCTS_CS), "ccts-ic": str(CCTS_IC), "ccts-act": str(CCTS_ACT),
    "cctsshp": str(CCTSSHP), "claimont": str(CLAIMONT), "dcterms": str(DCTERMS),
    "hgo": "https://hashgraphontology.xyz/core/", "iibount": str(IIBOUNT),
    "iiplat": str(IIPLAT), "iishape": str(IISHAPE), "impact": str(IMPACT),
    "owl": "http://www.w3.org/2002/07/owl#", "rdf": str(RDF),
    "rdfs": str(RDFS), "sh": str(SH), "time": "http://www.w3.org/2006/time#", "xsd": str(XSD),
}
SITE_CLASSES = {CCTS.Site, CCTS.PlantingSite, CCTS.CleanUpSite}
# The accepted outcome of each review predicate: what a review step's
# completion test asks of every latest review (glossary/ccts-glossary.ttl).
ACCEPTED = {
    CCTS.hasValidationReviewOutcome: CCTS_CS.valid,
    CCTS.hasVerificationReviewOutcome: CCTS_CS.verified,
}
# Labels for the members CCTS's ontology does not define: impactont's, on an
# impact corpus, and the platform's iiplat:impacts, on a design corpus (the
# site the activity acts on; 2026-12-23).
IMPACT_LABELS = {
    IMPACT.hasTemporalLocation: "monitoring period",
    IMPACT.hasIndicatorValueDelta: "change in the indicator's value",
    IIPLAT.impacts: "site the activity acts on",
}
# How a statement wrapper's comment names the question it answers. The default
# is "the <label> question", which reads for a noun label ("the title
# question") but not for a label that is a clause; those phrase it here.
QUESTION_PHRASES = {
    IIPLAT.impacts: "the question about the site that the activity acts on",
}


def question_phrase(src, prop):
    return QUESTION_PHRASES.get(prop, f"the {src.label(prop)} question")


SPARQL_PREFIXES = """        PREFIX rdf:      <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
        PREFIX dcterms:  <http://purl.org/dc/terms/>
        PREFIX hgo:      <https://hashgraphontology.xyz/core/>
        PREFIX claimont: <http://w3id.org/claimont#>
        PREFIX iiplat:   <https://independentimpact.org/ns/vocab/>
        PREFIX iibount:  <https://independentimpact.org/ns/vocab/bounties/>
        PREFIX impact:   <http://w3id.org/impactont#>
        PREFIX ccts:     <https://independentimpact.org/standards/ccts/>
        PREFIX ccts-cs:  <https://independentimpact.org/standards/ccts/concepts/>"""


def qname(iri):
    s = str(iri)
    for prefix, ns in sorted(PREFIXES.items(), key=lambda kv: -len(kv[1])):
        if s.startswith(ns):
            return f"{prefix}:{s[len(ns):]}"
    return f"<{s}>"


def local(iri):
    return str(iri).rsplit("/", 1)[-1].rsplit("#", 1)[-1]


class Review:
    """One reviewed property, as its review-value action says: the core
    property, the review predicate, the finding property that motivates the
    review, and whether the reviewed value is a statement or a claim."""

    def __init__(self, action, core, predicate, finding, claim):
        self.action, self.core, self.predicate, self.finding, self.claim = action, core, predicate, finding, claim


class Sources:
    def __init__(self):
        self.ont = Graph().parse(ONTOLOGY, format="turtle")
        self.cor = Graph().parse(CORPORA, format="turtle")
        self.act = Graph().parse(ACTIONS, format="turtle")
        self.val = Graph().parse(VALUE_SHAPES, format="turtle")
        self.con = Graph().parse(CONSTRAINTS, format="turtle")

    def corpora(self):
        return sorted(self.cor.subjects(RDF.type, IIPLAT.InformationCorpus), key=local)

    def members(self, corpus):
        return list(self.cor.objects(corpus, DCTERMS.hasPart))

    def answer_type(self, corpus):
        return self.cor.value(corpus, IIPLAT.answerType)

    def subject_class(self, corpus):
        return self.cor.value(corpus, IIPLAT.forSubjectClass)

    def is_review(self, corpus):
        return self.answer_type(corpus) == IIPLAT.Review

    def is_impact(self, corpus):
        """Whether the corpus is compiled for an impact (an
        iiplat:ImpactInformationCorpus; subject class impact:Impact)."""
        return (corpus, RDF.type, IIPLAT.ImpactInformationCorpus) in self.cor

    def is_activity_subject(self, corpus):
        """Whether the corpus's subject is an activity — reachable from an
        impact through impact:hasProvenance."""
        return not self.is_impact(corpus)

    def covers(self, action, corpus):
        """Whether the action covers the corpus's subject class: it names
        none (iiplat:forSubjectClass), or names the corpus's own. Two
        corpora may share a member — the impact corpora of the two activity
        types both list impactont's properties — and then the subject class
        is what tells one type's actions from the other's (as on the
        platform, ii-backend TS-0003 "A step requires actions")."""
        named = set(self.act.objects(action, IIPLAT.forSubjectClass))
        return not named or self.subject_class(corpus) in named

    def provide_action(self, prop, corpus=None):
        """The provide-value action for the property that is not a
        supporting action (one named under iiplat:supportWith is for a
        claim, not for the corpus's subject) and, given the corpus, covers
        its subject class; None for none, an error for several."""
        supporting = set(self.act.objects(None, IIPLAT.supportWith))
        found = []
        for action in self.act.subjects(IIPLAT.forProperty, prop):
            if (action, RDF.type, IIPLAT.ProvideValue) in self.act and action not in supporting:
                if corpus is None or self.covers(action, corpus):
                    found.append(action)
        if len(found) > 1:
            raise SystemExit(f"{qname(prop)}: several provide-value actions cover "
                             f"{qname(corpus) if corpus else 'it'}: {', '.join(qname(a) for a in found)}")
        return found[0] if found else None

    def supports(self, prop, corpus=None):
        """The provide-resource actions producing what the property's
        claims cite: those the one supporting action that the property's
        provide-value action (for the corpus) names under iiplat:supportWith
        comprises (iiplat:comprisesAction), sorted. Every claim property's
        action names exactly one supporting action — a provide-value action
        for claimont:isSupportedBy — comprising at least one."""
        action = self.provide_action(prop, corpus)
        if action is None:
            raise SystemExit(
                f"no provide-value action for claim property {qname(prop)} (actions/actions.ttl)")
        supporting = list(self.act.objects(action, IIPLAT.supportWith))
        if len(supporting) != 1:
            raise SystemExit(
                f"{qname(action)} names {len(supporting)} supporting actions (iiplat:supportWith): a claim's action names exactly one")
        if self.act.value(supporting[0], IIPLAT.forProperty) != CLAIMONT.isSupportedBy:
            raise SystemExit(
                f"{qname(supporting[0])} is not for claimont:isSupportedBy: a supporting action states the claim's exhibit list")
        out = list(self.act.objects(supporting[0], IIPLAT.comprisesAction))
        if not out:
            raise SystemExit(
                f"{qname(supporting[0])} comprises no provide-resource action (iiplat:comprisesAction): what a claim may cite is said by the actions that produce it")
        for a in out:
            if (a, RDF.type, IIPLAT.ProvideResource) not in self.act:
                raise SystemExit(f"{qname(a)} is not an iiplat:ProvideResource")
        return sorted(out, key=local)

    def resource_shape(self, action):
        """The shape of what a provide-resource action produces: its
        iiplat:outputValidityTest, which CCTS always names."""
        shape = self.act.value(action, IIPLAT.outputValidityTest)
        if shape is None:
            raise SystemExit(
                f"{qname(action)} names no iiplat:outputValidityTest: the resource's shape")
        return shape

    def is_review_predicate(self, prop):
        return prop in ACCEPTED

    def is_site_member(self, prop):
        return self.ont.value(prop, RDFS.domain) in SITE_CLASSES

    def is_site(self, corpus):
        """Whether the corpus is a site's: its subject class is a site class
        — the thing the activity acts on, reached from the activity through
        iiplat:impacts (2026-12-23)."""
        return self.subject_class(corpus) in SITE_CLASSES

    def claimed(self, prop):
        """Whether the property's values are claimed (a claimont:Claim) rather
        than stated, by the core corpus the property is a member of."""
        for corpus in self.cor.subjects(DCTERMS.hasPart, prop):
            if not self.is_review(corpus):
                return self.answer_type(corpus) == CLAIMONT.Claim
        raise SystemExit(f"{qname(prop)} is a member of no core corpus")

    def reviews(self, corpus):
        """The reviews a review corpus is made of: one per review-value
        action whose review predicate is a member of the corpus and whose
        reviewed property is a member of the corpus the review corpus reviews
        — the actions' finding property being a member of this corpus."""
        members = set(self.members(corpus))
        out = []
        for action in self.act.subjects(RDF.type, IIPLAT.ReviewValue):
            predicate = self.act.value(action, IIPLAT.reviewPredicate)
            motivating = list(self.act.objects(action, IIPLAT.motivateWith))
            if predicate not in members or len(motivating) != 1 or not self.covers(action, corpus):
                continue
            finding = self.act.value(motivating[0], IIPLAT.forProperty)
            if finding not in members:
                continue
            core = self.act.value(action, IIPLAT.forProperty)
            if predicate not in ACCEPTED:
                raise SystemExit(
                    f"{qname(action)}: no accepted outcome is known for {qname(predicate)}")
            out.append(Review(action, core, predicate,
                       finding, self.claimed(core)))
        out.sort(key=lambda r: local(r.core))
        if not out:
            raise SystemExit(
                f"{qname(corpus)}: no review-value action reviews into it (actions/actions.ttl)")
        return out

    def all_reviews(self):
        seen, out = set(), []
        for corpus in self.corpora():
            if self.is_review(corpus):
                for r in self.reviews(corpus):
                    if r.core not in seen:
                        seen.add(r.core)
                        out.append(r)
        out.sort(key=lambda r: local(r.core))
        return out

    def overrides(self, prop, corpus):
        """Whether the corpus has a value shape of its own for the member,
        <Corpus>-<local>-value — where what CCTS requires of a shared
        member differs by corpus (the delta: a count of trees for one
        impact corpus, an area for the other). The corpus's wrappers for the
        member are then named <Corpus>-<local>… (shape_local)."""
        return corpus is not None and (CCTSSHP[f"{local(corpus)}-{local(prop)}-value"], RDF.type, SH.NodeShape) in self.val

    def shape_local(self, prop, corpus=None):
        """The local-name stem of the member's wrappers: <local>, or
        <Corpus>-<local> where the corpus overrides the value shape."""
        return f"{local(corpus)}-{local(prop)}" if self.overrides(prop, corpus) else local(prop)

    def value_shape(self, prop, corpus=None):
        if self.overrides(prop, corpus):
            return CCTSSHP[f"{local(corpus)}-{local(prop)}-value"]
        candidate = CCTSSHP[f"{local(prop)}-value"]
        if (candidate, RDF.type, SH.NodeShape) in self.val:
            return candidate
        if local(prop).endswith("-reviewFinding"):
            return CCTSSHP["review-finding-value"]
        raise SystemExit(
            f"no value shape for {prop}: define {qname(candidate)} in {VALUE_SHAPES.name}")

    def named_of_provenance(self):
        """The review corpora whose -approved-of-provenance variant a step
        names (iiplat:readinessTest or iiplat:completionTest), read off the
        process graphs."""
        named = set()
        for path in PROCESS_GRAPHS:
            g = Graph().parse(path, format="turtle")
            for predicate in (IIPLAT.readinessTest, IIPLAT.completionTest, IIPLAT.applicabilityTest):
                for test in g.objects(None, predicate):
                    name = local(test)
                    if name.endswith("-approved-of-provenance"):
                        named.add(
                            CCTS_IC[name[: -len("-approved-of-provenance")]])
        return named

    def constraints_shape(self, corpus):
        candidate = CCTSSHP[f"{local(corpus)}-constraints"]
        return candidate if (candidate, RDF.type, SH.NodeShape) in self.con else None

    def shape_label(self, shape):
        """What a resource shape describes, as a noun phrase: its local name
        split at the capitals — cctsshp:DisposalReceipt → "disposal
        receipt"."""
        return re.sub(r"(?<!^)(?=[A-Z])", " ", local(shape)).lower()

    def label(self, iri):
        value = self.ont.value(
            iri, RDFS.label) or self.cor.value(iri, RDFS.label)
        if value is None:
            # A member that is not CCTS's — impactont's — is labelled here.
            value = IMPACT_LABELS.get(iri)
        return str(value) if value is not None else local(iri)


def header():
    lines = [f"@prefix {p + ':':<9} <{ns}> ." for p, ns in PREFIXES.items()]
    lines.append("")
    lines.append('''cctsshp:CorpusShapes a owl:Ontology ;
    dcterms:license <https://www.apache.org/licenses/LICENSE-2.0> ;
    owl:versionInfo "0.4.0" ;
    dcterms:title "Community Contribution Test Standard — Corpus Shapes (generated)"@en ;
    dcterms:description "The derived half of CCTS's data requirements, generated by tooling/generate_shapes.py from the ontology, the information corpora, the information actions, the property value shapes and the corpus constraints. Do not hand-edit. For every corpus member: the dereified wrapper (<local>, a sh:PropertyShape whose sh:path is the property) and the reified wrapper of the answer as submitted (<local>-statement or <local>-claim); for every reviewed property: the shape of a review of it (<core>-review, the review-value action's iiplat:outputValidityTest) and the -reviewed constraint; for every corpus: the completeness shape named by the corpus's iiplat:corpusShape (<Corpus>-complete) and, for a review corpus, the SPARQL ASK test its review step names as its completion test (<Corpus>-approved). Every node carries an explicit IRI."@en ;
    owl:imports <https://independentimpact.org/standards/ccts/> ,
        <https://independentimpact.org/standards/ccts/informationCorpora/> ,
        <https://independentimpact.org/standards/ccts/actions/> ,
        cctsshp:PropertyValueShapes , cctsshp:CorpusConstraints .
''')
    return "\n".join(lines)


def section(title):
    rule = "# " + "-" * 75
    return f"\n{rule}\n# {title}\n{rule}\n"


def dereified_wrapper(src, prop, corpus=None):
    l = src.shape_local(prop, corpus)
    return f'''
cctsshp:{l} a sh:PropertyShape ;
    sh:path {qname(prop)} ;
    sh:node cctsshp:{local(src.value_shape(prop, corpus))} ;
    sh:minCount 1 ;
    sh:maxCount 1 ;
    sh:message "Exactly one {src.label(prop)} must be stated and conform to its value shape."@en .
'''


def statement_wrapper(src, prop, finding, corpus=None):
    l = src.shape_local(prop, corpus)
    comment = (f"An rdf:Statement stating the reviewer's {src.label(prop)}, about the statement reviewed."
               if finding else f"An rdf:Statement answering {question_phrase(src, prop)}.")
    return f'''
cctsshp:{l}-statement a sh:NodeShape ;
    rdfs:comment "{comment}"@en ;
    sh:class rdf:Statement ;
    sh:property cctsshp:{l}-statement-subject , cctsshp:{l}-statement-predicate , cctsshp:{l}-statement-object .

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
    sh:node cctsshp:{local(src.value_shape(prop, corpus))} ;
    sh:minCount 1 ; sh:maxCount 1 .
'''


def claim_wrapper(src, prop, corpus=None):
    return supported_claim_wrapper(src, prop, src.supports(prop, corpus), corpus)


def single_support_claim_wrapper(src, prop, action, corpus=None):
    l, n = src.shape_local(prop, corpus), local(action)
    shape = src.resource_shape(action)
    return f'''
cctsshp:{l}-claim a sh:NodeShape ;
    rdfs:comment "A claimont:Claim answering {question_phrase(src, prop)}, citing as its evidence (claimont:isSupportedBy) at least one {src.shape_label(shape)} — the output of the provide-resource action that the claim's supporting action comprises (iiplat:supportWith, iiplat:comprisesAction) — each a node conforming to {qname(shape)}."@en ;
    sh:class claimont:Claim ;
    sh:node iishape:ClaimSupported ;
    sh:property cctsshp:{l}-claim-subject , cctsshp:{l}-claim-predicate , cctsshp:{l}-claim-object , cctsshp:{l}-claim-support .

cctsshp:{l}-claim-subject a sh:PropertyShape ;
    sh:path rdf:subject ;
    sh:nodeKind sh:IRI ;
    sh:minCount 1 ; sh:maxCount 1 .

cctsshp:{l}-claim-predicate a sh:PropertyShape ;
    sh:path rdf:predicate ;
    sh:hasValue {qname(prop)} ;
    sh:minCount 1 ; sh:maxCount 1 .

cctsshp:{l}-claim-object a sh:PropertyShape ;
    sh:path rdf:object ;
    sh:node cctsshp:{local(src.value_shape(prop, corpus))} ;
    sh:minCount 1 ; sh:maxCount 1 .

cctsshp:{l}-claim-support a sh:PropertyShape ;
    sh:path claimont:isSupportedBy ;
    sh:nodeKind sh:IRI ;
    sh:node {qname(shape)} ;
    sh:minCount 1 ;
    sh:message "The claim must cite at least one {src.shape_label(shape)}, each a node conforming to {qname(shape)}."@en .
'''


def supported_claim_wrapper(src, prop, actions, corpus=None):
    """The claim wrapper of a property whose claims cite evidence:
    claimont:isSupportedBy holds the resources cited, at least one per
    provide-resource action the claim's supporting action comprises, each
    conforming to its action's resource shape. SHACL Core without qualified
    value shapes cannot say "one of each", so where a claim cites several
    kinds the property shape holds every citation to the alternatives
    (sh:or) and the minimum count, and one SPARQL constraint per kind asks
    for a citation conforming to that kind's class (the action's
    iiplat:expectedOutputType). Where the claim cites one kind — every
    claim today — the property shape names that kind's shape outright."""
    l = src.shape_local(prop, corpus)
    if len(actions) == 1:
        return single_support_claim_wrapper(src, prop, actions[0], corpus)
    shapes = [src.resource_shape(a) for a in actions]
    names = [local(sh) for sh in shapes]
    cells = []
    for i, shape in enumerate(shapes):
        cell = f"cctsshp:{l}-claim-support-or" + ("" if i == 0 else f"-{i}")
        rest = "rdf:nil" if i == len(
            shapes) - 1 else f"cctsshp:{l}-claim-support-or-{i + 1}"
        cells.append(f"{cell} rdf:first {qname(shape)} ; rdf:rest {rest} .")
    or_cells = "\n".join(cells)
    sparql = "".join(f'''
cctsshp:{l}-claim-cites-{n} a sh:SPARQLConstraint ;
    sh:message "The claim cites no {src.shape_label(src.resource_shape(a))} ({qname(src.act.value(a, IIPLAT.expectedOutputType))})."@en ;
    sh:select """
{SPARQL_PREFIXES}
        SELECT $this WHERE {{
          FILTER NOT EXISTS {{
            $this claimont:isSupportedBy ?resource .
            ?resource a {qname(src.act.value(a, IIPLAT.expectedOutputType))} .
          }}
        }}
    """ .
''' for n, a in zip(names, actions))
    return f'''
cctsshp:{l}-claim a sh:NodeShape ;
    rdfs:comment "A claimont:Claim answering {question_phrase(src, prop)}, citing as its evidence (claimont:isSupportedBy) at least one of each: {", ".join(f"a {src.shape_label(sh)} ({qname(sh)})" for sh in shapes)} — the outputs of the provide-resource actions the claim's supporting action comprises (iiplat:supportWith, iiplat:comprisesAction), each a node conforming to its kind's shape."@en ;
    sh:class claimont:Claim ;
    sh:node iishape:ClaimSupported ;
    sh:property cctsshp:{l}-claim-subject , cctsshp:{l}-claim-predicate , cctsshp:{l}-claim-object , cctsshp:{l}-claim-support ;
    sh:sparql {" , ".join(f"cctsshp:{l}-claim-cites-{n}" for n in names)} .

cctsshp:{l}-claim-subject a sh:PropertyShape ;
    sh:path rdf:subject ;
    sh:nodeKind sh:IRI ;
    sh:minCount 1 ; sh:maxCount 1 .

cctsshp:{l}-claim-predicate a sh:PropertyShape ;
    sh:path rdf:predicate ;
    sh:hasValue {qname(prop)} ;
    sh:minCount 1 ; sh:maxCount 1 .

cctsshp:{l}-claim-object a sh:PropertyShape ;
    sh:path rdf:object ;
    sh:node cctsshp:{local(src.value_shape(prop, corpus))} ;
    sh:minCount 1 ; sh:maxCount 1 .

cctsshp:{l}-claim-support a sh:PropertyShape ;
    sh:path claimont:isSupportedBy ;
    sh:nodeKind sh:IRI ;
    sh:or cctsshp:{l}-claim-support-or ;
    sh:minCount {len(actions)} ;
    sh:message "The claim must cite at least one resource of each of its {len(actions)} kinds, each conforming to its kind's shape."@en .
{or_cells}
{sparql}'''


def review_shape(src, r):
    c = local(r.core)
    reviewed = "claim" if r.claim else "statement"
    return f'''
cctsshp:{c}-review a sh:NodeShape ;
    rdfs:comment "A review of the {src.label(r.core)}: an iiplat:Review of the owner's {reviewed} under {qname(r.predicate)}, motivated by the reviewer's {src.label(r.finding)}. The iiplat:outputValidityTest of {qname(r.action)}."@en ;
    sh:class iiplat:Review ;
    sh:property cctsshp:{c}-review-subject , cctsshp:{c}-review-predicate , cctsshp:{c}-review-object , cctsshp:{c}-review-motivation .

cctsshp:{c}-review-subject a sh:PropertyShape ;
    sh:path rdf:subject ;
    sh:nodeKind sh:IRI ;
    sh:minCount 1 ; sh:maxCount 1 ;
    sh:message "A review names the one {reviewed} it reviews."@en .

cctsshp:{c}-review-predicate a sh:PropertyShape ;
    sh:path rdf:predicate ;
    sh:hasValue {qname(r.predicate)} ;
    sh:minCount 1 ; sh:maxCount 1 .

cctsshp:{c}-review-object a sh:PropertyShape ;
    sh:path rdf:object ;
    sh:node cctsshp:{local(r.predicate)}-value ;
    sh:minCount 1 ; sh:maxCount 1 .

cctsshp:{c}-review-motivation a sh:PropertyShape ;
    sh:path iiplat:motivation ;
    sh:node cctsshp:{local(r.finding)}-statement ;
    sh:minCount 1 ; sh:maxCount 1 ;
    sh:message "A review of the {src.label(r.core)} is motivated by exactly one {src.label(r.finding)}."@en .
'''


def about_pattern(src, prop, via_provenance=False):
    """The pattern binding ?about to the node the property's value is stated
    on: the subject itself — the activity, or the impact for an impact
    corpus's member — or, for a site member, the site the activity acts on
    (iiplat:impacts; the site a thing of its own, 2026-12-23); or, with
    via_provenance, the activity an impact is the impact of, or the site
    the impact is a change in (impact:isStateDeltaOf), for a test asked of
    an impact about its provenance."""
    if via_provenance:
        if src.is_site_member(prop):
            return "$this impact:isStateDeltaOf ?about ."
        return "$this impact:hasProvenance ?activity .\n              BIND (?activity AS ?about)"
    if src.is_site_member(prop):
        return "$this iiplat:impacts ?about ."
    return "BIND ($this AS ?about)"


def latest_reviewed_pattern(r):
    """The owner's latest statement or claim of the reviewed property about
    ?about, as ?reviewed — latest by the consensus timestamp of the message
    that wrote it (its node-level dcterms:source, TS-0005 step 3). The
    timestamps are compared as strings, never as numbers: the platform
    writes them with nine zero-padded digits of nanoseconds, which makes
    string order chronological and keeps the precision a numeric cast
    would lose (ii-backend TS-0001 "Registration time")."""
    if r.claim:
        head = f"a claimont:Claim ; rdf:subject ?about ; rdf:predicate {qname(r.core)}"
    else:
        head = f"a rdf:Statement ; rdf:subject ?about ; rdf:predicate {qname(r.core)}"
    return f'''?reviewed {head} ;
                      dcterms:source/hgo:hasConsensusTimestamp ?stated .
            FILTER NOT EXISTS {{
              ?laterStated {head} ;
                           dcterms:source/hgo:hasConsensusTimestamp ?later .
              FILTER (STR(?later) > STR(?stated))
            }}'''


def latest_review_pattern(r, indent):
    """The latest registered review of ?reviewed under the predicate, as
    ?review with its ?outcome — latest by its submission record's consensus
    timestamp, compared as a string (ii-backend TS-0001 "Registration
    time"). A tie is no latest: where another review of the statement is
    registered at the same timestamp, neither is the latest and the
    statement stays unapproved, so two reviews that contradict each other
    can never pass on the strength of the one that says valid."""
    pad = " " * indent
    return (f'''?review a iiplat:Review ;
{pad}        rdf:subject ?reviewed ;
{pad}        rdf:predicate {qname(r.predicate)} ;
{pad}        rdf:object ?outcome ;
{pad}        iibount:submissionRecord ?record .
{pad}?record hgo:hasConsensusTimestamp ?registered .
{pad}FILTER NOT EXISTS {{
{pad}  ?laterReview a iiplat:Review ;
{pad}               rdf:subject ?reviewed ;
{pad}               rdf:predicate {qname(r.predicate)} ;
{pad}               iibount:submissionRecord ?laterRecord .
{pad}  ?laterRecord hgo:hasConsensusTimestamp ?laterRegistered .
{pad}  FILTER (?laterReview != ?review && STR(?laterRegistered) >= STR(?registered))
{pad}}}''')


def reviewed_constraint(src, r):
    c = local(r.core)
    return f'''
cctsshp:{c}-reviewed a sh:SPARQLConstraint ;
    sh:message "The owner's latest {src.label(r.core)} has no registered review under {qname(r.predicate)} naming a finding."@en ;
    sh:select """
{SPARQL_PREFIXES}
        SELECT $this WHERE {{
          {about_pattern(src, r.core)}
          {latest_reviewed_pattern(r)}
          FILTER NOT EXISTS {{
            ?review a iiplat:Review ;
                    rdf:subject ?reviewed ;
                    rdf:predicate {qname(r.predicate)} ;
                    iibount:submissionRecord ?record ;
                    iiplat:motivation ?finding .
            ?finding rdf:subject ?reviewed ;
                     rdf:predicate {qname(r.finding)} .
          }}
        }}
    """ .
'''


def complete_shape(src, corpus):
    name = local(corpus)
    cls = src.subject_class(corpus)
    review = src.is_review(corpus)
    site_corpus = src.is_site(corpus)
    members = src.members(corpus)
    constraints = src.constraints_shape(corpus)
    tail = " and the corpus's constraints hold" if constraints else ""
    what = ("every statement of the corpus it reviews has a registered review naming a finding"
            if review else f"every member of ccts-ic:{name} is answered")
    if src.is_impact(corpus) and not review:
        what += " and the impact is complete as the platform requires (iishape:ImpactComplete)"
    if site_corpus:
        # The site's corpus is compiled in the activity's run: the focus
        # node is the activity, and the site is reached through
        # iiplat:impacts (ii-backend TS-0003 "Things").
        head = (f"{src.label(corpus)} is complete for the site the subject acts on "
                f"(iiplat:impacts, one {qname(cls)}): {what}{tail}.")
        out = f'''
cctsshp:{name}-complete a sh:NodeShape ;
    rdfs:comment "{head}"@en ;
'''
    else:
        out = f'''
cctsshp:{name}-complete a sh:NodeShape ;
    rdfs:comment "{src.label(corpus)} is complete for the subject: {what}{tail}."@en ;
    sh:class {qname(cls)} ;
'''
    if review:
        refs = [
            f"cctsshp:{local(r.core)}-reviewed" for r in src.reviews(corpus)]
        out += "    sh:sparql " + " ,\n        ".join(refs) + " "
        if site_corpus:
            out += f";\n    sh:property cctsshp:{name}-site "
    else:
        act = [p for p in members if not src.is_site_member(p)]
        site = [p for p in members if src.is_site_member(p)]
        refs = [f"cctsshp:{src.shape_local(p, corpus)}" for p in act]
        if site:
            refs.append(f"cctsshp:{name}-site")
        out += "    sh:property " + " ,\n        ".join(refs) + " "
    nodes = []
    if src.is_impact(corpus) and not review:
        nodes.append("iishape:ImpactComplete")
    if constraints:
        nodes.append(f"cctsshp:{name}-constraints")
    if nodes:
        out += ";\n    sh:node " + " , ".join(nodes) + " "
    out += ".\n"
    site = [p for p in members if src.is_site_member(p)]
    site_class = qname(cls) if site_corpus else "ccts:Site"
    if review and site_corpus:
        out += f'''
cctsshp:{name}-site a sh:PropertyShape ;
    sh:path iiplat:impacts ;
    sh:nodeKind sh:IRI ;
    sh:class {site_class} ;
    sh:minCount 1 ; sh:maxCount 1 ;
    sh:message "The subject acts on exactly one {site_class}, the site ccts-ic:{name} reviews."@en .
'''
    elif not review and site:
        out += f'''
cctsshp:{name}-site a sh:PropertyShape ;
    sh:path iiplat:impacts ;
    sh:nodeKind sh:IRI ;
    sh:class {site_class} ;
    sh:node cctsshp:{name}-site-complete ;
    sh:minCount 1 ; sh:maxCount 1 ;
    sh:message "The subject acts on exactly one {site_class}, which must carry every site member of ccts-ic:{name}."@en .

cctsshp:{name}-site-complete a sh:NodeShape ;
    rdfs:comment "The site members of ccts-ic:{name}, on the site's node."@en ;
    sh:property {" , ".join(f"cctsshp:{src.shape_local(p, corpus)}" for p in site)} .
'''
    return out


def approved_query(src, corpus, via_provenance=False):
    name = local(corpus)
    reviews = src.reviews(corpus)
    predicates = sorted({qname(r.predicate) for r in reviews})
    accepted = sorted({qname(ACCEPTED[r.predicate]) for r in reviews})
    groups = []
    for r in reviews:
        groups.append(f'''            {{
              {about_pattern(src, r.core, via_provenance)}
              {latest_reviewed_pattern(r).replace(chr(10), chr(10) + "  ")}
              FILTER NOT EXISTS {{
                {latest_review_pattern(r, 16)}
                ?review iiplat:motivation ?finding .
                ?finding rdf:subject ?reviewed ;
                         rdf:predicate {qname(r.finding)} .
                FILTER (?outcome = {qname(ACCEPTED[r.predicate])})
              }}
            }}''')
    body = "\n            UNION\n".join(groups)
    if via_provenance:
        of = ("the site the subject is a change in ($this impact:isStateDeltaOf ?about): the readiness test of a step of a workflow run for an impact that requires the site's review"
              if src.is_site(corpus) else
              "the activity the subject is the impact of ($this impact:hasProvenance ?activity): the readiness test of a step of a workflow run for an impact that requires the activity's review")
        return f'''
cctsshp:{name}-approved-of-provenance a iiplat:SparqlAskQuery ;
    rdfs:comment "cctsshp:{name}-approved asked of {of} producing ccts-ic:{name} to have been accepted."@en ;
    iiplat:askQuery """
{SPARQL_PREFIXES}
        ASK {{
          FILTER NOT EXISTS {{
{body}
          }}
        }}
    """ .
'''
    return f'''
cctsshp:{name}-approved a iiplat:SparqlAskQuery ;
    rdfs:comment "The review step producing ccts-ic:{name} is complete: for every reviewed property, the owner's latest statement for the subject has a latest registered review — the deliverable of a review task, registered on its bounty's contract (iibount:submissionRecord) and ordered by the registration's consensus timestamp — under {" / ".join(predicates)} whose outcome is {" / ".join(accepted)} and which names a finding. Any other outcome, a reviewed statement without a review, or two reviews of one statement registered at the same timestamp (a tie is no latest), leaves the step open until the owner has addressed it and a fresh review accepts every statement."@en ;
    iiplat:askQuery """
{SPARQL_PREFIXES}
        ASK {{
          FILTER NOT EXISTS {{
{body}
          }}
        }}
    """ .
'''


def generate():
    src = Sources()
    out = [header()]
    # A core member's wrappers are emitted once per (member, corpus that
    # overrides its value shape) — once in all where none does, after a
    # check that every corpus listing it would derive the same wrapper.
    core, finding_members, seen = [], [], set()
    derived = {}
    for corpus in src.corpora():
        review = src.is_review(corpus)
        claim = src.answer_type(corpus) == CLAIMONT.Claim
        for p in src.members(corpus):
            if src.is_review_predicate(p):
                continue
            if review:
                if p not in seen:
                    seen.add(p)
                    finding_members.append(p)
                continue
            key = (p, corpus if src.overrides(p, corpus) else None)
            text = (dereified_wrapper(src, p, key[1]),
                    claim_wrapper(src, p, corpus) if claim else statement_wrapper(src, p, False, key[1]))
            if key in derived:
                if derived[key] != text:
                    raise SystemExit(f"{qname(p)}: {qname(corpus)} would derive other wrappers than another corpus "
                                     f"listing it; give one of them a value shape of its own (<Corpus>-{local(p)}-value)")
                continue
            derived[key] = text
            seen.add(p)
            core.append(key)
    core.sort(key=lambda k: (local(k[0]), local(k[1]) if k[1] else ""))
    finding_members.sort(key=local)
    reviews = src.all_reviews()

    out.append(
        section("Dereified wrappers — core members, one sh:PropertyShape per property (per corpus, where a corpus has a value shape of its own for the member)"))
    for key in core:
        out.append(derived[key][0])
    out.append(section("Reified wrappers — the answer as submitted: an rdf:Statement (a design value, a reviewer's finding) or a claimont:Claim (implementation, monitoring)"))
    for key in core:
        out.append(derived[key][1])
    for p in finding_members:
        out.append(statement_wrapper(src, p, finding=True))
    out.append(section(
        "Review shapes — one per reviewed property: the review-value action's iiplat:outputValidityTest"))
    for r in reviews:
        out.append(review_shape(src, r))
    out.append(section(
        "Reviewed constraints — one per reviewed property: the owner's latest statement has a registered review naming a finding"))
    for r in reviews:
        out.append(reviewed_constraint(src, r))
    out.append(
        section("Corpus completeness shapes — iiplat:corpusShape of each corpus"))
    for corpus in src.corpora():
        out.append(complete_shape(src, corpus))
    out.append(section(
        "Review step completion tests — the latest review of every reviewed statement carries the accepted outcome"))
    for corpus in src.corpora():
        if src.is_review(corpus):
            out.append(approved_query(src, corpus))
    named = src.named_of_provenance()
    if named:
        out.append(section(
            "The same tests asked of an impact's provenance — readiness tests of the steps of a workflow run for an impact"))
        for corpus in src.corpora():
            if corpus in named:
                if not (src.is_review(corpus) and src.is_activity_subject(corpus)):
                    raise SystemExit(
                        f"{qname(corpus)}: a step names its -approved-of-provenance, but it is not a review corpus of an activity or of a site")
                out.append(approved_query(src, corpus, via_provenance=True))
    return "".join(out)


def main():
    rendered = generate()
    if "--check" in sys.argv[1:]:
        current = OUTPUT.read_text(encoding="utf-8") if OUTPUT.exists() else ""
        if current != rendered:
            sys.stderr.write(
                f"{OUTPUT.relative_to(REPO_ROOT)} is stale; rerun tooling/generate_shapes.py\n")
            sys.exit(1)
        return
    OUTPUT.write_text(rendered, encoding="utf-8", newline="\n")
    print(f"wrote {OUTPUT.relative_to(REPO_ROOT)}")


if __name__ == "__main__":
    main()

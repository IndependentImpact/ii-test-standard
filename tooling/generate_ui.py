#!/usr/bin/env python3
"""Generate the UI projection of CCTS under ui/ — the shape2form bundles and
the workflow YAMLs — from the authored sources:

- informationCorpora/information-corpora.ttl
                                        the corpora: members (in order),
                                        subject class, answer form
                                        (iiplat:answerType);
- instruments/instruments.ttl           the questions: schema:name (the
                                        field's label), schema:text and
                                        skos:note (its help);
- actions/actions.ttl                   the information actions: which form
                                        performs which action, which review
                                        reviews which property under which
                                        predicate, motivated by which finding;
- informationCorpora/property-value-shapes.ttl
                                        one value shape per member and per
                                        support property, the outcome shape
                                        of a review
                                        predicate — the constraints a field
                                        carries;
- ontology/ccts-ontology.ttl, glossary/ccts-glossary.ttl
                                        labels and comments for the fields
                                        that are not questions (outcomes);
- workflows/*/<name>-process.ttl         the workflows: which step produces
                                        which corpus, gated and decided by
                                        which tests, anchored on which bounty;
- ui/option-sources.ttl                 the serve-options registry: which
                                        fields are register-backed, and which
                                        sibling fills each query placeholder.

The projection rule: A FORM IS THE SHAPE OF WHAT THE AGENT SUBMITS.

- A corpus answered by plain statements (iiplat:answerType rdf:Statement —
  the design corpora, and the site corpora) is one form on the subject, the
  projection of the corpus's completeness shape: one field per member, its
  path the property. A statement is nothing but (subject, predicate,
  object), so the UI wraps each field's value as the rdf:Statement the
  owner submits, and the projector unwraps it again (ii-backend TS-0005
  step 4). The site is a thing of its own (2026-12-23; TS-0003 "Things"):
  a design corpus names it under iiplat:impacts — a register-backed
  select over the sites the ledger holds (ui/option-sources.ttl), the
  owner having created the site through the platform's Things group — and
  the site corpus's form is a form on the site, whose statements the
  client publishes through the Things group on the run's branch, the
  subject being the site the activity names rather than the run's subject.
- A corpus answered by claims (claimont:Claim — implementation and
  monitoring) is one form PER PROVIDE-VALUE ACTION, the projection of the
  reified wrapper <local>-claim (informationCorpora/corpus-shapes.ttl): the
  value under rdf:object and, under claimont:isSupportedBy, the evidence
  the claim cites — the resources that the provide-resource actions
  produce which the claim's supporting action comprises
  (iiplat:supportWith → iiplat:comprisesAction; 2026-12-27 — until
  2026-12-21 the implementation claims carried a ccts:Evidence node,
  projected as an evidence subform, and until 2026-12-27 statements about
  the claim, a support statement subform with a predicate choice): one
  subform of the resource's node, entered at least once, as often as
  resources are cited — a photograph (schema:ImageObject and
  dcmitype:Image) or a receipt (schema:DigitalDocument), its IRI the IPFS
  URI the client assigns from the captured image or document; the fields
  are its metadata, the parts of the resource question — the content URL,
  the same URI, and for a photograph where it was taken, a schema:Place
  subform with the geotag's coordinates. The supporting action's own
  statement — the exhibit list, (claim, isSupportedBy, resources) — is
  what the client publishes beside the claim, the resources' nodes inline;
  a resource may be cited by any number of claims. Since a form has one
  field per path, a claim citing several kinds of resource cannot be
  projected (no claim does today). A plain field cannot carry
  citations, so a claim is submitted as a node of its own and gets a form
  of its own; rdf:subject (the activity, or the impact) and
  rdf:predicate (the property) are not fields — the step and the action
  fix them. A claimed value that is a node rather than a literal — the
  members of an impact corpus — is a subform under rdf:object: a composite
  question's parts (impact:comprises) are its fields, an instant part
  (time:hasBeginning, time:hasEnd) a nested instant subform with its one
  time:inXSDDateTimeStamp field; a value shape with property shapes of its
  own (the indicator-value delta's count) is a subform of those fields. The
  classes the platform's shapes fix for such nodes (iishape:, not among the
  sources here) are known by rule (OBJECT_CLASSES); the delta's data:lineage
  stub — a node typed data:DataAction and nothing else, until the Jellyfish
  integration — is no field: the client adds it when it composes the claim.
- A review corpus (iiplat:Review) is one form PER REVIEW-VALUE ACTION, the
  projection of <core>-review: the finding under iiplat:motivation (a subform,
  the finding's -statement wrapper: rdf:object is the finding) and the
  outcome under rdf:object. rdf:subject (the statement reviewed) and
  rdf:predicate (the review predicate) are not fields — the bounty task fixes
  the first, the action the second. One review form is one bounty task.

Every bundle is one corpus: ui/<corpus-slug>-ui-shapes.ttl (structure, in
shape2form's parsed subset — no sh:class, sh:nodeKind, sh:or, sh:hasValue,
sh:qualified*, sh:sparql; sh:hasValue projects to a one-member sh:in),
ui/<corpus-slug>.overlay.json
(presentation: a label and help text for every field, from the instruments;
the widget by rule; the cascade's optionSource bindings from the registry)
and ui/<corpus-slug>-annotations.ttl (the overlay as the ui: graph shape2form
compiles with the structure). Every form, subform and field IRI is in the
ccts-ui: namespace and starts with its corpus's local name, so that the
forms of the corpora that share a question (the common design questions)
stay distinct.

Every workflow is one YAML, ui/workflows/<name>.yaml: its steps in order,
each with its tests, the corpus it produces, who performs it (the subject's
owner, or the seat of the step's bounty) and the forms that perform its
actions. A step that requires provide-resource actions instead of producing
a corpus (the registration workflow's impact-creation steps, 2026-12-27)
lists the actions and their resource questions and has no bundle: the owner
performs it through the platform's Impacts group on the run's branch, the
creation's members being the resource question's parts.

The output must never be hand-edited; rerunning the generator on a clean
tree is a no-op (--check, asserted by tests/test_ui_projection.py)."""

import json
import re
import sys
from pathlib import Path

import yaml
from rdflib import Graph, Namespace, RDF, RDFS, URIRef
from rdflib.collection import Collection
from rdflib.namespace import DCTERMS, SKOS

REPO_ROOT = Path(__file__).resolve().parent.parent
ONTOLOGY = REPO_ROOT / "ontology" / "ccts-ontology.ttl"
GLOSSARY = REPO_ROOT / "glossary" / "ccts-glossary.ttl"
CORPORA = REPO_ROOT / "informationCorpora" / "information-corpora.ttl"
INSTRUMENTS = REPO_ROOT / "instruments" / "instruments.ttl"
ACTIONS = REPO_ROOT / "actions" / "actions.ttl"
VALUE_SHAPES = REPO_ROOT / "informationCorpora" / "property-value-shapes.ttl"
REGISTRY = REPO_ROOT / "ui" / "option-sources.ttl"
UI_DIR = REPO_ROOT / "ui"
WORKFLOWS_DIR = UI_DIR / "workflows"
PROCESS_GRAPHS = {
    "registration": REPO_ROOT / "workflows" / "registration" / "registration-process.ttl",
    "implementation": REPO_ROOT / "workflows" / "implementation" / "implementation-process.ttl",
    "tree-planting-monitoring-verification": REPO_ROOT / "workflows" / "tree-planting-monitoring-verification" / "tree-planting-monitoring-verification-process.ttl",
    "clean-up-monitoring-verification": REPO_ROOT / "workflows" / "clean-up-monitoring-verification" / "clean-up-monitoring-verification-process.ttl",
}
# The sources every form is a projection of, named in each workflow YAML.
CANONICAL_SOURCES = [
    "ontology/ccts-ontology.ttl",
    "glossary/ccts-glossary.ttl",
    "glossary/knowledge-domains.ttl",
    "indicators/indicators.ttl",
    "methodologies/methodologies.ttl",
    "methodologies/applicability-shapes.ttl",
    "informationCorpora/information-corpora.ttl",
    "informationCorpora/property-value-shapes.ttl",
    "informationCorpora/corpus-constraints.ttl",
    "informationCorpora/corpus-shapes.ttl",
    "instruments/instruments.ttl",
    "actions/actions.ttl",
    "workflows/applicability-tests.ttl",
    "workflows/completion-tests.ttl",
]

CCTS = Namespace("https://independentimpact.org/standards/ccts/")
CCTS_CS = Namespace("https://independentimpact.org/standards/ccts/concepts/")
CCTS_IC = Namespace("https://independentimpact.org/standards/ccts/informationCorpora/")
CCTS_INST = Namespace("https://independentimpact.org/standards/ccts/instruments/")
CCTS_ACT = Namespace("https://independentimpact.org/standards/ccts/actions/")
CCTS_WF = Namespace("https://independentimpact.org/standards/ccts/workflows/")
CCTS_UI = Namespace("https://independentimpact.org/standards/ccts/shape2form/")
CCTSSHP = Namespace("https://independentimpact.org/ns/shapes/standards/ccts/")
IIPLAT = Namespace("https://independentimpact.org/ns/vocab/")
IIBOUNT = Namespace("https://independentimpact.org/ns/vocab/bounties/")
CLAIMONT = Namespace("http://w3id.org/claimont#")
IMPACT = Namespace("http://w3id.org/impactont#")
TIME = Namespace("http://www.w3.org/2006/time#")
DATA = Namespace("https://jellyfiiish.xyz/ns/")
SCHEMA = Namespace("https://schema.org/")
DCMITYPE = Namespace("http://purl.org/dc/dcmitype/")
SH = Namespace("http://www.w3.org/ns/shacl#")
UI = Namespace("https://shape2form.dev/vocab/ui#")
XSD = Namespace("http://www.w3.org/2001/XMLSchema#")

PREFIXES = {
    "ccts": str(CCTS), "ccts-cs": str(CCTS_CS), "ccts-ic": str(CCTS_IC),
    "ccts-inst": str(CCTS_INST), "ccts-act": str(CCTS_ACT), "ccts-wf": str(CCTS_WF),
    "ccts-ui": str(CCTS_UI), "cctsshp": str(CCTSSHP), "claimont": str(CLAIMONT),
    "dcterms": str(DCTERMS), "iiplat": str(IIPLAT), "iibount": str(IIBOUNT),
    "impact": str(IMPACT), "time": str(TIME), "data": str(DATA), "dcmitype": str(DCMITYPE),
    "owl": "http://www.w3.org/2002/07/owl#", "rdf": str(RDF), "rdfs": str(RDFS),
    "schema": str(SCHEMA), "sh": str(SH), "xsd": str(XSD),
}
# The prefixes a bundle's Turtle declares (every bundle the same, for
# stable diffs).
BUNDLE_PREFIXES = ["ccts", "ccts-cs", "ccts-ui", "claimont", "dcmitype", "dcterms", "iiplat", "impact", "owl", "rdf",
                   "rdfs", "schema", "sh", "time", "xsd"]
# The classes of the node values an impact corpus's claims carry, fixed by
# the platform's shapes (ii-backend platform-shapes.ttl: iishape:Period,
# iishape:IndicatorValueDelta, iishape:UtcInstant), which are not among
# the sources here: keyed by the member's value shape.
OBJECT_CLASSES = {
    CCTSSHP["hasTemporalLocation-value"]: TIME.ProperInterval,
    CCTSSHP["TreePlantingMonitoring-hasIndicatorValueDelta-value"]: IMPACT.IndicatorValueDelta,
    CCTSSHP["CleanUpMonitoring-hasIndicatorValueDelta-value"]: IMPACT.IndicatorValueDelta,
    # A photograph's node (cctsshp:Photograph — the site's, under its value
    # shape, and a claim's, under the resource shape its provide-resource
    # action names; the classes are authored there, but stated here too,
    # with the others, for one rule), a receipt's, and the place a
    # photograph was taken.
    CCTSSHP["sitePhoto-value"]: (SCHEMA.ImageObject, DCMITYPE.Image),
    CCTSSHP["Photograph"]: (SCHEMA.ImageObject, DCMITYPE.Image),
    CCTSSHP["DisposalReceipt"]: SCHEMA.DigitalDocument,
    CCTSSHP["locationCreated-value"]: SCHEMA.Place,
}
# The value shapes whose literal is a content-addressed artefact, entered
# by capturing an image or a document: a photograph's or a receipt's IPFS URI.
IMAGE_SHAPES = {CCTSSHP["contentUrl-value"]}
# The parts of a composite question whose answer is an instant: a
# time:Instant with one time:inXSDDateTimeStamp.
INSTANT_PARTS = {TIME.hasBeginning, TIME.hasEnd}
# The value constraints shape2form parses, in the order a field states them.
PROJECTED = [SH.datatype, SH["in"], SH.minInclusive, SH.maxInclusive, SH.minExclusive,
             SH.maxExclusive, SH.minLength, SH.maxLength, SH.pattern]
WIDGET_RADIO, WIDGET_SELECT, WIDGET_SUBFORM, WIDGET_IMAGE = (
    str(UI.radio), str(UI.select), str(UI.subform), str(UI.imageCapture))
# At most this many fixed options are offered as radio buttons.
RADIO_MAX = 4


def qname(iri):
    s = str(iri)
    for prefix, ns in sorted(PREFIXES.items(), key=lambda kv: -len(kv[1])):
        if s.startswith(ns):
            return f"{prefix}:{s[len(ns):]}"
    return f"<{s}>"


def local(iri):
    return str(iri).rsplit("/", 1)[-1].rsplit("#", 1)[-1]


def slug(name):
    """TreePlantingDesignValidation -> tree-planting-design-validation."""
    return re.sub(r"(?<!^)(?=[A-Z])", "-", name).lower()


def ttl_str(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def capitalise(s):
    return s[:1].upper() + s[1:]


def text(graph, subject, predicate):
    value = graph.value(subject, predicate)
    return str(value) if value is not None else None


# ---------------------------------------------------------------------------
# Sources
# ---------------------------------------------------------------------------

class Sources:
    def __init__(self):
        self.ont = Graph().parse(ONTOLOGY, format="turtle")
        self.glo = Graph().parse(GLOSSARY, format="turtle")
        self.cor = Graph().parse(CORPORA, format="turtle")
        self.ins = Graph().parse(INSTRUMENTS, format="turtle")
        self.act = Graph().parse(ACTIONS, format="turtle")
        self.val = Graph().parse(VALUE_SHAPES, format="turtle")
        self.reg = Graph().parse(REGISTRY, format="turtle")
        self.registry = self.read_registry()

    # -- corpora --

    def corpora(self):
        return sorted(self.cor.subjects(RDF.type, IIPLAT.InformationCorpus), key=local)

    def members(self, corpus):
        return list(self.cor.objects(corpus, DCTERMS.hasPart))

    def answer_type(self, corpus):
        return self.cor.value(corpus, IIPLAT.answerType)

    def subject_class(self, corpus):
        return self.cor.value(corpus, IIPLAT.forSubjectClass)

    def is_impact(self, corpus):
        """Whether the corpus is compiled for an impact (an
        iiplat:ImpactInformationCorpus; its subject class a subclass of
        impact:Impact — ccts:LivingTreesImpact, ccts:AreaCleanedImpact)."""
        return (corpus, RDF.type, IIPLAT.ImpactInformationCorpus) in self.cor

    def title(self, corpus):
        return text(self.cor, corpus, DCTERMS.title)

    def is_review(self, corpus):
        return self.answer_type(corpus) == IIPLAT.Review

    def is_claimed(self, corpus):
        return self.answer_type(corpus) == CLAIMONT.Claim

    # -- instruments and actions --

    def supporting_actions(self):
        """Every action named under iiplat:supportWith: one performed on a
        claim, not on the corpus's subject."""
        return set(self.act.objects(None, IIPLAT.supportWith))

    def instrument(self, prop, action=None):
        """The question measuring the property: the one the action is
        performed with where an action is given, else the one named by the
        property's own provide-value action — never a supporting action's,
        which may measure the same property about a claim."""
        if action is None:
            action = self.provide_action(prop)
        q = self.act.value(action, IIPLAT.performWithInstrument)
        if q is not None:
            return q
        for q in self.ins.subjects(IIPLAT.measurand, prop):
            return q
        raise SystemExit(f"no question measures {qname(prop)} (instruments/instruments.ttl)")

    def question_label(self, prop, action=None):
        return text(self.ins, self.instrument(prop, action), SCHEMA.name)

    def question_help(self, prop, action=None):
        q = self.instrument(prop, action)
        parts = [text(self.ins, q, SCHEMA.text), text(self.ins, q, SKOS.note)]
        return " ".join(p for p in parts if p)

    def parts(self, question):
        """The parts of a composite question (impact:comprises), each as
        (measurand, question), in the order the register lists them."""
        out = [(self.ins.value(q, IIPLAT.measurand), q) for q in self.ins.objects(question, IMPACT.comprises)]
        # A period's beginning before its end; otherwise by the question's name.
        return sorted(out, key=lambda mq: (0 if mq[0] == TIME.hasBeginning else 1, local(mq[1])))

    def covers(self, action, corpus):
        """Whether the action covers the corpus's subject class: it names
        none (iiplat:forSubjectClass), or the corpus's own — what tells the
        two activity types' impact actions apart, both types' impact
        corpora listing impactont's properties (generate_shapes.py)."""
        named = set(self.act.objects(action, IIPLAT.forSubjectClass))
        return not named or self.subject_class(corpus) in named

    def provide_action(self, prop, corpus=None):
        supporting = self.supporting_actions()
        found = [a for a in self.act.subjects(IIPLAT.forProperty, prop)
                 if (a, RDF.type, IIPLAT.ProvideValue) in self.act and a not in supporting
                 and (corpus is None or self.covers(a, corpus))]
        if len(found) != 1:
            raise SystemExit(f"{len(found)} provide-value actions for {qname(prop)}"
                             f"{' covering ' + qname(corpus) if corpus else ''} (actions/actions.ttl)")
        return found[0]

    def supports(self, action):
        """The provide-resource actions producing what a claim's action's
        claims cite: those comprised by the one supporting action the
        claim's action names (iiplat:supportWith → iiplat:comprisesAction),
        in the order of their names; the generated shapes hold the claim to
        at least one of each (generate_shapes.py)."""
        supporting = list(self.act.objects(action, IIPLAT.supportWith))
        if len(supporting) != 1:
            raise SystemExit(f"{qname(action)} names {len(supporting)} supporting actions (iiplat:supportWith): "
                             "a claim's action names exactly one")
        out = sorted(self.act.objects(supporting[0], IIPLAT.comprisesAction), key=local)
        if not out:
            raise SystemExit(f"{qname(supporting[0])} comprises no provide-resource action (iiplat:comprisesAction)")
        return out

    def resource_question(self, action):
        """The question a provide-resource action is performed with: one
        asking for the resource itself, with no measurand, whose parts are
        the resource's metadata."""
        q = self.act.value(action, IIPLAT.performWithInstrument)
        if q is None:
            raise SystemExit(f"{qname(action)} names no instrument (iiplat:performWithInstrument)")
        return q

    def resource_shape(self, action):
        """The shape of what a provide-resource action produces: its
        iiplat:outputValidityTest, which CCTS always names."""
        shape = self.act.value(action, IIPLAT.outputValidityTest)
        if shape is None:
            raise SystemExit(f"{qname(action)} names no iiplat:outputValidityTest: the resource's shape")
        return shape

    def action_label(self, action):
        return text(self.act, action, SKOS.prefLabel)

    def reviews(self, corpus):
        """(action, core property, review predicate, finding property) for
        every review-value action reviewing into a review corpus, in the
        order of the corpus's members."""
        members = self.members(corpus)
        out = []
        for action in self.act.subjects(RDF.type, IIPLAT.ReviewValue):
            predicate = self.act.value(action, IIPLAT.reviewPredicate)
            motivating = list(self.act.objects(action, IIPLAT.motivateWith))
            if predicate not in members or len(motivating) != 1 or not self.covers(action, corpus):
                continue
            finding = self.act.value(motivating[0], IIPLAT.forProperty)
            if finding not in members:
                continue
            out.append((action, self.act.value(action, IIPLAT.forProperty), predicate, finding))
        out.sort(key=lambda r: members.index(r[3]))
        if not out:
            raise SystemExit(f"{qname(corpus)}: no review-value action reviews into it")
        return out

    # -- value shapes --

    def value_shape(self, prop, corpus=None):
        """The member's value shape: the corpus's own, <Corpus>-<local>-value,
        where it has one (the delta's — a count for one impact corpus, an
        area for the other), else <local>-value."""
        if corpus is not None:
            own = CCTSSHP[f"{local(corpus)}-{local(prop)}-value"]
            if (own, RDF.type, SH.NodeShape) in self.val:
                return own
        candidate = CCTSSHP[f"{local(prop)}-value"]
        if (candidate, RDF.type, SH.NodeShape) in self.val:
            return candidate
        if local(prop).endswith("-reviewFinding"):
            return CCTSSHP["review-finding-value"]
        raise SystemExit(f"no value shape for {qname(prop)}")

    def value_properties(self, shape):
        """The property shapes a value shape carries of its own — a node
        value's fields (the delta's count) — each as (path, constraints)."""
        out = []
        for ps in self.val.objects(shape, SH.property):
            constraints, image = self.project(self.val.value(ps, SH.node))
            for p in PROJECTED:
                v = self.val.value(ps, p)
                if v is not None:
                    constraints[p] = list(Collection(self.val, v)) if p == SH["in"] else v
            out.append((self.val.value(ps, SH.path), constraints, image))
        return sorted(out, key=lambda e: local(e[0]))

    def project(self, shape):
        """The constraints of a value shape in shape2form's subset, following
        sh:node to the shared shapes; sh:in as a list of IRIs. Also whether
        the chain reaches an IMAGE_SHAPES member (an image capture)."""
        constraints, image = {}, False
        while shape is not None:
            if shape in IMAGE_SHAPES:
                image = True
            for p in PROJECTED:
                v = self.val.value(shape, p)
                if v is not None and p not in constraints:
                    constraints[p] = list(Collection(self.val, v)) if p == SH["in"] else v
            shape = self.val.value(shape, SH.node)
        return constraints, image

    def concept_label(self, concept):
        return text(self.glo, concept, SKOS.prefLabel) or local(concept)

    def concept_definition(self, concept):
        return text(self.glo, concept, SKOS.definition) or ""

    def term_label(self, term):
        return capitalise(text(self.ont, term, RDFS.label) or local(term))

    def term_comment(self, term):
        return text(self.ont, term, RDFS.comment) or ""

    # -- the serve-options registry --

    def read_registry(self):
        """path -> {"sourceType": ..., "constraints": {parameter: sibling path}}."""
        registry = {}
        for ps in self.reg.subjects(UI.optionSource, None):
            path = self.reg.value(ps, SH.path)
            source = self.reg.value(ps, UI.optionSource)
            constraints = {}
            for c in self.reg.objects(source, UI.constraint):
                constraints[str(self.reg.value(c, UI.parameter))] = str(self.reg.value(c, UI.boundTo))
            query = str(self.reg.value(source, UI.query) or "")
            for parameter in re.findall(r"\$([A-Za-z_]\w*)", query):
                if parameter != "FLUREE_LEDGER" and parameter not in constraints:
                    raise SystemExit(f"{REGISTRY.name}: the query for {qname(path)} has a ${parameter} "
                                     "placeholder with no ui:constraint binding it to a sibling field")
            registry[path] = {"sourceType": str(self.reg.value(source, UI.sourceType)), "constraints": constraints}
        return registry


# ---------------------------------------------------------------------------
# The form model
# ---------------------------------------------------------------------------

class Field:
    def __init__(self, iri, path, label, help_, constraints=None, node=None, min_count=1,
                 max_count=1, widget=None, option_source=None):
        self.iri, self.path, self.label, self.help = iri, path, label, help_
        self.constraints = constraints or {}
        self.node = node              # a Form, for a subform
        self.min_count, self.max_count = min_count, max_count
        self.widget, self.option_source = widget, option_source


class Form:
    def __init__(self, iri, label, target_class, fields=None):
        self.iri, self.label, self.target_class = iri, label, target_class
        self.fields = fields or []

    def subforms(self):
        return [f.node for f in self.fields if f.node is not None]


class Bundle:
    def __init__(self, corpus, src):
        self.corpus = corpus
        self.slug = slug(local(corpus))
        self.name = local(corpus)
        self.title = src.title(corpus)
        self.forms = []       # top-level forms, in order
        self.performs = {}    # form IRI -> [actions] the form performs

    def all_forms(self):
        """The top-level forms, then every subform once, in first-use order
        — once by IRI: a subform several forms share (the planting
        photograph's, under each of the three claims) is built per form
        and emitted once."""
        out = list(self.forms)
        seen = {f.iri for f in out}
        queue = list(self.forms)
        while queue:
            for sub in queue.pop(0).subforms():
                if sub.iri not in seen:
                    seen.add(sub.iri)
                    out.append(sub)
                    queue.append(sub)
        return out

    @property
    def shapes_path(self):
        return f"ui/{self.slug}-ui-shapes.ttl"

    @property
    def overlay_path(self):
        return f"ui/{self.slug}.overlay.json"

    @property
    def annotations_path(self):
        return f"ui/{self.slug}-annotations.ttl"


def widget_for(constraints, image, option_source, node):
    if node is not None:
        return WIDGET_SUBFORM
    if option_source is not None:
        return WIDGET_SELECT
    if image:
        return WIDGET_IMAGE
    options = constraints.get(SH["in"])
    if options is not None:
        return WIDGET_RADIO if len(options) <= RADIO_MAX else WIDGET_SELECT
    return None


def member_field(src, prefix, prop, corpus=None):
    """A field answering a question: its path the property, its constraints
    the value shape's, its label and help the question's. A register-backed
    field offers no fixed options: the register, filtered by the sibling the
    registry names, supplies them."""
    node = object_form(src, prefix, prop, None, corpus)
    if node is not None:
        return Field(CCTS_UI[f"{prefix}-{local(prop)}"], prop, src.question_label(prop), src.question_help(prop),
                     node=node, widget=WIDGET_SUBFORM)
    constraints, image = src.project(src.value_shape(prop, corpus))
    option_source = src.registry.get(prop)
    if option_source is not None:
        constraints = {SH.datatype: XSD.anyURI}
    return Field(CCTS_UI[f"{prefix}-{local(prop)}"], prop, src.question_label(prop), src.question_help(prop),
                 constraints, widget=widget_for(constraints, image, option_source, None),
                 option_source=option_source)


def statement_bundle(src, corpus):
    """One form on the subject — the activity, or the site the activity
    acts on, for a site corpus."""
    b = Bundle(corpus, src)
    name = b.name
    form = Form(CCTS_UI[f"{name}-form"], b.title, src.subject_class(corpus))
    for prop in src.members(corpus):
        form.fields.append(member_field(src, name, prop, corpus))
    b.forms.append(form)
    b.performs[form.iri] = [src.provide_action(p, corpus) for p in src.members(corpus)]
    return b


def object_form(src, name, prop, action, corpus=None):
    """The subform of a value that is a node — a claimed value, a design
    member, a support: the parts of the composite question, or the value
    shape's own property shapes; None where the value is a literal (no
    parts, no property shapes)."""
    l = local(prop)
    value_shape = src.value_shape(prop, corpus)
    parts = src.parts(src.instrument(prop, action))
    properties = src.value_properties(value_shape)
    if not parts and not properties:
        return None
    cls = OBJECT_CLASSES.get(value_shape)
    if cls is None:
        raise SystemExit(f"{qname(prop)}: the value is a node but its class is not known (OBJECT_CLASSES)")
    form = Form(CCTS_UI[f"{name}-{l}-object-form"], src.question_label(prop, action), cls)
    part_fields(src, form, f"{name}-{l}", parts)
    for path, constraints, image in properties:
        form.fields.append(Field(CCTS_UI[f"{name}-{l}-{local(path)}"], path, src.question_label(prop, action),
                                 src.question_help(prop, action), constraints,
                                 widget=widget_for(constraints, image, None, None)))
    return form


def part_fields(src, form, prefix, parts):
    """The fields of a composite question's parts, on the form of its
    answer: an instant part is an instant subform; a part that is itself
    composite (where a photograph was taken: a place with its coordinates)
    is a subform of its own parts, its class the part's value shape's
    (OBJECT_CLASSES); any other part is a field constrained by the part
    property's own value shape."""
    for measurand, question in parts:
        label, help_ = text(src.ins, question, SCHEMA.name), " ".join(
            t for t in (text(src.ins, question, SCHEMA.text), text(src.ins, question, SKOS.note)) if t)
        m = local(measurand)
        subparts = src.parts(question)
        if measurand in INSTANT_PARTS:
            instant = Form(CCTS_UI[f"{prefix}-{m}-instant-form"], label, TIME.Instant)
            instant.fields.append(Field(CCTS_UI[f"{prefix}-{m}-instant-timestamp"], TIME.inXSDDateTimeStamp,
                                        label, help_ + " A UTC timestamp.", {SH.datatype: XSD.dateTimeStamp}))
            form.fields.append(Field(CCTS_UI[f"{prefix}-{m}"], measurand, label, help_, node=instant,
                                     widget=WIDGET_SUBFORM))
        elif subparts:
            cls = OBJECT_CLASSES.get(src.value_shape(measurand))
            if cls is None:
                raise SystemExit(f"{qname(question)}: the part's value is a node but its class is not known (OBJECT_CLASSES)")
            sub = Form(CCTS_UI[f"{prefix}-{m}-object-form"], label, cls)
            part_fields(src, sub, f"{prefix}-{m}", subparts)
            form.fields.append(Field(CCTS_UI[f"{prefix}-{m}"], measurand, label, help_, node=sub, widget=WIDGET_SUBFORM))
        else:
            constraints, image = src.project(src.value_shape(measurand))
            form.fields.append(Field(CCTS_UI[f"{prefix}-{m}"], measurand, label, help_, constraints,
                                     widget=widget_for(constraints, image, None, None)))


def resource_form(src, name, prop, action):
    """The subform of a resource a claim cites — the node the
    provide-resource action produces: its class the resource shape's
    (OBJECT_CLASSES, keyed by the action's iiplat:outputValidityTest), its
    fields the parts of the resource question (the node's metadata: a
    photograph's content URL and where it was taken, a receipt's content
    URL). The node's IRI, the IPFS URI of the captured image or document,
    the client assigns; the supporting action's statement citing it is the
    client's to publish beside the claim, the node inline."""
    q = src.resource_question(action)
    shape = src.resource_shape(action)
    cls = OBJECT_CLASSES.get(shape)
    if cls is None:
        raise SystemExit(f"{qname(action)}: the resource's class is not known (OBJECT_CLASSES, {qname(shape)})")
    parts = src.parts(q)
    if not parts:
        raise SystemExit(f"{qname(q)}: a resource question has parts, the resource's metadata")
    form = Form(CCTS_UI[f"{name}-{local(prop)}-support-form"], text(src.ins, q, SCHEMA.name), cls)
    part_fields(src, form, f"{name}-{local(prop)}-support", parts)
    return form


def claim_bundle(src, corpus):
    """One form per provide-value action, the projection of <local>-claim:
    the value (a field, or a subform for a node value) and, under
    claimont:isSupportedBy, the supports."""
    b = Bundle(corpus, src)
    name = b.name
    for prop in src.members(corpus):
        action = src.provide_action(prop, corpus)
        l = local(prop)
        form = Form(CCTS_UI[f"{name}-{l}-claim-form"], src.action_label(action), CLAIMONT.Claim)
        node = object_form(src, name, prop, action, corpus)
        if node is not None:
            form.fields.append(Field(CCTS_UI[f"{name}-{l}-claim-object"], RDF.object, src.question_label(prop, action),
                                     src.question_help(prop, action), node=node, widget=WIDGET_SUBFORM))
        else:
            constraints, image = src.project(src.value_shape(prop, corpus))
            form.fields.append(Field(CCTS_UI[f"{name}-{l}-claim-object"], RDF.object, src.question_label(prop, action),
                                     src.question_help(prop, action), constraints,
                                     widget=widget_for(constraints, image, None, None)))
        supports = src.supports(action)
        if len(supports) > 1:
            raise SystemExit(f"{qname(action)}: its claims cite {len(supports)} kinds of resource, which one field per "
                             "path cannot project (one subform under claimont:isSupportedBy)")
        resource = supports[0]
        q = src.resource_question(resource)
        help_ = " ".join(t for t in (text(src.ins, q, SCHEMA.text), text(src.ins, q, SKOS.note)) if t)
        form.fields.append(Field(CCTS_UI[f"{name}-{l}-claim-support"], CLAIMONT.isSupportedBy, "Evidence",
                                 f"What this claim cites in its support: at least one {text(src.ins, q, SCHEMA.name).lower()}, "
                                 f"as many as support the claim — a resource may be cited by several claims. {help_}",
                                 node=resource_form(src, name, prop, resource), min_count=1,
                                 max_count=None, widget=WIDGET_SUBFORM))
        b.forms.append(form)
        b.performs[form.iri] = [action]
    return b


def review_bundle(src, corpus):
    """One form per review-value action, the projection of <core>-review:
    the finding (a subform, the finding statement) and the outcome."""
    b = Bundle(corpus, src)
    name = b.name
    for action, core, predicate, finding in src.reviews(corpus):
        c, f = local(core), local(finding)
        finding_action = src.provide_action(finding, corpus)
        finding_form = Form(CCTS_UI[f"{name}-{f}-statement-form"], src.action_label(finding_action), RDF.Statement)
        constraints, _ = src.project(src.value_shape(finding))
        finding_form.fields.append(Field(CCTS_UI[f"{name}-{f}-statement-object"], RDF.object, "Finding",
                                         "Free text, about the statement reviewed; it motivates the outcome.",
                                         constraints))
        form = Form(CCTS_UI[f"{name}-{c}-review-form"], src.action_label(action), IIPLAT.Review)
        form.fields.append(Field(CCTS_UI[f"{name}-{c}-review-motivation"], IIPLAT.motivation,
                                 src.question_label(finding), src.question_help(finding), node=finding_form,
                                 widget=WIDGET_SUBFORM))
        outcomes, _ = src.project(src.value_shape(predicate))
        help_ = " ".join(f"{src.concept_label(o)} — {src.concept_definition(o)}" for o in outcomes[SH["in"]])
        form.fields.append(Field(CCTS_UI[f"{name}-{c}-review-object"], RDF.object, "Outcome", help_, outcomes,
                                 widget=widget_for(outcomes, False, None, None)))
        b.forms.append(form)
        b.performs[form.iri] = [action]
    return b


def build_bundle(src, corpus):
    if src.is_review(corpus):
        return review_bundle(src, corpus)
    if src.is_claimed(corpus):
        return claim_bundle(src, corpus)
    return statement_bundle(src, corpus)


# ---------------------------------------------------------------------------
# Emitters: the structure (Turtle), the overlay (JSON), the annotations
# ---------------------------------------------------------------------------

def bundle_description(src, b):
    corpus = b.corpus
    if src.is_review(corpus):
        kind = ("One form per review-value action of the corpus — the projection of the generated <core>-review "
                "shape: the reviewer's finding (a subform, the finding statement whose rdf:object is the finding) "
                "and the outcome (rdf:object). The statement reviewed (rdf:subject) and the review predicate "
                "(rdf:predicate) are fixed by the bounty task and the action, not entered. One form is one task "
                "of the review step's bounty.")
    elif src.is_claimed(corpus) and src.is_impact(corpus):
        kind = ("One form per provide-value action of the corpus — the projection of the generated <local>-claim "
                "shape — for a claim about the impact the workflow is run for: the claimed value (rdf:object, a "
                "subform where the value is a node — the period's beginning and end, each an instant; the "
                "delta's count) and the evidence the claim cites (claimont:isSupportedBy, a subform entered at least "
                "once, as often as resources are cited — here the count photograph: the photograph's node, a "
                "schema:ImageObject whose IRI is its IPFS URI, with its content URL and where it was taken — a "
                "place with its coordinates — as fields, the parts of the resource question). The claim's subject (the impact) and predicate "
                "(the property) are fixed by the step and the action, not entered; a photograph node's IRI is the IPFS URI of the captured image, assigned by "
                "the client, and the node travels inline with the claim's supporting statement — the exhibit list, (claim, claimont:isSupportedBy, resources), which the client publishes beside the claim; a resource may be cited by several claims. The delta's data:lineage stub — a node typed "
                "data:DataAction and nothing else, until the Jellyfish integration — is added by the client, not "
                "entered.")
    elif src.is_claimed(corpus):
        kind = ("One form per provide-value action of the corpus — the projection of the generated <local>-claim "
                "shape: the claimed value (rdf:object) and the evidence the claim cites (claimont:isSupportedBy, a "
                "subform entered at least once, as often as resources are cited: the resource's node — a "
                "photograph, a schema:ImageObject whose IRI is its IPFS URI, with its content URL and where it "
                "was taken — a place with its coordinates — as fields; or a disposal receipt, a "
                "schema:DigitalDocument named the same way, with its content URL — the parts of the resource "
                "question). The claim's subject (the activity) and predicate (the property) are fixed by the "
                "step and the action, not entered; a node's IRI is the IPFS URI of the captured image or "
                "document, assigned by the client, and the node travels inline with the claim's supporting "
                "statement — the exhibit list, (claim, claimont:isSupportedBy, resources), which the client "
                "publishes beside the claim; a resource may be cited by several claims.")
    else:
        kind = ("One form on the subject — the activity, or the site it acts on for a site corpus — the "
                "projection of the corpus's completeness shape: one field per member. Each value is submitted "
                "as the rdf:Statement the member's provide-value action outputs and unwrapped onto the subject "
                "by the projector; a site's statements are published through the platform's Things group on "
                "the run's branch, the activity's owner being admitted as the site's author.")
    return (f"The shape2form UI projection of {qname(corpus)} ({b.title}), generated by tooling/generate_ui.py "
            f"from the corpus, the instruments, the actions and the property value shapes. {kind} Labels and "
            "help come from the question register; constraints from the value shapes, within shape2form's "
            "parsed subset. The canonical constraints remain the corpus shapes "
            "(informationCorpora/corpus-shapes.ttl). Do not hand-edit.")


def emit_shapes(src, b):
    lines = [f"@prefix {p + ':':<9} <{PREFIXES[p]}> ." for p in BUNDLE_PREFIXES]
    lines.append("")
    lines.append(f"ccts-ui:{b.name}UiShapes a owl:Ontology ;")
    lines.append("    dcterms:license <https://www.apache.org/licenses/LICENSE-2.0> ;")
    lines.append('    owl:versionInfo "0.4.0" ;')
    lines.append(f"    dcterms:title {ttl_str('CCTS ' + b.title + ' shape2form UI shapes')}@en ;")
    lines.append(f"    dcterms:description {ttl_str(bundle_description(src, b))}@en .")
    for form in b.all_forms():
        lines.append("")
        lines.append(f"{qname(form.iri)} a sh:NodeShape ;")
        lines.append(f"    rdfs:label {ttl_str(form.label)}@en ;")
        classes = form.target_class if isinstance(form.target_class, tuple) else (form.target_class,)
        lines.append("    sh:targetClass " + " , ".join(qname(c) for c in classes) + " ;")
        lines.append("    sh:property " + " ,\n        ".join(qname(f.iri) for f in form.fields) + " .")
        for f in form.fields:
            lines.append("")
            lines.append(f"{qname(f.iri)} a sh:PropertyShape ;")
            lines.append(f"    sh:path {qname(f.path)} ;")
            if f.node is not None:
                lines.append(f"    sh:node {qname(f.node.iri)} ;")
            for p in PROJECTED:
                if p in f.constraints:
                    v = f.constraints[p]
                    if p == SH["in"]:
                        lines.append("    sh:in ( " + " ".join(qname(o) for o in v) + " ) ;")
                    elif p == SH.datatype:
                        lines.append(f"    sh:datatype {qname(v)} ;")
                    elif p == SH.pattern:
                        lines.append(f"    sh:pattern {ttl_str(str(v))} ;")
                    else:
                        lines.append(f"    {qname(p)} {v.toPython()} ;")
            lines.append(f"    sh:minCount {f.min_count} ;")
            if f.max_count is not None:
                lines.append(f"    sh:maxCount {f.max_count} ;")
            lines.append(f"    sh:description {ttl_str(f.help)}@en .")
    return "\n".join(lines) + "\n"


def overlay_entries(b):
    """(property shape IRI, overlay key, entry) for every field of a bundle."""
    out = []
    for form in b.all_forms():
        for order, f in enumerate(form.fields, start=1):
            entry = {"label": f.label, "help": f.help, "order": order}
            if f.widget is not None:
                entry["widget"] = f.widget
            if f.option_source is not None:
                entry["optionSource"] = f.option_source
            out.append((f.iri, f"{form.iri}|{f.path}", entry))
    return out


def emit_overlay(b):
    return json.dumps({key: entry for _, key, entry in overlay_entries(b)}, indent=2, ensure_ascii=False) + "\n"


def emit_annotations(b):
    lines = [
        "# GENERATED by tooling/generate_ui.py — do not hand-edit.",
        f"# The ui: graph of {b.overlay_path}, keyed by property shape; shape2form",
        f"# compiles it together with {b.shapes_path} (the graphs union).",
        "# Structure lives in the bundle; this file carries presentation only.",
        "",
        "@prefix ui: <https://shape2form.dev/vocab/ui#> .",
        "",
    ]
    for iri, _, entry in sorted(overlay_entries(b), key=lambda e: str(e[0])):
        props = [f"  ui:label {ttl_str(entry['label'])}", f"  ui:help {ttl_str(entry['help'])}",
                 f"  ui:order {entry['order']}"]
        if "widget" in entry:
            props.append(f"  ui:widget <{entry['widget']}>")
        if "optionSource" in entry:
            constraints = " ; ".join(
                f'ui:constraint [ ui:parameter {ttl_str(p)} ; ui:boundTo <{path}> ]'
                for p, path in entry["optionSource"]["constraints"].items())
            props.append(f"  ui:optionSource [ ui:sourceType {ttl_str(entry['optionSource']['sourceType'])}"
                         + (f" ; {constraints}" if constraints else "") + " ]")
        lines.append(f"<{iri}>")
        lines.append(" ;\n".join(props) + " .")
        lines.append("")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# The workflow YAMLs
# ---------------------------------------------------------------------------

def yname(iri):
    """A prefixed name for the YAML, or the full IRI where no prefix fits —
    or where the IRI is a namespace itself (the standard's)."""
    q = qname(iri)
    return str(iri) if q.startswith("<") or q.endswith(":") else q


def readiness(g, step):
    tests = sorted((yname(t) for t in g.objects(step, IIPLAT.readinessTest)), key=str)
    if not tests:
        return None
    return tests[0] if len(tests) == 1 else tests


def workflow_yaml(src, name, path, bundles):
    g = Graph().parse(path, format="turtle")
    workflows = list(g.subjects(RDF.type, IIPLAT.Workflow))
    if len(workflows) != 1:
        raise SystemExit(f"{path.name}: expected one iiplat:Workflow, found {len(workflows)}")
    wf = workflows[0]
    templates = path.with_name(path.name.replace("-process.ttl", "-bounty-templates.jsonld"))
    doc = {
        "workflow_id": str(wf),
        "title": text(g, wf, DCTERMS.title),
        "process_graph": str(path.relative_to(REPO_ROOT)).replace("\\", "/"),
        "bounty_templates": str(templates.relative_to(REPO_ROOT)).replace("\\", "/"),
        "workflow_target": yname(g.value(wf, IIPLAT.workflowTarget)),
        "subject_class": yname(g.value(wf, IIPLAT.forSubjectClass)),
        "applicability_test": yname(g.value(wf, IIPLAT.applicabilityTest)),
        "issues_credential_type": yname(g.value(wf, IIPLAT.issuesCredentialType)),
        "canonical_shape_sources": CANONICAL_SOURCES,
        "prefixes": {p: PREFIXES[p] for p in ("ccts", "ccts-act", "ccts-cs", "ccts-ic", "ccts-inst", "ccts-ui", "ccts-wf",
                                              "cctsshp", "claimont", "iiplat", "impact", "rdf")},
        "steps": [],
    }
    for step in Collection(g, g.value(wf, IIPLAT.hasWorkflowStep)):
        corpus = g.value(step, IIPLAT.producesCorpus)
        required = sorted(g.objects(step, IIPLAT.requiresAction), key=local)
        if (corpus is None) == (not required):
            raise SystemExit(f"{path.name}: {yname(step)} names neither or both of iiplat:producesCorpus and iiplat:requiresAction")
        template = g.value(step, IIPLAT.bountyTemplate)
        entry = {
            "id": yname(step),
            "title": text(g, step, DCTERMS.title),
            "applicability_test": yname(g.value(step, IIPLAT.applicabilityTest)),
            # One name, or a sorted list where a step names several readiness
            # tests (the design validation steps: the design and the site
            # corpora both complete; 2026-12-23).
            "readiness_test": readiness(g, step),
            "completion_test": yname(g.value(step, IIPLAT.completionTest)),
            "performed_by": "bounty-seat" if template is not None else "owner",
        }
        if corpus is None:
            # A step that requires actions rather than producing a corpus
            # (2026-12-27): the impact-creation steps, whose provide-resource
            # action the owner performs through the platform's Impacts group
            # on the run's branch — no shape2form bundle: the creation's
            # members are the resource question's parts (instruments/).
            for a in required:
                if (a, RDF.type, IIPLAT.ProvideResource) not in src.act:
                    raise SystemExit(f"{path.name}: {yname(step)} requires {yname(a)}, which is not an iiplat:ProvideResource; "
                                     "a step without a corpus requires provide-resource actions")
            entry.update({"corpus": None, "answer_type": None, "bundle": None, "overlay": None, "forms": [],
                          "actions": [yname(a) for a in required],
                          "resource_questions": [yname(src.resource_question(a)) for a in required]})
            doc["steps"].append(entry)
            continue
        b = bundles[corpus]
        entry.update({
            "corpus": yname(corpus),
            "answer_type": yname(src.answer_type(corpus)),
            "bundle": b.shapes_path,
            "overlay": b.overlay_path,
            "forms": [],
        })
        if template is not None:
            entry["bounty_template"] = yname(template)
            rules = [yname(r) for r in g.objects(step, IIPLAT.hasReputationRule)]
            if rules:
                entry["reputation_rules"] = sorted(rules)
        for form in b.forms:
            actions = b.performs[form.iri]
            f = {"form": local(form.iri)}
            if len(actions) == 1:
                f["action"] = yname(actions[0])
            else:
                f["actions"] = [yname(a) for a in actions]
            entry["forms"].append(f)
        doc["steps"].append(entry)
    header = (f"# GENERATED by tooling/generate_ui.py from {doc['process_graph']} — do not hand-edit.\n"
              "# The workflow's steps in order, each with its tests, the corpus it produces\n"
              "# (or, for a step that requires provide-resource actions instead, the actions and\n"
              "# their resource questions; no bundle), who performs it (the subject's owner, or\n"
              "# the seat of the step's bounty) and the forms that perform its actions (one\n"
              "# review form = one bounty task).\n")
    return header + yaml.safe_dump(doc, sort_keys=False, allow_unicode=True, width=100)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def generate():
    src = Sources()
    bundles = {corpus: build_bundle(src, corpus) for corpus in src.corpora()}
    outputs = {}
    for b in bundles.values():
        outputs[REPO_ROOT / b.shapes_path] = emit_shapes(src, b)
        outputs[REPO_ROOT / b.overlay_path] = emit_overlay(b)
        outputs[REPO_ROOT / b.annotations_path] = emit_annotations(b)
    for name, path in PROCESS_GRAPHS.items():
        outputs[WORKFLOWS_DIR / f"{name}.yaml"] = workflow_yaml(src, name, path, bundles)
    return outputs


def generated_paths():
    return (sorted(UI_DIR.glob("*-ui-shapes.ttl")) + sorted(UI_DIR.glob("*.overlay.json"))
            + sorted(UI_DIR.glob("*-annotations.ttl")) + sorted(WORKFLOWS_DIR.glob("*.yaml")))


def main(argv):
    outputs = generate()
    if "--check" in argv:
        stale = [str(p.relative_to(REPO_ROOT)) for p, content in outputs.items()
                 if not p.exists() or p.read_text(encoding="utf-8") != content]
        orphans = [str(p.relative_to(REPO_ROOT)) for p in generated_paths() if p not in outputs]
        if stale or orphans:
            for p in stale:
                print(f"stale: {p}", file=sys.stderr)
            for p in orphans:
                print(f"not generated by this tool, remove it: {p}", file=sys.stderr)
            print("rerun tooling/generate_ui.py", file=sys.stderr)
            return 1
        print(f"ui/ is up to date ({len(outputs)} files)")
        return 0
    WORKFLOWS_DIR.mkdir(parents=True, exist_ok=True)
    for p, content in outputs.items():
        p.write_text(content, encoding="utf-8", newline="\n")
    print(f"wrote {len(outputs)} files under ui/")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

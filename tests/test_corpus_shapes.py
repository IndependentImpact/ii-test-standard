"""The generated corpus shapes are fresh (regeneration is a no-op) and do
what the corpora say: for a tree planting activity whose design the projector
has unwrapped, the design corpus is complete; drop a member and it is not;
a review of the owner's latest statement of every reviewed property — an
iiplat:Review under ccts:hasValidationReviewOutcome naming a finding —
completes the validation corpus, a review without a finding does not; a
claim — about the activity or about an impact — conforms to its claim
wrapper only with one support statement per supporting action (the
planting photograph's content ID and coordinates for an implementation
claim, the disposal receipt's content ID for the disposal route); a review conforms to
its review shape (the review-value action's output validity test) only with
the predicate, an outcome of the scheme and a finding; the review step's ASK
test is true only when the latest registered review of every latest
statement is valid, and the same test asked of an impact's provenance
follows the impact's activity; and the monitoring corpus of a living-trees
impact is complete only when the period begins twelve months after planting
and the delta is at most the trees planted (the platform's impact-complete
shape, tests/fixtures/platform-shapes.ttl, resolving the iishape: nodes it
builds on)."""

import subprocess
import sys
import unittest
from pathlib import Path

from pyshacl import validate
from rdflib import BNode, Graph, Literal, Namespace, RDF, URIRef
from rdflib.namespace import XSD

from ledger import OFFICIAL

REPO_ROOT = Path(__file__).resolve().parent.parent
SHAPE_FILES = [
    REPO_ROOT / "informationCorpora" / "corpus-shapes.ttl",
    REPO_ROOT / "informationCorpora" / "property-value-shapes.ttl",
    REPO_ROOT / "informationCorpora" / "corpus-constraints.ttl",
    REPO_ROOT / "methodologies" / "applicability-shapes.ttl",
    REPO_ROOT / "workflows" / "applicability-tests.ttl",
    REPO_ROOT / "workflows" / "completion-tests.ttl",
    # The platform's shapes (iishape:), which the ledger holds: a snapshot.
    REPO_ROOT / "tests" / "fixtures" / "platform-shapes.ttl",
]
DATA_FILES = [
    REPO_ROOT / "ontology" / "ccts-ontology.ttl",
    REPO_ROOT / "glossary" / "ccts-glossary.ttl",
    REPO_ROOT / "methodologies" / "methodologies.ttl",
    REPO_ROOT / "indicators" / "indicators.ttl",
]

CCTS = Namespace("https://independentimpact.org/standards/ccts/")
CCTS_CS = Namespace("https://independentimpact.org/standards/ccts/concepts/")
CCTSSHP = Namespace("https://independentimpact.org/ns/shapes/standards/ccts/")
IIPLAT = Namespace("https://independentimpact.org/ns/vocab/")
CLAIMONT = Namespace("http://w3id.org/claimont#")
DCTERMS = Namespace("http://purl.org/dc/terms/")
IIBOUNT = Namespace("https://independentimpact.org/ns/vocab/bounties/")
HGO = Namespace("https://hashgraphontology.xyz/core/")
SH = Namespace("http://www.w3.org/ns/shacl#")
II = Namespace("https://data.independentimpact.org/")
METH = Namespace("http://independentimpact.org/methodology/")
IMPACT = Namespace("http://w3id.org/impactont#")
AIAO = Namespace("http://w3id.org/aiao#")
TIME = Namespace("http://www.w3.org/2006/time#")
DATA = Namespace("https://jellyfiiish.xyz/ns/")
SCHEMA = Namespace("https://schema.org/")
DCMITYPE = Namespace("http://purl.org/dc/dcmitype/")
EX = Namespace("https://example.org/run/")

ACTIVITY, SITE, IMPACT_NODE = EX.activity, EX.site, EX.impact
M001 = II["00000000-0000-4000-8000-000000000011"]
IND_TREES = II["00000000-0000-4000-8000-000000000021"]
IND_AREA = II["00000000-0000-4000-8000-000000000022"]
M002 = II["00000000-0000-4000-8000-000000000012"]
CCTS_INST = Namespace("https://independentimpact.org/standards/ccts/instruments/")
VALIDATION = CCTS.hasValidationReviewOutcome
# The reviewed properties of ccts-ic:TreePlantingDesign, each with the node
# its value is stated on (the activity, or its site) and whether it is an
# IRI-valued property (its statement's rdf:object a node) or a literal one.
# The reviewed members of the design corpus (about the activity) and of the
# site corpus (about the site the activity acts on — a thing of its own,
# named under iiplat:impacts; 2026-12-23), each reviewed in a step of its own.
DESIGN_REVIEWED = {
    "activityType": ("activity", CCTS_CS["tree-planting"]),
    "targetsIndicator": ("activity", IND_TREES),
    "appliesMethodology": ("activity", M001),
    "impacts": ("activity", None),
    "treeSpecies-proposed": ("activity", Literal("Malus domestica")),
    "treesNumber-proposed": ("activity", Literal(120)),
    "plantingDate-proposed": ("activity", Literal("2027-03-01", datatype=XSD.date)),
}
SITE_REVIEWED = {
    "siteAreaHectares": ("site", Literal("2.5", datatype=XSD.decimal)),
    "priorLandCover": ("site", CCTS_CS.grassland),
}
REVIEWED = {**DESIGN_REVIEWED, **SITE_REVIEWED}
PLATFORM = {"appliesMethodology", "impacts"}  # iiplat: properties among the reviewed


def shapes_graph():
    g = Graph()
    for path in SHAPE_FILES:
        g.parse(path, format="turtle")
    # The platform's shapes are loaded for the nodes CCTS reaches through
    # sh:node, not to validate the test data as the platform would: their
    # targets are dropped, so that only the shape conforms() targets runs.
    for target in (SH.targetClass, SH.targetNode, SH.targetSubjectsOf, SH.targetObjectsOf):
        g.remove((None, target, None))
    return g


def registers():
    g = Graph()
    for path in DATA_FILES:
        g.parse(path, format="turtle")
    # The registers name the methodology and indicator by their CCTS IRIs; on
    # the ledger the official IRIs carry the same edges (tests/ledger.py).
    for ccts_iri, official in OFFICIAL.items():
        for p, o in list(g.predicate_objects(ccts_iri)):
            g.add((official, p, OFFICIAL.get(o, o)))
    return g


def design_data():
    g = registers()
    g.add((ACTIVITY, RDF.type, CCTS.TreePlantingActivity))
    g.add((ACTIVITY, IIPLAT.title, Literal("Riverbank planting")))
    g.add((ACTIVITY, CCTS.activityType, CCTS_CS["tree-planting"]))
    g.add((ACTIVITY, CCTS.targetsIndicator, IND_TREES))
    g.add((ACTIVITY, IIPLAT.appliesMethodology, M001))
    g.add((ACTIVITY, IIPLAT.impacts, SITE))
    g.add((ACTIVITY, CCTS["treeSpecies-proposed"], Literal("Malus domestica")))
    g.add((ACTIVITY, CCTS["treesNumber-proposed"], Literal(120)))
    g.add((ACTIVITY, CCTS["plantingDate-proposed"],
          Literal("2027-03-01", datatype=XSD.date)))
    g.add((SITE, RDF.type, CCTS.PlantingSite))
    g.add((SITE, RDF.type, CCTS.Site))
    g.add((SITE, RDF.type, IMPACT.Thing))
    g.add((SITE, CCTS.sitePhoto, photograph(g, "bafy-site")))
    g.add((SITE, CCTS.siteAreaHectares, Literal("2.5", datatype=XSD.decimal)))
    g.add((SITE, CCTS.priorLandCover, CCTS_CS.grassland))
    return g


def stated(g, member, stamp):
    """The owner's statement of a reviewed property, as the projector keeps
    it beside the unwrapped triple: an rdf:Statement about the activity (or
    its site) carrying its message's consensus timestamp under
    dcterms:source (TS-0005 step 3)."""
    where, value = REVIEWED[member]
    s = URIRef(f"{EX}statement/{member}/{stamp}")
    g.add((s, RDF.type, RDF.Statement))
    g.add((s, RDF.subject, SITE if where == "site" else ACTIVITY))
    g.add((s, RDF.predicate, IIPLAT[member] if member in PLATFORM else CCTS[member]))
    g.add((s, RDF.object, SITE if value is None else value))
    source = BNode()
    g.add((s, DCTERMS.source, source))
    g.add((source, HGO.hasConsensusTimestamp, Literal(stamp)))
    return s


def review(g, reviewed, member, outcome, finding, stamp, motivated=True, predicate=VALIDATION):
    """A reviewer's review of the statement: an iiplat:Review under the
    predicate, naming its finding — a statement about the reviewed statement
    under the review question's property — delivered on a review task and
    registered on the bounty's contract at the timestamp."""
    # The outcome in the IRI keeps two reviews registered at one timestamp apart (the tie case).
    r = URIRef(f"{EX}review/{member}/{stamp}/{str(outcome).rsplit('/', 1)[-1]}")
    g.add((r, RDF.type, IIPLAT.Review))
    g.add((r, RDF.type, RDF.Statement))
    g.add((r, RDF.subject, reviewed))
    g.add((r, RDF.predicate, predicate))
    g.add((r, RDF.object, outcome))
    g.add((r, IIBOUNT.isDeliverableFor, EX.task))
    record = BNode()
    g.add((r, IIBOUNT.submissionRecord, record))
    g.add((record, HGO.hasConsensusTimestamp, Literal(stamp)))
    if motivated:
        f = URIRef(f"{r}/statements/1")
        g.add((r, IIPLAT.motivation, f))
        g.add((f, RDF.type, RDF.Statement))
        g.add((f, RDF.subject, reviewed))
        # The finding on the site the activity names (iiplat:impacts) is
        # CCTS's site identification finding.
        g.add((f, RDF.predicate, CCTS["site-reviewFinding" if member == "impacts" else f"{member}-reviewFinding"]))
        g.add((f, RDF.object, Literal(finding)))
    return r


def reviewed_design(g, outcome=CCTS_CS.valid, stamp="1700000000"):
    """Every reviewed member of the design stated and reviewed; the
    statements and reviews by member."""
    statements, reviews = {}, {}
    for i, member in enumerate(REVIEWED):
        statements[member] = stated(g, member, f"{stamp}.{i:09d}")
        reviews[member] = review(g, statements[member], member, outcome, "Checked.", f"{stamp}.{i + 100:09d}")
    return statements, reviews


def period(g, start, end):
    """A monitoring period as the platform wants it: a time:ProperInterval
    with a beginning and an end, each a time:Instant with a UTC timestamp."""
    p, b, e = BNode(), BNode(), BNode()
    g.add((p, RDF.type, TIME.ProperInterval))
    g.add((p, TIME.hasBeginning, b))
    g.add((b, RDF.type, TIME.Instant))
    g.add((b, TIME.inXSDDateTimeStamp, Literal(start, datatype=XSD.dateTimeStamp)))
    g.add((p, TIME.hasEnd, e))
    g.add((e, RDF.type, TIME.Instant))
    g.add((e, TIME.inXSDDateTimeStamp, Literal(end, datatype=XSD.dateTimeStamp)))
    return p


def delta(g, value, with_lineage=True):
    """An indicator-value delta: the value (a count, or a decimal area), and
    the stub data:DataAction under data:lineage (a node typed
    data:DataAction and nothing else)."""
    d = BNode()
    g.add((d, RDF.type, IMPACT.IndicatorValueDelta))
    g.add((d, RDF.value, value if isinstance(value, Literal) else Literal(value)))
    if with_lineage:
        action = BNode()
        g.add((d, DATA.lineage, action))
        g.add((action, RDF.type, DATA.DataAction))
    return d


CLAIMANT = URIRef(f"{EX}agent/owner")


def cite(g, c, supports):
    """The claim's exhibit list as the ledger holds it once the supporting
    action's statement — (claim, claimont:isSupportedBy, resources) — is
    unwrapped onto the claim: one claimont:isSupportedBy per resource cited
    (2026-12-27; until then one statement about the claim per support).
    The claimant, which the platform's iishape:Claim requires, is an agent."""
    g.add((c, CLAIMONT.isMadeBy, CLAIMANT))
    g.add((CLAIMANT, RDF.type, AIAO.Agent))
    for resource in supports:
        g.add((c, CLAIMONT.isSupportedBy, resource))


def impact_claim(g, prop, value, supports):
    """The owner's claim about the impact, citing the resources given."""
    c = URIRef(f"{EX}claim/{prop.rsplit('#', 1)[-1]}")
    g.add((c, RDF.type, CLAIMONT.Claim))
    g.add((c, RDF.subject, IMPACT_NODE))
    g.add((c, RDF.predicate, prop))
    g.add((c, RDF.object, value))
    cite(g, c, supports)
    return c


def photograph(g, cid, geotag=True, both_types=True):
    """A photograph's node — the site's or a supporting one: a
    schema:ImageObject and dcmitype:Image named by its IPFS URI, carrying
    that URI as its content URL and, unless told otherwise, the place it
    was taken (a schema:Place with the geotag's coordinates)."""
    node = URIRef(f"ipfs://{cid}")
    g.add((node, RDF.type, SCHEMA.ImageObject))
    if both_types:
        g.add((node, RDF.type, DCMITYPE.Image))
    g.add((node, SCHEMA.contentUrl, Literal(str(node), datatype=XSD.anyURI)))
    if geotag:
        place = BNode()
        g.add((node, SCHEMA.locationCreated, place))
        g.add((place, RDF.type, SCHEMA.Place))
        g.add((place, SCHEMA.latitude, Literal("-20.1", datatype=XSD.decimal)))
        g.add((place, SCHEMA.longitude, Literal("57.5", datatype=XSD.decimal)))
    return node


def photo_supports(g, *cids, geotag=True):
    """The photographs a claim cites, one node each."""
    return [photograph(g, cid, geotag) for cid in (cids or ("bafy-count",))]


def receipt(g, cid="bafy-receipt", typed=True):
    """A disposal receipt's node: a schema:DigitalDocument named by its
    IPFS URI, carrying that URI as its content URL."""
    node = URIRef(f"ipfs://{cid}")
    if typed:
        g.add((node, RDF.type, SCHEMA.DigitalDocument))
    g.add((node, SCHEMA.contentUrl, Literal(str(node), datatype=XSD.anyURI)))
    return node


def receipt_supports(g):
    return [receipt(g)]


def claim(g, prop, value, supports=None):
    """The owner's claim about the activity, citing the resources given —
    by default one planting photograph."""
    if supports is None:
        supports = photo_supports(g)
    c = URIRef(f"{EX}claim/{prop}")
    g.add((c, RDF.type, CLAIMONT.Claim))
    g.add((c, RDF.subject, ACTIVITY))
    g.add((c, RDF.predicate, CCTS[prop]))
    g.add((c, RDF.object, value))
    cite(g, c, supports)
    return c


def conforms(data, shape, focus):
    shapes = shapes_graph()
    shapes.add((shape, SH.targetNode, focus))
    ok, _, report = validate(data, shacl_graph=shapes,
                             inference="none", advanced=True)
    return ok, report


class CorpusShapesTest(unittest.TestCase):
    def test_generated_shapes_are_fresh(self):
        result = subprocess.run(
            [sys.executable, str(REPO_ROOT / "tooling" /
                                 "generate_shapes.py"), "--check"],
            capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_complete_design_conforms(self):
        ok, report = conforms(
            design_data(), CCTSSHP["TreePlantingDesign-complete"], ACTIVITY)
        self.assertTrue(ok, report)

    def test_design_missing_a_member_does_not_conform(self):
        data = design_data()
        data.remove((ACTIVITY, CCTS["treesNumber-proposed"], None))
        ok, _ = conforms(
            data, CCTSSHP["TreePlantingDesign-complete"], ACTIVITY)
        self.assertFalse(ok)

    def test_site_corpus_is_evaluated_for_the_activity_through_impacts(self):
        """The site's corpus is compiled in the activity's run: its
        completeness shape is evaluated for the activity and reaches the
        site through iiplat:impacts (TS-0003 "Things")."""
        data = design_data()
        ok, report = conforms(data, CCTSSHP["TreePlantingSite-complete"], ACTIVITY)
        self.assertTrue(ok, report)
        data.remove((SITE, CCTS.priorLandCover, None))
        self.assertFalse(conforms(data, CCTSSHP["TreePlantingSite-complete"], ACTIVITY)[0],
                         "a site member missing on the site")
        unnamed = design_data()
        unnamed.remove((ACTIVITY, IIPLAT.impacts, None))
        self.assertFalse(conforms(unnamed, CCTSSHP["TreePlantingSite-complete"], ACTIVITY)[0],
                         "an activity naming no site")
        self.assertFalse(conforms(unnamed, CCTSSHP["TreePlantingDesign-complete"], ACTIVITY)[0],
                         "the design names the site the activity acts on")
        forest = design_data()
        forest.set((SITE, CCTS.priorLandCover, CCTS_CS.forest))
        self.assertFalse(conforms(forest, CCTSSHP["TreePlantingSite-complete"], ACTIVITY)[0],
                         "CCTS-M001's applicability condition on the site is the site corpus's")

    def test_design_inconsistent_with_registers_does_not_conform(self):
        data = design_data()
        data.set((ACTIVITY, CCTS.activityType, CCTS_CS["community-clean-up"]))
        ok, _ = conforms(
            data, CCTSSHP["TreePlantingDesign-complete"], ACTIVITY)
        self.assertFalse(ok)

    def test_fully_reviewed_validation_corpus_is_complete(self):
        data = design_data()
        reviewed_design(data)
        ok, report = conforms(
            data, CCTSSHP["TreePlantingDesignValidation-complete"], ACTIVITY)
        self.assertTrue(ok, report)
        ok, report = conforms(
            data, CCTSSHP["TreePlantingSiteValidation-complete"], ACTIVITY)
        self.assertTrue(ok, report)

    def test_review_without_a_finding_does_not_complete_the_corpus(self):
        data = design_data()
        for i, member in enumerate(REVIEWED):
            s = stated(data, member, f"1700000000.{i:09d}")
            review(data, s, member, CCTS_CS.valid, "Checked.", f"1700000000.{i + 100:09d}", motivated=(i > 0))
        ok, _ = conforms(
            data, CCTSSHP["TreePlantingDesignValidation-complete"], ACTIVITY)
        self.assertFalse(ok)

    def test_claim_wrapper_requires_a_citation_of_each_kind(self):
        shape = CCTSSHP["treesNumber-implemented-claim"]
        data = registers()
        good = claim(data, "treesNumber-implemented", Literal(118))
        ok, report = conforms(data, shape, good)
        self.assertTrue(ok, report)
        bare = registers()
        self.assertFalse(conforms(bare, shape, claim(bare, "treesNumber-implemented", Literal(118), []))[0],
                         "an unsupported claim does not conform")
        two = registers()
        ok, report = conforms(two, shape, claim(two, "treesNumber-implemented", Literal(118),
                                               photo_supports(two, "bafy-one", "bafy-two")))
        self.assertTrue(ok, "a claim supported by two photographs conforms")
        untagged = registers()
        self.assertFalse(conforms(untagged, shape, claim(untagged, "treesNumber-implemented", Literal(118),
                                                         photo_supports(untagged, geotag=False)))[0],
                         "a photograph without the place it was taken does not conform")
        half = registers()
        self.assertFalse(conforms(half, shape, claim(half, "treesNumber-implemented", Literal(118),
                                                     [photograph(half, "bafy-x", both_types=False)]))[0],
                         "a photograph typed schema:ImageObject alone does not conform")
        wrong = registers()
        self.assertFalse(conforms(wrong, shape, claim(wrong, "treesNumber-implemented", Literal(118), receipt_supports(wrong)))[0],
                         "a receipt does not support a planting claim")
        unmade = registers()
        c = claim(unmade, "treesNumber-implemented", Literal(118))
        unmade.remove((c, CLAIMONT.isMadeBy, None))
        self.assertFalse(conforms(unmade, shape, c)[0], "a claim with no claimant does not conform (iishape:ClaimSupported)")
        # The same photograph cited by two claims: evidence is a resource in
        # its own right, which any number of claims may cite (2026-12-27).
        shared = registers()
        photo = photo_supports(shared, "bafy-shared")
        first = claim(shared, "treesNumber-implemented", Literal(118), photo)
        second = claim(shared, "plantingDate-implemented", Literal("2027-03-05", datatype=XSD.date), photo)
        self.assertTrue(conforms(shared, shape, first)[0])
        self.assertTrue(conforms(shared, CCTSSHP["plantingDate-implemented-claim"], second)[0],
                        "a photograph cited by an earlier claim supports a later one")
        # The disposal route cites the receipt alone.
        shape = CCTSSHP["disposalRoute-implemented-claim"]
        data = registers()
        good = claim(data, "disposalRoute-implemented", CCTS_CS.recycled, receipt_supports(data))
        ok, report = conforms(data, shape, good)
        self.assertTrue(ok, report)
        wrong = registers()
        self.assertFalse(conforms(wrong, shape, claim(wrong, "disposalRoute-implemented", CCTS_CS.recycled))[0],
                         "a photograph does not support the disposal route")
        untyped = registers()
        self.assertFalse(conforms(untyped, shape, claim(untyped, "disposalRoute-implemented", CCTS_CS.recycled,
                                                         [receipt(untyped, typed=False)]))[0],
                         "a receipt not typed schema:DigitalDocument does not conform")

    def test_review_shape_checks_predicate_outcome_and_finding(self):
        shape = CCTSSHP["treeSpecies-proposed-review"]
        data = registers()
        s = stated(data, "treeSpecies-proposed", "1700000000.000000001")
        good = review(data, s, "treeSpecies-proposed", CCTS_CS.valid, "Endemic.", "1700000000.000000002")
        self.assertTrue(conforms(data, shape, good)[0], "a valid review with a finding conforms")
        invalid = review(data, s, "treeSpecies-proposed", CCTS_CS.invalid, "Not endemic.", "1700000000.000000003")
        self.assertTrue(conforms(data, shape, invalid)[0], "an invalid review is still a well-formed review")
        outside = review(data, s, "treeSpecies-proposed", CCTS_CS.approved, "Endemic.", "1700000000.000000004")
        self.assertFalse(conforms(data, shape, outside)[0], "an outcome outside the scheme does not conform")
        unmotivated = review(data, s, "treeSpecies-proposed", CCTS_CS.valid, "", "1700000000.000000005", motivated=False)
        self.assertFalse(conforms(data, shape, unmotivated)[0], "a review without a finding does not conform")
        empty = review(data, s, "treeSpecies-proposed", CCTS_CS.valid, "", "1700000000.000000006")
        self.assertFalse(conforms(data, shape, empty)[0], "an empty finding does not conform")
        wrong_predicate = review(data, s, "treeSpecies-proposed", CCTS_CS.verified, "Checked.",
                                 "1700000000.000000007", predicate=CCTS.hasVerificationReviewOutcome)
        self.assertFalse(conforms(data, shape, wrong_predicate)[0], "a review under another predicate does not conform")

    def test_finding_statement_wrapper(self):
        data = registers()
        s = stated(data, "treeSpecies-proposed", "1700000000.000000001")
        r = review(data, s, "treeSpecies-proposed", CCTS_CS.valid, "Endemic.", "1700000000.000000002")
        finding = data.value(r, IIPLAT.motivation)
        self.assertTrue(conforms(data, CCTSSHP["treeSpecies-proposed-reviewFinding-statement"], finding)[0])
        data.set((finding, RDF.predicate, CCTS["treesNumber-proposed-reviewFinding"]))
        self.assertFalse(conforms(data, CCTSSHP["treeSpecies-proposed-reviewFinding-statement"], finding)[0])

    def implemented_tree(self):
        data = design_data()
        data.add(
            (ACTIVITY, CCTS["treeSpecies-implemented"], Literal("Malus domestica")))
        data.add((ACTIVITY, CCTS["treesNumber-implemented"], Literal(118)))
        data.add((ACTIVITY, CCTS["plantingDate-implemented"],
                 Literal("2027-03-05", datatype=XSD.date)))
        return data

    def monitored_impact(self, start="2028-03-06T00:00:00Z", end="2028-03-20T00:00:00Z", count=100,
                         with_lineage=True, modality=True):
        """A living-trees impact of the implemented activity, as the ledger
        holds it once the projector has unwrapped the owner's claims: its
        identity (indicator, provenance), its period, its delta and its
        modality on the node."""
        data = self.implemented_tree()
        # The ledger holds the indicator as an impact:Indicator through the
        # Indicator Ontology (ind:IndicatorDefinition rdfs:subClassOf it),
        # which is not among the registers here.
        data.add((IND_TREES, RDF.type, IMPACT.Indicator))
        # An activity's node carries aiao:Activity beside its CCTS class
        # (TS-0013 §6.1), the platform's validators doing no subclass reasoning.
        data.add((ACTIVITY, RDF.type, AIAO.Activity))
        # The owner types the impact with CCTS's subclass beside the
        # platform's two types (ontology/ccts-ontology.ttl).
        data.add((IMPACT_NODE, RDF.type, IMPACT.Impact))
        data.add((IMPACT_NODE, RDF.type, IMPACT.Event))
        data.add((IMPACT_NODE, RDF.type, CCTS.LivingTreesImpact))
        data.add((IMPACT_NODE, IMPACT.isDefinedByIndicator, IND_TREES))
        data.add((IMPACT_NODE, IMPACT.hasProvenance, ACTIVITY))
        data.add((IMPACT_NODE, IMPACT.isStateDeltaOf, SITE))
        data.add((IMPACT_NODE, IMPACT.hasTemporalLocation, period(data, start, end)))
        data.add((IMPACT_NODE, IMPACT.hasIndicatorValueDelta, delta(data, count, with_lineage)))
        if modality:
            data.add((IMPACT_NODE, IMPACT.hasModality, IMPACT.Real))
        return data

    def cleaned_impact(self, start="2027-09-15T00:00:00Z", end="2027-09-16T00:00:00Z", area="350",
                       waste="400", typed=True):
        """An area-cleaned impact of an implemented community clean-up
        activity (cleaned 2027-09-10 on a site with a 400 sqm waste area),
        as the ledger holds it once the owner's claims are unwrapped."""
        data = registers()
        data.add((IND_AREA, RDF.type, IMPACT.Indicator))
        data.add((ACTIVITY, RDF.type, AIAO.Activity))
        data.add((ACTIVITY, RDF.type, CCTS.CommunityCleanUpActivity))
        data.add((ACTIVITY, IIPLAT.appliesMethodology, M002))
        data.add((ACTIVITY, IIPLAT.impacts, SITE))
        data.add((ACTIVITY, CCTS["cleanUpDate-implemented"], Literal("2027-09-10", datatype=XSD.date)))
        data.add((SITE, RDF.type, CCTS.CleanUpSite))
        data.add((SITE, RDF.type, IMPACT.Thing))
        data.add((SITE, CCTS.wasteAreaSqm, Literal(waste, datatype=XSD.decimal)))
        data.add((IMPACT_NODE, RDF.type, IMPACT.Impact))
        data.add((IMPACT_NODE, RDF.type, IMPACT.Event))
        if typed:
            data.add((IMPACT_NODE, RDF.type, CCTS.AreaCleanedImpact))
        data.add((IMPACT_NODE, IMPACT.isDefinedByIndicator, IND_AREA))
        data.add((IMPACT_NODE, IMPACT.hasProvenance, ACTIVITY))
        data.add((IMPACT_NODE, IMPACT.isStateDeltaOf, SITE))
        data.add((IMPACT_NODE, IMPACT.hasTemporalLocation, period(data, start, end)))
        data.add((IMPACT_NODE, IMPACT.hasIndicatorValueDelta,
                  delta(data, Literal(area, datatype=XSD.decimal))))
        data.add((IMPACT_NODE, IMPACT.hasModality, IMPACT.Real))
        return data

    def test_monitoring_corpus_is_complete_for_a_well_formed_impact(self):
        shape = CCTSSHP["TreePlantingMonitoring-complete"]
        ok, report = conforms(self.monitored_impact(), shape, IMPACT_NODE)
        self.assertTrue(ok, report)
        self.assertFalse(conforms(self.monitored_impact(end="2028-03-01T00:00:00Z"), shape, IMPACT_NODE)[0],
                         "a period ending before it begins does not conform")
        self.assertFalse(conforms(self.monitored_impact(with_lineage=False), shape, IMPACT_NODE)[0],
                         "a delta without its lineage stub does not conform (iishape:ImpactComplete)")
        self.assertFalse(conforms(self.monitored_impact(modality=False), shape, IMPACT_NODE)[0],
                         "an impact without a modality is not complete (iishape:ImpactComplete)")

    def test_monitoring_constraints_twelve_months_and_delta_at_most_planted(self):
        shape = CCTSSHP["TreePlantingMonitoring-complete"]
        self.assertTrue(conforms(self.monitored_impact(start="2028-03-05T00:00:00Z"), shape, IMPACT_NODE)[0],
                        "a period beginning exactly twelve months after planting conforms")
        self.assertFalse(conforms(self.monitored_impact(start="2027-09-01T00:00:00Z", end="2027-09-20T00:00:00Z"),
                                  shape, IMPACT_NODE)[0],
                         "a period beginning before twelve months does not conform")
        self.assertFalse(conforms(self.monitored_impact(count=200), shape, IMPACT_NODE)[0],
                         "a delta above the trees planted does not conform")

    def test_impact_claim_wrapper_requires_a_citation_of_each_kind(self):
        shape = CCTSSHP["TreePlantingMonitoring-hasIndicatorValueDelta-claim"]
        data = registers()
        good = impact_claim(data, IMPACT.hasIndicatorValueDelta, delta(data, 100), photo_supports(data))
        ok, report = conforms(data, shape, good)
        self.assertTrue(ok, report)
        bare = registers()
        c = impact_claim(bare, IMPACT.hasIndicatorValueDelta, delta(bare, 100), [])
        self.assertFalse(conforms(bare, shape, c)[0], "a claim missing its support does not conform")
        # The site's design-time photograph cited as evidence of the count:
        # a photograph is a photograph, whatever it was first taken for —
        # the rule that refused it (a support had to be a statement about
        # the claim) was withdrawn 2026-12-27; the geotag must still fall
        # where the shape asks.
        site_photo = registers()
        c = impact_claim(site_photo, IMPACT.hasIndicatorValueDelta, delta(site_photo, 100),
                         [photograph(site_photo, "bafy-site")])
        self.assertTrue(conforms(site_photo, shape, c)[0], "a photograph taken before the claim conforms")
        literal = registers()
        c = impact_claim(literal, IMPACT.hasIndicatorValueDelta, delta(literal, 100), [])
        literal.add((c, CLAIMONT.isSupportedBy, Literal("bafy-count")))
        self.assertFalse(conforms(literal, shape, c)[0], "a photograph given as a bare content ID does not conform")
        stranger = registers()
        c = impact_claim(stranger, IMPACT.hasIndicatorValueDelta, delta(stranger, 100), receipt_supports(stranger))
        self.assertFalse(conforms(stranger, shape, c)[0], "a receipt does not support a tree count")
        period_shape = CCTSSHP["hasTemporalLocation-claim"]
        data = registers()
        good = impact_claim(data, IMPACT.hasTemporalLocation, period(data, "2028-03-06T00:00:00Z", "2028-03-20T00:00:00Z"),
                            photo_supports(data))
        ok, report = conforms(data, period_shape, good)
        self.assertTrue(ok, report)
        bare = registers()
        c = impact_claim(bare, IMPACT.hasTemporalLocation, period(bare, "2028-03-06T00:00:00Z", "2028-03-20T00:00:00Z"), [])
        self.assertFalse(conforms(bare, period_shape, c)[0], "an unsupported period claim does not conform")

    def test_clean_up_monitoring_corpus_is_complete_for_a_well_formed_impact(self):
        shape = CCTSSHP["CleanUpMonitoring-complete"]
        ok, report = conforms(self.cleaned_impact(), shape, IMPACT_NODE)
        self.assertTrue(ok, report)
        self.assertFalse(conforms(self.cleaned_impact(area="450"), shape, IMPACT_NODE)[0],
                         "cleaning more than the identified waste area does not conform")
        self.assertFalse(conforms(self.cleaned_impact(start="2027-09-01T00:00:00Z"), shape, IMPACT_NODE)[0],
                         "a period beginning before the implemented clean-up date does not conform")
        self.assertFalse(conforms(self.cleaned_impact(typed=False), shape, IMPACT_NODE)[0],
                         "an impact not typed ccts:AreaCleanedImpact is not the corpus's subject")
        integer = self.cleaned_impact()
        integer.set((integer.value(IMPACT_NODE, IMPACT.hasIndicatorValueDelta), RDF.value, Literal(350)))
        self.assertFalse(conforms(integer, shape, IMPACT_NODE)[0],
                         "an area that is not a decimal does not conform (the corpus's own delta shape)")
        # The tree planting corpus holds its delta to a count: a decimal
        # area under it does not conform.
        tree = self.monitored_impact()
        tree.set((tree.value(IMPACT_NODE, IMPACT.hasIndicatorValueDelta), RDF.value,
                  Literal("100.5", datatype=XSD.decimal)))
        self.assertFalse(conforms(tree, CCTSSHP["TreePlantingMonitoring-complete"], IMPACT_NODE)[0],
                         "a decimal delta does not conform to the tree planting corpus's count")

    def test_clean_up_impact_claim_wrapper(self):
        shape = CCTSSHP["CleanUpMonitoring-hasIndicatorValueDelta-claim"]
        data = registers()
        good = impact_claim(data, IMPACT.hasIndicatorValueDelta,
                            delta(data, Literal("350", datatype=XSD.decimal)), photo_supports(data))
        ok, report = conforms(data, shape, good)
        self.assertTrue(ok, report)
        count = registers()
        c = impact_claim(count, IMPACT.hasIndicatorValueDelta, delta(count, 350), photo_supports(count))
        self.assertFalse(conforms(count, shape, c)[0], "a count is not an area")

    def test_impact_applicability_tests_tell_the_types_apart(self):
        tree, cleaned = self.monitored_impact(), self.cleaned_impact()
        for test in ("check-impact-governed-by-ccts",):
            tree.add((ACTIVITY, AIAO.isGovernedBy, II["00000000-0000-4000-8000-000000000001"]))
            cleaned.add((ACTIVITY, AIAO.isGovernedBy, II["00000000-0000-4000-8000-000000000001"]))
            self.assertTrue(self.ask(tree, CCTSSHP[test], IMPACT_NODE))
            self.assertTrue(self.ask(cleaned, CCTSSHP[test], IMPACT_NODE))
        self.assertTrue(self.ask(tree, CCTSSHP["check-impact-of-tree-planting"], IMPACT_NODE))
        self.assertFalse(self.ask(tree, CCTSSHP["check-impact-of-clean-up"], IMPACT_NODE))
        self.assertTrue(self.ask(cleaned, CCTSSHP["check-impact-of-clean-up"], IMPACT_NODE))
        self.assertFalse(self.ask(cleaned, CCTSSHP["check-impact-of-tree-planting"], IMPACT_NODE))
        self.assertFalse(self.ask(self.cleaned_impact(typed=False), CCTSSHP["check-impact-of-clean-up"], IMPACT_NODE),
                         "an impact not typed with the subclass is not the clean-up workflow's")
        elsewhere = self.cleaned_impact()
        elsewhere.set((IMPACT_NODE, IMPACT.isStateDeltaOf, EX.otherSite))
        self.assertFalse(self.ask(elsewhere, CCTSSHP["check-impact-of-clean-up"], IMPACT_NODE),
                         "an impact in a site the activity does not act on is not the workflow's")
        self.assertTrue(self.ask(cleaned, CCTSSHP["check-impact-applies-m002"], IMPACT_NODE))
        self.assertFalse(self.ask(tree, CCTSSHP["check-impact-applies-m002"], IMPACT_NODE))

    def ask(self, data, test, subject=ACTIVITY):
        shapes = shapes_graph()
        query = str(shapes.value(test, IIPLAT.askQuery)
                    ).replace("$this", "?this")
        return bool(data.query(query, initBindings={"this": subject}))

    def test_approved_of_provenance_follows_the_impacts_activity(self):
        """The monitoring step's readiness test asks of the impact whether
        its activity's design is validated: true once every reviewed design
        statement of the activity carries a valid latest review, false while
        one is invalid — exactly as the test asked of the activity itself."""
        test = CCTSSHP["TreePlantingDesignValidation-approved-of-provenance"]
        site_test = CCTSSHP["TreePlantingSiteValidation-approved-of-provenance"]
        data = self.monitored_impact()
        statements, _ = reviewed_design(data)
        self.assertTrue(self.ask(data, test, IMPACT_NODE), "a validated design should ready the impact's monitoring")
        self.assertTrue(self.ask(data, CCTSSHP["TreePlantingDesignValidation-approved"]), "and the activity's own test agrees")
        self.assertTrue(self.ask(data, site_test, IMPACT_NODE),
                        "a validated site — the site the impact is a change in — should ready it too")
        review(data, statements["treeSpecies-proposed"], "treeSpecies-proposed", CCTS_CS.invalid,
               "Not endemic after all.", "1700000001.000000000")
        self.assertFalse(self.ask(data, test, IMPACT_NODE), "an invalid latest review should not ready it")
        review(data, statements["priorLandCover"], "priorLandCover", CCTS_CS.invalid,
               "It is forest.", "1700000001.000000000")
        self.assertFalse(self.ask(data, site_test, IMPACT_NODE), "an invalid site review should not ready it")

    def test_approved_only_when_latest_review_of_every_statement_is_valid(self):
        test = CCTSSHP["TreePlantingDesignValidation-approved"]
        data = design_data()
        statements, _ = reviewed_design(data)
        self.assertTrue(self.ask(data, test), "all valid should approve")
        # A later invalid review of one statement withdraws the approval...
        review(data, statements["treeSpecies-proposed"], "treeSpecies-proposed", CCTS_CS.invalid,
               "Not endemic after all.", "1700000001.000000000")
        self.assertFalse(self.ask(data, test), "a later invalid review should not approve")
        # ...and a still later valid one restores it.
        review(data, statements["treeSpecies-proposed"], "treeSpecies-proposed", CCTS_CS.valid,
               "The owner changed the species.", "1700000002.000000000")
        self.assertTrue(self.ask(data, test), "a later valid review should approve again")
        # A fresh statement by the owner has no review: what changed is
        # re-reviewed, and nothing else.
        fresh = stated(data, "treesNumber-proposed", "1700000003.000000000")
        self.assertFalse(self.ask(data, test), "a restated value without a review should not approve")
        review(data, fresh, "treesNumber-proposed", CCTS_CS.valid, "Fits the area.", "1700000004.000000000")
        self.assertTrue(self.ask(data, test), "the fresh statement's review should approve again")

    def test_tied_reviews_do_not_approve(self):
        """Two reviews of one statement registered at the same timestamp
        are neither the latest: a contradiction cannot pass on the strength
        of the one that says valid, and a later review settles it."""
        test = CCTSSHP["TreePlantingDesignValidation-approved"]
        data = design_data()
        statements, _ = reviewed_design(data)
        review(data, statements["treeSpecies-proposed"], "treeSpecies-proposed", CCTS_CS.invalid,
               "Not endemic.", "1700000001.000000000")
        review(data, statements["treeSpecies-proposed"], "treeSpecies-proposed", CCTS_CS.valid,
               "Endemic.", "1700000001.000000000")
        self.assertFalse(self.ask(data, test), "a tie should not approve")
        review(data, statements["treeSpecies-proposed"], "treeSpecies-proposed", CCTS_CS.valid,
               "Endemic, confirmed.", "1700000002.000000000")
        self.assertTrue(self.ask(data, test), "a later valid review should settle the tie")

    def test_not_approved_while_a_statement_is_unreviewed(self):
        data = design_data()
        for i, member in enumerate(REVIEWED):
            s = stated(data, member, f"1700000000.{i:09d}")
            if member not in ("priorLandCover", "treesNumber-proposed"):
                review(data, s, member, CCTS_CS.valid, "Checked.", f"1700000000.{i + 100:09d}")
        self.assertFalse(self.ask(data, CCTSSHP["TreePlantingDesignValidation-approved"]))
        self.assertFalse(self.ask(data, CCTSSHP["TreePlantingSiteValidation-approved"]),
                         "the site's unreviewed statement keeps the site validation open")

    def test_not_approved_by_an_unmotivated_review(self):
        test = CCTSSHP["TreePlantingDesignValidation-approved"]
        data = design_data()
        for i, member in enumerate(REVIEWED):
            s = stated(data, member, f"1700000000.{i:09d}")
            review(data, s, member, CCTS_CS.valid, "Checked.", f"1700000000.{i + 100:09d}", motivated=(i > 0))
        self.assertFalse(self.ask(data, test))


if __name__ == "__main__":
    unittest.main()

"""The generated corpus shapes are fresh (regeneration is a no-op) and do
what the corpora say: for a tree planting activity whose design the projector
has unwrapped, the design corpus is complete; drop a member and it is not;
nine motivated review statements complete the validation corpus, an
unmotivated one does not; a claim with photographic evidence conforms to its
claim wrapper, one without evidence does not; and the review step's ASK test
is true only when the latest registered judgement on every member is true."""

import subprocess
import sys
import unittest
from pathlib import Path

from pyshacl import validate
from rdflib import BNode, Graph, Literal, Namespace, RDF, URIRef
from rdflib.namespace import XSD

REPO_ROOT = Path(__file__).resolve().parent.parent
SHAPE_FILES = [
    REPO_ROOT / "informationCorpora" / "corpus-shapes.ttl",
    REPO_ROOT / "informationCorpora" / "property-value-shapes.ttl",
    REPO_ROOT / "informationCorpora" / "corpus-constraints.ttl",
    REPO_ROOT / "methodologies" / "applicability-shapes.ttl",
]
DATA_FILES = [
    REPO_ROOT / "ontology" / "ccts-ontology.ttl",
    REPO_ROOT / "glossary" / "ccts-glossary.ttl",
    REPO_ROOT / "methodologies" / "methodologies.ttl",
    REPO_ROOT / "indicators" / "indicators.ttl",
    REPO_ROOT / "catalog" / "official-iris.ttl",
]

CCTS = Namespace("https://independentimpact.org/standards/ccts/")
CCTS_CS = Namespace("https://independentimpact.org/standards/ccts/concepts/")
CCTSSHP = Namespace("https://independentimpact.org/ns/shapes/standards/ccts/")
IIPLAT = Namespace("https://independentimpact.org/ns/vocab/")
CLAIMONT = Namespace("https://w3id.org/claimont/")
DCTERMS = Namespace("http://purl.org/dc/terms/")
IIBOUNT = Namespace("https://independentimpact.org/ns/vocab/bounties/")
HGO = Namespace("https://hashgraphontology.xyz/core/")
SH = Namespace("http://www.w3.org/ns/shacl#")
II = Namespace("https://data.independentimpact.org/")
METH = Namespace("http://independentimpact.org/methodology/")
EX = Namespace("https://example.org/run/")

ACTIVITY, SITE = EX.activity, EX.site
M001 = II["00000000-0000-4000-8000-000000000011"]
IND_TREES = II["00000000-0000-4000-8000-000000000021"]
REVIEW_MEMBERS = [
    "activityType-acceptable", "targetsIndicator-acceptable", "appliesMethodology-acceptable",
    "site-acceptable", "treeSpecies-proposed-acceptable", "treesNumber-proposed-acceptable",
    "plantingDate-proposed-acceptable", "siteAreaHectares-acceptable", "priorLandCover-acceptable",
]


def shapes_graph():
    g = Graph()
    for path in SHAPE_FILES:
        g.parse(path, format="turtle")
    return g


def registers():
    g = Graph()
    for path in DATA_FILES:
        g.parse(path, format="turtle")
    # The registers name the methodology and indicator by their CCTS IRIs; on
    # the ledger the official IRIs carry the same edges (official-iris.ttl).
    same = dict(g.subject_objects(
        URIRef("http://www.w3.org/2002/07/owl#sameAs")))
    for ccts_iri, official in same.items():
        for p, o in list(g.predicate_objects(ccts_iri)):
            g.add((official, p, same.get(o, o)))
    return g


def design_data():
    g = registers()
    g.add((ACTIVITY, RDF.type, CCTS.TreePlantingActivity))
    g.add((ACTIVITY, IIPLAT.title, Literal("Riverbank planting")))
    g.add((ACTIVITY, CCTS.activityType, CCTS_CS["tree-planting"]))
    g.add((ACTIVITY, CCTS.targetsIndicator, IND_TREES))
    g.add((ACTIVITY, IIPLAT.appliesMethodology, M001))
    g.add((ACTIVITY, CCTS.site, SITE))
    g.add((ACTIVITY, CCTS["treeSpecies-proposed"], Literal("Malus domestica")))
    g.add((ACTIVITY, CCTS["treesNumber-proposed"], Literal(120)))
    g.add((ACTIVITY, CCTS["plantingDate-proposed"],
          Literal("2027-03-01", datatype=XSD.date)))
    g.add((SITE, RDF.type, CCTS.PlantingSite))
    g.add((SITE, RDF.type, CCTS.Site))
    g.add((SITE, CCTS.sitePhotoCid, Literal("bafy-site")))
    g.add((SITE, CCTS.photoLatitude, Literal("-20.1", datatype=XSD.decimal)))
    g.add((SITE, CCTS.photoLongitude, Literal("57.5", datatype=XSD.decimal)))
    g.add((SITE, CCTS.siteAreaHectares, Literal("2.5", datatype=XSD.decimal)))
    g.add((SITE, CCTS.priorLandCover, CCTS_CS.grassland))
    return g


def review_statement(g, member, value, motivation, timestamp, motivated=True):
    s = BNode()
    g.add((s, RDF.type, RDF.Statement))
    g.add((s, RDF.subject, ACTIVITY))
    g.add((s, RDF.predicate, CCTS[member]))
    g.add((s, RDF.object, Literal(value)))
    if motivated:
        g.add((s, IIPLAT.motivation, Literal(motivation)))
    delivery, record = BNode(), BNode()
    g.add((delivery, RDF.type, IIBOUNT.CorpusDeliverable))
    g.add((delivery, IIBOUNT.isDeliverableFor, EX.task))
    g.add((delivery, IIBOUNT.submissionRecord, record))
    g.add((delivery, DCTERMS.hasPart, s))
    g.add((record, HGO.hasConsensusTimestamp, Literal(timestamp)))
    return s


def claim(g, prop, value, with_evidence=True):
    c = BNode()
    g.add((c, RDF.type, CLAIMONT.Claim))
    g.add((c, CLAIMONT.hasSubject, ACTIVITY))
    g.add((c, CLAIMONT.hasPredicate, CCTS[prop]))
    g.add((c, CLAIMONT.hasObject, value))
    if with_evidence:
        e = BNode()
        g.add((c, CLAIMONT.isSupportedBy, e))
        g.add((e, RDF.type, CCTS.Evidence))
        g.add((e, CCTS.evidenceKind, CCTS_CS["geotagged-photograph"]))
        g.add((e, CCTS.evidenceContentCid, Literal("bafy-photo")))
        g.add((e, CCTS.photoLatitude, Literal("-20.1", datatype=XSD.decimal)))
        g.add((e, CCTS.photoLongitude, Literal("57.5", datatype=XSD.decimal)))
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
        data.remove((SITE, CCTS.priorLandCover, None))
        ok, _ = conforms(
            data, CCTSSHP["TreePlantingDesign-complete"], ACTIVITY)
        self.assertFalse(ok)

    def test_design_inconsistent_with_registers_does_not_conform(self):
        data = design_data()
        data.set((ACTIVITY, CCTS.activityType, CCTS_CS["community-clean-up"]))
        ok, _ = conforms(
            data, CCTSSHP["TreePlantingDesign-complete"], ACTIVITY)
        self.assertFalse(ok)

    def test_fully_answered_validation_corpus_is_complete(self):
        data = design_data()
        for i, member in enumerate(REVIEW_MEMBERS):
            review_statement(data, member, True, "Checked.",
                             f"1700000000.{i:09d}")
        ok, report = conforms(
            data, CCTSSHP["TreePlantingDesignValidation-complete"], ACTIVITY)
        self.assertTrue(ok, report)

    def test_unmotivated_judgement_does_not_complete_the_corpus(self):
        data = design_data()
        for i, member in enumerate(REVIEW_MEMBERS):
            review_statement(data, member, True, "Checked.",
                             f"1700000000.{i:09d}", motivated=(i > 0))
        ok, _ = conforms(
            data, CCTSSHP["TreePlantingDesignValidation-complete"], ACTIVITY)
        self.assertFalse(ok)

    def test_claim_wrapper_requires_evidence(self):
        data = registers()
        good = claim(data, "treesNumber-implemented", Literal(118))
        bad = claim(data, "treesNumber-implemented",
                    Literal(118), with_evidence=False)
        self.assertTrue(
            conforms(data, CCTSSHP["treesNumber-implemented-claim"], good)[0])
        self.assertFalse(
            conforms(data, CCTSSHP["treesNumber-implemented-claim"], bad)[0])

    def test_review_statement_wrapper_checks_predicate_and_value(self):
        data = registers()
        good = review_statement(
            data, "treeSpecies-proposed-acceptable", True, "Endemic.", "1700000000.000000001")
        wrong_value = review_statement(
            data, "treeSpecies-proposed-acceptable", "yes", "Endemic.", "1700000000.000000002")
        self.assertTrue(
            conforms(data, CCTSSHP["treeSpecies-proposed-acceptable-statement"], good)[0])
        self.assertFalse(conforms(
            data, CCTSSHP["treeSpecies-proposed-acceptable-statement"], wrong_value)[0])

    def implemented_tree(self):
        data = design_data()
        data.add(
            (ACTIVITY, CCTS["treeSpecies-implemented"], Literal("Malus domestica")))
        data.add((ACTIVITY, CCTS["treesNumber-implemented"], Literal(118)))
        data.add((ACTIVITY, CCTS["plantingDate-implemented"],
                 Literal("2027-03-05", datatype=XSD.date)))
        return data

    def test_monitoring_constraints_twelve_months_and_surviving_at_most_planted(self):
        shape = CCTSSHP["TreePlantingMonitoring-complete"]
        data = self.implemented_tree()
        data.add((ACTIVITY, CCTS.survivalCheckDate,
                 Literal("2028-03-06", datatype=XSD.date)))
        data.add((ACTIVITY, CCTS.treesSurviving, Literal(100)))
        data.add((ACTIVITY, CCTS.survivalRate,
                 Literal("0.85", datatype=XSD.decimal)))
        ok, report = conforms(data, shape, ACTIVITY)
        self.assertTrue(ok, report)
        early = self.implemented_tree()
        early.add((ACTIVITY, CCTS.survivalCheckDate,
                  Literal("2027-09-01", datatype=XSD.date)))
        early.add((ACTIVITY, CCTS.treesSurviving, Literal(100)))
        early.add((ACTIVITY, CCTS.survivalRate,
                  Literal("0.85", datatype=XSD.decimal)))
        self.assertFalse(conforms(early, shape, ACTIVITY)[
                         0], "a check before twelve months does not conform")
        too_many = self.implemented_tree()
        too_many.add((ACTIVITY, CCTS.survivalCheckDate,
                     Literal("2028-03-06", datatype=XSD.date)))
        too_many.add((ACTIVITY, CCTS.treesSurviving, Literal(200)))
        too_many.add((ACTIVITY, CCTS.survivalRate,
                     Literal("0.85", datatype=XSD.decimal)))
        self.assertFalse(conforms(too_many, shape, ACTIVITY)[
                         0], "more surviving than planted does not conform")

    def test_clean_up_monitoring_within_the_waste_area(self):
        shape = CCTSSHP["CleanUpMonitoring-complete"]
        data = registers()
        data.add((ACTIVITY, RDF.type, CCTS.CommunityCleanUpActivity))
        data.add((ACTIVITY, CCTS.site, SITE))
        data.add((SITE, RDF.type, CCTS.CleanUpSite))
        data.add((SITE, CCTS.wasteAreaSqm, Literal("400", datatype=XSD.decimal)))
        data.add((ACTIVITY, CCTS.areaCleanedSqm,
                 Literal("350", datatype=XSD.decimal)))
        ok, report = conforms(data, shape, ACTIVITY)
        self.assertTrue(ok, report)
        data.set((ACTIVITY, CCTS.areaCleanedSqm,
                 Literal("450", datatype=XSD.decimal)))
        self.assertFalse(conforms(data, shape, ACTIVITY)[
                         0], "cleaning more than the identified waste area does not conform")

    def ask(self, data, test):
        shapes = shapes_graph()
        query = str(shapes.value(test, IIPLAT.askQuery)
                    ).replace("$this", "?this")
        return bool(data.query(query, initBindings={"this": ACTIVITY}))

    def test_approved_only_when_latest_judgement_on_every_member_is_true(self):
        test = CCTSSHP["TreePlantingDesignValidation-approved"]
        data = design_data()
        for i, member in enumerate(REVIEW_MEMBERS):
            review_statement(data, member, True, "Checked.",
                             f"1700000000.{i:09d}")
        self.assertTrue(self.ask(data, test), "all true should approve")
        # A later false judgement on one member withdraws the approval...
        review_statement(
            data, REVIEW_MEMBERS[4], False, "Not endemic after all.", "1700000001.000000000")
        self.assertFalse(self.ask(data, test),
                         "a later false should not approve")
        # ...and a still later true one restores it.
        review_statement(
            data, REVIEW_MEMBERS[4], True, "Owner changed the species.", "1700000002.000000000")
        self.assertTrue(self.ask(data, test),
                        "a later true should approve again")

    def test_not_approved_while_a_member_is_unanswered(self):
        test = CCTSSHP["TreePlantingDesignValidation-approved"]
        data = design_data()
        for i, member in enumerate(REVIEW_MEMBERS[:-1]):
            review_statement(data, member, True, "Checked.",
                             f"1700000000.{i:09d}")
        self.assertFalse(self.ask(data, test))


if __name__ == "__main__":
    unittest.main()

"""The bounty templates of the review steps, against the platform's rules for
a template (ii-backend TS-0001 "Bounty templates"; TS-0003 "Bounty-anchored
steps"; the platform shapes iishpbount:BountyTemplate, iishpbount:BountyTask,
iishpbount:BountySeat and iishape:WorkflowStep) and against CCTS's own
corpora and reputation rules (informationCorpora/, reputationRequirements/):
every bounty-anchored step carries exactly one template, authored in the
*-bounty-templates.jsonld beside its process graph under the step's own IRI;
a template is an iibount:BountyTemplate with a REVIEW type, four whole-field
duration offsets in strictly increasing order from a positive team assembly
offset, one expert seat — excluding the workflow subject's author — holding
one task, and none of the members the instantiation adds; its task requires
the step's review corpus as its deliverable (iibount:requiredDeliverableCorpus,
the corpus the step produces), requires KSR in exactly the knowledge domains
the step's methodology requires — at the minimum the mandate's review
requirements set — and names no adjustment rules (a standard specifies none
for the Prototype); and placeholders stand only in titles and descriptions,
and only the two the platform fills."""

import re
import unittest
from pathlib import Path

from rdflib import BNode, Graph, Literal, Namespace, RDF, SKOS, URIRef, XSD
from rdflib.collection import Collection

REPO_ROOT = Path(__file__).resolve().parent.parent
PROCESS_DIR = REPO_ROOT / "dataRequirements" / "process-graphs"

IIPLAT = Namespace("https://independentimpact.org/ns/vocab/")
IIBOUNT = Namespace("https://independentimpact.org/ns/vocab/bounties/")
DCTERMS = Namespace("http://purl.org/dc/terms/")
HGO = Namespace("https://hashgraphontology.xyz/core/")
CCTS = Namespace("https://independentimpact.org/standards/ccts/")
CCTS_WF = Namespace("https://independentimpact.org/standards/ccts/workflows/")
CCTS_KD = Namespace("https://independentimpact.org/standards/ccts/knowledgeDomains/")
CCTS_RR = Namespace("https://independentimpact.org/standards/ccts/reputationRequirements/")
CCTS_M = Namespace("https://independentimpact.org/standards/ccts/methodologies/")

REVIEW = URIRef("https://independentimpact.org/ns/config/bounty-types#REVIEW")
EXPERT = URIRef("https://independentimpact.org/ns/config/bounty-seat-types#EXPERT")

# The review steps: (step local name, mandate, methodology local name).
REVIEW_STEPS = {
    "reg-s2-m001": ("validation", "ccts-m001"),
    "reg-s2-m002": ("validation", "ccts-m002"),
    "impl-s2-m001": ("verification", "ccts-m001"),
    "impl-s2-m002": ("verification", "ccts-m002"),
    "mv-s2-m001": ("verification", "ccts-m001"),
    "mv-s2-m002": ("verification", "ccts-m002"),
}
SEAT_EXCLUSION = URIRef("https://independentimpact.org/ns/config/bounty-seat-exclusions#WORKFLOW_SUBJECT_AUTHOR")
MANDATE_ACTION = {"validation": CCTS_RR["submit-validation-review"], "verification": CCTS_RR["submit-verification-review"]}

OFFSETS = (
    IIBOUNT.teamAssemblyPhaseOffset,
    IIBOUNT.missionPhaseOffset,
    IIBOUNT.disputeLodgingPhaseOffset,
    IIBOUNT.disputeResolutionPhaseOffset,
)
# iishpbount:BountyTemplate's pattern: the XML Schema form, whole fields only.
DURATION = re.compile(r"^P([0-9]+Y)?([0-9]+M)?([0-9]+D)?(T([0-9]+H)?([0-9]+M)?([0-9]+S)?)?$")
# What a template leaves open or never carries (TS-0001 "The template").
ABSENT = (
    IIBOUNT.teamAssemblyPhaseStart, IIBOUNT.missionPhaseStart,
    IIBOUNT.disputeLodgingPhaseStart, IIBOUNT.disputeResolutionPhaseStart,
    IIBOUNT.unspentFundsReturnAccount, IIBOUNT.subject, IIBOUNT.forWorkflowStep,
    IIPLAT.workflowSubject, IIPLAT.workflowRun, IIBOUNT.terminatedAt,
    IIBOUNT.isHeldBy, IIBOUNT.holderReputationAccount, IIBOUNT.holderRewardAccount,
    IIBOUNT.claimedAt, IIBOUNT.taskOutcome,
)
PLACEHOLDER = re.compile(r"\{\{([^{}]*)\}\}")
PLACEHOLDERS = {"subject", "subjectTitle"}


def process_graphs():
    graph = Graph()
    for path in sorted(PROCESS_DIR.glob("*.ttl")):
        graph.parse(path, format="turtle")
    return graph


def templates_graph():
    graph = Graph()
    for path in sorted(PROCESS_DIR.glob("*-bounty-templates.jsonld")):
        graph.parse(path, format="json-ld")
    return graph


def corpus_graph():
    graph = Graph()
    for path in sorted(p for p in REPO_ROOT.rglob("*.ttl") if "_to_delete" not in p.parts):
        if "tests" in path.parts:
            continue
        graph.parse(path, format="turtle")
    return graph


def months_days_seconds(duration):
    """An xsd:duration's (months, days, seconds) — enough to order whole-field
    durations that differ in one unit, as a template's offsets do."""
    m = re.match(r"^P(?:(\d+)Y)?(?:(\d+)M)?(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?$", duration)
    y, mo, d, h, mi, s = (int(x or 0) for x in m.groups())
    return (y * 12 + mo, d, h * 3600 + mi * 60 + s)


class BountyTemplateTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.processes = process_graphs()
        cls.templates = templates_graph()
        cls.corpus = corpus_graph()

    # --- placement ---------------------------------------------------------

    def test_every_review_step_carries_its_own_template_and_no_other_step_any(self):
        for step in self.processes.subjects(RDF.type, IIPLAT.WorkflowStep):
            name = str(step)[len(CCTS_WF):]
            named = list(self.processes.objects(step, IIPLAT.bountyTemplate))
            with self.subTest(step=name):
                if name in REVIEW_STEPS:
                    self.assertEqual(named, [URIRef(f"{step}/bounty-template")],
                                     "a bounty-anchored step carries exactly one template, <step>/bounty-template")
                    self.assertIn((named[0], RDF.type, IIBOUNT.BountyTemplate), self.templates,
                                  "the template is defined in a *-bounty-templates.jsonld beside the process graph")
                else:
                    self.assertEqual(named, [], "only the review steps are bounty-anchored")

    def test_every_template_belongs_to_a_review_step(self):
        for template in self.templates.subjects(RDF.type, IIBOUNT.BountyTemplate):
            with self.subTest(template=str(template)):
                self.assertTrue(str(template).endswith("/bounty-template"))
                step = URIRef(str(template)[: -len("/bounty-template")])
                self.assertIn(str(step)[len(CCTS_WF):], REVIEW_STEPS)
                self.assertIn((step, IIPLAT.bountyTemplate, template), self.processes)

    # --- the template's own form ------------------------------------------

    def test_template_form(self):
        for template in self.templates.subjects(RDF.type, IIBOUNT.BountyTemplate):
            g = self.templates
            with self.subTest(template=str(template)):
                self.assertEqual(list(g.objects(template, IIBOUNT.bountyType)), [REVIEW])
                self.assertEqual(len(list(g.objects(template, DCTERMS.title))), 1)
                self.assertEqual(len(list(g.objects(template, DCTERMS.description))), 1)
                for member in ABSENT:
                    self.assertEqual(list(g.objects(template, member)), [],
                                     f"a template carries no {member}")
                offsets = []
                for predicate in OFFSETS:
                    values = list(g.objects(template, predicate))
                    self.assertEqual(len(values), 1, f"exactly one {predicate}")
                    value = values[0]
                    self.assertEqual(value.datatype, XSD.duration)
                    self.assertRegex(str(value), DURATION)
                    offsets.append(months_days_seconds(str(value)))
                self.assertGreater(offsets[0], (0, 0, 0), "the team assembly phase starts strictly after instantiation")
                self.assertEqual(offsets, sorted(set(offsets)), "the four offsets put the phase starts in strictly increasing order")
                tasks = list(g.objects(template, IIBOUNT.hasTask))
                seats = list(g.objects(template, IIBOUNT.hasSeat))
                self.assertEqual(tasks, [URIRef(f"{template}/tasks/1")], "one task, addressed beneath the template")
                self.assertEqual(seats, [URIRef(f"{template}/seats/1")], "one seat, addressed beneath the template")
                self.assertIn((tasks[0], RDF.type, IIBOUNT.BountyTask), g)
                self.assertIn((seats[0], RDF.type, IIBOUNT.BountySeat), g)
                self.assertEqual(list(g.objects(seats[0], IIBOUNT.seatType)), [EXPERT],
                                 "the Prototype admits expert seats only; the trainee seat of Peer Review FR5 joins at the MVE")
                self.assertEqual(list(g.objects(seats[0], IIBOUNT.seatExclusion)), [SEAT_EXCLUSION],
                                 "a review seat excludes the workflow subject's author")
                self.assertEqual(list(g.objects(tasks[0], IIBOUNT.isAssignedToSeat)), seats)
                self.assertEqual(len(list(g.objects(tasks[0], DCTERMS.description))), 1)
                rewards = list(g.objects(tasks[0], IIBOUNT.hasReward))
                self.assertEqual(len(rewards), 1)
                self.assertEqual(list(g.objects(rewards[0], IIBOUNT.rewardAsset)), [HGO.HBAR],
                                 "the Prototype escrows and pays HBAR only")
                amount = g.value(rewards[0], IIBOUNT.rewardAmount)
                self.assertEqual(amount.datatype, XSD.integer)
                self.assertGreater(int(amount), 0)

    def test_placeholders_only_in_titles_and_descriptions_and_only_the_closed_set(self):
        for s, p, o in self.templates:
            if not isinstance(o, Literal):
                continue
            text = str(o)
            with self.subTest(subject=str(s), predicate=str(p)):
                if p in (DCTERMS.title, DCTERMS.description):
                    for found in PLACEHOLDER.findall(text):
                        self.assertIn(found, PLACEHOLDERS, f"{{{{{found}}}}} is outside the closed placeholder set")
                    self.assertNotRegex(text.replace("{{", "").replace("}}", ""), r"[{}]",
                                        "a lone brace is a template error; a template has no escape for a literal {{")
                else:
                    self.assertNotIn("{{", text, "placeholders stand only in titles and descriptions")

    # --- against CCTS's review requirements ---------------------------------

    def methodology_domains(self, code):
        methodology = CCTS_M[code]
        domains = set(self.corpus.objects(methodology, CCTS.requiresKnowledgeDomain))
        self.assertTrue(domains, f"{code} names its knowledge domains")
        return domains

    def requirement_minimum(self, mandate, domain):
        """The minimum the mandate's review requirement sets for the domain
        (ksr-rules.ttl: the requirement the mandate's review action carries
        under iiplat:hasReputationRule)."""
        for rule in self.corpus.objects(MANDATE_ACTION[mandate], IIPLAT.hasReputationRule):
            if (rule, RDF.type, IIPLAT.ReputationRequirement) in self.corpus \
                    and (rule, IIPLAT.reputationDomain, domain) in self.corpus:
                return int(self.corpus.value(rule, IIPLAT.minimumReputationScore))
        self.fail(f"no {mandate} review requirement in {domain}")

    def adjustment_rules(self, mandate, domain, outcome):
        """The adjustment rules the mandate's review event carries in the domain."""
        event = CCTS_RR[f"{mandate}-review-{outcome}"]
        return {
            rule for rule in self.corpus.objects(event, IIPLAT.hasReputationRule)
            if (rule, RDF.type, IIPLAT.ReputationAdjustmentRule) in self.corpus
            and (rule, IIPLAT.reputationDomain, domain) in self.corpus
        }

    def test_task_requires_the_methodology_domains_at_the_mandate_minimum(self):
        for name, (mandate, code) in REVIEW_STEPS.items():
            task = URIRef(f"{CCTS_WF}{name}/bounty-template/tasks/1")
            g = self.templates
            with self.subTest(step=name):
                step = CCTS_WF[name]
                corpus = self.processes.value(step, IIPLAT.producesCorpus)
                self.assertIsNotNone(corpus, f"{name} produces a corpus")
                self.assertEqual(list(g.objects(task, IIBOUNT.requiredDeliverableCorpus)), [corpus],
                                 "the task delivers the review corpus the step produces")
                self.assertEqual(list(g.objects(task, IIBOUNT.requiredDeliverableType)), [],
                                 "a review task delivers a corpus, not a node of a class")
                required = {}
                for req in g.objects(task, IIPLAT.hasReputationRequirement):
                    self.assertIn((req, RDF.type, IIPLAT.ReputationRequirement), g)
                    self.assertEqual(list(g.objects(req, IIPLAT.reputationAction)), [],
                                     "a task's requirement names no action (the member is retired): the task is the action")
                    domain = g.value(req, IIPLAT.reputationDomain)
                    self.assertNotIn(domain, required, "at most one requirement per domain")
                    required[domain] = int(g.value(req, IIPLAT.minimumReputationScore))
                domains = self.methodology_domains(code)
                self.assertEqual(set(required), domains,
                                 f"the template requires exactly {code}'s knowledge domains")
                for domain in domains:
                    self.assertIn((domain, RDF.type, IIPLAT.ReputationDomain), self.corpus)
                    self.assertEqual(required[domain], self.requirement_minimum(mandate, domain),
                                     f"the minimum in {domain} is the {mandate} review requirement's")

    def test_task_names_no_adjustment_rules(self):
        """A standard specifies no reputation adjustment rules for the
        Prototype (decided 2026-11-29): the KSR ruleset keeps its adjustment
        rules as later-phase design, and no template names them."""
        for name in REVIEW_STEPS:
            task = URIRef(f"{CCTS_WF}{name}/bounty-template/tasks/1")
            g = self.templates
            with self.subTest(step=name):
                for predicate in (IIBOUNT.acceptanceRule, IIBOUNT.rejectionRule, IIBOUNT.noSubmissionRule):
                    self.assertEqual(set(g.objects(task, predicate)), set(),
                                     f"a Prototype template names no {predicate}")

if __name__ == "__main__":
    unittest.main()

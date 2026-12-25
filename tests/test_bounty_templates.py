"""The bounty templates of the review steps, against the platform's rules for
a template (ii-backend TS-0001 "Bounty templates"; TS-0003 "Bounty-anchored
steps"; the platform shapes iishpbount:BountyTemplate, iishpbount:BountyTask,
iishpbount:BountySeat and iishape:WorkflowStep) and against CCTS's own
corpora, actions and reputation rules (informationCorpora/, actions/,
reputationRequirements/): every bounty-anchored step carries exactly one
template, authored in the *-bounty-templates.jsonld beside its process graph
under the step's own IRI; a template is an iibount:BountyTemplate with a
REVIEW type, four whole-field duration offsets in strictly increasing order
from a positive team assembly offset, one expert seat — excluding the
workflow subject's author — holding every task, and none of the members the
instantiation adds; its tasks are the review-value actions of the corpus the
step produces, one task per reviewed property (iibount:taskAction) and
nothing a task is filled with (no subject, no requirements) nor any
adjustment rule; the step's own rule adds exactly the knowledge domain its
methodology demands beyond the actions' field verification; and
placeholders stand only in titles and descriptions, and only the two the
platform fills."""

import re
import unittest
from pathlib import Path

from rdflib import BNode, Graph, Literal, Namespace, RDF, SKOS, URIRef, XSD
from rdflib.collection import Collection

REPO_ROOT = Path(__file__).resolve().parent.parent
PROCESS_DIR = REPO_ROOT / "workflows"

IIPLAT = Namespace("https://independentimpact.org/ns/vocab/")
IIBOUNT = Namespace("https://independentimpact.org/ns/vocab/bounties/")
DCTERMS = Namespace("http://purl.org/dc/terms/")
HGO = Namespace("https://hashgraphontology.xyz/core/")
CCTS = Namespace("https://independentimpact.org/standards/ccts/")
CCTS_WF = Namespace("https://independentimpact.org/standards/ccts/workflows/")
CCTS_KD = Namespace("https://independentimpact.org/standards/ccts/knowledgeDomains/")
CCTS_RR = Namespace("https://independentimpact.org/standards/ccts/reputationRequirements/")
CCTS_M = Namespace("https://independentimpact.org/standards/ccts/methodologies/")
CCTS_IC = Namespace("https://independentimpact.org/standards/ccts/informationCorpora/")

REVIEW = URIRef("https://independentimpact.org/ns/config/bounty-types#REVIEW")
EXPERT = URIRef("https://independentimpact.org/ns/config/bounty-seat-types#EXPERT")

# The review steps: (step local name, mandate, methodology local name).
REVIEW_STEPS = {
    "reg-s3-m001": ("validation", "ccts-m001"),
    "reg-s4-m001": ("validation", "ccts-m001"),
    "reg-s3-m002": ("validation", "ccts-m002"),
    "reg-s4-m002": ("validation", "ccts-m002"),
    "impl-s2-m001": ("verification", "ccts-m001"),
    "impl-s2-m002": ("verification", "ccts-m002"),
    "tpmv-s2-m001": ("verification", "ccts-m001"),
    "cumv-s2-m002": ("verification", "ccts-m002"),
}
SEAT_EXCLUSION = URIRef("https://independentimpact.org/ns/config/bounty-seat-exclusions#WORKFLOW_SUBJECT_AUTHOR")
# The requirement every review action carries (ksr-rules.ttl, shared by all
# of them) and its domain — what a step's own rule adds to or raises.
COMMON_RULE = CCTS_RR["req-review-field-verification"]
COMMON_DOMAIN = CCTS_KD["field-verification"]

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
    for path in sorted(PROCESS_DIR.glob("*/*-process.ttl")):
        graph.parse(path, format="turtle")
    return graph


def templates_graph():
    graph = Graph()
    for path in sorted(PROCESS_DIR.glob("*/*-bounty-templates.jsonld")):
        graph.parse(path, format="json-ld")
    return graph


def corpus_graph():
    graph = Graph()
    for path in sorted(REPO_ROOT.rglob("*.ttl")):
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
                tasks = sorted(g.objects(template, IIBOUNT.hasTask), key=str)
                seats = list(g.objects(template, IIBOUNT.hasSeat))
                self.assertTrue(tasks, "at least one task")
                self.assertEqual(set(tasks), {URIRef(f"{template}/tasks/{n}") for n in range(1, len(tasks) + 1)},
                                 "the tasks are numbered 1.. beneath the template")
                self.assertLessEqual(len(tasks), 16, "TS-0001: at most 16 tasks")
                self.assertEqual(seats, [URIRef(f"{template}/seats/1")], "one seat, addressed beneath the template")
                self.assertIn((seats[0], RDF.type, IIBOUNT.BountySeat), g)
                self.assertEqual(list(g.objects(seats[0], IIBOUNT.seatType)), [EXPERT],
                                 "the Prototype admits expert seats only; the trainee seat of Peer Review FR5 joins at the MVE")
                self.assertEqual(list(g.objects(seats[0], IIBOUNT.seatExclusion)), [SEAT_EXCLUSION],
                                 "a review seat excludes the workflow subject's author")
                for task in tasks:
                    self.assertIn((task, RDF.type, IIBOUNT.BountyTask), g)
                    self.assertEqual(list(g.objects(task, IIBOUNT.isAssignedToSeat)), seats)
                    self.assertEqual(len(list(g.objects(task, DCTERMS.description))), 1)
                    rewards = list(g.objects(task, IIBOUNT.hasReward))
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

    # --- against CCTS's actions and reputation rules -----------------------

    def methodology_domains(self, code):
        methodology = CCTS_M[code]
        domains = set(self.corpus.objects(methodology, CCTS.requiresKnowledgeDomain))
        self.assertTrue(domains, f"{code} names its knowledge domains")
        return domains

    def review_actions(self, corpus):
        """The review-value actions of a review corpus: those whose review
        predicate and whose motivating finding's property are members, and
        which cover the corpus's subject class (iiplat:forSubjectClass —
        naming none, or the corpus's own; the two types' monitoring
        verification corpora share their members, and the subject class
        tells their review actions apart)."""
        members = set(self.corpus.objects(corpus, DCTERMS.hasPart))
        subject_class = self.corpus.value(corpus, IIPLAT.forSubjectClass)
        out = set()
        for action in self.corpus.subjects(RDF.type, IIPLAT.ReviewValue):
            motivating = list(self.corpus.objects(action, IIPLAT.motivateWith))
            finding = self.corpus.value(motivating[0], IIPLAT.forProperty) if len(motivating) == 1 else None
            named = set(self.corpus.objects(action, IIPLAT.forSubjectClass))
            if (self.corpus.value(action, IIPLAT.reviewPredicate) in members and finding in members
                    and (not named or subject_class in named)):
                out.add(action)
        return out

    def test_tasks_are_the_review_actions_of_the_corpus_the_step_produces(self):
        for name, (mandate, code) in REVIEW_STEPS.items():
            g = self.templates
            with self.subTest(step=name):
                step = CCTS_WF[name]
                corpus = self.processes.value(step, IIPLAT.producesCorpus)
                self.assertIsNotNone(corpus, f"{name} produces a corpus")
                template = URIRef(f"{step}/bounty-template")
                named = {}
                for task in g.objects(template, IIBOUNT.hasTask):
                    actions = list(g.objects(task, IIBOUNT.taskAction))
                    self.assertEqual(len(actions), 1, "a task names exactly one action")
                    self.assertIn((actions[0], RDF.type, IIPLAT.ReviewValue), self.corpus,
                                  "a review task's action is a review-value action of actions/actions.ttl")
                    self.assertNotIn(actions[0], named, "one task per action")
                    named[actions[0]] = task
                    # What the instantiation fills is not authored (TS-0001 "The template").
                    for predicate in (IIBOUNT.taskSubject, IIPLAT.hasReputationRequirement,
                                      IIBOUNT.requiredDeliverableType, IIBOUNT.requiredDeliverableCorpus):
                        self.assertEqual(list(g.objects(task, predicate)), [], f"a template's task carries no {predicate}")
                self.assertEqual(set(named), self.review_actions(corpus),
                                 "the tasks are exactly the review-value actions of the step's corpus")

    def requirements_of(self, action):
        """The action's requirements by domain: every iiplat:ReputationRequirement it carries."""
        out = {}
        for rule in self.corpus.objects(action, IIPLAT.hasReputationRule):
            self.assertIn((rule, RDF.type, IIPLAT.ReputationRequirement), self.corpus, f"{rule} is a requirement")
            self.assertIn((rule, RDF.type, IIPLAT.ReputationRule), self.corpus)
            domain = self.corpus.value(rule, IIPLAT.reputationDomain)
            self.assertNotIn(domain, out, f"{action} carries at most one requirement per domain")
            out[domain] = int(self.corpus.value(rule, IIPLAT.minimumReputationScore))
        return out

    def test_review_actions_require_field_verification_and_the_step_adds_the_methodology_domain(self):
        """Every review action carries the shared field-verification
        requirement, some carry more (a rule is shared between actions, an
        action carries several); the step's own rule adds the knowledge
        domain its methodology demands — a domain none of its actions
        requires, or one some require at a lower minimum — so that the rule
        adds to the actions' requirements and never relaxes them (TS-0003
        "Bounty-anchored steps", step_rule_not_additive)."""
        self.assertIn((COMMON_RULE, IIPLAT.reputationDomain, COMMON_DOMAIN), self.corpus)
        shared_by_several = {
            rule for rule in self.corpus.subjects(RDF.type, IIPLAT.ReputationRequirement)
            if len(list(self.corpus.subjects(IIPLAT.hasReputationRule, rule))) > 1
        }
        self.assertIn(COMMON_RULE, shared_by_several, "the field-verification requirement is shared by the review actions")
        with_several = {
            action for action in self.corpus.subjects(RDF.type, IIPLAT.ReviewValue)
            if len(list(self.corpus.objects(action, IIPLAT.hasReputationRule))) > 1
        }
        self.assertTrue(with_several, "some review actions carry more than one rule, for demonstration")
        for name, (mandate, code) in REVIEW_STEPS.items():
            with self.subTest(step=name):
                step = CCTS_WF[name]
                corpus = self.processes.value(step, IIPLAT.producesCorpus)
                floor = {}
                for action in self.review_actions(corpus):
                    required = self.requirements_of(action)
                    self.assertIn(COMMON_RULE, set(self.corpus.objects(action, IIPLAT.hasReputationRule)),
                                  f"{action} carries the shared field-verification requirement")
                    self.assertEqual(required[COMMON_DOMAIN], 10)
                    for domain, minimum in required.items():
                        floor[domain] = max(floor.get(domain, 0), minimum)
                rules = list(self.processes.objects(step, IIPLAT.hasReputationRule))
                self.assertEqual(rules, [URIRef(f"{step}/rules/1")], "the step carries one rule of its own, <step>/rules/1")
                rule = rules[0]
                self.assertIn((rule, RDF.type, IIPLAT.ReputationRequirement), self.processes)
                self.assertIn((rule, RDF.type, IIPLAT.ReputationRule), self.processes)
                domain = self.processes.value(rule, IIPLAT.reputationDomain)
                minimum = int(self.processes.value(rule, IIPLAT.minimumReputationScore))
                self.assertNotEqual(domain, COMMON_DOMAIN, "the step's rule is about the methodology's own domain")
                self.assertGreater(minimum, floor.get(domain, 0),
                                   f"the step's rule adds to its actions' requirements in {domain} (never relaxes them)")
                self.assertEqual(set(floor) | {domain}, self.methodology_domains(code),
                                 f"the actions' domains and the step's together are exactly {code}'s knowledge domains")
                self.assertIn((domain, RDF.type, IIPLAT.ReputationDomain), self.corpus)

    def test_task_names_no_adjustment_rules(self):
        """A standard specifies no reputation adjustment rules for the
        Prototype (decided 2026-11-29; deferred 2026-12-04): the KSR ruleset
        keeps its adjustment rules as later-phase design, and no template
        names them."""
        for name in REVIEW_STEPS:
            template = URIRef(f"{CCTS_WF}{name}/bounty-template")
            g = self.templates
            with self.subTest(step=name):
                for task in g.objects(template, IIBOUNT.hasTask):
                    for predicate in (IIBOUNT.acceptanceRule, IIBOUNT.rejectionRule, IIBOUNT.noSubmissionRule):
                        self.assertEqual(set(g.objects(task, predicate)), set(),
                                         f"a Prototype template names no {predicate}")

if __name__ == "__main__":
    unittest.main()

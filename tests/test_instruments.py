"""The instrument register is complete and well-formed: exactly one question
per member of an information corpus (its review predicates aside) — the
question the member's own provide-value action is performed with — each
typed aiao:Instrument and schema:Question, each carrying a schema:name, a
schema:text and an iiplat:measurand, and no question carrying what a question
must not carry (an answer shape, a corpus link, a dcterms:description) — the
measurand's property shape and the corpus's dcterms:hasPart say those. The
other questions are the parts of a composite question (impact:comprises;
their measurands are properties of the answer's object) and the resource
questions — those the provide-resource actions are performed with, which
either a claim's supporting action comprises (iiplat:supportWith →
iiplat:comprisesAction) or a workflow step requires outright
(iiplat:requiresAction: the impact-creation steps; 2026-12-27): each asks
for the resource itself (a photograph, a receipt, an impact) and has no
measurand, since the action gathers an artefact, not information; its parts
are the resource's metadata, or the creation's members. Each is named by
exactly one action or one composite question, none a member's question."""

import unittest
from pathlib import Path

from rdflib import Graph, RDF, Namespace

REPO_ROOT = Path(__file__).resolve().parent.parent
REGISTER = REPO_ROOT / "instruments" / "instruments.ttl"
CORPORA = REPO_ROOT / "informationCorpora" / "information-corpora.ttl"
ACTIONS = REPO_ROOT / "actions" / "actions.ttl"

AIAO = Namespace("http://w3id.org/aiao#")
IMPACT = Namespace("http://w3id.org/impactont#")
SCHEMA = Namespace("https://schema.org/")
IIPLAT = Namespace("https://independentimpact.org/ns/vocab/")
DCTERMS = Namespace("http://purl.org/dc/terms/")
CCTS = Namespace("https://independentimpact.org/standards/ccts/")
CLAIMONT = Namespace("http://w3id.org/claimont#")

FORBIDDEN = (CCTS.hasAnswerShape, CCTS.elicitsProperty, DCTERMS.isPartOf, DCTERMS.description)


class QuestionRegisterTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.register = Graph().parse(REGISTER, format="turtle")
        cls.corpora = Graph().parse(CORPORA, format="turtle")
        cls.actions = Graph().parse(ACTIONS, format="turtle")
        cls.questions = set(cls.register.subjects(RDF.type, AIAO.Instrument))
        # The resource questions — those the provide-resource actions are
        # performed with — and the parts of the composite questions: not a
        # member's question.
        cls.resource_actions = set(cls.actions.subjects(RDF.type, IIPLAT.ProvideResource))
        cls.resource_questions = {
            q for a in cls.resource_actions for q in cls.actions.objects(a, IIPLAT.performWithInstrument)
        }
        cls.part_questions = set(cls.register.objects(None, IMPACT.comprises))
        cls.process_graphs = [Graph().parse(p, format="turtle") for p in sorted((REPO_ROOT / "workflows").glob("*/*-process.ttl"))]
        cls.member_questions = cls.questions - cls.resource_questions - cls.part_questions
        # The members a question answers: every corpus member but the
        # review predicates, which are carried by the reviews themselves
        # (ccts:hasValidationReviewOutcome, ccts:hasVerificationReviewOutcome)
        # and are no question's measurand.
        cls.members = {
            prop
            for corpus in cls.corpora.subjects(RDF.type, IIPLAT.InformationCorpus)
            for prop in cls.corpora.objects(corpus, DCTERMS.hasPart)
            if not str(prop).endswith("ReviewOutcome")
        }

    def test_exactly_one_question_per_corpus_member(self):
        """One member question per (corpus member, subject class the
        question's action covers): a member two corpora of different
        subject classes share — impactont's properties, listed by both
        types' impact corpora — has one question per type."""
        measurands = [
            self.register.value(q, IIPLAT.measurand) for q in self.member_questions
        ]
        expected = []
        for corpus in self.corpora.subjects(RDF.type, IIPLAT.InformationCorpus):
            subject_class = self.corpora.value(corpus, IIPLAT.forSubjectClass)
            for prop in self.corpora.objects(corpus, DCTERMS.hasPart):
                if str(prop).endswith("ReviewOutcome"):
                    continue
                actions = [a for a in self.actions.subjects(IIPLAT.forProperty, prop)
                           if (a, RDF.type, IIPLAT.ProvideValue) in self.actions]
                named = {a: set(self.actions.objects(a, IIPLAT.forSubjectClass)) for a in actions}
                covering = [a for a in actions if not named[a] or subject_class in named[a]]
                self.assertEqual(len(covering), 1, f"{prop} in {corpus}: {len(covering)} provide-value actions cover it")
                expected.append((prop, covering[0]))
        self.assertEqual(
            sorted(map(str, measurands)), sorted(str(prop) for prop, _ in set(expected)),
            "the member questions' measurands are not exactly the corpus members, one each per subject class",
        )

    def test_every_other_question_is_a_resource_question_or_a_part(self):
        """A resource question is performed with by exactly one
        provide-resource action, has no measurand and has parts; every
        provide-resource action is either comprised by exactly one
        supporting action — a provide-value action for
        claimont:isSupportedBy that a claim's action names — or required
        outright by a workflow step (iiplat:requiresAction), never both,
        and every supporting action comprises some; a part is a part of
        exactly one composite question and measures a property of the
        answer's object — never the question's own measurand (a part may
        itself be composite: where a photograph was taken)."""
        for q in self.resource_questions:
            with self.subTest(question=str(q)):
                actions = list(self.actions.subjects(IIPLAT.performWithInstrument, q))
                self.assertEqual(len(actions), 1)
                self.assertIsNone(self.register.value(q, IIPLAT.measurand), "a resource question has no measurand")
                self.assertTrue(list(self.register.objects(q, IMPACT.comprises)), "a resource question has parts")
        supporting = set(self.actions.objects(None, IIPLAT.supportWith))
        required = {a for g in self.process_graphs for a in g.objects(None, IIPLAT.requiresAction)}
        for a in self.resource_actions:
            with self.subTest(action=str(a)):
                comprising = list(self.actions.subjects(IIPLAT.comprisesAction, a))
                self.assertNotEqual(len(comprising) == 1, a in required,
                                    "a provide-resource action is comprised by one supporting action or required by a step")
                if comprising:
                    self.assertIn(comprising[0], supporting)
                    self.assertEqual(self.actions.value(comprising[0], IIPLAT.forProperty), CLAIMONT.isSupportedBy)
                self.assertIsNone(self.actions.value(a, IIPLAT.forProperty), "a provide-resource action names no property")
        for a in supporting:
            with self.subTest(action=str(a)):
                comprised = set(self.actions.objects(a, IIPLAT.comprisesAction))
                self.assertTrue(comprised and comprised <= self.resource_actions)
        for q in self.part_questions:
            with self.subTest(question=str(q)):
                wholes = list(self.register.subjects(IMPACT.comprises, q))
                self.assertEqual(len(wholes), 1)
                self.assertNotEqual(self.register.value(q, IIPLAT.measurand),
                                    self.register.value(wholes[0], IIPLAT.measurand))
        self.assertEqual(self.resource_questions & self.part_questions, set())

    def test_every_question_is_well_formed(self):
        for q in self.questions:
            with self.subTest(question=str(q)):
                self.assertIn((q, RDF.type, SCHEMA.Question), self.register)
                self.assertIsNotNone(self.register.value(q, SCHEMA.name))
                self.assertIsNotNone(self.register.value(q, SCHEMA.text))
                if q not in self.resource_questions:
                    self.assertIsNotNone(self.register.value(q, IIPLAT.measurand))
                for predicate in FORBIDDEN:
                    self.assertIsNone(
                        self.register.value(q, predicate),
                        f"a question must not carry {predicate}",
                    )

    def test_every_schema_question_is_an_instrument(self):
        schema_questions = set(self.register.subjects(RDF.type, SCHEMA.Question))
        self.assertEqual(schema_questions, self.questions)


if __name__ == "__main__":
    unittest.main()

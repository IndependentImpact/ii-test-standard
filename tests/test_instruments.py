"""The instrument register is complete and well-formed: exactly one question
per member of an information corpus (its review predicates aside), each typed aiao:Instrument and
schema:Question, each carrying a schema:name, a schema:text and an
iiplat:measurand that is a member of at least one corpus, and no question
carrying what a question must not carry (an answer shape, a corpus link, a
dcterms:description) — the measurand's property shape and the corpus's
dcterms:hasPart say those."""

import unittest
from pathlib import Path

from rdflib import Graph, RDF, Namespace

REPO_ROOT = Path(__file__).resolve().parent.parent
REGISTER = REPO_ROOT / "instruments" / "instruments.ttl"
CORPORA = REPO_ROOT / "informationCorpora" / "information-corpora.ttl"

AIAO = Namespace("https://w3id.org/aiao/")
SCHEMA = Namespace("https://schema.org/")
IIPLAT = Namespace("https://independentimpact.org/ns/vocab/")
DCTERMS = Namespace("http://purl.org/dc/terms/")
CCTS = Namespace("https://independentimpact.org/standards/ccts/")

FORBIDDEN = (CCTS.hasAnswerShape, CCTS.elicitsProperty, DCTERMS.isPartOf, DCTERMS.description)


class QuestionRegisterTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.register = Graph().parse(REGISTER, format="turtle")
        cls.corpora = Graph().parse(CORPORA, format="turtle")
        cls.questions = set(cls.register.subjects(RDF.type, AIAO.Instrument))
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
        measurands = [
            self.register.value(q, IIPLAT.measurand) for q in self.questions
        ]
        self.assertEqual(
            sorted(map(str, measurands)), sorted(map(str, self.members)),
            "the questions' measurands are not exactly the corpus members, one each",
        )

    def test_every_question_is_well_formed(self):
        for q in self.questions:
            with self.subTest(question=str(q)):
                self.assertIn((q, RDF.type, SCHEMA.Question), self.register)
                self.assertIsNotNone(self.register.value(q, SCHEMA.name))
                self.assertIsNotNone(self.register.value(q, SCHEMA.text))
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

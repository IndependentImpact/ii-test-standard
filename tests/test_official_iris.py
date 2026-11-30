"""The official IRIs (catalog/official-iris.ttl): what the platform evaluates
names the standard and its register entries by the IRIs they are published
under, and every such IRI this repository uses is one the map declares.

While CCTS is unpublished the official IRIs are placeholders
(ii:00000000-0000-4000-8000-0000000000NN); when it is published, each is
replaced by the IRI the platform returned, and this test finds every use."""

import re
import unittest
from pathlib import Path

from rdflib import Graph, URIRef

from ledger import OFFICIAL, REGISTER

REPO_ROOT = Path(__file__).resolve().parent.parent
PLATFORM_IRI = re.compile(r"https://data\.independentimpact\.org/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
REGISTERS = (
    REPO_ROOT / "indicators" / "indicators.ttl",
    REPO_ROOT / "methodologies" / "methodologies.ttl",
)
# Where the platform evaluates the standard's names: its shapes, its workflows' tests, and the ledger-view fixtures.
USES = (
    REPO_ROOT / "informationCorpora" / "property-value-shapes.ttl",
    REPO_ROOT / "informationCorpora" / "corpus-constraints.ttl",
    REPO_ROOT / "informationCorpora" / "corpus-shapes.ttl",
    REPO_ROOT / "workflows" / "applicability-tests.ttl",
    *sorted((REPO_ROOT / "tests" / "fixtures").glob("*.ttl")),
    *sorted((REPO_ROOT / "tests" / "fixtures").glob("*.jsonld")),
)


class OfficialIrisTest(unittest.TestCase):
    def test_the_map_is_one_to_one_onto_platform_iris(self):
        self.assertEqual(len(OFFICIAL), len(REGISTER))
        for official in REGISTER:
            self.assertRegex(str(official), PLATFORM_IRI)

    def test_every_mapped_register_entry_exists(self):
        registers = Graph()
        for path in REGISTERS:
            registers.parse(path, format="turtle")
        for register in OFFICIAL:
            if register == URIRef("https://independentimpact.org/standards/ccts/"):
                continue  # the standard itself
            with self.subTest(register=str(register)):
                self.assertTrue(any(registers.triples((register, None, None))), f"{register} is in no register")

    def test_every_platform_iri_used_is_declared(self):
        declared = {str(o) for o in REGISTER}
        for path in USES:
            for iri in set(PLATFORM_IRI.findall(path.read_text(encoding="utf-8"))):
                with self.subTest(file=str(path.relative_to(REPO_ROOT)), iri=iri):
                    self.assertIn(iri, declared, "a platform IRI the map does not declare")

    def test_the_platform_evaluates_no_register_iri(self):
        """Shapes, tests and ledger-view fixtures name no mapped register IRI by its register name."""
        names = {str(r) for r in OFFICIAL if str(r) != "https://independentimpact.org/standards/ccts/"}
        for path in USES:
            graph = Graph()
            graph.parse(path)
            text = path.read_text(encoding="utf-8")
            for name in names:
                with self.subTest(file=str(path.relative_to(REPO_ROOT)), name=name):
                    used = any(name in (str(s), str(o)) for s, _, o in graph) or name in text
                    self.assertFalse(used, f"{name} is named by its register IRI")


if __name__ == "__main__":
    unittest.main()

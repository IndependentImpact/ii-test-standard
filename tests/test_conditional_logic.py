"""The standard's conditional logic, proven with pyshacl.

Fixture matrix: two fully conformant activities (one per activity type) and
four deliberately broken ones, each isolating one conditional:

- methodology <-> indicator consistency (design SPARQL conditional 1)
- methodology <-> activity-type consistency (design SPARQL conditional 2)
- class <-> activity-type agreement (design SPARQL conditional 3)
- area cleaned <= identified waste area (monitoring cross-node SPARQL)

The valid fixtures also prove targetClass branching: validating BOTH
activity types' shapes at once flags neither valid activity — each detail and
monitoring shape fires only for its own class.
"""

import unittest
from pathlib import Path

from pyshacl import validate
from rdflib import Graph

from ledger import published

REPO_ROOT = Path(__file__).resolve().parent.parent
FIXTURES = REPO_ROOT / "tests" / "fixtures"

# Registers + ontology must be in the data graph: the SPARQL conditionals
# join across them, and targetClass/sh:class resolution follows the
# subclass hierarchy. They are read as the ledger holds them, the register
# entries under their official IRIs (tests/ledger.py), which the fixtures and
# the shapes name.
BACKGROUND = [
    REPO_ROOT / "ontology" / "ccts-ontology.ttl",
    REPO_ROOT / "glossary" / "ccts-glossary.ttl",
    REPO_ROOT / "indicators" / "indicators.ttl",
    REPO_ROOT / "methodologies" / "methodologies.ttl",
]
SHAPE_FILES = [
    REPO_ROOT / "dataRequirements" / "contribution-design-shapes.ttl",
    REPO_ROOT / "dataRequirements" / "monitoring-report-shapes.ttl",
]


def graph_of(paths):
    graph = Graph()
    for path in paths:
        graph.parse(path, format="turtle")
    return graph


def check(fixture_name):
    data = published(graph_of(BACKGROUND))
    data.parse(FIXTURES / fixture_name, format="turtle")
    conforms, _, report = validate(data, shacl_graph=graph_of(SHAPE_FILES))
    return conforms, str(report)


class ConditionalLogicTest(unittest.TestCase):
    def test_valid_tree_activity_conforms(self):
        conforms, report = check("valid-tree.ttl")
        self.assertTrue(conforms, report)

    def test_valid_clean_up_activity_conforms(self):
        conforms, report = check("valid-clean-up.ttl")
        self.assertTrue(conforms, report)

    def test_methodology_must_serve_declared_indicator(self):
        conforms, report = check("invalid-methodology-indicator.ttl")
        self.assertFalse(conforms)
        self.assertIn("does not serve the declared indicator", report)

    def test_methodology_must_serve_declared_activity_type(self):
        conforms, report = check("invalid-methodology-activity-type.ttl")
        self.assertFalse(conforms)
        self.assertIn("does not serve the declared activity type", report)

    def test_class_must_agree_with_activity_type(self):
        conforms, report = check("invalid-class-activity-type.ttl")
        self.assertFalse(conforms)
        self.assertIn("does not agree with its declared activity type", report)

    def test_area_cleaned_cannot_exceed_waste_area(self):
        conforms, report = check("invalid-area-cleaned.ttl")
        self.assertFalse(conforms)
        self.assertIn("cannot exceed the identified waste area", report)

    def test_no_cross_firing_between_activity_types(self):
        # Both activity types in one graph, all shapes at once: still conforms,
        # i.e. the tree shapes never fire on the clean-up activity or vice versa.
        data = published(graph_of(BACKGROUND))
        for fixture in ("valid-tree.ttl", "valid-clean-up.ttl"):
            data.parse(FIXTURES / fixture, format="turtle")
        conforms, _, report = validate(data, shacl_graph=graph_of(SHAPE_FILES))
        self.assertTrue(conforms, str(report))


if __name__ == "__main__":
    unittest.main()

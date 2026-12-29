"""The UI projection under ui/ is what tooling/generate_ui.py derives from the
corpora, the instruments, the actions and the value shapes (--check: a rerun
is a no-op and nothing else lies there); every bundle stays inside
shape2form's parsed subset (minimum-viable-test-standard-spec.md §D.1) and
every field carries a label and help text (§D.2); every field's path comes
from a namespace the build script admits; and the fields' constraints are
the value shapes' — a value shape change reaches the forms."""

import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

from rdflib import Graph, Namespace, RDF, URIRef
from rdflib.collection import Collection

REPO_ROOT = Path(__file__).resolve().parent.parent
UI_DIR = REPO_ROOT / "ui"
VALUE_SHAPES = REPO_ROOT / "informationCorpora" / "property-value-shapes.ttl"
SH = Namespace("http://www.w3.org/ns/shacl#")
UI = Namespace("https://shape2form.dev/vocab/ui#")
CCTS = Namespace("https://independentimpact.org/standards/ccts/")
CCTSSHP = Namespace("https://independentimpact.org/ns/shapes/standards/ccts/")
CCTS_UI = "https://independentimpact.org/standards/ccts/shape2form/"
# What a UI bundle must not use (spec §D.1): those belong in the canonical
# shapes, which remain the validation authority.
FORBIDDEN = {SH["class"], SH.nodeKind, SH["or"], SH["and"], SH.xone, SH.hasValue, SH.qualifiedValueShape,
             SH.qualifiedMinCount, SH.qualifiedMaxCount, SH.sparql, SH.equals, SH.disjoint, SH.lessThan}
PROJECTED = [SH.datatype, SH["in"], SH.minInclusive, SH.maxInclusive, SH.minExclusive, SH.maxExclusive,
             SH.minLength, SH.maxLength, SH.pattern]


def bundles():
    for shapes in sorted(UI_DIR.glob("*-ui-shapes.ttl")):
        slug = shapes.name[: -len("-ui-shapes.ttl")]
        yield slug, shapes, UI_DIR / f"{slug}.overlay.json", UI_DIR / f"{slug}-annotations.ttl"


def property_shapes(graph):
    for form in graph.subjects(RDF.type, SH.NodeShape):
        for ps in graph.objects(form, SH.property):
            yield form, ps


class UiProjectionTest(unittest.TestCase):
    def test_generated_ui_is_fresh(self):
        result = subprocess.run([sys.executable, str(REPO_ROOT / "tooling" / "generate_ui.py"), "--check"],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_one_bundle_per_corpus_with_overlay_and_annotations(self):
        corpora = Graph().parse(REPO_ROOT / "informationCorpora" / "information-corpora.ttl", format="turtle")
        expected = {re.sub(r"(?<!^)(?=[A-Z])", "-", str(c).rsplit("/", 1)[-1]).lower()
                    for c in corpora.subjects(RDF.type, URIRef("https://independentimpact.org/ns/vocab/InformationCorpus"))}
        found = set()
        for slug, shapes, overlay, annotations in bundles():
            found.add(slug)
            self.assertTrue(overlay.exists(), f"{slug}: no overlay")
            self.assertTrue(annotations.exists(), f"{slug}: no annotations")
        self.assertEqual(found, expected, "one bundle per information corpus")

    def test_bundles_stay_inside_the_parsed_subset(self):
        for slug, shapes, _, _ in bundles():
            graph = Graph().parse(shapes, format="turtle")
            with self.subTest(bundle=slug):
                used = {p for _, p, _ in graph if p in FORBIDDEN}
                self.assertEqual(used, set(), f"{slug} uses constraint components outside shape2form's subset")
                for form in graph.subjects(RDF.type, SH.NodeShape):
                    self.assertIsNotNone(graph.value(form, SH.targetClass), f"{form} has no sh:targetClass")
                    self.assertTrue(str(form).startswith(CCTS_UI))
                for form, ps in property_shapes(graph):
                    self.assertTrue(str(ps).startswith(CCTS_UI))
                    self.assertIsNotNone(graph.value(ps, SH.path), f"{ps} has no sh:path")
                    self.assertIsNotNone(graph.value(ps, SH.minCount), f"{ps} has no sh:minCount")
                    node = graph.value(ps, SH.node)
                    if node is not None:
                        self.assertIn((node, RDF.type, SH.NodeShape), graph, f"{ps}: sh:node {node} is not in the bundle")

    def test_every_field_has_a_label_and_help(self):
        for slug, shapes, overlay, annotations in bundles():
            graph = Graph().parse(shapes, format="turtle")
            entries = json.loads(overlay.read_text(encoding="utf-8"))
            ann = Graph().parse(annotations, format="turtle")
            with self.subTest(bundle=slug):
                keys = set()
                for form, ps in property_shapes(graph):
                    key = f"{form}|{graph.value(ps, SH.path)}"
                    keys.add(key)
                    self.assertIn(key, entries, f"{slug}: no overlay entry for {key}")
                    self.assertTrue(entries[key].get("label"), f"{key}: no label")
                    self.assertTrue(entries[key].get("help"), f"{key}: no help")
                    self.assertIn("order", entries[key])
                    self.assertEqual(str(ann.value(ps, UI.label)), entries[key]["label"], f"{ps}: annotation label")
                    self.assertEqual(str(ann.value(ps, UI.help)), entries[key]["help"], f"{ps}: annotation help")
                    if graph.value(ps, SH.node) is not None:
                        self.assertEqual(entries[key].get("widget"), str(UI.subform), f"{key}: a subform's widget")
                self.assertEqual(set(entries), keys, f"{slug}: overlay entries without a field")
                self.assertEqual(set(ann.subjects(UI.label, None)),
                                 {ps for _, ps in property_shapes(graph)}, f"{slug}: annotations ≠ fields")

    def test_paths_come_from_admitted_namespaces(self):
        script = (UI_DIR / "build-bundle.sh").read_text(encoding="utf-8")
        allowed = re.search(r'ALLOWED_PREFIXES="([^"]+)"', script).group(1).split(",")
        for slug, shapes, _, _ in bundles():
            graph = Graph().parse(shapes, format="turtle")
            for _, ps in property_shapes(graph):
                path = str(graph.value(ps, SH.path))
                with self.subTest(bundle=slug, path=path):
                    self.assertTrue(any(path.startswith(a) for a in allowed),
                                    f"{path} is outside the namespaces build-bundle.sh admits")

    def test_constraints_are_the_value_shapes(self):
        """Every field whose path is a corpus member carries exactly the
        projected constraints of that member's value shape (register-backed
        fields excepted: the register supplies their options)."""
        values = Graph().parse(VALUE_SHAPES, format="turtle")
        registry = Graph().parse(UI_DIR / "option-sources.ttl", format="turtle")
        register_backed = {registry.value(ps, SH.path) for ps in registry.subjects(UI.optionSource, None)}

        def projected(shape):
            out = {}
            while shape is not None:
                for p in PROJECTED:
                    v = values.value(shape, p)
                    if v is not None and p not in out:
                        out[p] = tuple(Collection(values, v)) if p == SH["in"] else v
                shape = values.value(shape, SH.node)
            return out

        checked = 0
        for slug, shapes, _, _ in bundles():
            graph = Graph().parse(shapes, format="turtle")
            for _, ps in property_shapes(graph):
                path = graph.value(ps, SH.path)
                local = str(path).rsplit("/", 1)[-1]
                shape = CCTSSHP[f"{local}-value"]
                if path in register_backed or (shape, RDF.type, SH.NodeShape) not in values or path == CCTS.site:
                    continue
                if graph.value(ps, SH.node) is not None:
                    # A subform (a node value — a photograph, a period): its
                    # value shape's constraints are on the node, not the field.
                    continue
                expected = projected(shape)
                actual = {}
                for p in PROJECTED:
                    v = graph.value(ps, p)
                    if v is not None:
                        actual[p] = tuple(Collection(graph, v)) if p == SH["in"] else v
                with self.subTest(bundle=slug, path=str(path)):
                    self.assertEqual(actual, expected, f"{ps}: constraints differ from {shape}")
                    checked += 1
        # The design members and the claimed values; a support's value is
        # entered in the support subform, whose object carries no constraints
        # (they are per predicate, the support wrappers'), so it is not here.
        self.assertGreater(checked, 15)


if __name__ == "__main__":
    unittest.main()

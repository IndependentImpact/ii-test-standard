"""Every form a workflow YAML declares is backed by a real sh:NodeShape in its
declared bundle; a gated (multi-form) step covers every CCTS activity type;
every canonical shape source exists; and the referenced process graph exists."""

import unittest
from pathlib import Path

import yaml
from rdflib import Graph, RDF, Namespace

REPO_ROOT = Path(__file__).resolve().parent.parent
WORKFLOW_DIR = REPO_ROOT / "dataRequirements" / "shape2form" / "workflows"
SH = Namespace("http://www.w3.org/ns/shacl#")
CCTS_UI = "https://independentimpact.org/standards/ccts/shape2form/"

ACTIVITY_TYPES = {
    "https://independentimpact.org/standards/ccts/concepts/tree-planting",
    "https://independentimpact.org/standards/ccts/concepts/community-clean-up",
}


def step_forms(step):
    """Yield (form, bundle, when) for both single-form and gated steps."""
    if "forms" in step:
        for candidate in step["forms"]:
            yield candidate["form"], candidate["bundle"], candidate.get("when")
    else:
        yield step["form"], step["bundle"], None


class WorkflowShapeBackingTest(unittest.TestCase):
    def workflows(self):
        paths = sorted(WORKFLOW_DIR.glob("*.yaml"))
        self.assertTrue(paths, "no workflow definitions found")
        for path in paths:
            yield path, yaml.safe_load(path.read_text())

    def node_shapes(self, bundle):
        graph = Graph()
        graph.parse(REPO_ROOT / bundle, format="turtle")
        return {
            str(s).rsplit("/", 1)[-1]
            for s in graph.subjects(RDF.type, SH.NodeShape)
            if str(s).startswith(CCTS_UI)
        }

    def test_forms_backed_by_node_shapes(self):
        for path, workflow in self.workflows():
            for step in workflow["steps"]:
                for form, bundle, _ in step_forms(step):
                    with self.subTest(workflow=path.name, step=step["id"], form=form):
                        self.assertTrue(
                            (REPO_ROOT / bundle).exists(),
                            f"{path.name}: missing bundle {bundle}",
                        )
                        self.assertIn(
                            form,
                            self.node_shapes(bundle),
                            f"{path.name}: step {step['id']} names form {form} "
                            f"with no backing sh:NodeShape in {bundle}",
                        )

    def test_gated_steps_cover_every_activity_type(self):
        for path, workflow in self.workflows():
            for step in workflow["steps"]:
                if "forms" not in step:
                    continue
                with self.subTest(workflow=path.name, step=step["id"]):
                    self.assertIn("selected_by", step)
                    covered = {when for _, _, when in step_forms(step)}
                    self.assertEqual(
                        covered,
                        ACTIVITY_TYPES,
                        f"{path.name}: gated step {step['id']} does not cover "
                        "every activity type exactly once",
                    )

    def test_canonical_sources_exist(self):
        for path, workflow in self.workflows():
            for source in workflow["canonical_shape_sources"]:
                with self.subTest(workflow=path.name, source=source):
                    self.assertTrue(
                        (REPO_ROOT / source).exists(),
                        f"{path.name}: canonical source {source} does not exist",
                    )

    def test_process_graphs_exist(self):
        for path, workflow in self.workflows():
            with self.subTest(workflow=path.name):
                self.assertTrue(
                    (REPO_ROOT / workflow["process_graph"]).exists(),
                    f"{path.name}: process graph {workflow['process_graph']} does not exist",
                )


if __name__ == "__main__":
    unittest.main()

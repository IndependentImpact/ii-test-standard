"""The workflow YAMLs under ui/workflows/ agree with the process graphs and
the bundles they name: every step of every process graph is in its YAML with
the same tests and corpus; every form a step names is a real sh:NodeShape in
the step's bundle; a compile step's forms perform the provide-value action of
every member of its corpus — one form for a statement corpus, whose fields
(the site subform's included) are the members, one form per member for a
claim corpus; a review step's forms are its bounty template's tasks, one per
review-value action; every canonical source and process graph exists."""

import unittest
from pathlib import Path

import yaml
from rdflib import Graph, Namespace, RDF, URIRef
from rdflib.collection import Collection
from rdflib.namespace import DCTERMS

REPO_ROOT = Path(__file__).resolve().parent.parent
WORKFLOW_DIR = REPO_ROOT / "ui" / "workflows"
CORPORA = REPO_ROOT / "informationCorpora" / "information-corpora.ttl"
ACTIONS = REPO_ROOT / "actions" / "actions.ttl"
SH = Namespace("http://www.w3.org/ns/shacl#")
IIPLAT = Namespace("https://independentimpact.org/ns/vocab/")
IIBOUNT = Namespace("https://independentimpact.org/ns/vocab/bounties/")
CLAIMONT = Namespace("http://w3id.org/claimont#")
CCTS = Namespace("https://independentimpact.org/standards/ccts/")
CCTS_UI = Namespace("https://independentimpact.org/standards/ccts/shape2form/")


def expand(doc, name):
    """A prefixed name of the YAML as an IRI, through its prefixes map."""
    if name is None:
        return None
    prefix, _, rest = name.partition(":")
    return URIRef(doc["prefixes"][prefix] + rest) if prefix in doc["prefixes"] else URIRef(name)


class WorkflowShapeBackingTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.corpora = Graph().parse(CORPORA, format="turtle")
        cls.actions = Graph().parse(ACTIONS, format="turtle")
        cls.bundle_graphs = {}

    def workflows(self):
        paths = sorted(WORKFLOW_DIR.glob("*.yaml"))
        self.assertTrue(paths, "no workflow definitions found")
        for path in paths:
            yield path, yaml.safe_load(path.read_text(encoding="utf-8"))

    def bundle(self, rel):
        if rel not in self.bundle_graphs:
            self.bundle_graphs[rel] = Graph().parse(REPO_ROOT / rel, format="turtle")
        return self.bundle_graphs[rel]

    def field_paths(self, graph, form):
        return {graph.value(ps, SH.path) for ps in graph.objects(form, SH.property)}

    def provide_action(self, prop, corpus):
        """The provide-value action for the member that covers the corpus's
        subject class (iiplat:forSubjectClass: naming none, or the corpus's
        own)."""
        subject_class = self.corpora.value(corpus, IIPLAT.forSubjectClass)
        for a in self.actions.subjects(IIPLAT.forProperty, prop):
            named = set(self.actions.objects(a, IIPLAT.forSubjectClass))
            if (a, RDF.type, IIPLAT.ProvideValue) in self.actions and (not named or subject_class in named):
                return a
        self.fail(f"no provide-value action for {prop} covering {corpus}")

    def test_canonical_sources_and_process_graphs_exist(self):
        for path, workflow in self.workflows():
            for source in workflow["canonical_shape_sources"] + [workflow["process_graph"], workflow["bounty_templates"]]:
                with self.subTest(workflow=path.name, source=source):
                    self.assertTrue((REPO_ROOT / source).exists(), f"{path.name}: {source} does not exist")

    def test_steps_agree_with_the_process_graph(self):
        for path, workflow in self.workflows():
            process = Graph().parse(REPO_ROOT / workflow["process_graph"], format="turtle")
            wf = process.value(predicate=RDF.type, object=IIPLAT.Workflow)
            self.assertEqual(str(wf), workflow["workflow_id"])
            steps = list(Collection(process, process.value(wf, IIPLAT.hasWorkflowStep)))
            self.assertEqual([expand(workflow, s["id"]) for s in workflow["steps"]], steps,
                             f"{path.name}: the YAML's steps are not the process graph's, in order")
            for entry, step in zip(workflow["steps"], steps):
                with self.subTest(workflow=path.name, step=entry["id"]):
                    for key, predicate in (("applicability_test", IIPLAT.applicabilityTest),
                                           ("completion_test", IIPLAT.completionTest),
                                           ("corpus", IIPLAT.producesCorpus),
                                           ("bounty_template", IIPLAT.bountyTemplate)):
                        self.assertEqual(expand(workflow, entry.get(key)), process.value(step, predicate),
                                         f"{key} differs from the process graph")
                    # A step may name several readiness tests (a list in the
                    # YAML), one (a name) or none (null).
                    named = entry.get("readiness_test")
                    named = [] if named is None else named if isinstance(named, list) else [named]
                    self.assertEqual({expand(workflow, n) for n in named},
                                     set(process.objects(step, IIPLAT.readinessTest)),
                                     "readiness_test differs from the process graph")
                    self.assertEqual(entry["performed_by"],
                                     "bounty-seat" if process.value(step, IIPLAT.bountyTemplate) else "owner")
                    if entry["corpus"] is not None:
                        self.assertEqual(expand(workflow, entry["answer_type"]),
                                         self.corpora.value(expand(workflow, entry["corpus"]), IIPLAT.answerType))
                    else:
                        self.assertIsNone(entry["answer_type"])

    def test_forms_backed_by_node_shapes(self):
        for path, workflow in self.workflows():
            for step in workflow["steps"]:
                if step["bundle"] is None:
                    continue
                graph = self.bundle(step["bundle"])
                self.assertTrue((REPO_ROOT / step["overlay"]).exists(), f"{path.name}: missing {step['overlay']}")
                for form in step["forms"]:
                    with self.subTest(workflow=path.name, step=step["id"], form=form["form"]):
                        self.assertIn((CCTS_UI[form["form"]], RDF.type, SH.NodeShape), graph,
                                      f"{path.name}: step {step['id']} names form {form['form']} "
                                      f"with no backing sh:NodeShape in {step['bundle']}")

    def test_resource_steps_require_provide_resource_actions(self):
        """A step with no corpus requires provide-resource actions, exactly
        the process graph's, each performed with a resource question (the
        impact-creation steps; 2026-12-27); it has no bundle and no forms."""
        for path, workflow in self.workflows():
            process = Graph().parse(REPO_ROOT / workflow["process_graph"], format="turtle")
            for step in workflow["steps"]:
                if step["corpus"] is not None:
                    self.assertNotIn("actions", step)
                    continue
                with self.subTest(workflow=path.name, step=step["id"]):
                    self.assertEqual(step["performed_by"], "owner")
                    self.assertIsNone(step["bundle"])
                    self.assertEqual(step["forms"], [])
                    required = {expand(workflow, a) for a in step["actions"]}
                    self.assertTrue(required)
                    self.assertEqual(required, set(process.objects(expand(workflow, step["id"]), IIPLAT.requiresAction)))
                    for a in required:
                        self.assertIn((a, RDF.type, IIPLAT.ProvideResource), self.actions)
                    self.assertEqual([expand(workflow, q) for q in step["resource_questions"]],
                                     [self.actions.value(expand(workflow, a), IIPLAT.performWithInstrument) for a in step["actions"]])

    def test_compile_steps_perform_every_members_action(self):
        for path, workflow in self.workflows():
            for step in workflow["steps"]:
                if step["performed_by"] != "owner" or step["corpus"] is None:
                    continue
                corpus = expand(workflow, step["corpus"])
                members = list(self.corpora.objects(corpus, DCTERMS.hasPart))
                expected = [self.provide_action(m, corpus) for m in members]
                performed = [expand(workflow, a) for f in step["forms"] for a in f.get("actions", [f.get("action")])]
                with self.subTest(workflow=path.name, step=step["id"]):
                    self.assertEqual(sorted(performed), sorted(expected),
                                     "the step's forms do not perform exactly the members' provide-value actions")
                    graph = self.bundle(step["bundle"])
                    if expand(workflow, step["answer_type"]) == CLAIMONT.Claim:
                        self.assertEqual(len(step["forms"]), len(members), "one claim form per member")
                        for form in step["forms"]:
                            paths = self.field_paths(graph, CCTS_UI[form["form"]])
                            self.assertEqual(paths, {RDF.object, CLAIMONT.isSupportedBy})
                    else:
                        self.assertEqual(len(step["forms"]), 1, "one form for a statement corpus")
                        form = CCTS_UI[step["forms"][0]["form"]]
                        paths = self.field_paths(graph, form)
                        for ps in graph.objects(form, SH.property):
                            if graph.value(ps, SH.path) == CCTS.site:
                                paths |= self.field_paths(graph, graph.value(ps, SH.node))
                        self.assertEqual(paths, set(members), "the form's fields are not the corpus's members")

    def test_review_steps_forms_are_the_bounty_tasks(self):
        for path, workflow in self.workflows():
            templates = Graph().parse(REPO_ROOT / workflow["bounty_templates"], format="json-ld")
            for step in workflow["steps"]:
                if step["performed_by"] != "bounty-seat":
                    continue
                template = expand(workflow, step["bounty_template"])
                tasks = list(templates.objects(template, IIBOUNT.hasTask))
                self.assertTrue(tasks, f"{path.name}: {step['id']}'s template has no tasks")
                task_actions = sorted(templates.value(t, IIBOUNT.taskAction) for t in tasks)
                form_actions = sorted(expand(workflow, f["action"]) for f in step["forms"])
                with self.subTest(workflow=path.name, step=step["id"]):
                    self.assertEqual(form_actions, task_actions, "one review form per bounty task, same actions")
                    graph = self.bundle(step["bundle"])
                    for form in step["forms"]:
                        self.assertEqual(self.field_paths(graph, CCTS_UI[form["form"]]),
                                         {RDF.object, IIPLAT.motivation})


if __name__ == "__main__":
    unittest.main()

#!/usr/bin/env python3
"""Emit the publication payload of a CCTS workflow.

The workflows in workflows/ are authored under the
standard's own IRIs (ccts-wf:registration, ccts-wf:reg-s1-tree, ...). On the
Independent Impact platform a workflow and its steps are entities identified
by UUIDv4s that the Workflow Handler reserves when the workflow is first saved
as a draft, and one of the workflow's references is to a platform node: its
target, the standard (ii-backend TS-0003 "Placement and identity"; TS-0013
§18.1). This tool turns one process graph into the `data`
member of a `POST /workflows/create` request:

- the workflow's and the steps' own IRIs are dropped, so that the handler
  reserves identifiers for them (first draft save), unless `--id` and
  `--step-id` supply the identifiers reserved earlier (later saves and the
  publication, which must carry them);
- `iiplat:workflowTarget` is replaced by the standard's platform IRI given
  on the command line. The standard's own edge, `iiplat:prescribesWorkflow`,
  is not part of this payload: it is written on the standard's node by the
  standard's author (`PUT /standards/{standardId}`, TS-0013 §11.4) once the
  workflow is published and has its identifier — as a methodology's or a
  certification body's prescription is written on that entity's own node —
  and a run can be started only for a prescribed workflow (TS-0003
  "Vocabulary");
- the bounty-anchored steps receive their bounty template nested under
  `iiplat:bountyTemplate` (TS-0003 "Bounty-anchored steps"; TS-0001 "Bounty
  templates"): the iibount:BountyTemplate node authored beside the process
  graph in `*-bounty-templates.jsonld` under the step's own IRI
  (ccts-wf:reg-s4-m001/bounty-template), with every IRI beneath it rebased
  onto the step's platform IRI (ii:<step-uuid>/bounty-template, its tasks
  ii:<step-uuid>/bounty-template/tasks/<n>, and so on); a task names its
  action by the action's own IRI (iibount:taskAction, ccts-act:…), content
  of the standard's namespace, which needs no mapping. A template can be
  nested only once its step has an identifier, so a publication needs
  `--step-id` for every bounty-anchored step; a draft (`--draft`) may leave
  a template out;
- a review step's own reputation rule (iiplat:hasReputationRule, the
  knowledge domain the step's methodology demands) is nested in the step
  under the step's platform IRI, ii:<step-uuid>/rules/<n> (TS-0003
  "Bounty-anchored steps"), rebased like the template; in a draft without a
  `--step-id` it keeps its CCTS IRI;
- the step list becomes a JSON-LD `@list` with the step nodes nested in it,
  as §18.1 asks, and the tests — the workflow's and the steps' applicability
  tests, the steps' readiness and completion tests — keep their IRIs, which
  are not platform identifiers (TS-0003 "Identity"): each is a node of the
  `cctsshp:` namespace, which the platform catalogues as ledger-authored
  under CCTS's authority (TS-0030 "Namespace Authority");
- with `--definitions PATH`, the tests themselves — every node of
  workflows/applicability-tests.ttl, workflows/completion-tests.ttl, corpus-shapes.ttl,
  property-value-shapes.ttl and corpus-constraints.ttl but the ontology
  headers — are written to PATH as the envelope's `definitions` member
  (TS-0013 §4.8.8): a JSON-LD document of `data`'s form whose root nodes the
  Workflow Handler writes into the `cctsshp:` graph, under CCTS's DID as
  their `dcterms:creator`, before the workflow is published. The client signs
  it separately (`definitionsSig`), since `data` goes to HCS byte for byte and
  the definitions never do. Every publication of either workflow may carry
  the whole bundle: a definition is revised by its author and replaced by
  name, so a repeat is idempotent.

Example:

    python3 tooling/emit_workflow_payload.py \\
        workflows/registration/registration-process.ttl \\
        --standard ii:3f0c...-uuid \\
        --id ii:8a2f...-uuid --step-id reg-s1-tree=ii:... --step-id reg-s2-tree=ii:... \\
        --step-id reg-s4-m001=ii:... --step-id reg-s5-m001=ii:... \\
        --step-id reg-s1-cleanup=ii:... --step-id reg-s2-cleanup=ii:... \\
        --step-id reg-s4-m002=ii:... --step-id reg-s5-m002=ii:... \\
        --definitions registration-definitions.json > registration.json

The output is the `data` member only; the client wraps it in the §4.8
envelope (`b`, `data`, `sig`, `pubkey`, and `definitions` with
`definitionsSig` where PATH was written) and signs both.
"""

import argparse
import json
import sys
from pathlib import Path

from rdflib import BNode, Graph, Literal, Namespace, RDF, URIRef
from rdflib.collection import Collection

IIPLAT = Namespace("https://independentimpact.org/ns/vocab/")
DCTERMS = Namespace("http://purl.org/dc/terms/")
OWL = Namespace("http://www.w3.org/2002/07/owl#")
CCTS_WF = "https://independentimpact.org/standards/ccts/workflows/"
CCTS_RR = "https://independentimpact.org/standards/ccts/reputationRequirements/"
PROCESS_DIR = Path(__file__).resolve().parent / ".." / "workflows"
IIBOUNT = Namespace("https://independentimpact.org/ns/vocab/bounties/")
_ROOT = Path(__file__).resolve().parent.parent
# The definitions a workflow's publication carries: the authored applicability
# and completion tests and the generated corpus shapes, with the authored value
# shapes and corpus constraints they reach through sh:node — all content of
# cctsshp:.
TESTS_BUNDLE = (
    _ROOT / "workflows" / "applicability-tests.ttl",
    _ROOT / "workflows" / "completion-tests.ttl",
    _ROOT / "informationCorpora" / "corpus-shapes.ttl",
    _ROOT / "informationCorpora" / "property-value-shapes.ttl",
    _ROOT / "informationCorpora" / "corpus-constraints.ttl",
)
CCTSSHP = "https://independentimpact.org/ns/shapes/standards/ccts/"

# The @context the definitions are compacted under: the vocabularies the
# tests are written in (workflows/applicability-tests.ttl's prefixes).
DEFINITIONS_CONTEXT = {
    "iiplat": "https://independentimpact.org/ns/vocab/",
    "dcterms": "http://purl.org/dc/terms/",
    "rdfs": "http://www.w3.org/2000/01/rdf-schema#",
    "rdf": "http://www.w3.org/1999/02/22-rdf-syntax-ns#",
    "sh": "http://www.w3.org/ns/shacl#",
    "xsd": "http://www.w3.org/2001/XMLSchema#",
    "aiao": "http://w3id.org/aiao#",
    "iibount": "https://independentimpact.org/ns/vocab/bounties/",
    "ccts": "https://independentimpact.org/standards/ccts/",
    "ccts-cs": "https://independentimpact.org/standards/ccts/concepts/",
    "ccts-m": "https://independentimpact.org/standards/ccts/methodologies/",
    "ccts-act": "https://independentimpact.org/standards/ccts/actions/",
    "cctsshp": CCTSSHP,
    # The monitoring workflow's tests are about an impact (impactont) and
    # its shapes build on the platform's (iishape:) and reach time: nodes.
    "impact": "http://w3id.org/impactont#",
    "iishape": "https://independentimpact.org/ns/shapes/",
    "time": "http://www.w3.org/2006/time#",
    "data": "https://jellyfiiish.xyz/ns/",
}

CONTEXT = {
    "ii": "https://data.independentimpact.org/",
    "rdfs": "http://www.w3.org/2000/01/rdf-schema#",
    "iiplat": "https://independentimpact.org/ns/vocab/",
    "iibount": "https://independentimpact.org/ns/vocab/bounties/",
    "dcterms": "http://purl.org/dc/terms/",
    "xsd": "http://www.w3.org/2001/XMLSchema#",
    "aiao": "http://w3id.org/aiao#",
    "hgo": "https://hashgraphontology.xyz/core/",
    "ccts": "https://independentimpact.org/standards/ccts/",
    "ccts-cs": "https://independentimpact.org/standards/ccts/concepts/",
    "ccts-kd": "https://independentimpact.org/standards/ccts/knowledgeDomains/",
    "ccts-rr": CCTS_RR,
    "ccts-act": "https://independentimpact.org/standards/ccts/actions/",
    "ccts-ic": "https://independentimpact.org/standards/ccts/informationCorpora/",
    "cctsshp": "https://independentimpact.org/ns/shapes/standards/ccts/",
    "impact": "http://w3id.org/impactont#",
}

# The template members whose objects travel nested, as TS-0001 nests a
# bounty's tasks and seats and their rewards (a template's task carries no
# requirements: the instantiation derives them); every other object is a
# reference by IRI. A step's own rules nest the same way.
NESTED = {IIBOUNT.hasTask, IIBOUNT.hasSeat, IIBOUNT.hasReward, IIPLAT.hasReputationRule}

# The steps whose work is done under a bounty instantiated from the step's
# template (workflows/*/*-process.ttl, the review steps).
BOUNTY_ANCHORED_STEPS = {"reg-s4-m001", "reg-s5-m001", "reg-s4-m002", "reg-s5-m002",
                         "impl-s2-m001", "impl-s2-m002", "tpmv-s2-m001", "cumv-s2-m002"}


def compact(iri):
    iri = str(iri)
    # The longest namespace wins: iibount: lies under iiplat:, ccts-kd: under ccts:.
    for prefix, ns in sorted(CONTEXT.items(), key=lambda item: -len(item[1])):
        if iri.startswith(ns):
            return f"{prefix}:{iri[len(ns):]}"
    return iri


def ref(iri):
    return {"@id": compact(iri)}


def literal(value):
    if isinstance(value, Literal) and value.language:
        return {"@value": str(value), "@language": value.language}
    if isinstance(value, Literal) and value.datatype:
        return {"@value": str(value), "@type": compact(value.datatype)}
    return str(value)


def templates_graph():
    """Every bounty template authored beside the process graphs, as one graph."""
    graph = Graph()
    for path in sorted(PROCESS_DIR.glob("*/*-bounty-templates.jsonld")):
        graph.parse(path, format="json-ld")
    return graph


def emit_nested(graph, root, step_iri, suffix, args):
    """A node authored under the step's own IRI — its bounty template, its
    rule — as a nested JSON-LD node under the step's platform IRI (TS-0001
    "Bounty templates"; TS-0003 "Bounty-anchored steps"): the node's own
    IRIs rebased onto `<step_iri>/<suffix>`, everything else compacted."""
    base = str(root)
    target = f"{step_iri}/{suffix}"

    def iri(node):
        value = str(node)
        if value == base or value.startswith(base + "/"):
            return target + value[len(base):]
        return compact(value)

    def node_of(subject):
        node = {}
        if not isinstance(subject, BNode):
            node["@id"] = iri(subject)
        types = sorted(graph.objects(subject, RDF.type))
        if types:
            node["@type"] = compact(types[0]) if len(types) == 1 else [compact(t) for t in types]
        for predicate in sorted(set(graph.predicates(subject, None)) - {RDF.type}, key=str):
            values = []
            for obj in sorted(graph.objects(subject, predicate), key=str):
                if isinstance(obj, Literal):
                    values.append(literal(obj))
                elif predicate in NESTED:
                    values.append(node_of(obj))
                else:
                    values.append({"@id": iri(obj)})
            node[compact(predicate)] = values if len(values) > 1 or predicate in NESTED else values[0]
        return node

    return node_of(root)


def emit_template(graph, template, step_iri, args):
    return emit_nested(graph, template, step_iri, "bounty-template", args)


def step_iri_local(template):
    """The step a template belongs to, from the template's own IRI."""
    value = str(template)
    return URIRef(value[: -len("/bounty-template")]) if value.endswith("/bounty-template") else URIRef(value)


def step_name(step):
    return str(step)[len(CCTS_WF):] if str(step).startswith(CCTS_WF) else str(step)


def emit(graph, args):
    workflows = list(graph.subjects(RDF.type, IIPLAT.Workflow))
    if len(workflows) != 1:
        sys.exit(f"expected exactly one iiplat:Workflow in {args.process_graph}, found {len(workflows)}")
    workflow = workflows[0]

    templates = templates_graph()
    step_ids = dict(item.split("=", 1) for item in args.step_id)

    steps = []
    for step in Collection(graph, graph.value(workflow, IIPLAT.hasWorkflowStep)):
        name = step_name(step)
        node = {"@type": "iiplat:WorkflowStep"}
        if name in step_ids:
            node = {"@id": step_ids[name], **node}
        node["dcterms:title"] = literal(graph.value(step, DCTERMS.title))
        description = graph.value(step, DCTERMS.description)
        if description is not None:
            node["dcterms:description"] = literal(description)
        if applicability := sorted(graph.objects(step, IIPLAT.applicabilityTest)):
            node["iiplat:applicabilityTest"] = [ref(t) for t in applicability]
        if readiness := sorted(graph.objects(step, IIPLAT.readinessTest)):
            node["iiplat:readinessTest"] = [ref(t) for t in readiness]
        node["iiplat:completionTest"] = [ref(t) for t in sorted(graph.objects(step, IIPLAT.completionTest))]
        # The corpus the step produces is a node of the standard's own
        # namespace (ccts-ic:), referenced by IRI like the tests.
        corpus = graph.value(step, IIPLAT.producesCorpus)
        if corpus is not None:
            node["iiplat:producesCorpus"] = ref(corpus)
        if actions := sorted(graph.objects(step, IIPLAT.requiresAction)):
            node["iiplat:requiresAction"] = [ref(a) for a in actions]
        # The step's own rules, nested under its platform IRI as
        # <step>/rules/<n> (TS-0003 "Bounty-anchored steps"); in a draft
        # without a platform IRI they keep their CCTS IRIs.
        if rules := sorted(graph.objects(step, IIPLAT.hasReputationRule), key=str):
            nested = []
            for n, rule in enumerate(rules, 1):
                if name in step_ids:
                    nested.append(emit_nested(graph, rule, step_ids[name], f"rules/{n}", args))
                else:
                    nested.append(emit_nested(graph, rule, str(rule), "", args) | {"@id": compact(rule)})
            node["iiplat:hasReputationRule"] = nested
        template = graph.value(step, IIPLAT.bountyTemplate)
        if template is not None:
            if (template, RDF.type, IIBOUNT.BountyTemplate) not in templates:
                sys.exit(f"step {name} names the bounty template {template}, which no *-bounty-templates.jsonld defines")
            if name in step_ids:
                node["iiplat:bountyTemplate"] = emit_template(templates, template, step_ids[name], args)
            elif args.draft:
                print(f"step {name}: no --step-id, so its bounty template is left out of this draft", file=sys.stderr)
            else:
                sys.exit(
                    f"step {name} is bounty-anchored and has no platform identifier to nest its template under; "
                    f"pass --step-id {name}=ii:<uuid>, or --draft to save without the template"
                )
        elif name in BOUNTY_ANCHORED_STEPS:
            sys.exit(f"step {name} is bounty-anchored but names no iiplat:bountyTemplate in the process graph")
        steps.append(node)

    root = {"@type": "iiplat:Workflow"}
    if args.id:
        root = {"@id": args.id, **root}
    root["dcterms:title"] = literal(graph.value(workflow, DCTERMS.title))
    description = graph.value(workflow, DCTERMS.description)
    if description is not None:
        root["dcterms:description"] = literal(description)
    root["iiplat:workflowTarget"] = {"@id": args.standard}
    root["iiplat:forSubjectClass"] = ref(graph.value(workflow, IIPLAT.forSubjectClass))
    if applicability := sorted(graph.objects(workflow, IIPLAT.applicabilityTest)):
        root["iiplat:applicabilityTest"] = [ref(t) for t in applicability]
    root["iiplat:hasWorkflowStep"] = {"@list": steps}
    credential = graph.value(workflow, IIPLAT.issuesCredentialType)
    if credential is not None:
        root["iiplat:issuesCredentialType"] = ref(credential)

    return {"@context": CONTEXT, "@graph": [root]}


def emit_definitions(bundle_path=TESTS_BUNDLE):
    """The `definitions` member (TS-0013 §4.8.8): the workflow-tests bundle
    as a JSON-LD document whose root nodes are the definitions — every IRI
    node of the bundle, each written into the cctsshp: graph by name. The
    namespace's own ontology header (cctsshp: a owl:Ontology) is catalogue
    content and is left out; so is any node under another namespace, which
    this publication has no authority over."""
    graph = Graph()
    for path in (bundle_path if isinstance(bundle_path, (tuple, list)) else (bundle_path,)):
        graph.parse(path, format="turtle")
    for header in list(graph.subjects(RDF.type, OWL.Ontology)):
        graph.remove((header, None, None))
    doc = json.loads(graph.serialize(format="json-ld", context=DEFINITIONS_CONTEXT, auto_compact=True))
    roots = doc.get("@graph", [])
    if not roots and "@id" in doc:
        roots = [{k: v for k, v in doc.items() if k != "@context"}]
    kept = []
    for node in roots:
        iri = node.get("@id", "")
        if iri.startswith("_:") or not iri:
            sys.exit("the workflow-tests bundle holds a blank node; every definition is named by an IRI")
        expanded = CCTSSHP + iri[len("cctsshp:"):] if iri.startswith("cctsshp:") else iri
        if not expanded.startswith(CCTSSHP):
            sys.exit(f"{iri} is not a node of the cctsshp: namespace; this publication defines nothing elsewhere")
        kept.append(node)
    kept.sort(key=lambda n: n["@id"])
    return {"@context": DEFINITIONS_CONTEXT, "@graph": kept}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("process_graph", type=Path, help="a workflow definition under workflows/")
    parser.add_argument("--standard", required=True, help="the standard's platform IRI (ii:<uuid>) for iiplat:workflowTarget")
    parser.add_argument("--id", help="the workflow's reserved platform IRI (ii:<uuid>), on a later save or the publication")
    parser.add_argument("--step-id", action="append", default=[], metavar="STEP=ii:UUID",
                        help="a step's reserved platform IRI, by the step's local name (reg-s1=ii:<uuid>)")
    parser.add_argument("--draft", action="store_true",
                        help="emit a draft payload: a bounty-anchored step without a --step-id is saved without its template, its rules under their CCTS IRIs")
    parser.add_argument("--definitions", type=Path, metavar="PATH",
                        help="also write the envelope's definitions member — the workflow tests, as the Workflow Handler writes them into the cctsshp: graph — to PATH")
    args = parser.parse_args()

    graph = Graph()
    graph.parse(args.process_graph, format="turtle")
    json.dump(emit(graph, args), sys.stdout, indent=2, ensure_ascii=False)
    sys.stdout.write("\n")
    if args.definitions:
        with open(args.definitions, "w", encoding="utf-8") as out:
            json.dump(emit_definitions(), out, indent=2, ensure_ascii=False)
            out.write("\n")


if __name__ == "__main__":
    main()

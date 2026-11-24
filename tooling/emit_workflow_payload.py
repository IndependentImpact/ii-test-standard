#!/usr/bin/env python3
"""Emit the publication payload of a CCTS workflow.

The workflows in dataRequirements/process-graphs/ are authored under the
standard's own IRIs (ccts-wf:registration, ccts-wf:reg-s1, ...). On the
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
- the bounty-anchored steps receive their `iiplat:bountyTemplate`, the
  ipfs://<CID> of the template the author pinned (TS-0003 "Bounty-anchored
  steps"); a publication without one is refused, a draft (`--draft`) is not;
- the step list becomes a JSON-LD `@list` with the step nodes nested in it,
  as §18.1 asks, and the tests — the workflow's and the steps' applicability
  tests, the steps' readiness and completion tests — keep their IRIs, which
  are not platform identifiers (TS-0003 "Identity"): each is a node of the
  `cctsshp:` namespace, which the platform catalogues as ledger-authored
  under CCTS's authority (TS-0030 "Namespace Authority");
- with `--definitions PATH`, the tests themselves — every node of
  dataRequirements/workflow-tests.ttl but the namespace's own ontology
  header — are written to PATH as the envelope's `definitions` member
  (TS-0013 §4.8.8): a JSON-LD document of `data`'s form whose root nodes the
  Workflow Handler writes into the `cctsshp:` graph, under CCTS's DID as
  their `dcterms:creator`, before the workflow is published. The client signs
  it separately (`definitionsSig`), since `data` goes to HCS byte for byte and
  the definitions never do. Every publication of either workflow may carry
  the whole bundle: a definition is revised by its author and replaced by
  name, so a repeat is idempotent.

Example:

    python3 tooling/emit_workflow_payload.py \\
        dataRequirements/process-graphs/registration-process.ttl \\
        --standard ii:3f0c...-uuid \\
        --bounty-template reg-s3-m001=ipfs://bafkrei... \\
        --bounty-template reg-s3-m002=ipfs://bafkrei... \\
        --definitions registration-definitions.json > registration.json

The output is the `data` member only; the client wraps it in the §4.8
envelope (`b`, `data`, `sig`, `pubkey`, and `definitions` with
`definitionsSig` where PATH was written) and signs both.
"""

import argparse
import json
import sys
from pathlib import Path

from rdflib import Graph, Literal, Namespace, RDF, URIRef
from rdflib.collection import Collection

IIPLAT = Namespace("https://independentimpact.org/ns/vocab/")
DCTERMS = Namespace("http://purl.org/dc/terms/")
OWL = Namespace("http://www.w3.org/2002/07/owl#")
CCTS_WF = "https://independentimpact.org/standards/ccts/workflows/"
TESTS_BUNDLE = Path(__file__).resolve().parent.parent / "dataRequirements" / "workflow-tests.ttl"
CCTSSHP = "https://independentimpact.org/ns/shapes/standards/ccts/"

# The @context the definitions are compacted under: the vocabularies the
# tests are written in (dataRequirements/workflow-tests.ttl's prefixes).
DEFINITIONS_CONTEXT = {
    "iiplat": "https://independentimpact.org/ns/vocab/",
    "dcterms": "http://purl.org/dc/terms/",
    "rdfs": "http://www.w3.org/2000/01/rdf-schema#",
    "rdf": "http://www.w3.org/1999/02/22-rdf-syntax-ns#",
    "sh": "http://www.w3.org/ns/shacl#",
    "xsd": "http://www.w3.org/2001/XMLSchema#",
    "aiao": "https://w3id.org/aiao/",
    "iibount": "https://independentimpact.org/ns/vocab/bounties/",
    "ccts": "https://independentimpact.org/standards/ccts/",
    "ccts-cs": "https://independentimpact.org/standards/ccts/concepts/",
    "ccts-m": "https://independentimpact.org/standards/ccts/methodologies/",
    "cctsshp": CCTSSHP,
}

CONTEXT = {
    "ii": "https://data.independentimpact.org/",
    "iiplat": "https://independentimpact.org/ns/vocab/",
    "dcterms": "http://purl.org/dc/terms/",
    "aiao": "https://w3id.org/aiao/",
    "ccts-cs": "https://independentimpact.org/standards/ccts/concepts/",
    "cctsshp": "https://independentimpact.org/ns/shapes/standards/ccts/",
}

# The steps whose work is done under a bounty instantiated from the step's
# template (dataRequirements/process-graphs/*.ttl, the review steps).
BOUNTY_ANCHORED_STEPS = {"reg-s3-m001", "reg-s3-m002", "mv-s2-m001", "mv-s2-m002"}


def compact(iri):
    iri = str(iri)
    for prefix, ns in CONTEXT.items():
        if iri.startswith(ns):
            return f"{prefix}:{iri[len(ns):]}"
    return iri


def ref(iri):
    return {"@id": compact(iri)}


def literal(value):
    if isinstance(value, Literal) and value.language:
        return {"@value": str(value), "@language": value.language}
    return str(value)


def step_name(step):
    return str(step)[len(CCTS_WF):] if str(step).startswith(CCTS_WF) else str(step)


def emit(graph, args):
    workflows = list(graph.subjects(RDF.type, IIPLAT.Workflow))
    if len(workflows) != 1:
        sys.exit(f"expected exactly one iiplat:Workflow in {args.process_graph}, found {len(workflows)}")
    workflow = workflows[0]

    templates = dict(item.split("=", 1) for item in args.bounty_template)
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
        if name in templates:
            template = templates[name]
            if not template.startswith("ipfs://"):
                sys.exit(f"step {name}: a bounty template is named as ipfs://<CID>, not {template}")
            node["iiplat:bountyTemplate"] = {"@id": template}
        elif name in BOUNTY_ANCHORED_STEPS and not args.draft:
            sys.exit(
                f"step {name} is bounty-anchored and names no template; pass "
                f"--bounty-template {name}=ipfs://<CID>, or --draft to save without one"
            )
        steps.append(node)

    root = {"@type": "iiplat:Workflow"}
    if args.id:
        root = {"@id": args.id, **root}
    root["dcterms:title"] = literal(graph.value(workflow, DCTERMS.title))
    description = graph.value(workflow, DCTERMS.description)
    if description is not None:
        root["dcterms:description"] = literal(description)
    root["iiplat:workflowTarget"] = {"@id": args.standard}
    root["iiplat:subjectClass"] = ref(graph.value(workflow, IIPLAT.subjectClass))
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
    graph.parse(bundle_path, format="turtle")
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
    parser.add_argument("process_graph", type=Path, help="a workflow definition under dataRequirements/process-graphs/")
    parser.add_argument("--standard", required=True, help="the standard's platform IRI (ii:<uuid>) for iiplat:workflowTarget")
    parser.add_argument("--bounty-template", action="append", default=[], metavar="STEP=ipfs://CID",
                        help="the bounty template of a bounty-anchored step, by the step's local name (reg-s3-m001=ipfs://bafkrei...)")
    parser.add_argument("--id", help="the workflow's reserved platform IRI (ii:<uuid>), on a later save or the publication")
    parser.add_argument("--step-id", action="append", default=[], metavar="STEP=ii:UUID",
                        help="a step's reserved platform IRI, by the step's local name (reg-s1=ii:<uuid>)")
    parser.add_argument("--draft", action="store_true", help="emit a draft payload: bounty-anchored steps may lack their template")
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

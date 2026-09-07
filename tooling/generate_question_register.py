#!/usr/bin/env python3
"""Generate the derived question register.

One aiao:Instrument per property shape in the UI bundles, per the derived-
register contract (docs/minimum-viable-test-standard-spec.md section C):

- phrasing (skos:prefLabel) comes from the overlay's ui:label, via the
  generated annotations sibling;
- guidance (dcterms:description) comes from canonical sh:description,
  supplemented by the overlay's ui:help;
- ccts:elicitsProperty links the question to the ontology property it elicits;
- ccts:hasAnswerShape links it to the SHACL property shape that constrains an
  acceptable answer.

The shapes stay the single source of truth: this file must never be hand-
edited. Rerunning the generator must be a no-op on a clean tree (asserted by
tests/test_question_register.py).
"""

import json
import sys
from pathlib import Path

from rdflib import Graph, Namespace, RDF, SKOS

SH = Namespace("http://www.w3.org/ns/shacl#")
UI = Namespace("https://shape2form.dev/vocab/ui#")
CCTS = Namespace("https://independentimpact.org/standards/ccts/")
CCTS_QR = Namespace("https://independentimpact.org/standards/ccts/questionRegister/")

REPO_ROOT = Path(__file__).resolve().parent.parent
BUNDLES = [
    ("contribution-design", "dataRequirements/shape2form/contribution-design-ui-shapes.ttl"),
    ("tree-planting-detail", "dataRequirements/shape2form/tree-planting-detail-ui-shapes.ttl"),
    ("clean-up-detail", "dataRequirements/shape2form/clean-up-detail-ui-shapes.ttl"),
    ("tree-planting-monitoring", "dataRequirements/shape2form/tree-planting-monitoring-ui-shapes.ttl"),
    ("clean-up-monitoring", "dataRequirements/shape2form/clean-up-monitoring-ui-shapes.ttl"),
]
OUTPUT = REPO_ROOT / "questionRegister" / "question-register.jsonld"

CONTEXT = {
    "aiao": "https://w3id.org/aiao/",
    "dcterms": "http://purl.org/dc/terms/",
    "skos": "http://www.w3.org/2004/02/skos/core#",
    "ccts": "https://independentimpact.org/standards/ccts/",
    "ccts-qr": "https://independentimpact.org/standards/ccts/questionRegister/",
}


def literal_en(value):
    return {"@value": str(value), "@language": "en"}


def build_register():
    questions = []
    for bundle_name, bundle_path in BUNDLES:
        graph = Graph()
        graph.parse(REPO_ROOT / bundle_path, format="turtle")
        annotations_path = REPO_ROOT / bundle_path.replace(
            "-ui-shapes.ttl", "-annotations.ttl"
        )
        graph.parse(annotations_path, format="turtle")

        for prop_shape in sorted(graph.subjects(RDF.type, SH.PropertyShape)):
            path = graph.value(prop_shape, SH.path)
            if path is None:
                continue
            label = graph.value(prop_shape, UI.label)
            description = graph.value(prop_shape, SH.description)
            help_text = graph.value(prop_shape, UI.help)

            local_name = str(prop_shape).rsplit("/", 1)[-1]
            question = {
                "@id": f"ccts-qr:q-{local_name}",
                "@type": "aiao:Instrument",
                "ccts:elicitsProperty": {"@id": str(path)},
                "ccts:hasAnswerShape": {"@id": str(prop_shape)},
                "dcterms:isPartOf": {"@id": f"ccts-qr:{bundle_name}"},
            }
            if label is not None:
                question["skos:prefLabel"] = literal_en(label)
            if description is not None:
                question["dcterms:description"] = literal_en(description)
            if help_text is not None:
                question["skos:note"] = literal_en(help_text)
            questions.append(question)

    sections = [
        {
            "@id": f"ccts-qr:{bundle_name}",
            "@type": "ccts:QuestionRegisterSection",
            "skos:prefLabel": literal_en(f"CCTS {bundle_name} questions"),
        }
        for bundle_name, _ in BUNDLES
    ]

    return {
        "@context": CONTEXT,
        "@graph": [
            {
                "@id": "ccts-qr:register",
                "@type": "ccts:QuestionRegister",
                "skos:prefLabel": literal_en(
                    "Community Contribution Test Standard — Derived Question Register"
                ),
                "dcterms:description": literal_en(
                    "Generated from the UI shape bundles and their annotation "
                    "siblings by tooling/generate_question_register.py. "
                    "Do not hand-edit."
                ),
            }
        ]
        + sections
        + questions,
    }


def main():
    register = build_register()
    rendered = json.dumps(register, indent=2, ensure_ascii=False, sort_keys=False)
    if "--check" in sys.argv:
        current = OUTPUT.read_text(encoding="utf-8") if OUTPUT.exists() else ""
        if current.strip() != rendered.strip():
            print(
                "question register is stale: rerun tooling/generate_question_register.py",
                file=sys.stderr,
            )
            return 1
        print("question register is up to date")
        return 0
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(rendered + "\n", encoding="utf-8", newline="\n")
    print(f"wrote {OUTPUT.relative_to(REPO_ROOT)} ({len(register['@graph'])} nodes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

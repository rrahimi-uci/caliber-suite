#!/usr/bin/env python3
"""Seed a disposable stack with the overview video's refund story, through the CALIBER SDK.

What it creates (all from the cookbook labs' own assets, nothing invented):

* the 11 policy documents of lab 06 in the object store (bucket ``policy-corpus``) and a knowledge
  base ``support-policies`` built from them (local ``all-MiniLM-L6-v2`` embeddings, markdown chunks);
* lab 09's ``refund-intake`` workflow: version 1 as shipped, published, and version 2 with the lab's
  three patched node bodies, validated and published;
* a few runs of real tickets on each version, so the run history and Observability are not empty.

Run it against a stack started as the video's README describes (needs ``--s3``, the stand-in
account service on 127.0.0.1:8780 and ``CALIBER_EGRESS_ALLOWED_HOSTS=127.0.0.1``)::

    source ../.tmp/cookbook-env/<name>/env.sh
    export CALIBER_TOKEN=calpat_...
    PYTHONPATH=../sdk/caliber-sdk ../caliber/.venv/bin/python seed_demo.py
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

from caliber_sdk import CaliberClient

REPO = Path(__file__).resolve().parent.parent
LAB06 = REPO / "docs-site/cookbooks/06-knowledge-retrieval-policy-qa-lab/assets"
LAB09 = REPO / "docs-site/cookbooks/09-workflow-debugger-self-healing-lab/assets"
BUCKET, PREFIX = "policy-corpus", "policies/"
EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
PATCHED_NODES = ("validate", "check_reference", "decide")
#: Tickets run on each version before recording: healthy, a schema failure, an upstream failure.
HISTORY = ("F01", "F02", "F12", "F32")


def tickets() -> dict[str, str]:
    rows = [json.loads(line) for line in (LAB09 / "dataset/failing-inputs.jsonl").read_text().splitlines() if line.strip()]
    return {row["id"]: row["input"]["payload"] for row in rows}


def seed_knowledge(caliber: CaliberClient) -> None:
    existing = [kb for kb in caliber.knowledge_bases.list() if kb.name == "support-policies"]
    if existing:
        print("knowledge base support-policies already exists:", existing[0].knowledge_base_id)
        return
    caliber.object_store.create_bucket(BUCKET)
    for path in sorted((LAB06 / "dataset/sources").glob("*.md")):
        if path.name == "README.md":
            continue
        caliber.object_store.upload(BUCKET, filename=path.name, content=path.read_bytes(), prefix=PREFIX, media_type="text/markdown")
    created = caliber.knowledge_bases.create(
        "support-policies",
        description="Refund, billing, support-SLA, security and HR policies the support team answers from",
        source_bucket=BUCKET,
        sources=[{"kind": "folder", "path": PREFIX}],
        chunking_strategy="markdown",
        chunking_config={"chunk_size": 1400, "chunk_overlap": 120},
        embedding_model=EMBEDDING_MODEL,
    )
    version_id = created.extra["version"]["knowledge_base_version_id"]
    deadline = time.monotonic() + 600
    while True:
        version = caliber.knowledge_bases.version(version_id)
        if version["status"] in ("completed", "failed"):
            break
        if time.monotonic() > deadline:
            sys.exit(f"knowledge build {version_id} still {version['status']}")
        time.sleep(2)
    print("knowledge base", created.knowledge_base_id, version_id, version["status"], version["summary"].get("chunk_count"), "chunks")
    if version["status"] != "completed":
        sys.exit(version.get("error_summary"))


def seed_workflow(caliber: CaliberClient) -> None:
    if any(w.name == "refund-intake" for w in caliber.workflows.list()):
        print("workflow refund-intake already exists")
        return
    workflow = caliber.workflows.import_workflow(
        manifest_yaml=(LAB09 / "workflow/ticket-intake.v1.workflow.yaml").read_text(), name="refund-intake"
    )
    v1 = caliber.workflows.versions.publish(caliber.workflows.versions.list(workflow.workflow_id)[0].version_id)
    manifest = caliber.workflows.versions.get(v1.version_id).manifest
    for node in PATCHED_NODES:
        manifest["nodes"][node]["code"] = (LAB09 / f"workflow/patch/{node}.py").read_text()
    v2 = caliber.workflows.versions.create(workflow.workflow_id, manifest)
    report = caliber.workflows.versions.validate(v2.version_id)
    if report["valid"] is not True:
        sys.exit(f"version 2 does not validate: {report}")
    v2 = caliber.workflows.versions.publish(v2.version_id)
    print("workflow", workflow.workflow_id, "v1", v1.version_id, "v2", v2.version_id)
    payloads = tickets()
    for version in (v1, v2):
        for ticket in HISTORY:
            run = caliber.workflows.runs.wait(
                caliber.workflows.runs.submit(workflow_version_id=version.version_id, input=payloads[ticket]).workflow_run_id,
                timeout=120,
                raise_on_failure=False,
            )
            print(f"  {version.version_id} {ticket}: {run.status}")


def main() -> None:
    with CaliberClient() as caliber:
        seed_knowledge(caliber)
        seed_workflow(caliber)


if __name__ == "__main__":
    main()

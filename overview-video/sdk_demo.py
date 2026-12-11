"""The CALIBER SDK script shown in the overview video. It runs as shown against the seeded stack."""
import json
import sys

from caliber_sdk import CaliberClient

ticket = {"ticket_id": "T-3132", "account_id": "A-9001", "amount": 55,
          "currency": "USD", "reason": "Item arrived damaged", "order_ref": "ORD-2291-A"}

with CaliberClient() as caliber:  # reads CALIBER_BASE_URL and CALIBER_TOKEN
    workflow = next(w for w in caliber.workflows.list() if w.name == "refund-intake")
    version = caliber.workflows.versions.list(workflow.workflow_id)[0]  # the newest version
    run = caliber.workflows.runs.submit(workflow_version_id=version.version_id,
                                        input=json.dumps(ticket))
    run = caliber.workflows.runs.wait(run.workflow_run_id, raise_on_failure=False)
    print(run.workflow_run_id, f"v{version.version_number}", run.status)
    print(run.extra["summary"]["output"])
    sys.exit(0 if run.status == "completed" else 1)

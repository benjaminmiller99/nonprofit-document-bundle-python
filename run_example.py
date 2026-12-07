"""Run the document decision locally, or publish it when an API key is present."""

import os
import sys

from src.bundle_service import InfraiClient, NonprofitBundle, choose_split_plan, publish_bundle_work


def main() -> None:
    bundle = NonprofitBundle("donor-receipt.pdf", "volunteer-reminder.pdf", "campaign-report.pdf")
    plan = choose_split_plan(bundle)
    print(f"receipt={plan.receipt_pages} reminder={plan.volunteer_pages} report={plan.report_pages}")
    if "--publish" in sys.argv:
        if not os.environ.get("INFRAI_API_KEY"):
            raise RuntimeError("--publish requires INFRAI_API_KEY")
        result = publish_bundle_work(InfraiClient(), "nonprofit-bundles", bundle)
        print(json_result(result))


def json_result(result: dict[str, object]) -> str:
    return "queued=" + str(result)


if __name__ == "__main__":
    main()

import pytest

from src.bundle_service import NonprofitBundle, choose_split_plan


def test_bundle_decision_assigns_one_page_to_each_audience_document():
    bundle = NonprofitBundle("receipt.pdf", "reminder.pdf", "report.pdf")

    assert choose_split_plan(bundle).volunteer_pages == "2"


def test_empty_campaign_report_cannot_be_published():
    bundle = NonprofitBundle("receipt.pdf", "reminder.pdf", "")

    with pytest.raises(ValueError, match="receipt, reminder, and report"):
        choose_split_plan(bundle)

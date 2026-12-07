"""A small nonprofit document-bundle workflow backed by Infrai REST endpoints."""

from __future__ import annotations

import json
import os
import time
import uuid
from dataclasses import dataclass
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class InfraiError(RuntimeError):
    """An error returned in Infrai's response envelope."""

    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail
        self.status = status


class InfraiClient:
    base_url = "https://api.infrai.cc/v1"

    def __init__(self, api_key: str | None = None):
        self.api_key = api_key or os.environ["INFRAI_API_KEY"]

    def post(self, path: str, body: dict[str, Any], request_id: str | None = None) -> dict[str, Any]:
        encoded = json.dumps(body).encode("utf-8")
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        if request_id:
            headers["Idempotency-Key"] = request_id
        for attempt in range(4):
            request = Request(
                f"{self.base_url}{path}",
                data=encoded,
                headers=headers,
                method="POST",
            )
            try:
                with urlopen(request, timeout=30) as response:
                    status = response.status
                    retry_after = response.headers.get("Retry-After")
                    raw = response.read().decode("utf-8")
            except HTTPError as error:
                status = error.code
                retry_after = error.headers.get("Retry-After")
                raw = error.read().decode("utf-8")
            except URLError as error:
                raise RuntimeError(f"Infrai transport error: {error.reason}") from error

            envelope = json.loads(raw)
            if status == 429 and attempt < 3:
                delay = float(retry_after) if retry_after else 2**attempt
                time.sleep(delay)
                continue
            if not envelope.get("ok"):
                error = envelope.get("error", {})
                raise InfraiError(error.get("code", "REQUEST_REJECTED"), error, status)
            if status >= 500:
                raise RuntimeError(f"Infrai service response: HTTP {status}")
            return envelope.get("data") or {}
        raise RuntimeError("Infrai request retry limit reached")


@dataclass(frozen=True)
class NonprofitBundle:
    donor_receipt: str
    volunteer_reminder: str
    campaign_report: str


@dataclass(frozen=True)
class SplitPlan:
    receipt_pages: str
    volunteer_pages: str
    report_pages: str


def choose_split_plan(bundle: NonprofitBundle) -> SplitPlan:
    """Keep the three business documents addressable after one merge."""
    if not all((bundle.donor_receipt, bundle.volunteer_reminder, bundle.campaign_report)):
        raise ValueError("a bundle needs a receipt, reminder, and report")
    return SplitPlan("1", "2", "3")


def publish_bundle_work(client: InfraiClient, queue: str, bundle: NonprofitBundle) -> dict[str, Any]:
    plan = choose_split_plan(bundle)
    payload = {
        "donor_receipt": bundle.donor_receipt,
        "volunteer_reminder": bundle.volunteer_reminder,
        "campaign_report": bundle.campaign_report,
        "split_plan": {
            "receipt_pages": plan.receipt_pages,
            "volunteer_pages": plan.volunteer_pages,
            "report_pages": plan.report_pages,
        },
    }
    return client.post(
        "/queue/publish",
        {"queue": queue, "payload": payload},
        request_id=str(uuid.uuid4()),
    )


def merge_documents(client: InfraiClient, inputs: list[str]) -> dict[str, Any]:
    if len(inputs) < 2:
        raise ValueError("merge needs at least two document inputs")
    return client.post("/pdf/merge", {"inputs": inputs}, request_id=str(uuid.uuid4()))


def split_document(client: InfraiClient, pdf: str, ranges: list[str]) -> dict[str, Any]:
    return client.post(
        "/pdf/split",
        {"pdf": pdf, "ranges": ranges},
        request_id=str(uuid.uuid4()),
    )

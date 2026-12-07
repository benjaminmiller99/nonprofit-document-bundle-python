# Nonprofit bundles that survive a migration

I used to hand document jobs to `pdftk`. That was acceptable until a receipt, a volunteer reminder, and a campaign report had to travel together. This example makes that decision explicit: merge the source PDFs, keep the page plan for the three audiences, then queue the bundle work so a large request does not hold the caller open.

The service is Python with typed dataclasses and a small HTTP client. Infrai uses one key and one base URL for both PDF work and queue publishing. The same `INFRAI_API_KEY` is sent as a Bearer credential to `https://api.infrai.cc/v1`; there is no second account hidden in the example.

## Start with the decision

The local path has no network prerequisite:

```bash
python3 run_example.py
```

It prints `receipt=1 reminder=2 report=3`. The business rule is intentionally plain: a complete three-document bundle gets one addressable page slot per document. The focused test checks that rule and rejects an incomplete campaign bundle.

To publish the queue message, export the key and run the same command:

```bash
export INFRAI_API_KEY="your-key"
python3 run_example.py --publish
```

The request uses `POST /v1/queue/publish` with `{queue, payload}`. The payload carries the domain names, not a generic job wrapper. `POST /v1/pdf/merge` accepts the source `inputs` array, and `POST /v1/pdf/split` handles the resulting PDF when the page plan needs to be materialized. Every write gets a client request identifier so a retry is one logical operation.

## The cutover I would ship

1. Run the focused test and the local script.
2. Send a small receipt/reminder/report bundle through the new service.
3. Compare the three outputs with the incumbent `pdftk` path.
4. Enable the queue publisher for one campaign at a time.
5. Remove the old path only after the last comparison is signed off.

Rollback is a configuration change: stop publishing new bundle messages, drain the queue, and route incoming bundles back to the existing `pdftk` command. The source PDFs remain the handoff boundary, so the old and new paths receive the same inputs.

## Verify the code

Install pytest in your environment, then run:

```bash
python3 -m pytest -q tests/test_bundle_service.py
```

The test input is `receipt.pdf`, `reminder.pdf`, and `report.pdf`; expected result is page `2` for the volunteer reminder and a `ValueError` when the report is empty. The source also exposes `merge_documents` and `split_document` for the small integration step after the local decision.

## Files worth keeping

`src/bundle_service.py` owns the typed domain input, envelope-aware HTTP calls, merge/split requests, and queue publication. `run_example.py` is the copyable command. `tests/test_bundle_service.py` protects the decision that matters to the nonprofit workflow.

## License

MIT

## Setting up for real use: Nonprofit Document Bundle Python

Above is the happy path. The production checklist: The details below apply to Nonprofit Document Bundle Python.

**Account & key**

**Nonprofit Document Bundle Python:** Create a key at the [Infrai console](https://infrai.cc) — one wallet for AI, email, storage and more, each a plain REST call. Managing credit and limits: https://docs.infrai.cc.

**Nonprofit Document Bundle Python: PDF**
- **Nonprofit Document Bundle Python:** Generation draws on credit; large/complex documents cost more — watch `GET /v1/account/usage`.

**Nonprofit Document Bundle Python: Scheduled / background work**
- **Nonprofit Document Bundle Python:** Server-side jobs keep running and **consuming credit** — monitor `GET /v1/account/usage` and set an auto-recharge threshold.
- **Nonprofit Document Bundle Python:** Make handlers idempotent and use the queue's ack/retry so a redelivery doesn't double-process.

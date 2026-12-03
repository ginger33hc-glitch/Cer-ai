# Keratoconus queue retention review — awaiting owner approval

Base: `10ccd4e924c1350e2c4a38ee3f315f82026d7bef` (main inspected 2026-12-03).
Introducing commit inspected: `1a5e85689eaa5c92e675bbae08a66b5ff9aa07d1`.
No production deployment or main-branch update is authorized for this proposal until the owner approves it.

## Reproduction

Synthetic records only; no patient data, live analysis calls, or production traffic.
Seed 64 unexpired COMPLETED records and GET `/keratoconus/jobs/synthetic-0`.
The original `_prune()` deletes the earliest-expiring record before lookup; GET returns 410.
The same loss occurs with FAILED records and with 65 retained records. Creating another
analysis also evicts uncollected results. Retrying the original request ID can reach upload
capture again after its completed record has been deleted.

The final 13-test queue suite against unchanged base production code: **7 failed, 6 passed**.
Failures: four polling combinations (64/65 × COMPLETED/FAILED), new-job preservation,
completed retry, and mixed active/completed/failed retention.
This confirms a reproducible code defect, not an observed incident on the live service.

## Change

Only `keratoconus_module/jobs.py` runtime behavior changes:
- `_prune()` removes expired entries only.
- Admission counts nonterminal jobs instead of all retained records, before and after
  the upload await. The existing 64-active-job limit still returns 503 when full.
- Completed and failed records retain their existing one-hour expiry. Reading is not
  treated as proof that a browser received the response: repeated GET/retry remains possible.
- Existing request-ID deduplication and the no-await check-and-insert section remain intact.

Clinical extraction/scoring, PDF generation, credit checks, authentication and ownership
checks are unchanged. Refractive surgery and IOL job code are unchanged.

## Comparison with refractive jobs

| Behavior | Keratoconus before | Keratoconus proposed | Existing refractive jobs |
|---|---|---|---|
| Capacity eviction | At >=64 records, removes terminal records | None before expiry | At >64 records, removes oldest by creation time, potentially active |
| Admission | Total record count | Active job count, max 64 | Inserts after pruning, no equivalent active admission check |
| Polling | Can evict requested result | Expiry-only pruning | Can evict oldest record under pressure |
| Retention | 1 hour after worker cleanup, unless capacity eviction | Same hour, protected from capacity eviction | 1 hour, extended by polling/retry, subject to capacity eviction |
| Concurrency | Recheck after uploads, synchronous insertion | Same | Async lock |

The refractive implementation is not a safe retention template and was not changed.

## Validation

Python 3.12. Dependencies installed from `requirements-dev.in` plus `httpx` in an isolated
virtual environment (not the hash-locked Python 3.13 CI environment).

```
OPENAI_API_KEY=test-key-for-import-only python -m pytest \
  tests/test_keratoconus_jobs.py tests/test_keratoconus.py \
  tests/test_keratoconus_completion.py tests/test_keratoconus_progress_client.py \
  tests/test_analysis_job_service.py tests/test_operational_security.py -q
```

**70 passed**. Includes all 13 queue tests, clinical screening thresholds, report PDF
construction, existing authentication/ownership, progress, and refractive job transport tests.
Queue tests include expiry boundary, full post-completion TTL, 64-active rejection without
cancellation, simultaneous distinct submissions at the last slot, and concurrent same-ID retries.
`git diff --check` passes. No live-browser or production load test was performed.

## Operational limits

Completed result count can now exceed 64 within the existing retention hour; total memory
is therefore workload-dependent, without a new hard result-count cap. Captured image bytes
continue to be cleared by the existing worker cleanup. Pruning remains request-driven.
A strict fixed result cap plus guaranteed retention and continued admission would require
persistent result storage or explicit backpressure; neither is introduced in this targeted fix.
Results still live in process memory, and server restarts or the normal TTL can still cause 410.
The patch does not promise indefinite retention until a doctor opens a result.

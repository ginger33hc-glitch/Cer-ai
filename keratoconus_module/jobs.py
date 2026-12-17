"""Short polling transport for the existing screening milestones and assessment."""
import asyncio
import json
from time import monotonic

from fastapi import File, Form, HTTPException, UploadFile
from fastapi.responses import JSONResponse
from analysis_job_service import _actor_id, _capture_uploads, _uploads, _job_id
from .web import screening_events, validate_refractions

_jobs = {}
TTL = 3600
# Limit active screenings, independently of retained results.
MAX_JOBS = 64


def _prune():
    for key, job in list(_jobs.items()):
        if job['expires'] <= monotonic():
            job['task'].cancel()
            del _jobs[key]


def _active_jobs():
    # Keep terminal results (including unread ones) until their TTL expires.
    # Polling and retries must not evict a result to admit another screening.
    return sum(job['status'] not in {'COMPLETED', 'FAILED'} for job in _jobs.values())


async def _run(core, key, captured, refractions, name, age):
    job = _jobs[key]
    uploads = _uploads(captured)
    try:
        async for line in screening_events(core, uploads, refractions, name, age):
            event = json.loads(line)
            if event['type'] == 'progress':
                job['progress'] = event
            elif event['type'] == 'result':
                job.update(status='COMPLETED', result=event['result'])
                job['progress'] = {'code': 'WAITING_INPUT' if event['percent'] < 100 else 'COMPLETED', 'percent': event['percent']}
            elif event['type'] == 'error':
                job.update(status='FAILED', detail=event['detail'])
    except asyncio.CancelledError:
        raise
    except Exception:
        job.update(status='FAILED', detail='Screening could not be completed. Please retry.')
    finally:
        for upload in uploads:
            await upload.close()
        captured.clear()
        job['expires'] = monotonic() + TTL


def install(core):
    @core.app.post('/keratoconus/jobs', status_code=202)
    async def create_job(images: list[UploadFile] = File(...), refractions: str = Form(...),
                         patient_name: str = Form(..., min_length=1, max_length=200),
                         patient_age: int = Form(..., ge=1, le=120),
                         assessment_request_id: str | None = Form(None)):
        actor = _actor_id(core)
        check_credit = getattr(core, '_cerai_assert_demo_credit', None)
        if callable(check_credit):
            check_credit(actor)
        if len(images) != 5:
            raise HTTPException(422, 'Select exactly 5 Pentacam images.')
        try:
            validate_refractions(json.loads(refractions))
        except json.JSONDecodeError as exc:
            raise HTTPException(422, 'Invalid refraction JSON.') from exc
        if not patient_name.strip():
            raise HTTPException(422, 'Enter the patient name.')
        key = _job_id(actor, assessment_request_id)
        _prune()
        if key in _jobs:
            return JSONResponse({'job_id': key}, status_code=202)
        if _active_jobs() >= MAX_JOBS:
            raise HTTPException(503, 'Screening is busy. Please retry shortly.')
        captured = await _capture_uploads(images)
        # Recheck after upload awaits: concurrent retries must share one job.
        if key not in _jobs:
            _prune()
            if _active_jobs() >= MAX_JOBS:
                raise HTTPException(503, 'Screening is busy. Please retry shortly.')
            _jobs[key] = {'actor': actor, 'expires': monotonic() + TTL, 'status': 'PROCESSING',
                          'progress': {'code': 'UPLOAD_COMPLETE', 'percent': 10}}
            _jobs[key]['task'] = asyncio.create_task(_run(core, key, captured, refractions, patient_name, patient_age))
        return JSONResponse({'job_id': key}, status_code=202)

    @core.app.get('/keratoconus/jobs/{key}')
    async def status(key: str):
        _prune()
        job = _jobs.get(key)
        if job is None:
            raise HTTPException(410, 'Screening job expired or the server restarted.')
        if job['actor'] != _actor_id(core):
            raise HTTPException(403, 'This screening belongs to another user.')
        return JSONResponse({field: job[field] for field in ('status', 'progress', 'result', 'detail') if field in job},
                            headers={'Cache-Control': 'no-store'})

"""Operational job progress must remain authenticated and independent of HTTP lifetime."""
import asyncio
import json
import time
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from fastapi import FastAPI
from fastapi.testclient import TestClient

import operational_security
import user_access
from keratoconus_module import jobs
from test_keratoconus import fixture_case


def test_screening_job_progress_retries_and_ownership(monkeypatch):
    jobs._jobs.clear()
    app = FastAPI()
    calls = []
    async def events(core, images, refs, name, age):
        calls.append(user_access.current_principal().user_id)
        yield json.dumps({'type': 'progress', 'code': 'ANALYZING_IMAGES', 'percent': 40})
        await asyncio.sleep(.15)
        yield json.dumps({'type': 'result', 'percent': 100, 'result': {'patient': {'name': name}, 'eyes': []}})
    monkeypatch.setattr(jobs, 'screening_events', events)
    def auth(request):
        name = request.cookies.get('cer_ai_session')
        return user_access.Principal(name, name, name, 'DOCTOR') if name else None
    core = SimpleNamespace(app=app, _cerai_named_users_enabled=True,
                           _cerai_authenticate_request=auth,
                           _cerai_current_principal=user_access.current_principal,
                           _cerai_bind_principal=user_access.bind_current_principal,
                           _cerai_reset_principal=user_access.reset_current_principal)
    jobs.install(core)
    operational_security.install(core)
    files = [('images', (f'{i}.png', b'synthetic', 'image/png')) for i in range(5)]
    data = {'refractions': json.dumps(fixture_case()[1]), 'patient_name': 'Synthetic', 'patient_age': '30', 'assessment_request_id': 'one'}
    with TestClient(app, base_url='https://testserver') as client:
        assert client.post('/keratoconus/jobs', data=data, files=files).status_code == 401
        client.cookies.set('cer_ai_session', 'doctor-1')
        response = client.post('/keratoconus/jobs', data=data, files=files)
        assert response.status_code == 202, response.text
        url = '/keratoconus/jobs/' + response.json()['job_id']
        assert client.get(url).json()['progress']['percent'] == 40
        assert client.post('/keratoconus/jobs', data=data, files=files).json() == response.json()
        for _ in range(100):
            status = client.get(url)
            if status.json()['status'] == 'COMPLETED':
                break
            time.sleep(.01)
        assert status.json()['result']['patient']['name'] == 'Synthetic'
        assert status.headers['cache-control'] == 'no-store'
        assert calls == ['doctor-1']
        client.cookies.set('cer_ai_session', 'doctor-2')
        assert client.get(url).status_code == 403
        client.cookies.clear()
        assert client.get(url).status_code == 401
    jobs._jobs.clear()



@pytest.fixture
def queue_app(monkeypatch):
    monkeypatch.setattr(jobs, '_jobs', {})
    app = FastAPI()
    core = SimpleNamespace(app=app)
    jobs.install(core)
    return app


def seed_jobs(count, status='COMPLETED'):
    for i in range(count):
        jobs._jobs[f'synthetic-{i}'] = {
            'actor': 'access-key-session', 'expires': jobs.monotonic() + 100 + i,
            'status': status, 'result': {'synthetic': i},
            'progress': {'percent': 100}, 'task': Mock(),
        }


def submit(client, request_id='new'):
    return client.post('/keratoconus/jobs', data={
        'refractions': json.dumps(fixture_case()[1]),
        'patient_name': 'Synthetic', 'patient_age': '30',
        'assessment_request_id': request_id,
    }, files=[('images', (f'{i}.png', b'synthetic', 'image/png')) for i in range(5)])


@pytest.mark.parametrize('status', ['COMPLETED', 'FAILED'])
@pytest.mark.parametrize('count', [64, 65])
def test_poll_preserves_unexpired_results_at_capacity(queue_app, status, count):
    seed_jobs(count, status)
    with TestClient(queue_app) as client:
        for _ in range(2):
            response = client.get('/keratoconus/jobs/synthetic-0')
            assert response.status_code == 200
            assert response.json()['status'] == status
            assert response.json()['result'] == {'synthetic': 0}
    assert len(jobs._jobs) == count


def test_new_job_preserves_all_uncollected_results(queue_app, monkeypatch):
    seed_jobs(64)
    async def events(*args):
        yield json.dumps({'type': 'result', 'percent': 100, 'result': {'new': True}})
    monkeypatch.setattr(jobs, 'screening_events', events)
    with TestClient(queue_app) as client:
        response = submit(client)
        assert response.status_code == 202
        for i in range(64):
            result = client.get(f'/keratoconus/jobs/synthetic-{i}')
            assert result.status_code == 200
            assert result.json()['result'] == {'synthetic': i}


def test_completed_retry_does_not_start_again_at_capacity(queue_app, monkeypatch):
    seed_jobs(64)
    key = jobs._job_id('access-key-session', 'retry')
    jobs._jobs[key] = jobs._jobs.pop('synthetic-0')
    capture = Mock(side_effect=AssertionError('retry must not capture uploads'))
    monkeypatch.setattr(jobs, '_capture_uploads', capture)
    with TestClient(queue_app) as client:
        assert submit(client, 'retry').json() == {'job_id': key}
        assert client.get('/keratoconus/jobs/' + key).status_code == 200
    capture.assert_not_called()


def test_active_limit_rejects_new_job_without_cancelling_work(queue_app):
    seed_jobs(64, 'PROCESSING')
    with TestClient(queue_app) as client:
        assert submit(client).status_code == 503
        assert client.get('/keratoconus/jobs/synthetic-0').status_code == 200
    assert len(jobs._jobs) == 64
    for job in jobs._jobs.values():
        job['task'].cancel.assert_not_called()


def test_expiry_still_removes_only_expired_jobs(queue_app, monkeypatch):
    monkeypatch.setattr(jobs, 'monotonic', lambda: 1000)
    seed_jobs(2)
    expired_task = jobs._jobs['synthetic-0']['task']
    jobs._jobs['synthetic-0']['expires'] = 1000
    with TestClient(queue_app) as client:
        assert client.get('/keratoconus/jobs/synthetic-0').status_code == 410
        assert client.get('/keratoconus/jobs/synthetic-1').status_code == 200
    expired_task.cancel.assert_called_once()
    jobs._jobs['synthetic-1']['task'].cancel.assert_not_called()


@pytest.mark.parametrize('same_request', [False, True])
def test_capacity_rechecked_after_concurrent_uploads(queue_app, monkeypatch, same_request):
    monkeypatch.setattr(jobs, 'MAX_JOBS', 1)
    create = next(r.endpoint for r in queue_app.routes if r.path == '/keratoconus/jobs')
    async def scenario():
        arrived = 0
        ready = asyncio.Event()
        release = asyncio.Event()
        async def capture(images):
            nonlocal arrived
            arrived += 1
            if arrived == 2:
                ready.set()
            await ready.wait()
            return []
        async def run(*args):
            await release.wait()
        monkeypatch.setattr(jobs, '_capture_uploads', capture)
        monkeypatch.setattr(jobs, '_run', run)
        async def start(key):
            try:
                response = await create(images=[None]*5, refractions=json.dumps(fixture_case()[1]),
                                        patient_name='Synthetic', patient_age=30, assessment_request_id=key)
                return response.status_code
            except jobs.HTTPException as exc:
                return exc.status_code
        results = await asyncio.gather(start('a'), start('a' if same_request else 'b'))
        assert sorted(results) == ([202, 202] if same_request else [202, 503])
        assert len(jobs._jobs) == 1
        release.set()
        await asyncio.gather(*(j['task'] for j in jobs._jobs.values()))
    asyncio.run(scenario())


def test_mixed_queue_admits_work_and_retains_failure(queue_app, monkeypatch):
    monkeypatch.setattr(jobs, 'MAX_JOBS', 2)
    seed_jobs(3)
    jobs._jobs['synthetic-1']['status'] = 'FAILED'
    jobs._jobs['synthetic-2']['status'] = 'PROCESSING'
    async def events(*args):
        yield json.dumps({'type': 'result', 'percent': 100, 'result': {'new': True}})
    monkeypatch.setattr(jobs, 'screening_events', events)
    with TestClient(queue_app) as client:
        assert submit(client).status_code == 202
        assert client.get('/keratoconus/jobs/synthetic-0').status_code == 200
        assert client.get('/keratoconus/jobs/synthetic-1').json()['status'] == 'FAILED'
        assert client.get('/keratoconus/jobs/synthetic-2').json()['status'] == 'PROCESSING'
    jobs._jobs['synthetic-2']['task'].cancel.assert_not_called()


def test_completion_retains_result_for_full_ttl(queue_app, monkeypatch):
    clock = [1000]
    monkeypatch.setattr(jobs, 'monotonic', lambda: clock[0])
    seed_jobs(1, 'PROCESSING')
    async def events(*args):
        clock[0] = 1050
        yield json.dumps({'type': 'result', 'percent': 100, 'result': {'synthetic': True}})
    monkeypatch.setattr(jobs, 'screening_events', events)
    asyncio.run(jobs._run(None, 'synthetic-0', [], '{}', 'Synthetic', 30))
    assert jobs._jobs['synthetic-0']['expires'] == 1050 + jobs.TTL
    with TestClient(queue_app) as client:
        clock[0] = 1050 + jobs.TTL - 1
        assert client.get('/keratoconus/jobs/synthetic-0').status_code == 200
        clock[0] += 1
        assert client.get('/keratoconus/jobs/synthetic-0').status_code == 410

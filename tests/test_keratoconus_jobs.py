"""Operational job progress must remain authenticated and independent of HTTP lifetime."""
import asyncio
import json
import time
from types import SimpleNamespace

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


def test_completed_jobs_release_capacity_without_cancelling_active_work(monkeypatch):
    jobs._jobs.clear()
    monkeypatch.setattr(jobs, 'MAX_JOBS', 2)
    jobs._jobs.update({'completed': {'expires': time.monotonic()+100, 'status': 'COMPLETED'}, 'running': {'expires': time.monotonic()+100, 'status': 'PROCESSING'}})
    jobs._prune()
    assert list(jobs._jobs) == ['running']
    jobs._jobs.clear()

"""Release-specific regression tests using independent temporary synthetic data."""
import csv
import io
import sqlite3
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient
from backend.app import app, cache
from backend.warehouse import run, status, audit
from backend.views import PAGE_NAMES
from scripts.demo_data import generate


@pytest.fixture
def demo(tmp_path, monkeypatch):
    source = generate(tmp_path / 'DEMO_ONLY.json')
    db = tmp_path / 'demo.sqlite3'
    monkeypatch.setenv('ABO_DB', str(db))
    monkeypatch.setenv('ABO_RUNTIME', str(tmp_path))
    monkeypatch.setenv('ABO_SOURCE', str(source))
    monkeypatch.setenv('ABO_DEMO', '1')
    cache.invalidate()
    yield TestClient(app, base_url='http://localhost'), source, db
    cache.invalidate()


def test_demo_readiness_isolation_and_integrity(demo, monkeypatch):
    client, source, db = demo
    assert client.get('/api/ready').status_code == 503
    assert run(source, db)['status'] == 'completed'
    assert client.get('/api/ready').json() == {'ready':True,'demo_mode':True}
    assert run(source, db)['status'] == 'skipped_unchanged'
    assert all(row['documented_count'] is None for row in audit(db)['source_inventory'])
    with sqlite3.connect(db) as connection:
        assert connection.execute('pragma integrity_check').fetchone()[0] == 'ok'
    monkeypatch.delenv('ABO_DEMO')
    assert run(source, db)['status'] == 'failed'
    assert run(source, db.parent/'authorized.sqlite3')['status'] == 'failed'
    assert status(db)['demo_mode'] is True


def test_all_pages_and_demo_export(demo):
    client, source, db = demo
    assert run(source, db)['status'] == 'completed'
    for page in PAGE_NAMES:
        response = client.get(f'/api/view/{page}')
        assert response.status_code == 200, page
        assert response.json()['demo_mode'] is True
    response = client.get('/api/export/executive/invoices.csv')
    assert response.headers['x-abo-data-mode'] == 'demo'
    assert 'DEMO-' in response.headers['content-disposition']
    records = list(csv.DictReader(io.StringIO(response.content.decode('utf-8-sig'))))
    assert len(records) == 120
    assert all(row['data_mode'].startswith('DEMO MODE') for row in records)


def test_copilot_matches_scoped_report(demo):
    client, source, db = demo
    run(source, db)
    for branch in ('b1', 'b2', 'missing'):
        report = client.get(f'/api/view/executive?branch={branch}').json()
        reply = client.get(f'/api/copilot?intent=performance&branch={branch}&language=ar').json()
        assert reply['method'] == 'offline_deterministic'
        assert reply['metrics'][0]['value'] == report['kpis'][0]['value']
        assert reply['scope']['branch'] == branch
        assert reply['demo_mode'] is True
        assert 'راجع' in reply['answer']
    for intent in ('sales','customers','suppliers','inventory','priorities','quality','forecast'):
        assert client.get(f'/api/copilot?intent={intent}').status_code == 200
    assert client.get('/api/copilot?intent=SELECT%20password').status_code == 422
    assert client.get('/api/copilot?intent=performance&language=xx').status_code == 422
    assert client.get('/api/copilot?intent=performance&start=2026-10-01&end=2026-09-01').status_code == 422


def test_concurrent_refresh_and_failed_refresh(demo):
    _, source, db = demo
    with ThreadPoolExecutor(max_workers=3) as pool:
        outcomes = list(pool.map(lambda _: run(source, db)['status'], range(3)))
    assert outcomes.count('completed') == 1
    assert outcomes.count('skipped_unchanged') == 2
    fingerprint = status(db)['source_fingerprint']
    source.write_text('bad json', encoding='utf-8')
    assert run(source, db)['status'] == 'failed'
    assert status(db)['source_fingerprint'] == fingerprint


def test_mutations_require_local_json_and_strict_fields(demo):
    client, source, db = demo
    run(source, db)
    assert client.post('/api/etl/run', json={'unexpected':True}).status_code == 422
    assert client.post('/api/etl/run', json={}, headers={'origin':'https://external.example'}).status_code == 403
    assert client.post('/api/etl/run', content='{}').status_code == 415
    assert client.get('/api/view/forecast?horizon=43').status_code == 422
    assert client.get('/api/warehouse/users').status_code == 404

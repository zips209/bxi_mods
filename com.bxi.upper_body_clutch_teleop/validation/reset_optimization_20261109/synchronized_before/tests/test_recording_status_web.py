import json
from pathlib import Path
import sys
from threading import Thread
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest
import yaml

MOD = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(MOD))
from recording_status_web import WebStatus, make_server


def message(beat, state='IDLE', **extra):
    return json.dumps(dict(schema_version=1, recorder_session=1,
                           heartbeat_monotonic_ns=beat, state=state, ready=True,
                           elapsed_sec=12, episode_id='episode-test', **extra))


def test_retained_duplicate_stale_and_restarted_recorder_are_not_live():
    now = [0.0]
    status = WebStatus(lambda: now[0])
    status.ingest(message(1))
    assert not status.snapshot()['available']
    status.ingest(message(2, 'RECORDING'))
    assert status.snapshot()['state'] == 'RECORDING'
    now[0] = 2.1
    status.ingest(message(2, 'RECORDING'))
    assert not status.snapshot()['available']
    data = json.loads(message(3))
    data['recorder_session'] = 2
    status.ingest(json.dumps(data))
    assert not status.snapshot()['available']


def test_states_saved_and_specific_error():
    status = WebStatus()
    status.ingest(message(1))
    for beat, state in enumerate(['STARTING', 'RECORDING', 'FINALIZING', 'IDLE', 'ERROR'], 2):
        reason = 'write_error: No space left on device' if state == 'ERROR' else ''
        status.ingest(message(beat, state, saved=(state == 'IDLE'), reason=reason))
        result = status.snapshot()
        assert result['available'] and result['state'] == state
        assert result['reason'] == reason
        assert result['saved'] == (state == 'IDLE')


def test_http_serves_only_page_and_status_and_port_closes():
    status = WebStatus()
    server = make_server(status, '127.0.0.1', 0)
    thread = Thread(target=server.serve_forever)
    thread.start()
    base = f'http://127.0.0.1:{server.server_port}'
    try:
        with urlopen(base + '/') as response:
            assert '机器人采集状态' in response.read().decode()
            assert response.headers['Cache-Control'] == 'no-store'
        with urlopen(base + '/api/status') as response:
            assert not json.load(response)['available']
        status.ingest(message(1))
        status.ingest(message(2, 'RECORDING'))
        with urlopen(base + '/api/status') as response:
            assert json.load(response)['state'] == 'RECORDING'
        for path in ['/mod.yaml', '/../recording_feedback.py', '/api/start']:
            with pytest.raises(HTTPError) as error:
                urlopen(base + path)
            assert error.value.code == 404
        with pytest.raises(HTTPError) as error:
            urlopen(Request(base + '/api/status', data=b'{}', method='POST'))
        assert error.value.code == 501
    finally:
        server.shutdown()
        thread.join(2)
        server.server_close()
    assert not thread.is_alive()
    assert server.socket.fileno() == -1


def test_mod_starts_web_with_teleop_and_stops_it_on_exit():
    manifest = yaml.safe_load((MOD / 'mod.yaml').read_text())
    node = manifest['nodes']['recording_status_web']
    assert node['lifecycle'] == 'state'
    assert node['states'] == ['upper_body_clutch_teleop']
    assert (MOD / node['entrypoint']).is_file()
    assert node['shutdown']['signal'] == 'SIGINT'


def test_saved_episode_reports_pairing_quality_and_encoder_fallback():
    status = WebStatus()
    status.ingest(message(1))
    quality = dict(frames=10, valid_frames=9, invalid_frames=1,
                   invalid_reasons={'missing_feedback': 1})
    encoders = {'color': {'name': 'libx264', 'fallback_reason': 'QSV unavailable'}}
    status.ingest(message(2, saved=True, frame_quality=quality, encoders=encoders))
    data = status.snapshot()
    assert data['saved'] and data['frame_quality'] == quality
    assert data['encoders'] == encoders
    status.ingest(message(3, 'STARTING', frame_quality=None, encoders={}))
    data = status.snapshot()
    assert 'frame_quality' not in data and data['encoders'] == {}


def test_invalid_optional_quality_cannot_replace_live_status():
    status = WebStatus()
    status.ingest(message(1))
    status.ingest(message(2, frame_quality=dict(frames=1, valid_frames=2, invalid_frames=-1)))
    assert status.snapshot()['available']
    assert 'frame_quality' not in status.snapshot()

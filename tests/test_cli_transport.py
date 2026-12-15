"""Exercise CLI failure handling with the real client and offline transports."""

import io
import json
import os
from pathlib import Path
from urllib.error import HTTPError, URLError

import pytest

from pogo_analyzer import cli, lineups
from pogo_analyzer.pokebattler import PoliteClient

FIXTURES = Path(__file__).parent / "fixtures"


class Response(io.BytesIO):
    status = 200


def fixture(name):
    return json.loads((FIXTURES / name).read_text())


@pytest.fixture
def transport(monkeypatch):
    """Inject only I/O and time; preserve PoliteClient's real error handling."""
    original_init = PoliteClient.__init__
    now = [100.0]
    calls = []
    clients = []

    def install(reply):
        def opener(request, timeout):
            calls.append(request.full_url)
            value = reply(request.full_url)
            if isinstance(value, Exception):
                raise value
            if isinstance(value, int):
                raise HTTPError(request.full_url, value, "test response", {}, io.BytesIO())
            if isinstance(value, bytes):
                return Response(value)
            return Response(json.dumps(value).encode())

        def sleep(delay):
            now[0] += delay

        def init(self, *args, **kwargs):
            original_init(
                self,
                *args,
                **kwargs,
                opener=opener,
                clock=lambda: now[0],
                wall_clock=lambda: now[0],
                sleep=sleep,
            )
            clients.append(self)

        monkeypatch.setattr(PoliteClient, "__init__", init)
        return calls, clients

    return install


@pytest.mark.parametrize("source_url", [lineups.EVENT_INFO_URL, lineups.PVPOKE_GM_URL])
@pytest.mark.parametrize(("status", "exit_code"), [(404, 5), (429, 3)])
def test_source_errors_name_github(transport, tmp_path, capsys, source_url, status, exit_code):
    def reply(url):
        return status if url == source_url else fixture("lineups.json")

    calls, clients = transport(reply)
    assert cli.main(["lineups", "--cache-dir", str(tmp_path)]) == exit_code
    captured = capsys.readouterr()
    assert not captured.out
    assert len(captured.err.splitlines()) == 1
    assert f"raw.githubusercontent.com returned HTTP {status}" in captured.err
    assert "Pokebattler" not in captured.err
    assert "Traceback" not in captured.err
    assert clients[0].network_requests == len(calls)
    if status == 429:
        assert f"after {len(calls)} requests; try again later" in captured.err


@pytest.mark.parametrize("failure", [URLError("offline"), 400, b"bad JSON"])
@pytest.mark.parametrize("source_url", [lineups.EVENT_INFO_URL, lineups.PVPOKE_GM_URL])
def test_lineup_source_failure_has_no_rows(transport, tmp_path, capsys, failure, source_url):
    transport(lambda url: failure if url == source_url else fixture("lineups.json"))
    assert cli.main(["lineups", "--cache-dir", str(tmp_path)]) == 5
    captured = capsys.readouterr()
    assert not captured.out
    assert len(captured.err.splitlines()) == 1
    assert "raw.githubusercontent.com" in captured.err


@pytest.mark.skipif(os.geteuid() == 0, reason="root can write chmod read-only directories")
def test_read_only_cache_exits_six(transport, tmp_path, capsys):
    calls, clients = transport(lambda url: fixture("lineups.json"))
    cache_dir = tmp_path / "read-only"
    cache_dir.mkdir()
    cache_dir.chmod(0o555)
    try:
        assert cli.main(["lineups", "--cache-dir", str(cache_dir)]) == 6
    finally:
        cache_dir.chmod(0o755)
    captured = capsys.readouterr()
    assert f"stopped: cache error at {cache_dir / 'sources'}:" in captured.err
    assert "Permission denied" in captured.err
    assert not captured.out and not calls
    assert all(client.network_requests == 0 for client in clients)

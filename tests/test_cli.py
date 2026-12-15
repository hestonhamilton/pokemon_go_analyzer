import json
from pathlib import Path

import pytest

from pogo_analyzer import cli, lineups

FIXTURES = Path(__file__).parent / "fixtures"


def fixture(name):
    return json.loads((FIXTURES / name).read_text())


class FakeClient:
    instances = []

    def __init__(self, cache_dir, **kwargs):
        self.kwargs = kwargs
        self.network_requests = 0
        self.cache_only = False
        self.urls = []
        self.instances.append(self)

    def get_json(self, url):
        self.urls.append(url)
        if url == lineups.EVENT_INFO_URL:
            return fixture("lineups.json")
        if url == lineups.PVPOKE_GM_URL:
            return fixture("species.json")
        raise AssertionError(f"Unexpected URL: {url}")


@pytest.fixture(autouse=True)
def fake(monkeypatch):
    FakeClient.instances = []
    monkeypatch.setattr(cli, "PoliteClient", FakeClient)


def test_lineups():
    characters = lineups.load_lineups(FakeClient("cache"))
    assert [c.tier for c in characters] == [f"RAID_LEVEL_{n}" for n in range(1, 6)]
    assert [c.name for c in characters] == [
        "Fire grunt (female)",
        "Mixed grunt (male)",
        "Decoy grunt (female)",
        "Cliff",
        "Giovanni",
    ]
    assert characters[0].slots[0][0].species == "mr_mime"
    assert characters[0].slots[1][0].species == "weezing_galarian"


def test_lineup_tolerates_missing_gender_slots_and_encounter_id(monkeypatch, capsys):
    data = fixture("lineups.json")
    entry = data["1"]
    del entry["gender"]
    entry["encounters"] = {"first": [{"template": "BAD"}, {"id": 122}]}
    original = FakeClient.get_json
    monkeypatch.setattr(
        FakeClient,
        "get_json",
        lambda self, url: data if url == lineups.EVENT_INFO_URL else original(self, url),
    )
    character = lineups.load_lineups(FakeClient("cache"))[0]
    assert character.name == "Fire grunt (unknown)"
    assert character.slots[1:] == [[], []]
    assert len(character.slots[0]) == 1
    assert "Skipping malformed encounter" in capsys.readouterr().err


@pytest.mark.parametrize(
    "bad",
    [{"not_pokemon": []}, [], {"pokemon": "x"}],
)
def test_malformed_species_source_exits_5(bad, monkeypatch, capsys):
    original = FakeClient.get_json

    def get_json(self, url):
        return bad if url == lineups.PVPOKE_GM_URL else original(self, url)

    monkeypatch.setattr(FakeClient, "get_json", get_json)
    assert cli.main(["lineups"]) == 5
    err = capsys.readouterr().err
    assert "raw.githubusercontent.com" in err and "Traceback" not in err


def test_species_entries_without_fields_are_skipped(monkeypatch):
    data = fixture("species.json")
    data["pokemon"] = [{"dex": 1}, "junk", *data["pokemon"]]
    original = FakeClient.get_json

    def get_json(self, url):
        return data if url == lineups.PVPOKE_GM_URL else original(self, url)

    monkeypatch.setattr(FakeClient, "get_json", get_json)
    assert lineups.load_lineups(FakeClient("cache"))


@pytest.mark.parametrize(
    "field,value",
    [("active", None), ("active", 1), ("grunt", None), ("grunt", []), ("type", None), ("type", 1)],
)
@pytest.mark.parametrize("missing", [True, False])
def test_malformed_entry_is_skipped(field, value, missing, monkeypatch, capsys):
    data = fixture("lineups.json")
    if missing:
        del data["1"][field]
    else:
        data["1"][field] = value
    original = FakeClient.get_json
    monkeypatch.setattr(
        FakeClient,
        "get_json",
        lambda self, url: data if url == lineups.EVENT_INFO_URL else original(self, url),
    )
    assert all(c.name != "Fire grunt (female)" for c in lineups.load_lineups(FakeClient("cache")))
    assert capsys.readouterr().err.splitlines() == ["Skipping malformed entry 1"]


@pytest.mark.parametrize(
    "bad",
    [
        {},
        {"id": []},
        {"id": "122"},
        {"id": 122, "form": []},
        {"id": 122, "template": ""},
        {"id": 122, "template": []},
    ],
)
def test_malformed_encounter_is_skipped(bad, monkeypatch, capsys):
    data = fixture("lineups.json")
    data["1"]["encounters"]["first"] = [bad, {"id": 122}]
    original = FakeClient.get_json
    monkeypatch.setattr(
        FakeClient,
        "get_json",
        lambda self, url: data if url == lineups.EVENT_INFO_URL else original(self, url),
    )
    assert len(lineups.load_lineups(FakeClient("cache"))[0].slots[0]) == 1
    assert "Skipping malformed encounter" in capsys.readouterr().err


def test_invalid_species_fields_are_skipped_silently(monkeypatch, capsys):
    data = fixture("species.json")
    data["pokemon"] = [
        {"dex": [], "speciesId": "bad"},
        {"dex": 122, "speciesId": []},
        *data["pokemon"],
    ]
    original = FakeClient.get_json
    monkeypatch.setattr(
        FakeClient,
        "get_json",
        lambda self, url: data if url == lineups.PVPOKE_GM_URL else original(self, url),
    )
    assert lineups.load_lineups(FakeClient("cache"))[0].slots[0][0].species == "mr_mime"
    assert not capsys.readouterr().err


def test_lineups_command_prints_sources_and_species(capsys):
    assert cli.main(["lineups"]) == 0
    out = capsys.readouterr().out
    assert "Fire grunt (female) | RAID_LEVEL_1" in out
    assert "mr_mime" in out
    assert "WatWowMap" in out and "PvPoke" in out
    assert FakeClient.instances[0].urls == [lineups.EVENT_INFO_URL, lineups.PVPOKE_GM_URL]


@pytest.mark.parametrize("command", ["counters", "tally"])
def test_retired_commands_are_rejected(command, capsys):
    with pytest.raises(SystemExit) as exc:
        cli.main([command])
    assert exc.value.code == 2
    assert "invalid choice" in capsys.readouterr().err


def test_unknown_dex_remains_visible(monkeypatch):
    data = fixture("lineups.json")
    data["1"]["encounters"]["first"] = [{"id": 99999}]
    original = FakeClient.get_json
    monkeypatch.setattr(
        FakeClient,
        "get_json",
        lambda self, url: data if url == lineups.EVENT_INFO_URL else original(self, url),
    )
    assert lineups.load_lineups(FakeClient("cache"))[0].slots[0][0].species == "dex_99999"

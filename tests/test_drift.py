import copy
import json

from pogo_analyzer import drift
from pogo_analyzer.cli import main


def report():
    rows = [
        dict(
            speciesId=f"s{i}",
            fast_move="FAST",
            charged_move="CHARGE",
            win_rate=1.0,
            mean_turns=i,
            mean_player_hp_fraction_left=0.5,
        )
        for i in range(21)
    ]
    return {
        "battle_date": "2026-11-14",
        "era": "era",
        "character": {"name": "Cliff", "finalists": {"40": rows}},
    }


def compare(left, right):
    return drift.compare({"Cliff": left}, {"Cliff": right}, {"url": "hash"}, {"url": "hash"})


def test_identical():
    data = compare(report(), report())
    assert not data["drift"]
    assert data["characters"]["Cliff"]["levels"]["40"]["speed"]["top_20"]["overlap"] == 20


def test_swapped_species():
    left = report()
    right = copy.deepcopy(left)
    right["character"]["finalists"]["40"][0]["speciesId"] = "replacement"
    data = compare(left, right)
    assert data["drift"]
    top = data["characters"]["Cliff"]["levels"]["40"]["speed"]["top_10"]
    assert top == {"overlap": 9, "screened_only": ["s0"], "full_only": ["replacement"]}


def test_moveset_and_date():
    left = report()
    right = copy.deepcopy(left)
    right["battle_date"] = "2026-11-15"
    right["character"]["finalists"]["40"][0]["charged_move"] = "OTHER"
    data = compare(left, right)
    character = data["characters"]["Cliff"]
    assert not data["drift"] and not character["comparable"]
    assert "battle_date" in character["provenance_differences"]
    change = character["levels"]["40"]["speed"]["moveset_changes"][0]
    assert change["speciesId"] == "s0" and change["full"]["charged_move"] == "OTHER"
    assert change["screened"]["win_rate"] == 1.0 and change["full"]["mean_turns"] == 0


def test_command(tmp_path, capsys):
    for folder in ("screened", "full"):
        root = tmp_path / folder
        (root / "characters").mkdir(parents=True)
        (root / "manifest.json").write_text(
            json.dumps({"sources": [{"url": "url", "sha256": "hash"}]})
        )
        (root / "characters" / "cliff.json").write_text(json.dumps(report()))
    out = tmp_path / "result.json"
    assert (
        main(
            [
                "drift",
                "--screened",
                str(tmp_path / "screened"),
                "--full",
                str(tmp_path / "full"),
                "--out",
                str(out),
            ]
        )
        == 0
    )
    assert not json.loads(out.read_text())["drift"]
    assert "drift: none" in capsys.readouterr().err


def test_trim_keeps_result():
    left = report()
    for i, row in enumerate(left["character"]["finalists"]["40"]):
        row["lineups"] = ["heavy"] * 3
        row["win_rate"] = 1.0 - i / 100
    extra = dict(left["character"]["finalists"]["40"][5], charged_moves=["CHARGE", "X"])
    left["character"]["finalists"]["40"].append(extra)
    right = copy.deepcopy(left)
    right["character"]["finalists"]["40"].reverse()
    trimmed = drift._trim(left)
    assert all("lineups" not in r for r in trimmed["character"]["finalists"]["40"])
    assert compare(trimmed, drift._trim(right)) == compare(left, right)

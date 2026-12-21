import json

from vaani.settings import Settings, SettingsStore


def test_missing_file_gives_defaults(tmp_path):
    assert SettingsStore(tmp_path / "nope.json").load() == Settings()


def test_save_then_load_roundtrip(tmp_path):
    store = SettingsStore(tmp_path / "sub" / "s.json")
    saved = Settings(default_lens="email", hotkey="right_command", history_enabled=False,
                     input_device="Test Mic", custom_lenses={"formal": "Write formally."})
    store.save(saved)
    assert store.load() == saved


def test_corrupt_file_gives_defaults(tmp_path):
    path = tmp_path / "s.json"
    path.write_text("{not json")
    assert SettingsStore(path).load() == Settings()


def test_invalid_values_fall_back_individually(tmp_path):
    path = tmp_path / "s.json"
    path.write_text(json.dumps({
        "default_lens": 5, "hotkey": "caps_lock", "history_enabled": "yes",
        "custom_lenses": {"ok": "fine", "bad": 3, "worse": None},
    }))
    loaded = SettingsStore(path).load()
    assert loaded.default_lens == "plain"
    assert loaded.hotkey == "right_option"
    assert loaded.history_enabled is True
    assert loaded.custom_lenses == {"ok": "fine"}


def test_non_object_json_gives_defaults(tmp_path):
    path = tmp_path / "s.json"
    path.write_text("[1, 2]")
    assert SettingsStore(path).load() == Settings()

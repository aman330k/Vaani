from vaani.history import HistoryStore


def test_add_and_recent_newest_first(tmp_path):
    store = HistoryStore(tmp_path / "h.sqlite")
    store.add("plain", "raw one", "Final one.")
    store.add("email", "raw two", "Final two.")
    entries = store.recent()
    assert [e.final for e in entries] == ["Final two.", "Final one."]
    assert entries[0].lens == "email" and entries[0].raw == "raw two"


def test_disabled_stores_nothing_and_creates_no_file(tmp_path):
    path = tmp_path / "h.sqlite"
    store = HistoryStore(path, enabled=False)
    store.add("plain", "raw", "final")
    assert store.recent() == []
    assert not path.exists()


def test_old_entries_viewable_and_deletable_when_disabled(tmp_path):
    store = HistoryStore(tmp_path / "h.sqlite")
    store.add("plain", "raw", "final")
    store.enabled = False
    entries = store.recent()
    assert len(entries) == 1
    store.delete(entries[0].id)
    assert store.recent() == []


def test_clear_and_get(tmp_path):
    store = HistoryStore(tmp_path / "h.sqlite")
    store.add("plain", "a", "A")
    entry = store.recent()[0]
    assert store.get(entry.id).final == "A"
    store.clear()
    assert store.get(entry.id) is None


def test_limit_prunes_oldest(tmp_path):
    store = HistoryStore(tmp_path / "h.sqlite", limit=3)
    for i in range(5):
        store.add("plain", f"r{i}", f"f{i}")
    assert [e.final for e in store.recent(10)] == ["f4", "f3", "f2"]


def test_database_file_is_owner_only(tmp_path):
    path = tmp_path / "h.sqlite"
    HistoryStore(path).add("plain", "r", "f")
    assert path.stat().st_mode & 0o777 == 0o600

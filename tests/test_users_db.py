from pathlib import Path

import bot.users_db as users_db


def test_touch_and_stats(tmp_path: Path, monkeypatch):
    db = tmp_path / "users.db"
    monkeypatch.setattr(users_db, "DB_PATH", db)
    users_db.init_users_db()
    users_db.touch_user(111, username="a", first_name="A", is_start=True)
    users_db.touch_user(222, username="b", first_name="B", is_start=True)
    users_db.opt_out(222)
    s = users_db.get_stats(30)
    assert s["total"] == 2
    assert s["opted_out"] == 1
    assert s["active"] == 1

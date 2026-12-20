"""safe_write: personal files are replaced whole or not at all, owner-only.

Oracles: POSIX os.replace is atomic within one filesystem, so a reader sees
the old file or the new one, never half of one; and a file holding one
person's profile must not be readable by other users (mode 0600), whatever
the umask. A plain open(path, "w") fails both: it truncates first, and it
creates files 0666 minus the umask.
"""

import json
import os
import stat
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import safe_write  # noqa: E402


def test_write_json_round_trips(tmp_path):
    p = tmp_path / "profile.json"
    safe_write.write_json(str(p), {"name": "Ana", "city": "Gary"})
    assert json.loads(p.read_text()) == {"name": "Ana", "city": "Gary"}


def test_a_failed_write_leaves_the_old_file_whole(tmp_path):
    p = tmp_path / "profile.json"
    p.write_text('{"keep": "me"}')

    class Unserializable:
        pass

    with pytest.raises(TypeError):
        safe_write.write_json(str(p), {"ok": 1, "bad": Unserializable()})
    assert p.read_text() == '{"keep": "me"}'
    # and no temp file is left lying around next to it
    assert sorted(x.name for x in tmp_path.iterdir()) == ["profile.json"]


def test_new_files_are_owner_only_even_with_a_wide_open_umask(tmp_path):
    p = tmp_path / "ledger.csv"
    old = os.umask(0)
    try:
        safe_write.write_csv(str(p), ["id", "company"], [{"id": "A1", "company": "X"}])
    finally:
        os.umask(old)
    assert stat.S_IMODE(p.stat().st_mode) == 0o600
    assert p.read_text().splitlines() == ["id,company", "A1,X"]

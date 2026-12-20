"""ledger.save: a bad row must not wipe the job-application ledger.

Regression: save() used open(LEDGER, "w"), which empties the file before
writing. csv.DictWriter raises ValueError on a row with a field not in the
header (documented csv behaviour), so one bad row used to leave a ledger
holding only the rows before it - the person's application history gone.
"""

import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import ledger  # noqa: E402


def _row(i, company):
    r = {f: "" for f in ledger.FIELDS}
    r.update({"id": "A%04d" % i, "company": company})
    return r


def test_a_bad_row_leaves_the_saved_ledger_untouched(tmp_path, monkeypatch):
    path = tmp_path / "ledger.csv"
    monkeypatch.setattr(ledger, "LEDGER", str(path))
    good = [_row(1, "Acme"), _row(2, "Globex")]
    ledger.save(good)
    before = path.read_text()

    bad = dict(_row(3, "Initech"), not_a_column="x")
    with pytest.raises(ValueError):
        ledger.save([bad] + good)

    assert path.read_text() == before
    assert [r["company"] for r in ledger.load()] == ["Acme", "Globex"]

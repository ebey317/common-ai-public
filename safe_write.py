#!/usr/bin/env python3
"""
COMMON AI - safe writes for personal files
==========================================
Every file this repo keeps (profile, ledger, intake answers, state) is one
person's real life. A plain open(path, "w") truncates the file FIRST and then
writes, so a crash, a full disk or a bad row halfway through leaves a cut-off
file, and the old version is already gone. A new file made that way is also
readable by every user on the machine (0666 minus the umask).

These helpers write to a temp file in the same folder, flush it to disk, set
it to owner-only (0600), and only then swap it into place with os.replace,
which is atomic on the same filesystem. If anything fails, the old file is
untouched and the temp file is removed.

Standard library only, Python 3.8+.
"""

import contextlib
import csv
import json
import os
import tempfile

PRIVATE_MODE = 0o600


@contextlib.contextmanager
def atomic_open(path, newline=None, mode=PRIVATE_MODE):
    """Open a text file for writing that replaces `path` only on success."""
    path = os.path.abspath(path)
    folder = os.path.dirname(path)
    fd, tmp = tempfile.mkstemp(prefix="." + os.path.basename(path) + ".",
                               suffix=".tmp", dir=folder)
    try:
        os.fchmod(fd, mode)
        with os.fdopen(fd, "w", encoding="utf-8", newline=newline) as fh:
            yield fh
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, path)
    except BaseException:
        with contextlib.suppress(OSError):
            os.unlink(tmp)
        raise


def write_json(path, obj, **dump_kwargs):
    """Write `obj` as JSON to `path`, atomically and owner-only."""
    dump_kwargs.setdefault("indent", 2)
    with atomic_open(path) as fh:
        json.dump(obj, fh, **dump_kwargs)


def write_csv(path, fieldnames, rows):
    """Write dict rows as CSV with a header, atomically and owner-only."""
    with atomic_open(path, newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)

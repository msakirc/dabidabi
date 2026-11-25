"""pytest plugin (auto-loaded via the ``pytest11`` entry point): let the
interpreter exit after a test session that used dabidabi.

aiosqlite runs every connection on a NON-daemon worker thread that only ends
when the connection is closed. dabidabi keeps one shared connection in a
module global, and tests that reset ``dabidabi._db_connection`` or open their
own connections leave more behind; any one of them makes the interpreter wait
forever in ``threading._shutdown`` after pytest has printed its summary.

At session end this closes the shared connection properly, then ``stop()``s
every aiosqlite connection still alive (aiosqlite's public, loop-free way to
end a worker). It does nothing unless dabidabi / aiosqlite were imported.
"""
from __future__ import annotations

import asyncio
import gc
import sys
import warnings


def release_aiosqlite_threads() -> None:
    """Close dabidabi's shared connection and stop every live aiosqlite worker.

    Idempotent; safe to call more than once.
    """
    dabidabi = sys.modules.get("dabidabi")
    if dabidabi is not None and getattr(dabidabi, "_db_connection", None) is not None:
        loop = asyncio.new_event_loop()
        try:
            loop.run_until_complete(
                asyncio.wait_for(dabidabi.close_db(checkpoint=False), timeout=10)
            )
        except Exception:
            pass  # the sweep below still stops its worker thread
        finally:
            loop.close()

    aiosqlite = sys.modules.get("aiosqlite")
    if aiosqlite is None:
        return
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")  # stop() may warn about no event loop
        for obj in gc.get_objects():
            if isinstance(obj, aiosqlite.Connection):  # stop() is idempotent
                try:
                    obj.stop()
                except Exception:
                    pass


def pytest_unconfigure(config):  # noqa: ARG001 — pytest hook signature
    release_aiosqlite_threads()

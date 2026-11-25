"""get_db() must not hand out a connection whose aiosqlite worker has died.

Repro of the in-suite 120 s hang: a query whose event loop closes before the
result is delivered makes aiosqlite's worker raise "Event loop is closed"
inside its own error handler, so the thread exits. The Connection still looks
open; without the guard every later query on the shared connection waits
forever.
"""
import asyncio
import os
import tempfile
import time

import dabidabi

_SLOW = ("WITH RECURSIVE c(x) AS (SELECT 1 UNION ALL SELECT x+1 FROM c "
         "WHERE x<3000000) SELECT count(*) FROM c")


def _run(loop, coro):
    return loop.run_until_complete(coro)


def test_get_db_reconnects_after_worker_death():
    orig = dabidabi.DB_PATH
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        loop1 = asyncio.new_event_loop()
        _run(loop1, dabidabi.close_db(checkpoint=False))
        dabidabi.configure(os.path.join(d, "dw.db"))

        async def abandon():
            db = await dabidabi.get_db()
            asyncio.ensure_future(db.execute(_SLOW))  # result owed to loop1
            await asyncio.sleep(0.05)

        _run(loop1, abandon())
        dead = dabidabi._db_connection
        loop1.close()
        for _ in range(100):  # the worker dies once the slow query finishes
            if not dabidabi._worker_alive(dead):
                break
            time.sleep(0.05)
        assert not dabidabi._worker_alive(dead), "repro did not kill the worker"

        loop2 = asyncio.new_event_loop()
        try:
            async def query():
                db = await dabidabi.get_db()
                cur = await db.execute("SELECT 1")
                return (await cur.fetchone())[0]

            assert _run(loop2, asyncio.wait_for(query(), timeout=10)) == 1
            assert dabidabi._db_connection is not dead
        finally:
            _run(loop2, dabidabi.close_db(checkpoint=False))
            loop2.close()
            dabidabi.DB_PATH = orig


def test_get_db_reconnects_after_direct_close():
    """A singleton closed via conn.close() (not close_db) must not be reused."""
    orig = dabidabi.DB_PATH
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        loop = asyncio.new_event_loop()
        try:
            _run(loop, dabidabi.close_db(checkpoint=False))
            dabidabi.configure(os.path.join(d, "closed.db"))
            first = _run(loop, dabidabi.get_db())
            _run(loop, first.close())  # bypasses close_db: singleton not cleared

            async def query():
                db = await dabidabi.get_db()
                return (await (await db.execute("SELECT 1")).fetchone())[0]

            assert _run(loop, query()) == 1
            assert dabidabi._db_connection is not first
        finally:
            _run(loop, dabidabi.close_db(checkpoint=False))
            loop.close()
            dabidabi.DB_PATH = orig

"""dabidabi.pytest_plugin — lets the interpreter exit after a test session."""
import asyncio
from pathlib import Path

import aiosqlite

from dabidabi.pytest_plugin import release_aiosqlite_threads


def test_release_stops_orphan_aiosqlite_worker(tmp_path):
    async def open_and_forget():
        return await aiosqlite.connect(tmp_path / "orphan.db")

    loop = asyncio.new_event_loop()
    try:
        conn = loop.run_until_complete(open_and_forget())
    finally:
        loop.close()
    worker = conn._thread  # the non-daemon thread that blocks interpreter exit
    assert worker.is_alive() and not worker.daemon

    release_aiosqlite_threads()
    worker.join(timeout=5)
    assert not worker.is_alive()
    release_aiosqlite_threads()  # idempotent


def test_plugin_is_advertised_to_pytest():
    text = (Path(__file__).parents[1] / "pyproject.toml").read_text("utf-8")
    section = text.split("[project.entry-points.pytest11]", 1)[1].split("\n[", 1)[0]
    assert 'dabidabi = "dabidabi.pytest_plugin"' in section

from agents.ceo import create_ceo_agent


class TestAsyncSqliteSaver:
    async def test_ceo_creates_with_async_sqlite_saver(self, tmp_path):
        db = str(tmp_path / "test.db")
        ceo = await create_ceo_agent(db_path=db)
        try:
            assert ceo is not None
            # Checkpointer should be AsyncSqliteSaver (not MemorySaver)
            from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
            assert isinstance(ceo.checkpointer, AsyncSqliteSaver)
        finally:
            await ceo.close()

    async def test_fallback_to_memory_saver_when_import_fails(self, monkeypatch):
        import builtins
        real_import = builtins.__import__

        def mock_import(name, *args, **kwargs):
            if name == "aiosqlite" or name.startswith("langgraph.checkpoint.sqlite"):
                raise ImportError("not installed")
            return real_import(name, *args, **kwargs)

        monkeypatch.setattr(builtins, "__import__", mock_import)
        import importlib

        import agents.ceo as ceo_mod
        importlib.reload(ceo_mod)
        ceo = await ceo_mod.create_ceo_agent()
        try:
            from langgraph.checkpoint.memory import MemorySaver
            assert isinstance(ceo.checkpointer, MemorySaver)
        finally:
            await ceo.close()
            # Restore
            importlib.reload(ceo_mod)

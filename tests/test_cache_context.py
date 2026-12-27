"""O limite de cache das Configurações (max_gb e auto_cleanup) precisa ser aplicado de verdade."""
import os
import tempfile
import unittest
from pathlib import Path

from app.settings import Settings


class CacheLimitContextTests(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp(prefix="aae_ctx_")
        self._old = os.environ.get("AIAE_HOME")
        os.environ["AIAE_HOME"] = self.home
        self.ctx = None

    def tearDown(self):
        if self.ctx is not None:
            self.ctx.shutdown()
        if self._old is None:
            os.environ.pop("AIAE_HOME", None)
        else:
            os.environ["AIAE_HOME"] = self._old

    def _fill(self, n=4, size=300_000):
        folder = Path(self.home) / "cache" / "proxies"
        folder.mkdir(parents=True, exist_ok=True)
        files = []
        for i in range(n):
            f = folder / f"p{i}.mp4"
            f.write_bytes(b"x" * size)
            os.utime(f, (1_700_000_000 + i, 1_700_000_000 + i))     # p0 é o mais antigo
            files.append(f)
        return files

    @staticmethod
    def _settings(max_gb, auto=True):
        s = Settings()
        s.ai.use_ollama = False
        s.ai.whisper_enabled = False
        s.cache.max_gb = max_gb
        s.cache.auto_cleanup = auto
        return s

    def _make(self, settings):
        from app.context import AppContext
        self.ctx = AppContext(settings)
        if self.ctx._cache_cleanup_thread is not None:
            self.ctx._cache_cleanup_thread.join(10)
        return self.ctx

    def test_startup_applies_the_size_limit_oldest_first(self):
        files = self._fill()                          # 1,2 MB no total
        self._make(self._settings(max_gb=0.0007))     # ≈ 750 KB: só cabem 2 arquivos
        self.assertEqual([f.name for f in files if f.exists()], ["p2.mp4", "p3.mp4"])

    def test_changing_the_limit_in_settings_is_applied(self):
        files = self._fill()
        ctx = self._make(self._settings(max_gb=5))
        self.assertTrue(all(f.exists() for f in files))
        ctx.settings.cache.max_gb = 0.0004             # ≈ 430 KB: cabe 1 arquivo
        ctx.refresh_profile()
        ctx._cache_cleanup_thread.join(10)
        self.assertEqual(ctx.cache.max_gb, 0.0004)
        self.assertEqual([f.name for f in files if f.exists()], ["p3.mp4"])

    def test_auto_cleanup_off_keeps_everything(self):
        files = self._fill()
        self._make(self._settings(max_gb=0.0004, auto=False))
        self.assertTrue(all(f.exists() for f in files))


if __name__ == "__main__":
    unittest.main()

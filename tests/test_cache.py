import tempfile
import unittest
from pathlib import Path

from cache.manager import CacheManager


class CacheManagerTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp()) / "cache"
        self.cache = CacheManager(self.root, max_gb=1)

    def test_artifact_paths_are_separated_and_created(self):
        paths = [
            self.cache.analysis("abc"),
            self.cache.peaks("abc"),
            self.cache.pcm("abc", 48000),
            self.cache.proxy("abc", 540),
            self.cache.thumb("abc"),
            self.cache.text_image("title"),
        ]
        self.assertEqual(len(set(paths)), len(paths))
        for path in paths:
            self.assertTrue(path.parent.is_dir())
            self.assertEqual(path.parent.parent, self.root)

    def test_strip_and_temp_directories_are_unique(self):
        self.assertEqual(self.cache.strip_dir("media-a"), self.cache.strip_dir("media-a"))
        a, b = self.cache.tmp_dir(), self.cache.tmp_dir()
        self.assertNotEqual(a, b)
        self.assertTrue(a.is_dir() and b.is_dir())
        self.assertTrue(a.name.startswith("aae_"))

    def test_cleanup_tmp_only_removes_old_temp_and_preserves_assets(self):
        asset = self.cache.thumb("keep")
        asset.write_bytes(b"keep")
        stale = self.cache.tmp_dir()
        (stale / "partial").write_bytes(b"partial")
        # Simula pasta temporária abandonada sem esperar um dia.
        import os
        os.utime(stale, (1, 1))
        removed = self.cache.cleanup_tmp(older_than_s=0)
        self.assertGreaterEqual(removed, 1)
        self.assertFalse(stale.exists())
        self.assertEqual(asset.read_bytes(), b"keep")

    def test_preview_audio_and_cache_management_api(self):
        preview = self.cache.preview_audio("project-1")
        self.assertTrue(preview.parent.is_dir())
        thumb = self.cache.thumb("media-1")
        thumb.write_bytes(b"thumbnail")
        sizes = self.cache.sizes()
        self.assertIn("thumbs", sizes)
        self.assertEqual(sizes["thumbs"], len(b"thumbnail"))
        freed = self.cache.clear("thumbs")
        self.assertEqual(freed, len(b"thumbnail"))
        self.assertFalse(thumb.exists())
        self.assertEqual(self.cache.sizes()["thumbs"], 0)

    def test_rejects_path_traversal_and_empty_keys(self):
        with self.assertRaises(ValueError):
            self.cache.dir("../outside")
        with self.assertRaises(ValueError):
            self.cache.analysis("")


if __name__ == "__main__":
    unittest.main()


class CacheLimitTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp()) / "cache"
        self.cache = CacheManager(self.root, max_gb=1)

    def test_every_directory_the_manager_creates_is_a_known_kind(self):
        from cache.manager import KINDS
        self.cache.analysis("a")
        self.cache.peaks("a")
        self.cache.pcm("a")
        self.cache.proxy("a")
        self.cache.thumb("a")
        self.cache.strip_dir("a")
        self.cache.text_image("t")
        self.cache.preview_audio("p")
        criadas = {p.name for p in self.root.iterdir() if p.is_dir()}
        self.assertEqual(criadas - set(KINDS), set(), "pasta de cache fora de KINDS: sizes() e clear() não a enxergam")

    def test_clear_all_also_clears_timeline_strips_and_text_images(self):
        strip = self.cache.strip_dir("media-a")
        strip.mkdir(parents=True, exist_ok=True)
        (strip / "0001.jpg").write_bytes(b"x" * 100)
        text = self.cache.text_image("title")
        text.write_bytes(b"y" * 100)
        self.assertGreaterEqual(self.cache.sizes()["strips"], 100)
        self.assertGreaterEqual(self.cache.sizes()["text"], 100)
        self.assertGreaterEqual(self.cache.clear(), 200)
        self.assertFalse(text.exists())
        self.assertEqual(list(strip.parent.iterdir()), [])

    def test_cleanup_removes_least_recently_used_even_when_access_time_is_stale(self):
        # No Windows o horário de acesso quase nunca é atualizado: a ordem precisa considerar a modificação.
        import os
        import time
        a = self.cache.thumb("lido-recentemente")
        b = self.cache.thumb("modificado-recentemente")
        a.write_bytes(b"a" * 600)
        b.write_bytes(b"b" * 600)
        agora = time.time()
        os.utime(a, (agora - 100, agora - 1000))    # lido há pouco, modificado há muito
        os.utime(b, (agora - 5000, agora - 50))     # modificado há pouco, horário de acesso velho
        self.cache.max_gb = 700 / 1024 ** 3          # precisa liberar um dos dois
        self.assertEqual(self.cache.cleanup(), 1)
        self.assertTrue(b.exists())
        self.assertFalse(a.exists())

    def test_clear_reports_only_what_was_really_freed(self):
        from unittest.mock import patch
        f = self.cache.thumb("x")
        f.write_bytes(b"z" * 300)
        with patch("cache.manager.shutil.rmtree"):       # simula arquivos travados (Windows)
            self.assertEqual(self.cache.clear("thumbs"), 0)
        self.assertTrue(f.exists())

"""Nenhum botão, rótulo ou caixa pode ficar cortado nas páginas, em tamanhos comuns de janela (Qt real, offscreen)."""
import importlib.util
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class UiLayoutTests(unittest.TestCase):
    @unittest.skipUnless(importlib.util.find_spec("PySide6"), "PySide6 não instalado")
    def test_no_text_is_cut_off_at_common_window_sizes(self):
        r = subprocess.run([sys.executable, str(ROOT / "tests" / "ui_layout_runner.py")],
                           capture_output=True, text=True, timeout=300, cwd=str(ROOT))
        out = r.stdout + r.stderr
        self.assertEqual(r.returncode, 0, out[-4000:])
        self.assertIn("LAYOUT: nada cortado", out)


if __name__ == "__main__":
    unittest.main()

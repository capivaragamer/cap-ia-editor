"""Requisitos: um único OpenCV (headless), para não conflitar com o Qt do PySide6."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILES = ("requirements.txt", "requirements-dev.txt", "requirements-ai.txt")


def _lines(name):
    out = []
    for raw in (ROOT / name).read_text(encoding="utf-8").splitlines():
        line = raw.split("#", 1)[0].strip()
        if line and not line.startswith("-"):
            out.append(line)
    return out


class RequirementsTests(unittest.TestCase):
    def test_no_requirement_asks_for_the_full_opencv_package(self):
        for name in FILES:
            for line in _lines(name):
                pkg = re.split(r"[\[<>=!~ ;]", line, maxsplit=1)[0].lower().replace("_", "-")
                self.assertNotIn(pkg, ("opencv-python", "opencv-contrib-python"), f"{name}: {line}")

    def test_scenedetect_does_not_pull_the_full_opencv(self):
        # O PySceneDetect 0.7+ exige o pacote opencv-python (completo) e o instalaria ao lado do headless.
        for name in ("requirements-dev.txt", "requirements-ai.txt"):
            linha = next((x for x in _lines(name) if x.lower().startswith("scenedetect")), None)
            self.assertIsNotNone(linha, name)
            self.assertIn("opencv-headless", linha, f"{name}: {linha}")
            self.assertRegex(linha, r"<\s*0\.7", f"{name}: {linha}")


if __name__ == "__main__":
    unittest.main()

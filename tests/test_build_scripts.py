"""Script de build do Windows: armadilhas do PowerShell que derrubaram o build no PC do usuário."""
import re
import shutil
import subprocess
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "installer" / "build_exe.ps1"


class BuildScriptTests(unittest.TestCase):
    def setUp(self):
        self.raw = SCRIPT.read_bytes()
        self.text = self.raw.decode("utf-8-sig")

    def test_native_version_checks_do_not_close_the_pipe_early(self):
        # "ffprobe -version | Select-Object -First 1" fecha o pipe cedo: o programa termina com erro de pipe quebrado e o
        # $LASTEXITCODE reprova um ffprobe que está funcionando (foi o que impediu o build de gerar o executável).
        self.assertIsNone(re.search(r"-version\s*\|\s*Select-Object\s+-First", self.text))

    def test_native_stderr_is_not_merged_into_the_pipeline(self):
        # No Windows PowerShell 5.1, "2>&1" com $ErrorActionPreference = "Stop" transforma a primeira linha do stderr
        # (o unittest escreve tudo nele) em erro fatal.
        self.assertIn('$ErrorActionPreference = "Stop"', self.text)
        self.assertIsNone(re.search(r"2>&1\s*\|", self.text))

    def test_script_is_utf8_with_bom(self):
        # Sem BOM o Windows PowerShell 5.1 lê os acentos como ANSI ("dependÃªncias").
        self.assertTrue(self.raw.startswith(b"\xef\xbb\xbf"))

    def test_script_parses(self):
        exe = shutil.which("pwsh") or shutil.which("powershell")
        if not exe:
            self.skipTest("PowerShell não encontrado")
        cmd = ("$e=$null;$t=$null;[void][System.Management.Automation.Language.Parser]::ParseFile("
               f"'{SCRIPT}',[ref]$t,[ref]$e); if($e.Count){{$e | ForEach-Object {{ $_.Message }}; exit 1}}")
        r = subprocess.run([exe, "-NoProfile", "-Command", cmd], capture_output=True, text=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()

"""Diagnóstico de IA e GPU: leitura do nvidia-smi, medição do Ollama (com servidor falso) e relatório completo sem GPU."""
import json
import os
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from ai import diagnostico


class FakeOllama(BaseHTTPRequestHandler):
    SIZES = {"a:1b": (2_000_000_000, 2_000_000_000), "b:7b": (6_000_000_000, 2_400_000_000)}   # (size, size_vram)
    loaded: dict = {}
    unloaded: list = []

    def log_message(self, *args):  # silencia o log do servidor
        pass

    def _send(self, body: dict) -> None:
        data = json.dumps(body).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/api/tags":
            self._send({"models": [{"name": n} for n in self.SIZES]})
        elif self.path == "/api/ps":
            self._send({"models": [{"name": n, "size": s, "size_vram": v} for n, (s, v) in self.loaded.items()]})
        else:
            self._send({})

    def do_POST(self):
        payload = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        name = payload.get("model")
        if payload.get("keep_alive") == 0:
            self.loaded.pop(name, None)
            self.unloaded.append(name)
        else:
            self.loaded[name] = self.SIZES[name]
        self._send({"response": "ok"})


class DiagnosticoTests(unittest.TestCase):
    def test_parse_nvidia_smi(self):
        got = diagnostico.parse_nvidia_smi("NVIDIA GeForce RTX 3070, 551.23, 8192, 1100, 7000\n")
        self.assertEqual(got, [{"name": "NVIDIA GeForce RTX 3070", "driver": "551.23", "total": 8192, "used": 1100, "free": 7000}])
        self.assertEqual(diagnostico.parse_nvidia_smi("linha quebrada"), [])

    def test_ollama_section_measures_how_much_of_each_model_is_on_the_gpu(self):
        FakeOllama.loaded, FakeOllama.unloaded = {}, []
        server = ThreadingHTTPServer(("127.0.0.1", 0), FakeOllama)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            r = diagnostico.Report()
            diagnostico.ollama_section(r, f"http://127.0.0.1:{server.server_address[1]}", ["a:1b", "b:7b", "c:9b"], total_vram_mb=8192)
        finally:
            server.shutdown()
            server.server_close()
        text = "\n".join(r.lines)
        self.assertIn("a:1b: 2.0 GB carregado, 100% na GPU", text)
        self.assertIn("b:7b: 6.0 GB carregado, 40% na GPU", text)
        self.assertTrue(any("b:7b" in w and "40%" in w for w in r.warnings), r.warnings)
        self.assertTrue(any("c:9b" in w and "NÃO instalado" in w for w in r.warnings), r.warnings)
        self.assertEqual(sorted(FakeOllama.unloaded), ["a:1b", "b:7b"], "cada modelo testado precisa ser descarregado no fim")

    def test_unreachable_ollama_is_a_warning_not_a_crash(self):
        r = diagnostico.Report()
        diagnostico.ollama_section(r, "http://127.0.0.1:9", ["qwen2.5:7b"])
        self.assertTrue(any("Ollama não respondeu" in w for w in r.warnings))

    def test_full_report_runs_without_gpu_and_is_saved(self):
        home = tempfile.mkdtemp(prefix="aae_diag_")
        old = os.environ.get("AIAE_HOME")
        os.environ["AIAE_HOME"] = home
        try:
            out = Path(home) / "relatorio.txt"
            r = diagnostico.run(["--rapido", "--saida", str(out)])
        finally:
            if old is None:
                os.environ.pop("AIAE_HOME", None)
            else:
                os.environ["AIAE_HOME"] = old
        self.assertTrue(out.is_file())
        self.assertIn("RESUMO", out.read_text(encoding="utf-8"))
        self.assertIn("RESUMO", "\n".join(r.lines))


if __name__ == "__main__":
    unittest.main()

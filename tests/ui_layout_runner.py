"""Roda com o Qt REAL (offscreen) e procura botões, rótulos e caixas CORTADOS nas páginas, em três tamanhos de janela.

Chamado por test_ui_layout.py. Só reprova corte GRAVE (falta mais de ~15% da largura necessária), para não depender
de diferenças de 1 ou 2 pixels entre sistemas."""
import os
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AIAE_HOME"] = tempfile.mkdtemp(prefix="aae_layout_")

from PySide6.QtWidgets import QAbstractButton, QAbstractScrollArea, QApplication, QComboBox, QLabel, QToolButton, QWidget  # noqa: E402

app = QApplication.instance() or QApplication(sys.argv[:1])
from ui.theme import apply_theme  # noqa: E402

apply_theme(app)
from app.context import AppContext  # noqa: E402
from app.settings import Settings  # noqa: E402

cfg = Settings()
cfg.ai.use_ollama = False
cfg.ai.whisper_enabled = False
cfg.ai.silero_vad_enabled = False
cfg.ai.scene_detector_enabled = False
from ui.bridge import Bridge, Services  # noqa: E402
from ui.main_window import MainWindow  # noqa: E402

win = MainWindow(Services(AppContext(cfg), Bridge()))
TOL = 0.85          # abaixo de 85% da largura necessária = corte grave


def pump(seconds: float = 0.12) -> None:
    end = time.time() + seconds
    while time.time() < end:
        app.processEvents()
        time.sleep(0.004)


def in_scroll(w: QWidget) -> bool:
    p = w.parentWidget()
    while p is not None:
        if isinstance(p, QAbstractScrollArea):
            return True
        p = p.parentWidget()
    return False


def audit(page: QWidget) -> list[str]:
    found = []
    for w in page.findChildren(QWidget):
        if not w.isVisibleTo(page) or w.width() <= 2 or w.height() <= 2 or in_scroll(w):
            continue
        name = f"{type(w).__name__}[{w.objectName() or '-'}] {w.width()}x{w.height()}"
        if isinstance(w, (QAbstractButton, QToolButton)) and w.text():
            need = w.sizeHint().width()
            if w.width() < need * TOL:
                found.append(f"botão cortado: {name} '{w.text()[:24]}' precisa de {need}")
        elif isinstance(w, QLabel) and w.text() and not w.pixmap() and not w.text().startswith("<"):
            if w.wordWrap():
                if w.heightForWidth(w.width()) > w.height() * 1.15 + 2:
                    found.append(f"texto quebrado cortado: {name} '{w.text()[:24]}'")
            elif w.width() < w.fontMetrics().horizontalAdvance(w.text()) * TOL:
                found.append(f"rótulo cortado: {name} '{w.text()[:24]}'")
        elif isinstance(w, QComboBox) and w.width() < 50:
            found.append(f"caixa de seleção espremida: {name}")
    return found


problems: list[str] = []
sizes = [(1560, 940), (1366, 768), (win.minimumWidth(), win.minimumHeight())]
win.resize(win.minimumWidth(), win.minimumHeight())
win.show()
pump(0.3)
hint = win.minimumSizeHint()
if win.minimumWidth() < hint.width() or win.minimumHeight() < hint.height():
    problems.append(f"[tamanho mínimo] a janela aceita {win.minimumWidth()}x{win.minimumHeight()}, mas o conteúdo exige "
                    f"{hint.width()}x{hint.height()}: os painéis se sobrepõem")
for W, H in sizes:
    win.resize(W, H)
    win.show()
    pump(0.3)
    for key in win.pages:
        win.go(key)
        pump(0.12)
        for item in audit(win.pages[key] if isinstance(win.pages, dict) else win):
            problems.append(f"[{W}x{H} · página {key}] {item}")
if problems:
    print("LAYOUT: partes cortadas")
    print("\n".join(problems[:40]))
    sys.exit(1)
print("LAYOUT: nada cortado")

"""Uji asap untuk CI: jendela, highlighter, konfigurasi, dan eksekusi proses."""
import time

from . import config
from .window import MainWindow


def run(app):
    window = MainWindow()
    window.open_path(str(config.DEFAULT_PATH))
    if window.current() is None or window.current().lexer() is None:
        return 1
    console = window.console
    console.run("echo kp-ok", str(config.DEFAULT_PATH))
    deadline = time.monotonic() + 30
    while console.process and time.monotonic() < deadline:
        app.processEvents()
        time.sleep(0.02)
    text = console.output.toPlainText()
    console.stop()
    return 0 if text.count("kp-ok") >= 2 and "kode 0" in text else 1

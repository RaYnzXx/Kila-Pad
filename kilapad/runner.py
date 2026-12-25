"""Panel output dan eksekusi proses tanpa membekukan UI."""
import codecs
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from PyQt6.QtCore import QProcess, QProcessEnvironment
from PyQt6.QtGui import QFont, QTextCursor
from PyQt6.QtWidgets import QLineEdit, QPlainTextEdit, QVBoxLayout, QWidget

WINDOWS = os.name == "nt"
FROZEN = getattr(sys, "frozen", False)  # True pada biner PyInstaller
# Membuat grup proses baru supaya Stop ikut mematikan proses turunan.
POSIX_WRAPPER = "import os,sys; os.setsid(); os.execv('/bin/sh', ['sh','-c',sys.argv[1]])"


def python_path():
    """Di biner hasil build, sys.executable adalah Kila-Pad, bukan Python."""
    if not FROZEN:
        return sys.executable
    names = ("python", "py") if WINDOWS else ("python3", "python")
    return next(filter(None, map(shutil.which, names)), names[0])


class Console(QWidget):
    def __init__(self):
        super().__init__()
        self.output = QPlainTextEdit(readOnly=True)
        self.output.setMaximumBlockCount(5000)  # batasi pemakaian RAM
        font = QFont("Consolas", 10)
        font.setStyleHint(QFont.StyleHint.Monospace)
        self.output.setFont(font)
        self.input = QLineEdit(placeholderText="Input untuk program, lalu Enter")
        self.input.returnPressed.connect(self._send_input)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self.output)
        layout.addWidget(self.input)
        self.process = None

    def write(self, text):
        cursor = self.output.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        cursor.insertText(text.replace("\r\n", "\n"))
        self.output.setTextCursor(cursor)

    def run(self, template, path):
        self.stop()
        self.output.clear()
        stem = Path(path).stem
        out = os.path.join(tempfile.gettempdir(), f"kilapad_{stem}" + (".exe" if WINDOWS else ""))

        # Path dikirim lewat environment variable agar nama file tidak dieksekusi shell.
        env = QProcessEnvironment.systemEnvironment()
        env.insert("KP_FILE", path)
        env.insert("KP_OUT", out)
        env.insert("KP_PY", python_path())
        if FROZEN and WINDOWS:
            import ctypes
            ctypes.windll.kernel32.SetDllDirectoryW(None)  # jangan wariskan DLL bawaan
            env.remove("QT_PLUGIN_PATH")
        env.insert("PYTHONIOENCODING", "utf-8")
        ref = (lambda n: f'"%{n}%"') if WINDOWS else (lambda n: f'"${n}"')
        command = template
        for key, var in (("{file}", "KP_FILE"), ("{out}", "KP_OUT"), ("{python}", "KP_PY")):
            command = command.replace(key, ref(var))

        proc = QProcess(self)
        proc.setProcessEnvironment(env)
        proc.setWorkingDirectory(str(Path(path).parent))
        proc.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        decoder = codecs.getincrementaldecoder("utf-8")(errors="replace")
        started = time.perf_counter()

        def read():
            self.write(decoder.decode(bytes(proc.readAllStandardOutput())))

        def finished(code, _status):
            read()
            self.write(f"\n[selesai, kode {code}, {time.perf_counter() - started:.2f} dtk]\n")
            self.process = None
            proc.deleteLater()

        proc.readyReadStandardOutput.connect(read)
        proc.finished.connect(finished)
        proc.errorOccurred.connect(lambda _e: self.write(f"\n[error: {proc.errorString()}]\n"))
        self.process = proc
        self.write(f"> {template}\n")
        if WINDOWS:
            proc.setProgram("cmd.exe")
            proc.setNativeArguments(f'/S /C "{command}"')
        else:
            proc.setProgram(sys.executable)
            proc.setArguments(["--kp-exec", command] if FROZEN else ["-c", POSIX_WRAPPER, command])
        proc.start()

    def stop(self):
        proc = self.process
        if not proc:
            return
        pid = proc.processId()
        if pid:
            if WINDOWS:
                subprocess.run(["taskkill", "/T", "/F", "/PID", str(pid)],
                               capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
            else:
                try:
                    os.killpg(pid, signal.SIGKILL)
                except OSError:
                    proc.kill()
        proc.waitForFinished(2000)

    def _send_input(self):
        if self.process:
            line = self.input.text() + "\n"
            self.process.write(line.encode("utf-8"))
            self.write(line)
            self.input.clear()

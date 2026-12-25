from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QAction, QKeySequence
from PyQt6.QtWidgets import QFileDialog, QMainWindow, QMessageBox, QSplitter, QTabWidget

from . import config
from .editor import Editor
from .runner import Console

Button = QMessageBox.StandardButton


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.cfg = config.load()
        self.resize(1000, 700)
        self.setWindowTitle("Kila-Pad")

        self.tabs = QTabWidget(documentMode=True, tabsClosable=True, movable=True)
        self.tabs.tabCloseRequested.connect(self.close_tab)
        self.console = Console()
        splitter = QSplitter(Qt.Orientation.Vertical)
        splitter.addWidget(self.tabs)
        splitter.addWidget(self.console)
        splitter.setSizes([500, 200])
        self.setCentralWidget(splitter)
        self._build_menu()

    def _build_menu(self):
        menus = {
            "&File": [("Baru", "Ctrl+N", self.new_tab), ("Buka…", "Ctrl+O", self.open_dialog),
                      ("Simpan", "Ctrl+S", lambda: self.save(self.current())),
                      ("Simpan sebagai…", "Ctrl+Shift+S", lambda: self.save(self.current(), True)),
                      ("Tutup tab", "Ctrl+W", lambda: self.close_tab(self.tabs.currentIndex())),
                      ("Konfigurasi", "Ctrl+,", lambda: self.open_path(config.ensure_user_config()))],
            "&Run": [("Jalankan", "F5", self.run_current), ("Hentikan", "Shift+F5", self.console.stop)],
        }
        for title, items in menus.items():
            menu = self.menuBar().addMenu(title)
            for text, key, slot in items:
                action = QAction(text, self)
                action.setShortcut(QKeySequence(key))
                action.triggered.connect(lambda _=False, s=slot: s())
                menu.addAction(action)

    def current(self):
        return self.tabs.currentWidget()

    def new_tab(self):
        editor = Editor(self.cfg)
        editor.modificationChanged.connect(lambda _m, e=editor: self._update_title(e))
        self.tabs.setCurrentIndex(self.tabs.addTab(editor, "Tanpa judul"))
        editor.setFocus()
        return editor

    def _update_title(self, editor):
        index = self.tabs.indexOf(editor)
        name = Path(editor.path).name if editor.path else "Tanpa judul"
        self.tabs.setTabText(index, ("● " if editor.isModified() else "") + name)
        self.tabs.setTabToolTip(index, editor.path or "")

    def open_dialog(self):
        for path in QFileDialog.getOpenFileNames(self, "Buka file")[0]:
            self.open_path(path)

    def open_path(self, path):
        full = str(Path(path).resolve())
        for i in range(self.tabs.count()):
            if self.tabs.widget(i).path == full:
                self.tabs.setCurrentIndex(i)
                return
        previous = self.current()
        reuse = previous and not previous.path and not previous.isModified() and not previous.text()
        editor = previous if reuse else self.new_tab()
        try:
            editor.load(full)
        except (OSError, UnicodeDecodeError) as error:
            if not reuse:
                self.tabs.removeTab(self.tabs.indexOf(editor))
                editor.deleteLater()
            QMessageBox.warning(self, "Gagal membuka file", f"{full}\n{error}")
            return
        self._update_title(editor)

    def save(self, editor, ask=False):
        if not editor:
            return False
        path = editor.path
        if ask or not path:
            path = QFileDialog.getSaveFileName(self, "Simpan file", path or "")[0]
            if not path:
                return False
        try:
            editor.save(path)
        except OSError as error:
            QMessageBox.warning(self, "Gagal menyimpan", str(error))
            return False
        self._update_title(editor)
        if Path(editor.path) == config.USER_PATH.resolve():
            self.cfg = config.load()
            for i in range(self.tabs.count()):
                self.tabs.widget(i).apply_config(self.cfg)
        return True

    def run_current(self):
        editor = self.current()
        if not editor or ((editor.isModified() or not editor.path) and not self.save(editor)):
            return
        ext = Path(editor.path).suffix.lower().lstrip(".")
        command = self.cfg.get(f"run.{ext}")
        if command:
            self.console.run(command, editor.path)
        else:
            self.console.write(f"Belum ada perintah run.{ext}. Tambahkan lewat Ctrl+,\n")

    def _confirm_discard(self, editor):
        if not editor.isModified():
            return True
        self.tabs.setCurrentWidget(editor)
        answer = QMessageBox.question(
            self, "Kila-Pad", "Simpan perubahan?",
            Button.Save | Button.Discard | Button.Cancel, Button.Save)
        if answer == Button.Save:
            return self.save(editor)
        return answer == Button.Discard

    def close_tab(self, index):
        editor = self.tabs.widget(index)
        if editor and self._confirm_discard(editor):
            self.tabs.removeTab(self.tabs.indexOf(editor))
            editor.deleteLater()
            if self.tabs.count() == 0:
                self.new_tab()

    def closeEvent(self, event):
        if all(self._confirm_discard(self.tabs.widget(i)) for i in range(self.tabs.count())):
            self.console.stop()
            event.accept()
        else:
            event.ignore()

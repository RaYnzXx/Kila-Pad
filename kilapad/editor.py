import codecs
from pathlib import Path

from PyQt6.Qsci import QsciScintilla
from PyQt6.QtCore import QIODevice, QSaveFile
from PyQt6.QtGui import QColor, QFont

from . import config
from .lexers import lexer_for


class Editor(QsciScintilla):
    def __init__(self, cfg):
        super().__init__()
        self.path = None
        self.bom = False
        self.cfg = cfg
        self.setUtf8(True)
        self.setMarginType(0, QsciScintilla.MarginType.NumberMargin)
        self.setAutoIndent(True)
        self.setBraceMatching(QsciScintilla.BraceMatch.SloppyBraceMatch)
        self.setCaretLineVisible(True)
        self.setCaretLineBackgroundColor(QColor("#eef4fb"))
        self.linesChanged.connect(self._resize_margin)
        self.apply_config(cfg)

    def apply_config(self, cfg):
        self.cfg = cfg
        font = QFont(cfg.get("font.family", "Consolas"), config.get_int(cfg, "font.size", 11))
        font.setStyleHint(QFont.StyleHint.Monospace)
        self.setFont(font)
        lexer = lexer_for(self.path, self) if self.path else None
        if lexer:
            lexer.setDefaultFont(font)
            lexer.setFont(font)
        self.setLexer(lexer)
        self.setMarginsFont(font)
        self.setTabWidth(config.get_int(cfg, "tab.size", 4))
        self.setIndentationsUseTabs(cfg.get("use.tabs", "false").lower() == "true")
        self._resize_margin()

    def _resize_margin(self):
        self.setMarginWidth(0, "0" * (len(str(self.lines())) + 2))

    def load(self, path):
        data = Path(path).read_bytes()
        self.bom = data.startswith(codecs.BOM_UTF8)
        text = data.decode("utf-8-sig")  # non-UTF-8 ditolak agar file tidak rusak
        self.path = str(Path(path).resolve())
        mode = QsciScintilla.EolMode.EolWindows if "\r\n" in text else QsciScintilla.EolMode.EolUnix
        self.setEolMode(mode)
        self.setText(text)
        self.apply_config(self.cfg)
        self.setModified(False)

    def save(self, path):
        data = self.text().encode("utf-8")
        if self.bom:
            data = codecs.BOM_UTF8 + data
        out = QSaveFile(path)  # tulis atomik
        if not out.open(QIODevice.OpenModeFlag.WriteOnly):
            raise OSError(out.errorString())
        out.write(data)
        if not out.commit():
            raise OSError(out.errorString())
        new_path = str(Path(path).resolve())
        changed = new_path != self.path
        self.path = new_path
        if changed:
            self.apply_config(self.cfg)
        self.setModified(False)

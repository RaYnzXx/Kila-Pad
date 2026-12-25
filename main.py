import os
import sys


def exec_shell(command):
    """Dipakai biner hasil build (Linux/macOS) untuk menjalankan perintah F5."""
    os.setsid()
    # Kembalikan environment yang diubah PyInstaller sebelum menjalankan program lain.
    original = os.environ.pop("LD_LIBRARY_PATH_ORIG", None)
    if original is not None:
        os.environ["LD_LIBRARY_PATH"] = original
    else:
        os.environ.pop("LD_LIBRARY_PATH", None)
    os.environ.pop("QT_PLUGIN_PATH", None)
    os.environ.pop("QML2_IMPORT_PATH", None)
    os.execv("/bin/sh", ["sh", "-c", command])


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "--kp-exec":
        exec_shell(sys.argv[2])

    from PyQt6.QtWidgets import QApplication
    from kilapad.window import MainWindow

    app = QApplication(sys.argv)
    if "--selftest" in sys.argv:
        try:
            from kilapad import selftest
            code = selftest.run(app)
        except Exception as error:
            print(error, file=sys.stderr)
            code = 1
        sys.exit(code)

    window = MainWindow()
    for path in sys.argv[1:]:
        window.open_path(path)
    if window.tabs.count() == 0:
        window.new_tab()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()

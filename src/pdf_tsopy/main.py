# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
"""Σημείο εισόδου της εφαρμογής PDF-Tsopy (python -m pdf_tsopy.main)."""
import sys
import traceback


def _install_crash_log():
    """Εγκαθιστά καταγραφή σφαλμάτων (faulthandler και sys.excepthook)."""
    import os
    from pathlib import Path

    if os.environ.get("LOCALAPPDATA"):
        base = Path(os.environ["LOCALAPPDATA"]) / "PDF-Tsopy"
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Logs" / "PDF-Tsopy"
    else:
        base = Path(os.environ.get("XDG_STATE_HOME", Path.home() / ".local" / "state")) / "PDF-Tsopy"
    base.mkdir(parents=True, exist_ok=True)
    log = base / "crash.log"

    try:
        import faulthandler

        fh = open(log, "a", encoding="utf-8")
        faulthandler.enable(file=fh)
        globals()["_crash_fh"] = fh
    except Exception:
        pass

    def hook(exc_type, exc, tb):
        """Καταγράφει την εξαίρεση και ενημερώνει τον χρήστη."""
        text = "".join(traceback.format_exception(exc_type, exc, tb))
        try:
            with open(log, "a", encoding="utf-8") as f:
                f.write(text + "\n")
        except Exception:
            pass
        try:
            from PyQt6.QtWidgets import QApplication, QMessageBox

            if QApplication.instance() is None:
                raise RuntimeError("no QApplication")
            box = QMessageBox()
            box.setIcon(QMessageBox.Icon.Critical)
            box.setWindowTitle("PDF-Tsopy")
            from pdf_tsopy.messages import msg

            box.setText(msg("Σφάλμα (καταγράφηκε στο {0})").format(log))
            box.setDetailedText(text)
            box.exec()
        except Exception:
            sys.__excepthook__(exc_type, exc, tb)

    sys.excepthook = hook


def main():
    """Εκκίνηση της εφαρμογής."""
    _install_crash_log()

    if "--ocr-selftest" in sys.argv:
        from pdf_tsopy.operations.ocr import selftest

        i = sys.argv.index("--ocr-selftest")
        sys.exit(selftest(sys.argv[i + 1] if len(sys.argv) > i + 1 else None))

    # Φάση 1
    from PyQt6.QtWidgets import QApplication
    from PyQt6.QtCore import QCoreApplication

    app = QApplication(sys.argv)

    try:
        from pdf_tsopy import ocr_fix

        ocr_fix.install()
    except Exception:
        pass

    from pdf_tsopy.i18n import set_first_language

    set_first_language()

    from pdf_tsopy import donation

    donation.run_startup_prompt()

    from pdf_tsopy.i18n import install_translator

    install_translator(app)

    from pdf_tsopy.settings import apply_network_policy

    apply_network_policy()

    from pdf_tsopy.ui.launch_screen import LaunchScreen

    splash = LaunchScreen()
    splash.show()
    app.processEvents()

    # Φάση 2
    try:
        splash.set_progress(5, QCoreApplication.translate("main", "Chargement de PyMuPDF…"))
        import pymupdf  # noqa: F401

        splash.set_progress(20, QCoreApplication.translate("main", "Chargement de PyQt6…"))
        from PyQt6.QtCore import Qt  # noqa: F401

        splash.set_progress(35, QCoreApplication.translate("main", "Chargement des convertisseurs…"))
        import pdf2docx  # noqa: F401
        import pdfplumber  # noqa: F401
        import openpyxl  # noqa: F401
        import pptx  # noqa: F401

        splash.set_progress(55, QCoreApplication.translate("main", "Chargement de l'interface…"))
        from pdf_tsopy.app import create_app

        splash.set_progress(75, QCoreApplication.translate("main", "Initialisation de la fenêtre…"))
        create_app(app)

        splash.set_progress(95, QCoreApplication.translate("main", "Prêt !"))
        app.processEvents()
    except Exception:
        err = traceback.format_exc()
        splash.hide()
        from PyQt6.QtWidgets import QMessageBox

        box = QMessageBox()
        box.setWindowTitle(QCoreApplication.translate("main", "Erreur au démarrage"))
        box.setText("Το PDF Tsopy δεν μπόρεσε να ξεκινήσει.\nPDF Tsopy could not start.")
        box.setDetailedText(err)
        box.setIcon(QMessageBox.Icon.Critical)
        box.exec()
        sys.exit(1)

    # Φάση 3
    splash.close()
    splash.deleteLater()

    from pdf_tsopy.registration import auto_register

    auto_register()

    win = getattr(app, "_main_window", None)
    if win is not None and hasattr(win, "check_updates_on_startup"):
        win.check_updates_on_startup()

    if len(sys.argv) > 1 and sys.argv[1].lower().endswith(".pdf"):
        if win is not None and hasattr(win, "_open_document"):
            win._open_document(sys.argv[1])

    sys.exit(app.exec())


if __name__ == "__main__":
    main()

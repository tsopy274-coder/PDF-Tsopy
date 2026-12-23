# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
import os, sys
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from PyQt6.QtWidgets import QApplication
qapp = QApplication.instance() or QApplication([])


def test_long_stamp_text_fits_inside_frame(tmp_path):
    from PIL import Image
    import numpy as np
    from pdf_tsopy.ui import signature_dialog as m
    for text in ("ΑΠΑΓΟΡΕΥΕΤΑΙ Η ΑΝΑΠΑΡΑΓΩΓΗ", "ΑΥΣΤΗΡΩΣ ΕΜΠΙΣΤΕΥΤΙΚΟ"):
        out = m.create_stamp_png(text, "#B00020", "rect", tmp_path / "s.png")
        a = np.array(Image.open(out))[..., 3] > 0
        band = a[80:160, 15:-15]                  # ζώνη κειμένου, μέσα από το πλαίσιο
        cols = np.where(band.any(axis=0))[0]
        assert len(cols) and cols.min() >= 3 and cols.max() <= band.shape[1] - 4   # δεν ακουμπά/κόβεται

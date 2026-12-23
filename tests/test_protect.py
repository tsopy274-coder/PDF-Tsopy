# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Haris Tsopelas (By Tsopy)
import importlib.util
from pathlib import Path

import pymupdf
import pytest

spec = importlib.util.spec_from_file_location(
    "protect", Path(__file__).resolve().parents[1] / "src/pdf_tsopy/operations/protect.py")
protect = importlib.util.module_from_spec(spec); spec.loader.exec_module(protect)


def _doc():
    d = pymupdf.open(); d.new_page().insert_text((72, 100), "hello"); return d


def test_encrypt_then_decrypt_roundtrip(tmp_path):
    p = tmp_path / "e.pdf"
    protect.encrypt(_doc(), p, "user", "owner")
    d = pymupdf.open(str(p))
    assert d.needs_pass
    assert protect.decrypt(d, "wrong") is False
    assert protect.decrypt(d, "user") is True
    out = tmp_path / "plain.pdf"; d.save(str(out))
    r = pymupdf.open(str(out)); assert not r.needs_pass and "hello" in r[0].get_text()


def test_owner_only_restrictions_are_lifted(tmp_path):
    p = tmp_path / "r.pdf"
    _doc().save(str(p), encryption=pymupdf.PDF_ENCRYPT_AES_256, user_pw="", owner_pw="own",
                permissions=pymupdf.PDF_PERM_ACCESSIBILITY)
    d = pymupdf.open(str(p))
    assert protect.decrypt(d, "nope") is False
    assert protect.decrypt(d, "own") is True


def test_plain_document_needs_nothing():
    assert protect.decrypt(_doc(), "") is True


def test_encrypt_requires_a_password(tmp_path):
    with pytest.raises(ValueError):
        protect.encrypt(_doc(), tmp_path / "x.pdf", "", None)

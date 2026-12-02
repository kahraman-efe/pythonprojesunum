import sqlite3

import pytest

from main import DB, hash_password, is_hashed, verify_password


@pytest.fixture
def db(tmp_path):
    return DB(str(tmp_path / "test.db"))


def test_hash_dogrulama():
    h = hash_password("gizli123")
    assert is_hashed(h)
    assert "gizli123" not in h
    assert verify_password("gizli123", h)
    assert not verify_password("yanlis", h)


def test_ayni_sifre_farkli_hash_uretir():
    assert hash_password("abc") != hash_password("abc")


def test_kayit_sifreyi_duz_metin_saklamaz(db):
    db.register("efe", "sifre1", 65, 170, 20, "Erkek", "Orta Aktif", "Normal")
    with sqlite3.connect(db.path) as c:
        stored = c.execute("SELECT password FROM users WHERE username='efe'").fetchone()[0]
    assert stored != "sifre1"
    assert is_hashed(stored)


def test_giris(db):
    db.register("efe", "sifre1", 65, 170, 20, "Erkek", "Orta Aktif", "Normal")
    assert db.login("efe", "sifre1") is not None
    assert db.login("efe", "yanlis") is None
    assert db.login("yok", "sifre1") is None


def test_eski_duz_metin_sifre_giriste_yukseltilir(db):
    db.register("efe", "x", 65, 170, 20, "Erkek", "Orta Aktif", "Normal")
    with sqlite3.connect(db.path) as c:
        c.execute("UPDATE users SET password='eskisifre' WHERE username='efe'")
    assert db.login("efe", "eskisifre") is not None
    with sqlite3.connect(db.path) as c:
        stored = c.execute("SELECT password FROM users WHERE username='efe'").fetchone()[0]
    assert is_hashed(stored)
    assert db.login("efe", "eskisifre") is not None

import storage


def test_family_link(tmp_path):
    conn = storage.connect(str(tmp_path / "t.db"))
    assert storage.link_family(conn, 1, 2)
    assert storage.link_family(conn, 1, 2)  # linking twice is fine
    assert not storage.link_family(conn, 3, 3)  # cannot link yourself
    assert storage.guardians(conn, 1) == [2]
    assert storage.guardians(conn, 3) == []


def test_lang(tmp_path):
    conn = storage.connect(str(tmp_path / "t.db"))
    assert storage.get_lang(conn, 5) == "ru"
    storage.set_lang(conn, 5, "ky")
    assert storage.get_lang(conn, 5) == "ky"


def test_redact_hides_numbers_and_usernames():
    out = storage.redact("Пишите @scammer_bot или звоните +996 555 123 456, карта 4169 5850 1234 5678")
    assert "555" not in out and "4169" not in out and "scammer" not in out


def test_number_formats_match():
    assert storage.hash_number("+996 555 123 456") == storage.hash_number("0555123456")
    assert storage.find_numbers("звоните 0700-12-34-56") == ["0700-12-34-56"]

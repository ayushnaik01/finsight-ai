from app.utils.coerce import as_str, as_str_list


def test_as_str_list_splits_blob():
    assert as_str_list("a\nb\nc") == ["a", "b", "c"]


def test_as_str_list_strips_bullets():
    assert as_str_list("- one\n- two") == ["one", "two"]


def test_as_str_list_from_objects():
    assert as_str_list([{"point": "x"}, {"text": "y"}, {"risk": "z"}]) == ["x", "y", "z"]


def test_as_str_list_none():
    assert as_str_list(None) == []


def test_as_str_joins_list():
    assert as_str(["a", "b"]) == "a b"


def test_as_str_default():
    assert as_str(None, "n/a") == "n/a"

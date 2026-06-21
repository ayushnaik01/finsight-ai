from app.utils.tickers import candidate_symbols, display_from_symbol, normalize_input


def test_candidates_prefer_indian_listings():
    assert candidate_symbols("RELIANCE") == ["RELIANCE.NS", "RELIANCE.BO", "RELIANCE"]


def test_candidates_respect_explicit_suffix():
    assert candidate_symbols("AAPL.NS") == ["AAPL.NS"]


def test_candidates_empty():
    assert candidate_symbols("   ") == []


def test_display_strips_known_suffix():
    assert display_from_symbol("RELIANCE.NS") == "RELIANCE"
    assert display_from_symbol("INFY.BO") == "INFY"
    assert display_from_symbol("AAPL") == "AAPL"


def test_normalize_input():
    assert normalize_input("  infy ") == "INFY"
    assert normalize_input(None) == ""

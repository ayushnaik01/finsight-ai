"""Ticker normalization for Indian (NSE/BSE) and global symbols.

yfinance expects exchange suffixes for non-US listings: ``.NS`` for NSE and
``.BO`` for BSE. Because this product targets Indian equities (e.g. RELIANCE,
INFY, TCS), we try the NSE listing first, then BSE, then the bare symbol (US).
This also avoids accidentally resolving an Indian company's US ADR — e.g. bare
``INFY`` is the NYSE ADR, whereas ``INFY.NS`` is the NSE listing the user means.
"""

from __future__ import annotations


def normalize_input(raw: str) -> str:
    return (raw or "").strip().upper()


def candidate_symbols(raw: str) -> list[str]:
    """Ordered list of yfinance symbols to try for a user-entered ticker."""
    t = normalize_input(raw)
    if not t:
        return []
    if "." in t:  # user already specified an exchange suffix
        return [t]
    return [f"{t}.NS", f"{t}.BO", t]


def display_from_symbol(symbol: str) -> str:
    """Strip the exchange suffix for display, e.g. ``RELIANCE.NS`` -> ``RELIANCE``."""
    s = symbol.upper()
    for suffix in (".NS", ".BO"):
        if s.endswith(suffix):
            return s[: -len(suffix)]
    return s

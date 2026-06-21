"""Defensive coercion for LLM JSON output.

LLMs occasionally return a bullet list as a single string, or list items as
objects instead of strings. These helpers normalize whatever comes back into the
str / list[str] shapes our Pydantic models expect.
"""

from __future__ import annotations

import re
from typing import Any


def as_str(v: Any, default: str = "") -> str:
    if v is None:
        return default
    if isinstance(v, str):
        return v.strip()
    if isinstance(v, (list, tuple)):
        return " ".join(as_str(x) for x in v if x is not None).strip()
    if isinstance(v, dict):
        return " ".join(as_str(x) for x in v.values()).strip()
    return str(v)


def as_str_list(v: Any) -> list[str]:
    if v is None:
        return []
    if isinstance(v, str):
        parts = [p.strip(" -•\t*") for p in re.split(r"[\n;]+", v) if p.strip()]
        return parts or ([v.strip()] if v.strip() else [])
    if isinstance(v, (list, tuple)):
        out: list[str] = []
        for x in v:
            if isinstance(x, dict):
                s = as_str(
                    x.get("point") or x.get("text") or x.get("title") or x.get("risk") or x
                )
            else:
                s = as_str(x)
            if s:
                out.append(s)
        return out
    return [as_str(v)]

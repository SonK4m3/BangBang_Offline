"""Optional fast JSON codec for checkpoint/world persistence.

orjson is vendored for the Windows spike under server/vendor/orjson. If it is
missing (Linux tests, unsupported ABI, packaging stripped) the exact stdlib
json.dumps arguments used before are the fallback. The codec deliberately does
not change the JSON format: compact separators and ensure_ascii=False.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

_STDLIB_OPTIONS = {"ensure_ascii": False, "separators": (",", ":")}
_VENDOR = Path(__file__).resolve().with_name("vendor")
if _VENDOR.is_dir() and str(_VENDOR) not in sys.path:
    sys.path.insert(0, str(_VENDOR))

try:  # optional spike dependency
    import orjson as _orjson
except (ImportError, OSError):  # wrong platform/ABI or vendored package absent
    _orjson = None

AVAILABLE = _orjson is not None
BACKEND = "orjson" if AVAILABLE else "stdlib"
try:
    _EXCEPTIONS = (TypeError, ValueError, _orjson.JSONEncodeError) if AVAILABLE else (TypeError, ValueError)
except AttributeError:  # pragma: no cover - older orjson
    _EXCEPTIONS = (TypeError, ValueError)


def dumps(value) -> str:
    """Return compact JSON text; fall back to stdlib when orjson cannot encode."""
    if _orjson is not None:
        try:
            return _orjson.dumps(value).decode("utf-8")
        except _EXCEPTIONS:
            pass
    return json.dumps(value, **_STDLIB_OPTIONS)


def info() -> dict:
    return {"backend": BACKEND,
            "orjson": getattr(_orjson, "__version__", None) if AVAILABLE else None}

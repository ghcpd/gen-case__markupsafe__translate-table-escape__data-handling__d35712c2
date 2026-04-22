_ESCAPE_TABLE = str.maketrans(
    {
        "&": "&amp;",
        ">": "&gt;",
        "<": "&lt;",
        "'": "&#39;",
        '"': "&quot;",
    }
)
"""Pre-built translation table for HTML entity escaping. Using
:meth:`str.translate` with a pre-built table is faster than chained
:meth:`str.replace` calls for strings containing few characters to escape.
"""


def _escape_inner(s: str, /) -> str:
    return s.translate(_ESCAPE_TABLE)

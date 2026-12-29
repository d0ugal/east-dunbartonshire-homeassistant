"""Error descriptions that are safe to log."""

from __future__ import annotations


def describe_error(err: Exception) -> str:
    """Describe a failed request without its message.

    HTTP client errors include the request URL, which can hold the user's
    address, property reference or home location. Logs end up in bug reports.
    """
    status = getattr(err, "status", None)
    return f"{type(err).__name__} (HTTP {status})" if status else type(err).__name__

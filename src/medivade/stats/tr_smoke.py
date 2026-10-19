"""Lower-casing for the catalog search and R's reader while the data is still Turkish. Removed
in step 4 of plan/english-system.md, when both read English."""


def tr_lower(text: str) -> str:
    """Lower-case with Turkish rules: I → ı and İ → i, which str.lower() gets wrong."""
    return text.replace("I", "ı").replace("İ", "i").lower()

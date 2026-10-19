"""The lower-casing the catalog search and R's reader use until step 4 of
plan/english-system.md."""

from medivade.stats.tr_smoke import tr_lower


def test_turkish_lowercasing_maps_dotted_and_dotless_i() -> None:
    assert tr_lower("İNDİRİM") == "indirim"
    assert tr_lower("KAÇIRMA") == "kaçırma"

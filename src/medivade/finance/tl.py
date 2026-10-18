"""Turkish lira amounts as Turkish text: 4.000 TL, 4.250,50 TL."""


def format_tl(kurus: int) -> str:
    lira, rest = divmod(abs(kurus), 100)
    sign = "-" if kurus < 0 else ""
    grouped = f"{lira:,}".replace(",", ".")
    return f"{sign}{grouped} TL" if rest == 0 else f"{sign}{grouped},{rest:02d} TL"

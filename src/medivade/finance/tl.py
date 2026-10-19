"""Turkish lira amounts as English text: 4,000 TL, 4,250.50 TL."""


def format_tl(kurus: int) -> str:
    lira, rest = divmod(abs(kurus), 100)
    sign = "-" if kurus < 0 else ""
    return f"{sign}{lira:,} TL" if rest == 0 else f"{sign}{lira:,}.{rest:02d} TL"

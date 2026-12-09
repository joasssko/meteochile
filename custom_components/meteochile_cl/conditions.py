"""Map MeteoChile icons to Home Assistant weather conditions."""
from __future__ import annotations

from collections.abc import Iterable

ICON_MAP: dict[str, str] = {
    "despejado": "sunny",
    "despejadonoche": "clear-night",
    "pocasnubes": "sunny",
    "pocasnubesnoche": "clear-night",
    "parcial": "partlycloudy",
    "parcialnoche": "partlycloudy",
    "parcialalta": "partlycloudy",
    "parcialaltanoche": "partlycloudy",
    "cubierto": "cloudy",
    "cubiertonoche": "cloudy",
    "nublado": "cloudy",
    "nieblacubierto": "fog",
    "nubladoniebla": "fog",
    "nubladonieblanoche": "fog",
    "niebla": "fog",
    "neblina": "fog",
    "llovizna": "rainy",
    "lluvia_debil": "rainy",
    "chubascos": "rainy",
    "lluvia": "rainy",
    "lluvianoche": "rainy",
    "lluvia_moderada": "rainy",
    "lluvia_fuerte": "pouring",
    "solparciallluvia": "rainy",
    "vientolluvia": "rainy",
    "nieve": "snowy",
    "chubascos_nieve": "snowy",
    "vientonieve": "snowy-rainy",
    "lluvianieve": "snowy-rainy",
    "tormenta": "lightning",
    "tormentaelectrica": "lightning",
    "lluviaelectrica": "lightning-rainy",
    "nieveelectrica": "lightning-rainy",
    "tormentaarena": "exceptional",
    "viento": "windy",
    "viento3": "windy",
    "vientonube": "windy-variant",
}

# Most severe first: used to summarize several periods into one condition.
PRIORITY: list[str] = [
    "lightning-rainy",
    "lightning",
    "snowy-rainy",
    "snowy",
    "hail",
    "pouring",
    "rainy",
    "exceptional",
    "fog",
    "windy-variant",
    "windy",
    "cloudy",
    "partlycloudy",
    "sunny",
    "clear-night",
]


def icon_to_condition(icon: str | None) -> str | None:
    """Map an icon file name (e.g. ``parcialnoche.png``) to a condition."""
    if not icon:
        return None
    name = icon.lower().rsplit("/", 1)[-1].replace(".png", "").strip()
    if not name:
        return None
    if name in ICON_MAP:
        return ICON_MAP[name]
    # Unknown icon (e.g. "parcialalta2"): check keywords by severity so that
    # "lluvia" wins over "parcial" in combined names.
    if "tormenta" in name and ("arena" in name or "polvo" in name):
        return "exceptional"
    if "electrica" in name or "tormenta" in name:
        if any(word in name for word in ("lluvia", "nieve", "chubasco")):
            return "lightning-rainy"
        return "lightning"
    if "nieve" in name:
        if "lluvia" in name or "llovizna" in name:
            return "snowy-rainy"
        return "snowy"
    if "granizo" in name:
        return "hail"
    if "lluvia" in name or "llovizna" in name or "chubasco" in name:
        return "pouring" if "fuerte" in name else "rainy"
    if "niebla" in name or "neblina" in name:
        return "fog"
    if "viento" in name:
        if "nub" in name or "cubierto" in name:
            return "windy-variant"
        return "windy"
    if "cubierto" in name or "nublado" in name:
        return "cloudy"
    if "parcial" in name or "nubosidad" in name:
        return "partlycloudy"
    if "despejado" in name or "pocasnubes" in name:
        return "clear-night" if "noche" in name else "sunny"
    return None


def worst(conditions: Iterable[str | None]) -> str | None:
    """Return the most severe condition of a list."""
    best: str | None = None
    best_rank = len(PRIORITY)
    for condition in conditions:
        if condition is None:
            continue
        rank = PRIORITY.index(condition) if condition in PRIORITY else len(PRIORITY) - 1
        if best is None or rank < best_rank:
            best, best_rank = condition, rank
    return best

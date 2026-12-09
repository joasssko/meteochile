"""Parsers for the public MeteoChile files (pronostico.js, condicionactual.js, UV)."""
from __future__ import annotations

from dataclasses import dataclass, field
import html
import re
from typing import Any


class ParseError(ValueError):
    """The file does not have the expected format."""


# --------------------------------------------------------------------------- JS


class _JSReader:
    """Read a JavaScript object/array literal (unquoted keys, ' or " strings)."""

    def __init__(self, text: str, pos: int = 0) -> None:
        self.text = text
        self.pos = pos

    def _skip(self) -> None:
        text = self.text
        while self.pos < len(text):
            char = text[self.pos]
            if char.isspace():
                self.pos += 1
            elif text.startswith("//", self.pos):
                end = text.find("\n", self.pos)
                self.pos = len(text) if end == -1 else end + 1
            elif text.startswith("/*", self.pos):
                end = text.find("*/", self.pos + 2)
                if end == -1:
                    raise ParseError("Unterminated comment")
                self.pos = end + 2
            else:
                return

    def _peek(self) -> str:
        self._skip()
        if self.pos >= len(self.text):
            raise ParseError("Unexpected end of input")
        return self.text[self.pos]

    def value(self) -> Any:
        char = self._peek()
        if char == "{":
            return self._object()
        if char == "[":
            return self._array()
        if char in "\"'":
            return self._string()
        return self._bare()

    def _object(self) -> dict[str, Any]:
        self.pos += 1
        result: dict[str, Any] = {}
        while True:
            char = self._peek()
            if char == "}":
                self.pos += 1
                return result
            key = self._string() if char in "\"'" else str(self._bare())
            if self._peek() != ":":
                raise ParseError(f"Expected ':' after {key!r}")
            self.pos += 1
            result[key] = self.value()
            char = self._peek()
            if char == ",":
                self.pos += 1
            elif char != "}":
                raise ParseError(f"Expected ',' or '}}' at {self.pos}")

    def _array(self) -> list[Any]:
        self.pos += 1
        result: list[Any] = []
        while True:
            char = self._peek()
            if char == "]":
                self.pos += 1
                return result
            result.append(self.value())
            char = self._peek()
            if char == ",":
                self.pos += 1
            elif char != "]":
                raise ParseError(f"Expected ',' or ']' at {self.pos}")

    def _string(self) -> str:
        quote = self.text[self.pos]
        self.pos += 1
        out: list[str] = []
        escapes = {"n": "\n", "t": "\t", "r": "\r", "/": "/"}
        while self.pos < len(self.text):
            char = self.text[self.pos]
            self.pos += 1
            if char == quote:
                return "".join(out)
            if char == "\\" and self.pos < len(self.text):
                nxt = self.text[self.pos]
                self.pos += 1
                if nxt == "u":
                    out.append(chr(int(self.text[self.pos : self.pos + 4], 16)))
                    self.pos += 4
                else:
                    out.append(escapes.get(nxt, nxt))
            else:
                out.append(char)
        raise ParseError("Unterminated string")

    def _bare(self) -> Any:
        match = re.compile(r"[A-Za-z0-9_$.+-]+").match(self.text, self.pos)
        if not match:
            raise ParseError(f"Unexpected character at {self.pos}")
        self.pos = match.end()
        token = match.group(0)
        if token in ("true", "false"):
            return token == "true"
        if token in ("null", "undefined"):
            return None
        try:
            return int(token)
        except ValueError:
            pass
        try:
            return float(token)
        except ValueError:
            return token


def read_js_value(text: str, pos: int = 0) -> tuple[Any, int]:
    """Read one literal starting at ``pos``; return it and the end position."""
    reader = _JSReader(text, pos)
    value = reader.value()
    return value, reader.pos


def clean_text(value: Any) -> str:
    """Unescape HTML entities, turn <br> into spaces and trim."""
    if not value:
        return ""
    text = html.unescape(str(value))
    text = re.sub(r"<br\s*/?>", " ", text, flags=re.IGNORECASE)
    return re.sub(r"\s+", " ", text).strip()


def _to_float(value: Any) -> float | None:
    if value is None or value == "":
        return None
    try:
        return float(str(value).replace(",", "."))
    except ValueError:
        return None


# ------------------------------------------------------------------- forecast

PERIODS = ("madrugada", "manana", "tarde", "noche")


@dataclass(slots=True)
class DayForecast:
    """One forecast day (offset from the forecast's base date)."""

    temp_min: float | None
    temp_max: float | None
    icons: list[str]
    texts: list[str]
    temp_estimated: bool = False


@dataclass(slots=True)
class CityForecast:
    """Forecast of one city of pronostico.js."""

    city_id: str
    name: str
    region: str
    base_date: str
    issued: str
    rest_of_day_icon: str
    rest_of_day_text: str
    summary: str
    days: list[DayForecast] = field(default_factory=list)


_RANGE_RE = re.compile(
    r"m[ií]nima\s+(-?[\d,\.]+)\s+hasta\s+(-?[\d,\.]+).*?"
    r"m[aá]xima\s+(-?[\d,\.]+)\s+hasta\s+(-?[\d,\.]+)",
    re.IGNORECASE | re.DOTALL,
)


def _range_from_text(text: str) -> tuple[float | None, float | None]:
    """Days 6 and 7 only bring ranges in text: use the middle of each range."""
    match = _RANGE_RE.search(text)
    if not match:
        return None, None
    lo_a, lo_b, hi_a, hi_b = (_to_float(g) for g in match.groups())
    if None in (lo_a, lo_b, hi_a, hi_b):
        return None, None
    return round((lo_a + lo_b) / 2, 1), round((hi_a + hi_b) / 2, 1)


def _split_temp(value: Any) -> tuple[float | None, float | None]:
    parts = str(value or "").split("/")
    if len(parts) == 2:
        return _to_float(parts[0]), _to_float(parts[1])
    if len(parts) == 1:
        return None, _to_float(parts[0])
    return None, None


def _as_list(value: Any) -> list[str]:
    if isinstance(value, list):
        return [str(item or "") for item in value]
    if value:
        return [str(value)]
    return []


def parse_forecast(text: str) -> dict[str, CityForecast]:
    """Parse every ``Pronostico.push({...})`` block."""
    result: dict[str, CityForecast] = {}
    for match in re.finditer(r"Pronostico\.push\(\s*", text):
        try:
            block, _ = read_js_value(text, match.end())
        except ParseError:
            continue
        if not isinstance(block, dict) or not block.get("indice"):
            continue

        city_id = str(block["indice"]).strip()
        temps = block.get("temperatura") or []
        icons = block.get("icono") or []
        texts = block.get("texto") or []
        try:
            total = int(block.get("tope") or len(temps))
        except (TypeError, ValueError):
            total = len(temps)

        days: list[DayForecast] = []
        for idx in range(total):
            day_icons = _as_list(icons[idx]) if idx < len(icons) else []
            day_texts = [clean_text(t) for t in _as_list(texts[idx])] if idx < len(texts) else []
            estimated = False
            if idx < len(temps) and temps[idx]:
                temp_min, temp_max = _split_temp(temps[idx])
            else:
                temp_min, temp_max = _range_from_text(" ".join(day_texts))
                estimated = temp_max is not None
                if estimated:
                    # The text holds the temperature ranges, not a condition.
                    day_texts = []
            if temp_max is None and temp_min is None and not any(day_icons):
                continue
            days.append(
                DayForecast(
                    temp_min=temp_min,
                    temp_max=temp_max,
                    icons=day_icons,
                    texts=day_texts,
                    temp_estimated=estimated,
                )
            )

        result[city_id] = CityForecast(
            city_id=city_id,
            name=clean_text(block.get("ciudad")) or city_id,
            region=str(block.get("region") or ""),
            base_date=str(block.get("fechasql") or ""),
            issued=str(block.get("fechasqlredaccion") or ""),
            rest_of_day_icon=str(block.get("icono_resto_dia") or ""),
            rest_of_day_text=clean_text(block.get("texto_resto_dia")),
            summary=clean_text(block.get("redaccion")),
            days=days,
        )
    return result


# --------------------------------------------------------------- observations


@dataclass(slots=True)
class Observation:
    """Hourly observation of an aerodrome station (condicionactual.js)."""

    code: str
    time: str
    wind_bearing: float | None
    wind_speed: float | None  # km/h
    visibility: float | None  # km
    weather: str
    temperature: float | None
    clouds: str
    icon: str
    humidity: float | None
    description: str


def parse_observations(text: str) -> tuple[dict[str, Observation], str | None]:
    """Parse condicionactual.js. Stations without data are left out."""
    result: dict[str, Observation] = {}
    for match in re.finditer(
        r"CondicionActualMetar\[\s*['\"](\w+)['\"]\s*\]\s*=\s*(['\"])(.*?)\2\s*;", text
    ):
        code, raw = match.group(1), match.group(3)
        fields = raw.split("|")
        if len(fields) < 11 or not fields[0]:
            continue
        visibility = _to_float(fields[4])
        result[code] = Observation(
            code=code,
            time=fields[1],
            wind_bearing=_to_float(fields[2]) if fields[2] != "VRB" else None,
            wind_speed=_to_float(fields[3]),
            visibility=min(visibility, 9999) / 1000 if visibility is not None else None,
            weather=fields[5],
            temperature=_to_float(fields[6]),
            clouds=fields[7],
            icon=fields[8],
            humidity=_to_float(fields[9]),
            description=clean_text(fields[10]),
        )
    updated = re.search(r"CondicionActualMetar_actualizado\s*=\s*['\"]([^'\"]*)", text)
    return result, (updated.group(1).replace(" hrs.", "").strip() if updated else None)


# ------------------------------------------------------------------------- UV

UV_CATEGORIES = {
    "1-2": ("low", 1),
    "3-5": ("moderate", 3),
    "6-7": ("high", 6),
    "8-10": ("very_high", 8),
    "11+": ("extreme", 11),
}


@dataclass(slots=True)
class UVForecast:
    """UV index forecast of a city (pronostico_radiacion_uv.js)."""

    raw: str
    category: str | None
    index: int | None
    date: str


def parse_uv(text: str) -> dict[str, UVForecast]:
    """Parse the UV file; keys are the same ids as the forecast cities."""
    start = text.find("[")
    if start == -1:
        return {}
    try:
        items, _ = read_js_value(text, start)
    except ParseError:
        return {}
    result: dict[str, UVForecast] = {}
    for item in items if isinstance(items, list) else []:
        if not isinstance(item, dict) or not item.get("codigo"):
            continue
        raw = str(item.get("indice") or "").strip()
        category, index = UV_CATEGORIES.get(raw, (None, None))
        if index is None:
            number = _to_float(raw.rstrip("+"))
            index = int(number) if number is not None else None
        result[str(item["codigo"])] = UVForecast(
            raw=raw, category=category, index=index, date=str(item.get("fecha") or "")
        )
    return result


def decode(raw: bytes) -> str:
    """The public files are ASCII with HTML entities; tolerate Latin-1 too."""
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("latin-1")

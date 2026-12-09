/*
 * MeteoChile card for Home Assistant.
 *
 * Served by the meteochile_cl integration, which also loads it on every
 * frontend page, so no Lovelace resource needs to be added by hand.
 *
 * Shows the current conditions of a MeteoChile weather entity, the four
 * periods of the day (madrugada, mañana, tarde, noche) and the daily or
 * day/night forecast. No external dependencies.
 */
const CARD_VERSION = "0.2.0";
const DOMAIN = "meteochile_cl";

/* ----------------------------------------------------------------- texts */

const TEXTS = {
  es: {
    conditions: {
      "clear-night": "Despejado",
      cloudy: "Nublado",
      exceptional: "Excepcional",
      fog: "Niebla",
      hail: "Granizo",
      lightning: "Tormenta eléctrica",
      "lightning-rainy": "Lluvia con tormenta",
      partlycloudy: "Nubosidad parcial",
      pouring: "Lluvia intensa",
      rainy: "Lluvia",
      snowy: "Nieve",
      "snowy-rainy": "Aguanieve",
      sunny: "Despejado",
      windy: "Viento",
      "windy-variant": "Viento y nubes",
    },
    periods: { madrugada: "Madrugada", manana: "Mañana", tarde: "Tarde", noche: "Noche" },
    uv: { low: "Bajo", moderate: "Moderado", high: "Alto", very_high: "Muy alto", extreme: "Extremo" },
    compass: ["N", "NE", "E", "SE", "S", "SO", "O", "NO"],
    humidity: "Humedad",
    wind: "Viento",
    gust: "Ráfaga",
    pressure: "Presión",
    uv_index: "Índice UV",
    rain: "Lluvia",
    dew_point: "Punto de rocío",
    visibility: "Visibilidad",
    from: "del",
    today_periods: "Hoy por momentos",
    periods_of: "Por momentos",
    forecast: "Pronóstico",
    daily: "Diario",
    twice_daily: "Día y noche",
    today: "Hoy",
    day: "día",
    night: "noche",
    max: "máx",
    min: "mín",
    max_short: "Máx",
    min_short: "Mín",
    rest_of_day: "Resto del día",
    source: "Fuente: DMC",
    obs: "Obs.",
    station: "Estación",
    not_found: "Entidad no encontrada",
    unavailable: "No disponible",
    no_forecast: "Sin pronóstico",
    editor: {
      entity: "Entidad de pronóstico (ciudad MeteoChile)",
      name: "Nombre (opcional)",
      layout: "Diseño",
      layout_full: "Completa",
      layout_compact: "Compacta",
      forecast_type: "Pronóstico inicial",
      forecast_days: "Días de pronóstico",
      rain_entity: "Sensor de lluvia (opcional)",
      show_details: "Mostrar datos actuales",
      show_periods: "Mostrar momentos del día",
      show_forecast: "Mostrar pronóstico",
    },
  },
  en: {
    conditions: {
      "clear-night": "Clear",
      cloudy: "Cloudy",
      exceptional: "Exceptional",
      fog: "Fog",
      hail: "Hail",
      lightning: "Lightning",
      "lightning-rainy": "Thunderstorm",
      partlycloudy: "Partly cloudy",
      pouring: "Pouring",
      rainy: "Rain",
      snowy: "Snow",
      "snowy-rainy": "Sleet",
      sunny: "Sunny",
      windy: "Windy",
      "windy-variant": "Windy and cloudy",
    },
    periods: { madrugada: "Early morning", manana: "Morning", tarde: "Afternoon", noche: "Night" },
    uv: { low: "Low", moderate: "Moderate", high: "High", very_high: "Very high", extreme: "Extreme" },
    compass: ["N", "NE", "E", "SE", "S", "SW", "W", "NW"],
    humidity: "Humidity",
    wind: "Wind",
    gust: "Gust",
    pressure: "Pressure",
    uv_index: "UV index",
    rain: "Rain",
    dew_point: "Dew point",
    visibility: "Visibility",
    from: "from",
    today_periods: "Today by period",
    periods_of: "By period",
    forecast: "Forecast",
    daily: "Daily",
    twice_daily: "Day & night",
    today: "Today",
    day: "day",
    night: "night",
    max: "high",
    min: "low",
    max_short: "High",
    min_short: "Low",
    rest_of_day: "Rest of the day",
    source: "Source: DMC",
    obs: "Obs.",
    station: "Station",
    not_found: "Entity not found",
    unavailable: "Unavailable",
    no_forecast: "No forecast",
    editor: {
      entity: "Forecast entity (MeteoChile city)",
      name: "Name (optional)",
      layout: "Layout",
      layout_full: "Full",
      layout_compact: "Compact",
      forecast_type: "Initial forecast",
      forecast_days: "Forecast days",
      rain_entity: "Rain sensor (optional)",
      show_details: "Show current details",
      show_periods: "Show periods of the day",
      show_forecast: "Show forecast",
    },
  },
};

function lang(hass) {
  const code = (hass && (hass.locale?.language || hass.language)) || "es";
  return code.toLowerCase().startsWith("es") ? "es" : "en";
}

function texts(hass) {
  return TEXTS[lang(hass)];
}

function esc(value) {
  return String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

/* ----------------------------------------------------------------- icons */

const C_SUN = "#E9A23B";
const C_MOON = "#8FA3C7";
const C_CLOUD = "var(--meteochile-cloud-color, #8C97A8)";
const C_RAIN = "#3D8FD9";
const C_BOLT = "#E9C23B";

const CLOUD_BIG = `<path d="M7 18.5h10.5a3.6 3.6 0 0 0 .5-7.15A5.2 5.2 0 0 0 8 10.2a4.2 4.2 0 0 0-1 8.3z" stroke="${C_CLOUD}"/>`;
const CLOUD_SMALL = `<path d="M8.5 20h9a3 3 0 0 0 .4-5.97A4.4 4.4 0 0 0 9.4 13a3.5 3.5 0 0 0-.9 7z" stroke="${C_CLOUD}"/>`;
const CLOUD_UP = `<path d="M7 15h10.5a3.6 3.6 0 0 0 .5-7.15A5.2 5.2 0 0 0 8 6.7 4.2 4.2 0 0 0 7 15z" stroke="${C_CLOUD}"/>`;

const ICONS = {
  sun: `<circle cx="12" cy="12" r="4" stroke="${C_SUN}"/><path d="M12 3v2M12 19v2M3 12h2M19 12h2M5.6 5.6l1.4 1.4M17 17l1.4 1.4M5.6 18.4L7 17M17 7l1.4-1.4" stroke="${C_SUN}"/>`,
  moon: `<path d="M19.5 14.5A7.5 7.5 0 0 1 9.5 4.5a7.5 7.5 0 1 0 10 10z" stroke="${C_MOON}"/>`,
  psun: `<circle cx="9" cy="9" r="3" stroke="${C_SUN}"/><path d="M9 3.2v1M3.2 9h1M4.9 4.9l.7.7M13.1 4.9l-.7.7" stroke="${C_SUN}"/>${CLOUD_SMALL}`,
  pmoon: `<path d="M14 9.6A4.6 4.6 0 0 1 8.4 4 4.6 4.6 0 1 0 14 9.6z" stroke="${C_MOON}"/>${CLOUD_SMALL}`,
  cloud: CLOUD_BIG,
  rain: `${CLOUD_UP}<path d="M8.5 18l-1 2.5M12.5 18l-1 2.5M16.5 18l-1 2.5" stroke="${C_RAIN}"/>`,
  pouring: `${CLOUD_UP}<path d="M7.5 17.5l-1.5 4M11 17.5l-1.5 4M14.5 17.5l-1.5 4M18 17.5l-1.5 4" stroke="${C_RAIN}"/>`,
  storm: `${CLOUD_UP}<path d="M12.5 15.5l-2 3.5h3l-2 3.5" stroke="${C_BOLT}"/><path d="M7.5 18l-.8 2M17 18l-.8 2" stroke="${C_RAIN}"/>`,
  snow: `${CLOUD_UP}<path d="M8 19h.01M12 18h.01M16 19h.01M10 21.5h.01M14 21.5h.01" stroke="${C_MOON}" stroke-width="2.4"/>`,
  fog: `<path d="M4 9h16M6 13h12M4 17h16" stroke="${C_CLOUD}"/>`,
  wind: `<path d="M3 9h11a3 3 0 1 0-3-3M3 13h15a3 3 0 1 1-3 3M3 17h7" stroke="${C_CLOUD}"/>`,
  alert: `<path d="M12 4l9 16H3z" stroke="${C_SUN}"/><path d="M12 10v4M12 17h.01" stroke="${C_SUN}"/>`,
};

function iconKey(condition, night) {
  switch (condition) {
    case "sunny":
      return night ? "moon" : "sun";
    case "clear-night":
      return "moon";
    case "partlycloudy":
      return night ? "pmoon" : "psun";
    case "rainy":
      return "rain";
    case "pouring":
      return "pouring";
    case "lightning":
    case "lightning-rainy":
      return "storm";
    case "snowy":
    case "snowy-rainy":
    case "hail":
      return "snow";
    case "fog":
      return "fog";
    case "windy":
    case "windy-variant":
      return "wind";
    case "exceptional":
      return "alert";
    default:
      return "cloud";
  }
}

function icon(condition, night, size) {
  return `<svg class="icon" width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${ICONS[iconKey(condition, night)]}</svg>`;
}

/* ---------------------------------------------------------------- styles */

const STYLE = `
:host { display: block; }
ha-card { padding: 16px 20px 14px; display: flex; flex-direction: column; gap: 18px; }
.muted { color: var(--secondary-text-color); }
.head { display: flex; justify-content: space-between; align-items: flex-start; gap: 12px; cursor: pointer; }
.head .title { font-size: 18px; line-height: 24px; font-weight: 500; margin: 0; }
.head .sub { font-size: 13px; line-height: 18px; }
.badge { font-size: 12px; line-height: 16px; padding: 3px 8px; border-radius: 999px; border: 1px solid var(--divider-color); white-space: nowrap; }
.now { display: flex; align-items: center; gap: 16px; cursor: pointer; }
.now .info { display: flex; flex-direction: column; gap: 2px; min-width: 0; }
.temp { display: flex; align-items: flex-start; gap: 2px; }
.temp .value { font-size: 56px; line-height: 60px; letter-spacing: -1px; }
.temp .unit { font-size: 22px; line-height: 30px; }
.cond { font-size: 15px; line-height: 20px; font-weight: 500; }
.small { font-size: 13px; line-height: 18px; }
.tiles { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px; }
.tile { background: var(--secondary-background-color); border-radius: 10px; padding: 10px 12px; display: flex; flex-direction: column; gap: 2px; min-width: 0; }
.tile .label, .tile .extra { font-size: 12px; line-height: 16px; color: var(--secondary-text-color); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.tile .val { font-size: 16px; line-height: 22px; font-weight: 500; white-space: nowrap; }
.section { display: flex; flex-direction: column; gap: 8px; }
.section-head { display: flex; justify-content: space-between; align-items: center; gap: 12px; }
h2 { margin: 0; font-size: 13px; line-height: 18px; font-weight: 500; color: var(--secondary-text-color); text-transform: uppercase; letter-spacing: 0.6px; }
.periods { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 8px; }
.period { border-radius: 10px; padding: 10px 6px; display: flex; flex-direction: column; align-items: center; gap: 6px; text-align: center; border: 1px solid var(--divider-color); }
.period.current { border-color: var(--primary-color); background: var(--secondary-background-color); }
.period .name { font-size: 12px; line-height: 16px; font-weight: 500; }
.period .text { font-size: 12px; line-height: 15px; color: var(--secondary-text-color); }
.seg { display: flex; gap: 2px; padding: 3px; border-radius: 999px; background: var(--secondary-background-color); }
.seg button { font: inherit; font-size: 13px; line-height: 18px; padding: 6px 14px; min-height: 32px; border: 0; border-radius: 999px; cursor: pointer; background: transparent; color: var(--secondary-text-color); }
.seg button[aria-pressed="true"] { background: var(--primary-text-color); color: var(--card-background-color, var(--ha-card-background, #fff)); }
.rows { display: flex; flex-direction: column; }
.row { display: grid; align-items: center; column-gap: 8px; min-height: 46px; border-top: 1px solid var(--divider-color); }
.row.daily { grid-template-columns: 52px 28px minmax(0, 1fr) 34px 60px 34px; }
.row.twice { grid-template-columns: 84px 28px minmax(0, 1fr) 60px; }
.row .day { display: flex; flex-direction: column; }
.row .day b { font-size: 14px; line-height: 18px; font-weight: 500; }
.row .day span { font-size: 12px; line-height: 15px; color: var(--secondary-text-color); }
.row .text { font-size: 13px; line-height: 17px; color: var(--secondary-text-color); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.row .lo { font-size: 14px; text-align: right; color: var(--secondary-text-color); }
.row .hi { font-size: 14px; font-weight: 500; }
.row .t { display: flex; flex-direction: column; align-items: flex-end; }
.row .t b { font-size: 15px; line-height: 19px; font-weight: 500; }
.row .t span { font-size: 12px; line-height: 15px; color: var(--secondary-text-color); }
.bar { position: relative; height: 6px; border-radius: 3px; background: var(--divider-color); }
.bar i { position: absolute; top: 0; bottom: 0; border-radius: 3px; background: linear-gradient(90deg, #5AA9E6, #E9A23B); }
.foot { display: flex; justify-content: space-between; gap: 12px; font-size: 12px; line-height: 16px; color: var(--secondary-text-color); }
.compact-now { display: flex; align-items: center; gap: 12px; cursor: pointer; }
.compact-now .info { display: flex; flex-direction: column; flex-grow: 1; min-width: 0; }
.compact-now .info .sub { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.compact-now .t { display: flex; flex-direction: column; align-items: flex-end; }
.compact-now .t b { font-size: 36px; line-height: 40px; font-weight: 400; }
.strip { display: grid; gap: 4px; border-top: 1px solid var(--divider-color); padding-top: 12px; }
.strip .d { display: flex; flex-direction: column; align-items: center; gap: 4px; }
.strip .d b { font-size: 13px; line-height: 17px; font-weight: 500; }
.strip .d .hi { font-size: 14px; line-height: 18px; font-weight: 500; }
.strip .d .lo { font-size: 13px; line-height: 17px; color: var(--secondary-text-color); }
.warning { padding: 16px; color: var(--error-color); }
`;

/* ------------------------------------------------------------------ card */

const DEFAULTS = {
  layout: "full",
  forecast_type: "daily",
  forecast_days: 7,
  show_details: true,
  show_periods: true,
  show_forecast: true,
};

class MeteoChileCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._forecast = null;
    this._forecastType = null;
    this._unsub = null;
    this._subKey = null;
    this._lastState = null;
    this._lastSun = null;
  }

  static async getConfigElement() {
    // ha-form is lazy loaded; a built-in card editor brings it in.
    if (!customElements.get("ha-form")) {
      await customElements.get("hui-entities-card")?.getConfigElement?.();
    }
    return document.createElement("meteochile-card-editor");
  }

  static getStubConfig(hass) {
    const entities = hass?.entities || {};
    const ids = Object.keys(hass?.states || {}).filter((id) => id.startsWith("weather."));
    const ours = ids.find((id) => entities[id]?.platform === DOMAIN);
    return { entity: ours || ids[0] || "" };
  }

  setConfig(config) {
    if (!config || !config.entity) {
      throw new Error("entity is required");
    }
    this._config = { ...DEFAULTS, ...config };
    const type = this._config.forecast_type === "twice_daily" ? "twice_daily" : "daily";
    this._forecastType = type;
    this._forecast = null;
    this._resubscribe();
    this._render();
  }

  set hass(hass) {
    const first = !this._hass;
    this._hass = hass;
    const state = hass.states[this._config?.entity];
    const sun = hass.states["sun.sun"]?.state;
    const rain = this._config?.rain_entity ? hass.states[this._config.rain_entity] : null;
    if (first || state !== this._lastState || sun !== this._lastSun || rain !== this._lastRain) {
      this._lastState = state;
      this._lastSun = sun;
      this._lastRain = rain;
      if (first) this._resubscribe();
      this._render();
    }
  }

  connectedCallback() {
    this._resubscribe();
  }

  disconnectedCallback() {
    this._unsubscribe();
  }

  getCardSize() {
    if (this._config?.layout === "compact") return 3;
    let size = 4;
    if (this._config?.show_details) size += 2;
    if (this._config?.show_periods) size += 2;
    if (this._config?.show_forecast) size += 5;
    return size;
  }

  getGridOptions() {
    return this._config?.layout === "compact"
      ? { columns: 12, rows: 3, min_columns: 6, min_rows: 3 }
      : { columns: 12, min_columns: 6 };
  }

  /* ------------------------------------------------- forecast subscription */

  _wantsForecast() {
    return this._config?.layout === "compact" || this._config?.show_forecast;
  }

  async _resubscribe() {
    if (!this._hass || !this._config || !this.isConnected) return;
    const type = this._config.layout === "compact" ? "daily" : this._forecastType;
    const key = `${this._config.entity}|${type}`;
    if (!this._wantsForecast()) {
      this._unsubscribe();
      return;
    }
    if (this._subKey === key && this._unsub) return;
    this._unsubscribe();
    this._subKey = key;
    try {
      const unsub = this._hass.connection.subscribeMessage(
        (event) => {
          if (this._subKey !== key) return;
          this._forecast = { type, items: event.forecast || [] };
          this._render();
        },
        { type: "weather/subscribe_forecast", entity_id: this._config.entity, forecast_type: type },
      );
      this._unsub = unsub;
      await unsub;
    } catch (err) {
      if (this._subKey === key) {
        this._forecast = { type, items: [] };
        this._unsub = null;
        this._render();
      }
    }
  }

  _unsubscribe() {
    const unsub = this._unsub;
    this._unsub = null;
    this._subKey = null;
    if (unsub) {
      unsub.then((fn) => fn && fn()).catch(() => {});
    }
  }

  _setType(type) {
    if (type === this._forecastType) return;
    this._forecastType = type;
    this._forecast = null;
    this._resubscribe();
    this._render();
  }

  _moreInfo() {
    const event = new Event("hass-more-info", { bubbles: true, composed: true });
    event.detail = { entityId: this._config.entity };
    this.dispatchEvent(event);
  }

  /* --------------------------------------------------------------- helpers */

  _isNight() {
    const sun = this._hass?.states["sun.sun"];
    if (sun) return sun.state === "below_horizon";
    const hour = new Date().getHours();
    return hour < 7 || hour >= 20;
  }

  _num(value, digits = 0) {
    if (value === null || value === undefined || value === "" || isNaN(Number(value))) return null;
    return Number(value).toLocaleString(this._locale(), {
      maximumFractionDigits: digits,
      minimumFractionDigits: digits,
    });
  }

  _locale() {
    return this._hass?.locale?.language || this._hass?.language || "es";
  }

  _condition(state) {
    const t = texts(this._hass);
    return t.conditions[state] || state;
  }

  _compass(bearing) {
    if (bearing === null || bearing === undefined || isNaN(Number(bearing))) return "";
    const t = texts(this._hass);
    return t.compass[Math.round(Number(bearing) / 45) % 8];
  }

  _localDate(value) {
    // Dates such as "2026-12-09" are local days, not UTC midnights.
    if (/^\d{4}-\d{2}-\d{2}$/.test(value)) {
      const [y, m, d] = value.split("-").map(Number);
      return new Date(y, m - 1, d);
    }
    return new Date(value);
  }

  _sameDay(a, b) {
    return a.getFullYear() === b.getFullYear() && a.getMonth() === b.getMonth() && a.getDate() === b.getDate();
  }

  _dayLabel(date) {
    const t = texts(this._hass);
    if (this._sameDay(date, new Date())) return t.today;
    const name = date.toLocaleDateString(this._locale(), { weekday: "short" }).replace(".", "");
    return name.charAt(0).toUpperCase() + name.slice(1);
  }

  _dateLabel(date) {
    return date.toLocaleDateString(this._locale(), { day: "numeric", month: "short" }).replace(".", "");
  }

  /* ---------------------------------------------------------------- render */

  _render() {
    if (!this.shadowRoot || !this._config) return;
    const hass = this._hass;
    if (!hass) {
      this.shadowRoot.innerHTML = `<style>${STYLE}</style><ha-card></ha-card>`;
      return;
    }
    const t = texts(hass);
    const stateObj = hass.states[this._config.entity];
    if (!stateObj) {
      this.shadowRoot.innerHTML = `<style>${STYLE}</style><ha-card><div class="warning">${esc(t.not_found)}: ${esc(this._config.entity)}</div></ha-card>`;
      return;
    }
    const body =
      this._config.layout === "compact" ? this._renderCompact(stateObj) : this._renderFull(stateObj);
    this.shadowRoot.innerHTML = `<style>${STYLE}</style><ha-card>${body}</ha-card>`;
    this.shadowRoot.querySelectorAll("[data-more-info]").forEach((el) =>
      el.addEventListener("click", () => this._moreInfo()),
    );
    this.shadowRoot.querySelectorAll("[data-type]").forEach((el) =>
      el.addEventListener("click", () => this._setType(el.dataset.type)),
    );
  }

  _name(stateObj) {
    return this._config.name || stateObj.attributes.friendly_name || this._config.entity;
  }

  _source(stateObj) {
    const a = stateObj.attributes;
    const t = texts(this._hass);
    if (a.station) {
      const when = a.station_measured_at ? new Date(a.station_measured_at) : null;
      const time = when && !isNaN(when)
        ? when.toLocaleTimeString(this._locale(), { hour: "2-digit", minute: "2-digit" })
        : "";
      return `${t.station} ${a.station}${time ? ` · ${time}` : ""}`;
    }
    if (a.observation_station) {
      return `${t.obs} ${a.observation_station_name || a.observation_station}${a.observation_time ? ` · ${a.observation_time}` : ""}`;
    }
    return "";
  }

  _todayRange(stateObj) {
    const periods = stateObj.attributes.day_periods;
    if (periods && this._sameDay(this._localDate(periods.date), new Date())) {
      return { hi: periods.temp_max, lo: periods.temp_min };
    }
    const first = this._forecast?.type === "daily" ? this._forecast.items[0] : null;
    if (first && this._sameDay(this._localDate(first.datetime), new Date())) {
      return { hi: first.temperature, lo: first.templow };
    }
    return null;
  }

  _renderFull(stateObj) {
    const t = texts(this._hass);
    const a = stateObj.attributes;
    const unavailable = stateObj.state === "unavailable" || stateObj.state === "unknown";
    const night = this._isNight();
    const unit = a.temperature_unit || "°C";
    const range = this._todayRange(stateObj);
    const condText = a.observation_description || this._condition(stateObj.state);
    const lines = [];
    if (range && (range.hi !== null || range.lo !== null)) {
      const parts = [];
      if (range.hi !== null && range.hi !== undefined) parts.push(`${t.max_short} ${this._num(range.hi)}°`);
      if (range.lo !== null && range.lo !== undefined) parts.push(`${t.min_short} ${this._num(range.lo)}°`);
      lines.push(parts.join(" · "));
    }
    if (a.rest_of_day) lines.push(`${t.rest_of_day}: ${a.rest_of_day}`);

    let html = `
      <div class="head" data-more-info>
        <div>
          <h1 class="title">${esc(this._name(stateObj))}</h1>
          <div class="sub muted">${esc(this._source(stateObj))}</div>
        </div>
        <div class="badge muted">MeteoChile</div>
      </div>
      <div class="now" data-more-info>
        ${icon(stateObj.state, night, 72)}
        <div class="info">
          <div class="temp">
            <span class="value">${unavailable ? "–" : esc(this._num(a.temperature, 1) ?? "–")}</span>
            <span class="unit muted">${esc(unit)}</span>
          </div>
          <div class="cond">${esc(unavailable ? t.unavailable : condText)}</div>
          ${lines.map((line) => `<div class="small muted">${esc(line)}</div>`).join("")}
        </div>
      </div>`;

    if (this._config.show_details) html += this._renderTiles(stateObj);
    if (this._config.show_periods) html += this._renderPeriods(stateObj);
    if (this._config.show_forecast) html += this._renderForecast();
    html += `<div class="foot"><span></span><span>${esc(t.source)}</span></div>`;
    return html;
  }

  _renderTiles(stateObj) {
    const t = texts(this._hass);
    const a = stateObj.attributes;
    const tiles = [];
    const speedUnit = a.wind_speed_unit || "km/h";
    if (a.humidity !== undefined && a.humidity !== null) {
      const dew = this._num(a.dew_point);
      tiles.push([t.humidity, `${this._num(a.humidity)} %`, dew !== null ? `${t.dew_point} ${dew}°` : ""]);
    }
    if (a.wind_speed !== undefined && a.wind_speed !== null) {
      const dir = this._compass(a.wind_bearing);
      tiles.push([t.wind, `${this._num(a.wind_speed)} ${speedUnit}`, dir ? `${t.from} ${dir}` : ""]);
    }
    if (a.wind_gust_speed !== undefined && a.wind_gust_speed !== null) {
      tiles.push([t.gust, `${this._num(a.wind_gust_speed)} ${speedUnit}`, ""]);
    }
    if (a.pressure !== undefined && a.pressure !== null) {
      tiles.push([t.pressure, `${this._num(a.pressure)} ${a.pressure_unit || "hPa"}`, ""]);
    }
    if (a.uv_index !== undefined && a.uv_index !== null) {
      const category = a.uv_category ? t.uv[a.uv_category] || a.uv_category : "";
      const value = a.uv_category === "extreme" ? "11+" : this._num(a.uv_index);
      tiles.push([t.uv_index, value, category]);
    }
    const rain = this._config.rain_entity ? this._hass.states[this._config.rain_entity] : null;
    if (rain && !isNaN(Number(rain.state))) {
      tiles.push([
        t.rain,
        `${this._num(rain.state, 1)} ${rain.attributes.unit_of_measurement || "mm"}`,
        "",
      ]);
    } else if (a.visibility !== undefined && a.visibility !== null) {
      tiles.push([t.visibility, `${this._num(a.visibility)} ${a.visibility_unit || "km"}`, ""]);
    }
    if (!tiles.length) return "";
    return `<div class="tiles">${tiles
      .slice(0, 6)
      .map(
        ([label, value, extra]) => `
        <div class="tile">
          <div class="label">${esc(label)}</div>
          <div class="val">${esc(value)}</div>
          <div class="extra">${esc(extra) || "&nbsp;"}</div>
        </div>`,
      )
      .join("")}</div>`;
  }

  _renderPeriods(stateObj) {
    const t = texts(this._hass);
    const data = stateObj.attributes.day_periods;
    if (!data || !Array.isArray(data.periods) || !data.periods.length) return "";
    const day = this._localDate(data.date);
    const isToday = this._sameDay(day, new Date());
    const hour = new Date().getHours();
    // madrugada 0-6, mañana 6-12, tarde 12-20, noche 20-24 (local time).
    const currentKey = !isToday ? null : hour < 6 ? "madrugada" : hour < 12 ? "manana" : hour < 20 ? "tarde" : "noche";
    const title = isToday ? t.today_periods : `${t.periods_of} · ${this._dayLabel(day)} ${this._dateLabel(day)}`;
    const cells = data.periods
      .map((p) => {
        const night = p.period === "madrugada" || p.period === "noche";
        const text = p.text || (p.condition ? this._condition(p.condition) : "");
        return `
        <div class="period${p.period === currentKey ? " current" : ""}">
          <div class="name">${esc(t.periods[p.period] || p.period)}</div>
          ${icon(p.condition, night, 32)}
          <div class="text">${esc(text)}</div>
        </div>`;
      })
      .join("");
    return `<div class="section"><h2>${esc(title)}</h2><div class="periods">${cells}</div></div>`;
  }

  _renderForecast() {
    const t = texts(this._hass);
    const type = this._forecastType;
    const items = this._forecast && this._forecast.type === type ? this._forecast.items : null;
    const days = Math.max(1, Math.min(7, Number(this._config.forecast_days) || 7));
    let rows = "";
    if (items === null) {
      rows = "";
    } else if (!items.length) {
      rows = `<div class="row small muted" style="grid-template-columns: 1fr">${esc(t.no_forecast)}</div>`;
    } else if (type === "daily") {
      const list = items.slice(0, days);
      const temps = list.flatMap((f) => [f.temperature, f.templow]).filter((v) => v !== null && v !== undefined);
      const lo = Math.min(...temps);
      const span = Math.max(1, Math.max(...temps) - lo);
      rows = list
        .map((f) => {
          const date = this._localDate(f.datetime);
          const hi = f.temperature ?? f.templow;
          const low = f.templow ?? hi;
          const left = ((low - lo) / span) * 100;
          const width = Math.max(4, ((hi - low) / span) * 100);
          return `
          <div class="row daily">
            <div class="day"><b>${esc(this._dayLabel(date))}</b><span>${esc(this._dateLabel(date))}</span></div>
            ${icon(f.condition, false, 28)}
            <div class="text">${esc(this._condition(f.condition))}</div>
            <div class="lo">${f.templow !== null && f.templow !== undefined ? `${esc(this._num(f.templow))}°` : ""}</div>
            <div class="bar"><i style="left: ${left}%; width: ${Math.min(width, 100 - left)}%"></i></div>
            <div class="hi">${hi !== null && hi !== undefined ? `${esc(this._num(hi))}°` : ""}</div>
          </div>`;
        })
        .join("");
    } else {
      rows = items
        .slice(0, days * 2)
        .map((f) => {
          const date = this._localDate(f.datetime);
          const night = f.is_daytime === false;
          const label = this._sameDay(date, new Date())
            ? t.today
            : `${this._dayLabel(date)} ${date.getDate()}`;
          return `
          <div class="row twice">
            <div class="day"><b>${esc(label)}</b><span>${esc(night ? t.night : t.day)}</span></div>
            ${icon(f.condition, night, 28)}
            <div class="text">${esc(this._condition(f.condition))}</div>
            <div class="t"><b>${f.temperature !== null && f.temperature !== undefined ? `${esc(this._num(f.temperature))}°` : "–"}</b><span>${esc(night ? t.min : t.max)}</span></div>
          </div>`;
        })
        .join("");
    }
    return `
      <div class="section">
        <div class="section-head">
          <h2>${esc(t.forecast)}</h2>
          <div class="seg" role="group" aria-label="${esc(t.forecast)}">
            <button type="button" data-type="daily" aria-pressed="${type === "daily"}">${esc(t.daily)}</button>
            <button type="button" data-type="twice_daily" aria-pressed="${type === "twice_daily"}">${esc(t.twice_daily)}</button>
          </div>
        </div>
        <div class="rows">${rows}</div>
      </div>`;
  }

  _renderCompact(stateObj) {
    const t = texts(this._hass);
    const a = stateObj.attributes;
    const unavailable = stateObj.state === "unavailable" || stateObj.state === "unknown";
    const range = this._todayRange(stateObj);
    const condText = a.observation_description || this._condition(stateObj.state);
    const sub = [this._name(stateObj)];
    if (a.humidity !== undefined && a.humidity !== null) sub.push(`${this._num(a.humidity)} %`);
    if (a.wind_speed !== undefined && a.wind_speed !== null) {
      sub.push(`${this._num(a.wind_speed)} ${a.wind_speed_unit || "km/h"} ${this._compass(a.wind_bearing)}`.trim());
    }
    const items = this._forecast && this._forecast.type === "daily" ? this._forecast.items.slice(0, 5) : [];
    const strip = items.length
      ? `<div class="strip" style="grid-template-columns: repeat(${items.length}, minmax(0, 1fr))">${items
          .map((f) => {
            const date = this._localDate(f.datetime);
            return `
            <div class="d">
              <b>${esc(this._dayLabel(date))}</b>
              ${icon(f.condition, false, 30)}
              <span class="hi">${f.temperature !== null && f.temperature !== undefined ? `${esc(this._num(f.temperature))}°` : "–"}</span>
              <span class="lo">${f.templow !== null && f.templow !== undefined ? `${esc(this._num(f.templow))}°` : ""}</span>
            </div>`;
          })
          .join("")}</div>`
      : "";
    const rangeText =
      range && range.hi !== null && range.hi !== undefined
        ? `${this._num(range.hi)}° / ${this._num(range.lo)}°`
        : "";
    return `
      <div class="compact-now" data-more-info>
        ${icon(stateObj.state, this._isNight(), 48)}
        <div class="info">
          <div class="cond">${esc(unavailable ? t.unavailable : condText)}</div>
          <div class="sub small muted">${esc(sub.join(" · "))}</div>
        </div>
        <div class="t">
          <b>${unavailable ? "–" : `${esc(this._num(a.temperature, 1) ?? "–")}°`}</b>
          <span class="small muted">${esc(rangeText)}</span>
        </div>
      </div>
      ${strip}`;
  }
}

/* ---------------------------------------------------------------- editor */

class MeteoChileCardEditor extends HTMLElement {
  setConfig(config) {
    this._config = { ...config };
    this._render();
  }

  set hass(hass) {
    this._hass = hass;
    this._render();
  }

  _schema() {
    const e = texts(this._hass).editor;
    return [
      { name: "entity", required: true, selector: { entity: { domain: "weather", integration: DOMAIN } } },
      { name: "name", selector: { text: {} } },
      {
        name: "layout",
        selector: {
          select: {
            mode: "dropdown",
            options: [
              { value: "full", label: e.layout_full },
              { value: "compact", label: e.layout_compact },
            ],
          },
        },
      },
      {
        type: "grid",
        name: "",
        schema: [
          {
            name: "forecast_type",
            selector: {
              select: {
                mode: "dropdown",
                options: [
                  { value: "daily", label: texts(this._hass).daily },
                  { value: "twice_daily", label: texts(this._hass).twice_daily },
                ],
              },
            },
          },
          { name: "forecast_days", selector: { number: { min: 1, max: 7, mode: "box" } } },
        ],
      },
      { name: "rain_entity", selector: { entity: { domain: "sensor", device_class: "precipitation" } } },
      { name: "show_details", selector: { boolean: {} } },
      { name: "show_periods", selector: { boolean: {} } },
      { name: "show_forecast", selector: { boolean: {} } },
    ];
  }

  _render() {
    if (!this._hass || !this._config) return;
    if (!this._form) {
      this._form = document.createElement("ha-form");
      this._form.computeLabel = (schema) => texts(this._hass).editor[schema.name] || schema.name;
      this._form.addEventListener("value-changed", (ev) => {
        ev.stopPropagation();
        const config = { ...ev.detail.value };
        Object.keys(config).forEach((key) => {
          if (config[key] === "" || config[key] === undefined) delete config[key];
        });
        this._config = config;
        this.dispatchEvent(
          new CustomEvent("config-changed", { detail: { config }, bubbles: true, composed: true }),
        );
      });
      this.appendChild(this._form);
    }
    this._form.hass = this._hass;
    this._form.data = { ...DEFAULTS, ...this._config };
    this._form.schema = this._schema();
  }
}

if (!customElements.get("meteochile-card")) {
  customElements.define("meteochile-card", MeteoChileCard);
}
if (!customElements.get("meteochile-card-editor")) {
  customElements.define("meteochile-card-editor", MeteoChileCardEditor);
}

window.customCards = window.customCards || [];
if (!window.customCards.some((card) => card.type === "meteochile-card")) {
  window.customCards.push({
    type: "meteochile-card",
    name: "MeteoChile",
    description: "Tiempo actual, momentos del día y pronóstico de MeteoChile.",
    preview: true,
    documentationURL: "https://github.com/joasssko/meteochile",
  });
}

console.info(`%c METEOCHILE-CARD %c ${CARD_VERSION} `, "color: white; background: #1F6FB2; font-weight: 700", "color: #1F6FB2");

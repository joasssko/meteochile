"""Constants for the MeteoChile integration."""
from __future__ import annotations

from datetime import timedelta
from typing import Final

DOMAIN: Final = "meteochile_cl"
ATTRIBUTION: Final = "Datos de la Dirección Meteorológica de Chile (meteochile.gob.cl)"
MANUFACTURER: Final = "Dirección Meteorológica de Chile"

# Entry types
CONF_ENTRY_TYPE: Final = "entry_type"
ENTRY_TYPE_STATION: Final = "station"
ENTRY_TYPE_CITY: Final = "city"

# Station (EMA) entries
CONF_STATION_ID: Final = "station_id"
CONF_EMAIL: Final = "email"
CONF_TOKEN: Final = "token"
CONF_SCAN_INTERVAL: Final = "scan_interval"
DEFAULT_STATION_SCAN_MINUTES: Final = 10
MIN_STATION_SCAN_MINUTES: Final = 5
MAX_STATION_SCAN_MINUTES: Final = 60

# City (forecast) entries
CONF_CITY_ID: Final = "city_id"
CONF_REGION: Final = "region"
CONF_LINKED_STATION: Final = "linked_station"
CONF_OBSERVATION_STATION: Final = "observation_station"
NO_STATION: Final = "none"

# Public files
PUBLIC_BASE: Final = "https://archivos.meteochile.gob.cl/portaldmc"
URL_FORECAST: Final = f"{PUBLIC_BASE}/meteochile/js/pronostico.js"
URL_OBSERVATIONS: Final = f"{PUBLIC_BASE}/appdata/condicionactual.js"
URL_UV: Final = f"{PUBLIC_BASE}/appdata/pronostico_radiacion_uv.js"
URL_EMA: Final = (
    "https://climatologia.meteochile.gob.cl/application/servicios/getEmaResumenDiario/{station_id}"
)

REQUEST_TIMEOUT: Final = 20
OBSERVATION_INTERVAL: Final = timedelta(minutes=10)
FORECAST_INTERVAL: Final = timedelta(minutes=30)

# The forecast and the extremes of the station API use Chilean local time.
TIME_ZONE: Final = "America/Santiago"

REGIONS: Final[dict[str, str]] = {
    "01a": "Arica y Parinacota",
    "01b": "Tarapacá",
    "02": "Antofagasta",
    "03": "Atacama",
    "04": "Coquimbo",
    "05": "Valparaíso",
    "05m": "Metropolitana",
    "06": "O'Higgins",
    "07": "Maule",
    "08a": "Ñuble",
    "08b": "Biobío",
    "09": "La Araucanía",
    "10a": "Los Ríos",
    "10b": "Los Lagos",
    "11": "Aysén",
    "12": "Magallanes",
    "ip": "Isla de Pascua",
    "jf": "Juan Fernández",
    "an": "Antártica",
}

# Stations published in condicionactual.js (hourly observations, no token).
OBSERVATION_STATIONS: Final[dict[str, str]] = {
    "SCAR": "Arica (Chacalluta)",
    "SCDA": "Iquique (Diego Aracena)",
    "SCCF": "Calama (El Loa)",
    "SCFA": "Antofagasta (Cerro Moreno)",
    "SCAT": "Caldera (Desierto de Atacama)",
    "SCSE": "La Serena (La Florida)",
    "SCVM": "Viña del Mar (Torquemada)",
    "SCRD": "Viña del Mar (Rodelillo)",
    "SCSN": "Santo Domingo",
    "SCEL": "Santiago (Pudahuel)",
    "SCTB": "Santiago (Tobalaba)",
    "SCQN": "Santiago (Quinta Normal)",
    "SCRG": "Rancagua",
    "SCIC": "Curicó",
    "SCCH": "Chillán",
    "SCIE": "Concepción (Carriel Sur)",
    "SCGE": "Los Ángeles",
    "SCQP": "Temuco",
    "SCVD": "Valdivia (Pichoy)",
    "SCJO": "Osorno",
    "SCTE": "Puerto Montt (El Tepual)",
    "SCON": "Quellón",
    "SCTN": "Chaitén",
    "SCFT": "Futaleufú",
    "SCMK": "Melinka",
    "SCAS": "Puerto Aysén",
    "SCCY": "Coyhaique",
    "SCBA": "Balmaceda",
    "SCCC": "Chile Chico",
    "SCHR": "Cochrane",
    "SCNT": "Puerto Natales",
    "SCCI": "Punta Arenas",
    "SCFM": "Porvenir",
    "SCGZ": "Puerto Williams",
    "SCIP": "Isla de Pascua (Mataveri)",
    "SCIR": "Juan Fernández",
    "SCRM": "Antártica (Teniente Marsh)",
}

# Suggested observation station for a forecast city: city first, then region.
SUGGESTED_STATION_BY_CITY: Final[dict[str, str]] = {
    "iquique": "SCDA",
    "calama": "SCCF",
    "antofagasta": "SCFA",
    "caldera": "SCAT",
    "copiapo": "SCAT",
    "vdelmar": "SCVM",
    "valpo": "SCRD",
    "snantonio": "SCSN",
    "algarrobo": "SCSN",
    "colina": "SCEL",
    "stgop": "SCEL",
    "stgoo": "SCTB",
    "angeles": "SCGE",
    "osorno": "SCJO",
    "quellon": "SCON",
    "chaiten": "SCTN",
    "futaleufu": "SCFT",
    "melinka": "SCMK",
    "aysen": "SCAS",
    "balmaceda": "SCBA",
    "chchico": "SCCC",
    "cochrane": "SCHR",
    "natales": "SCNT",
    "porvenir": "SCFM",
    "pwilliams": "SCGZ",
}
SUGGESTED_STATION_BY_REGION: Final[dict[str, str]] = {
    "01a": "SCAR",
    "01b": "SCDA",
    "02": "SCFA",
    "03": "SCAT",
    "04": "SCSE",
    "05": "SCRD",
    "05m": "SCQN",
    "06": "SCRG",
    "07": "SCIC",
    "08a": "SCCH",
    "08b": "SCIE",
    "09": "SCQP",
    "10a": "SCVD",
    "10b": "SCTE",
    "11": "SCCY",
    "12": "SCCI",
    "ip": "SCIP",
    "jf": "SCIR",
    "an": "SCRM",
}

FALLBACK_CITIES: Final[dict[str, str]] = {
    "visviri": "Visviri",
    "arica": "Arica",
    "putre": "Putre",
    "colchane": "Colchane",
    "iquique": "Iquique",
    "pica": "Pica",
    "ollague": "Ollagüe",
    "tocopilla": "Tocopilla",
    "calama": "Calama",
    "snpedro": "San Pedro",
    "mejillones": "Mejillones",
    "antofagasta": "Antofagasta",
    "taltal": "Taltal",
    "salvador": "El Salvador",
    "chanaral": "Chañaral",
    "caldera": "Caldera",
    "copiapo": "Copiapó",
    "huasco": "Huasco",
    "freirina": "Freirina",
    "vallenar": "Vallenar",
    "serena": "La Serena/Coquimbo",
    "tololo": "El Tololo",
    "vicuna": "Vicuña",
    "ovalle": "Ovalle",
    "combarbala": "Combarbalá",
    "illapel": "Illapel",
    "vilos": "Los Vilos",
    "ligua": "La Ligua",
    "papudo": "Papudo/Zapallar",
    "snfelipe": "San Felipe",
    "andes": "Los Andes",
    "calera": "La Calera/Quillota",
    "vdelmar": "Viña del Mar",
    "valpo": "Valparaíso",
    "olmue": "Villa Alemana/Quilpué",
    "casablanca": "Casablanca",
    "algarrobo": "Algarrobo",
    "snantonio": "San Antonio/Cartagena",
    "snantonioi": "San Antonio Interior",
    "colina": "Colina",
    "stgoc": "Santiago Sector Centro",
    "stgon": "Santiago Sector Norte",
    "stgoo": "Santiago Sector Oriente",
    "stgos": "Santiago Sector Sur",
    "stgop": "Santiago Sector Poniente",
    "curacavi": "Curacaví",
    "melipilla": "Melipilla",
    "snjosemaipo": "San José de Maipo",
    "pichilemu": "Pichilemu",
    "rancagua": "Rancagua",
    "rengo": "Rengo",
    "snfernando": "San Fernando",
    "stacruz": "Santa Cruz",
    "curico": "Curicó",
    "molina": "Molina",
    "constitucion": "Constitución",
    "talca": "Talca",
    "linares": "Linares",
    "cauquenes": "Cauquenes",
    "parral": "Parral",
    "cobquecura": "Cobquecura",
    "sancarlos": "San Carlos",
    "chillan": "Chillán",
    "concepcion": "Concepción",
    "talcahuano": "Talcahuano",
    "lota": "Lota",
    "lebu": "Lebu",
    "angeles": "Los Ángeles",
    "angol": "Angol",
    "temuco": "Temuco",
    "psaavedra": "Puerto Saavedra",
    "villarica": "Villarrica/Pucón",
    "panguipulli": "Panguipulli",
    "valdivia": "Valdivia",
    "riobueno": "Río Bueno",
    "union": "La Unión",
    "ranco": "Lago Ranco",
    "osorno": "Osorno",
    "pmontt": "Puerto Montt",
    "cochamo": "Cochamó",
    "ancud": "Ancud",
    "castro": "Castro",
    "chaiten": "Chaitén",
    "quellon": "Quellón",
    "futaleufu": "Futaleufú",
    "melinka": "Melinka",
    "lagoverde": "Lago Verde",
    "aysen": "Puerto Aysén",
    "cisnes": "Puerto Cisnes",
    "coyhaique": "Coyhaique",
    "balmaceda": "Balmaceda",
    "pibanez": "Puerto Ingeniero Ibáñez",
    "chchico": "Chile Chico",
    "cochrane": "Cochrane",
    "tortel": "Caleta Tortel",
    "ohiggins": "Villa O'Higgins",
    "torres": "Torres del Paine",
    "natales": "Puerto Natales",
    "parenas": "Punta Arenas",
    "porvenir": "Porvenir",
    "pwilliams": "Puerto Williams",
    "rapanui": "Isla de Pascua",
    "jfernandez": "Archipiélago Juan Fernández",
    "antartica": "Península Antártica",
}

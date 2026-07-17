"""
th_calculator.py - Taksi Helsinki hinta-arviolaskuri
Lahde: taksihelsinki.fi (virallinen 2026-hinnasto, haettu 6.7.2026)
"""
from datetime import datetime, time
from zoneinfo import ZoneInfo

HELSINKI_TZ = ZoneInfo("Europe/Helsinki")

# Suomen arkipyhat 2026 (kiintea + laskettava, tarkistettu manuaalisesti)
PYHAPAIVAT_2026 = {
    (1, 1), (1, 6), (4, 3), (4, 5), (4, 6), (5, 1), (5, 14),
    (5, 24), (6, 19), (6, 20), (11, 7), (12, 6), (12, 24),
    (12, 25), (12, 26),
}

TARIFFIT = {
    "paiva": {
        "nimi": "Ma-La 06:00-18:00",
        "aloitus": 5.70, "km": 1.14, "min": 1.14, "minimi": 14.40,
    },
    "korotettu": {
        "nimi": "Su/pyha tai yo 18:00-06:00",
        "aloitus": 8.00, "km": 1.30, "min": 1.14, "minimi": 14.40,
    },
    "ryhma": {
        "nimi": "5-8 hlo, joka paiva 00-24",
        "aloitus": 8.30, "km": 1.97, "min": 1.19, "minimi": 20.00,
    },
}

ENNAKKOTILAUSMAKSU = 7.60


def _on_pyhapaiva(pvm):
    return (pvm.month, pvm.day) in PYHAPAIVAT_2026


def _valitse_taksa(start_time, passenger_count):
    if passenger_count is not None and passenger_count >= 5:
        return "ryhma"

    if start_time is None:
        start_time = datetime.now(HELSINKI_TZ)

    viikonpaiva = start_time.weekday()  # 0=ma ... 6=su
    kello = start_time.time()
    on_yo = kello >= time(18, 0) or kello < time(6, 0)
    on_su = viikonpaiva == 6
    on_pyha = _on_pyhapaiva(start_time.date())

    if on_yo or on_su or on_pyha:
        return "korotettu"
    return "paiva"


def th_calculate_price(distance_km, duration_min, passenger_count=1,
                        start_time=None, ennakkotilaus=False, **kwargs):
    """
    Laskee Taksi Helsinki -hinta-arvion.

    Args:
        distance_km: ajomatka kilometreina
        duration_min: ajoaika minuutteina
        passenger_count: matkustajamaara (1-8), oletus 1
        start_time: ISO-aikaleima (str) tai None (kayttaa nykyhetkea)
        ennakkotilaus: True jos tilaus tehty >=15 min etukateen

    Returns:
        dict: hinta-arvio breakdownilla
    """
    if isinstance(start_time, str):
        start_time = datetime.fromisoformat(start_time)
        if start_time.tzinfo is None:
            start_time = start_time.replace(tzinfo=HELSINKI_TZ)

    taksa_avain = _valitse_taksa(start_time, passenger_count)
    taksa = TARIFFIT[taksa_avain]

    hinta = taksa["aloitus"] + distance_km * taksa["km"] + duration_min * taksa["min"]
    if ennakkotilaus:
        hinta += ENNAKKOTILAUSMAKSU
    hinta = max(hinta, taksa["minimi"])

    return {
        "hinta_arvio_eur": round(hinta, 2),
        "taksaluokka": taksa_avain,
        "taksan_nimi": taksa["nimi"],
        "breakdown": {
            "aloitusmaksu": taksa["aloitus"],
            "km_osuus": round(distance_km * taksa["km"], 2),
            "min_osuus": round(duration_min * taksa["min"], 2),
            "ennakkotilausmaksu": ENNAKKOTILAUSMAKSU if ennakkotilaus else 0,
            "minimihinta": taksa["minimi"],
        },
        "disclaimer": "Hinta-arvio, ei sitova. Perustuu taksihelsinki.fi 2026-hinnastoon.",
        "lahde": "https://taksihelsinki.fi/en/book-a-taxi/taxi-fares/",
    }


TOOLS = [
    {
        "name":        "th_calculate_price",
        "description": (
            "Laskee Taksi Helsinki -hinta-arvion kyydille annetulla matkalla (km) ja "
            "kestolla (min). Kayta aina kun kayttaja kysyy paljonko taksimatka maksaa, "
            "hinta-arviota, tariffia tai kyydin hintaa."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "distance_km":      {"type": "number",  "description": "Ajomatka kilometreina"},
                "duration_min":     {"type": "number",  "description": "Ajoaika minuutteina"},
                "passenger_count":  {"type": "integer", "default": 1, "description": "Matkustajamaara 1-8"},
                "start_time":       {"type": "string",  "description": "ISO-aikaleima, esim 2026-07-06T14:00:00. Jos tyhja, kaytetaan nykyhetkea."},
                "ennakkotilaus":    {"type": "boolean", "default": False, "description": "True jos tilaus tehty vahintaan 15 min etukateen"},
            },
            "required": ["distance_km", "duration_min"],
        },
        "function": th_calculate_price,
    },
]


from tools.registry import registry

TH_CALCULATOR_SCHEMA = {
    "description": (
        "Laskee Taksi Helsinki -hinta-arvion kyydille annetulla matkalla (km) ja "
        "kestolla (min). Kayta aina kun kayttaja kysyy paljonko taksimatka maksaa, "
        "hinta-arviota, tariffia tai kyydin hintaa."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "distance_km":      {"type": "number",  "description": "Ajomatka kilometreina"},
            "duration_min":     {"type": "number",  "description": "Ajoaika minuutteina"},
            "passenger_count":  {"type": "integer", "default": 1, "description": "Matkustajamaara 1-8"},
            "start_time":       {"type": "string",  "description": "ISO-aikaleima, esim 2026-07-06T14:00:00. Jos tyhja, kaytetaan nykyhetkea."},
            "ennakkotilaus":    {"type": "boolean", "default": False, "description": "True jos tilaus tehty vahintaan 15 min etukateen"},
        },
        "required": ["distance_km", "duration_min"],
    },
}


def _th_calculate_price_handler(**kwargs):
    """Wrapper joka ottaa Hermesin parametrit vastaan ja kutsuu th_calculate_price:a."""
    # Poimi vain ne parametrit jotka th_calculate_price haluaa
    params = {}
    for key in ['distance_km', 'duration_min', 'passenger_count', 'start_time', 'ennakkotilaus']:
        if key in kwargs:
            params[key] = kwargs[key]
    return th_calculate_price(**params)


registry.register(
    name="th_calculate_price",
    toolset="th_calculator",
    schema=TH_CALCULATOR_SCHEMA,
    handler=_th_calculate_price_handler,
    emoji="🚕",
)


if __name__ == "__main__":
    # Pikatesti: paiva vs. yo
    import json
    paiva = th_calculate_price(10, 20, start_time="2026-07-06T14:00:00")
    yo = th_calculate_price(10, 20, start_time="2026-07-06T23:00:00")
    print("PAIVA:", json.dumps(paiva, ensure_ascii=False, indent=2))
    print("YO:", json.dumps(yo, ensure_ascii=False, indent=2))

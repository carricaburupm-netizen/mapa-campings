"""Baja de OpenStreetMap los campings, estaciones de servicio y lugares con wifi
de la provincia de Buenos Aires y los guarda en lugares.js.

Uso: python3 herramientas/importar.py
"""
import json
import math
import re
import sys
import time
import unicodedata
import urllib.parse
import urllib.request

SERVIDORES = [
    "https://overpass-api.de/api/interpreter",
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
]
CONSULTA = """[out:json][timeout:90];
area["ISO3166-2"="AR-B"]->.a;
(
  nwr["tourism"~"^(camp_site|caravan_site)$"](area.a);
  nwr["amenity"="fuel"](area.a);
  nwr["internet_access"~"^(wlan|yes)$"](area.a);
  node["place"~"^(city|town|village)$"](area.a);
);
out center tags;"""

# Puntos marcados como camping que por el nombre son otra cosa (lotes de campo, comercios).
NO_SON_CAMPINGS = re.compile(
    r"^(rapipago|mazza|indexa|heathy|syf|santa rica|la juanita|la diosma|la alianza|san juan"
    r"|física de roble|el desafío|índigo star|muegano|finca azul|santa maría|rocío del sur"
    r"|marcal 1|santa celestina.*|la horqueta.*|don ramon.*|puente canesa|sauces|camli)$",
    re.IGNORECASE,
)
NO_ES_PARA_VIAJEROS = {"private", "no"}
TIPOS = {"node": "n", "way": "w", "relation": "r"}


def bajar():
    datos = urllib.parse.urlencode({"data": CONSULTA}).encode()
    # Los servidores son gratuitos y a veces están llenos: se insiste, esperando cada vez más.
    for vuelta, url in enumerate(SERVIDORES * 3):
        time.sleep(5 * (vuelta // len(SERVIDORES)))
        try:
            pedido = urllib.request.Request(url, datos, {"User-Agent": "mapa-campings/1.0"})
            with urllib.request.urlopen(pedido, timeout=100) as r:
                respuesta = json.load(r)
            if respuesta["elements"] and "remark" not in respuesta:
                return respuesta
            print("Respuesta incompleta de", url, file=sys.stderr)
        except (OSError, ValueError) as error:
            print("No respondió", url, error, file=sys.stderr)
    sys.exit("Ningún servidor respondió. Probá de nuevo más tarde.")


def primero(t, *claves):
    return next((t[k].strip() for k in claves if t.get(k, "").strip()), None)


def si_no(t, *claves):
    """True, False o None (nadie lo cargó)."""
    for k in claves:
        v = t.get(k, "").lower()
        if v == "no" or v == "none":
            return False
        if v:
            return True
    return None


def web(t):
    u = primero(t, "website", "contact:website", "url")
    if not u:
        return None
    if not re.match(r"https?://", u):
        u = "https://" + u
    return u


def base(e):
    t = e["tags"]
    centro = e.get("center", e)
    calle = primero(t, "addr:street")
    direccion = " ".join(x for x in [calle, t.get("addr:housenumber") if calle else None] if x)
    ciudad = primero(t, "addr:city")
    p = {
        "id": TIPOS[e["type"]] + str(e["id"]),
        "lat": round(centro["lat"], 5),
        "lon": round(centro["lon"], 5),
        "nombre": primero(t, "name", "brand", "operator"),
        "direccion": ", ".join(x for x in [direccion, ciudad] if x) or None,
        "telefono": primero(t, "phone", "contact:phone", "contact:mobile", "mobile", "contact:whatsapp"),
        "web": web(t),
        "horario": primero(t, "opening_hours"),
    }
    return p


def limpio(p):
    return {k: v for k, v in p.items() if v is not None}


def camping(e):
    t = e["tags"]
    p = base(e)
    ducha = t.get("shower", "").lower()
    p.update(
        agua=si_no(t, "drinking_water"),
        banos=si_no(t, "toilets"),
        ducha=True if ducha == "hot" else False if ducha == "no" else None,
        fuego=si_no(t, "bbq", "openfire", "fireplace"),
        luz=si_no(t, "power_supply", "electricity"),
        mascotas=si_no(t, "dog", "pets"),
        motorhome=True if t["tourism"] == "caravan_site" else si_no(t, "motorhome", "caravans"),
        carpa=si_no(t, "tents"),
        wifi={"wlan": True, "yes": True, "no": False}.get(t.get("internet_access")),
        pileta=si_no(t, "swimming_pool"),
        pago=si_no(t, "fee"),
        operador=primero(t, "operator"),
    )
    return limpio(p)


def estacion(e):
    t = e["tags"]
    p = base(e)
    p.update(
        marca=primero(t, "brand"),
        nafta=si_no(t, "fuel:octane_95", "fuel:octane_98"),
        gasoil=si_no(t, "fuel:diesel"),
        gnc=si_no(t, "fuel:cng"),
        banos=si_no(t, "toilets"),
        ducha=si_no(t, "shower"),
        wifi={"wlan": True, "yes": True, "no": False}.get(t.get("internet_access")),
        tienda=True if t.get("shop") == "convenience" else None,
    )
    if p["marca"] == p["nombre"]:
        p["marca"] = None
    return limpio(p)


RUBROS = {
    "cafe": "Café", "restaurant": "Restaurante", "fast_food": "Comida rápida", "bar": "Bar",
    "pub": "Bar", "ice_cream": "Heladería", "library": "Biblioteca", "hotel": "Hotel",
    "hostel": "Hostel", "guest_house": "Hospedaje", "motel": "Motel", 
    "chalet": "Cabaña", "bus_station": "Terminal de ómnibus", 
    "university": "Universidad", "townhall": "Municipio", "community_centre": "Centro comunitario",
    "coworking_space": "Coworking", "park": "Parque", "supermarket": "Supermercado",
    "internet_cafe": "Cíber",
}


def conwifi(e):
    t = e["tags"]
    p = base(e)
    rubro = next((RUBROS[t[k]] for k in ("amenity", "tourism", "leisure", "shop") if t.get(k) in RUBROS), None)
    gratis = t.get("internet_access:fee", "").lower()
    p.update(
        rubro=rubro,
        gratis=True if gratis == "no" else "clientes" if gratis == "customers" else False if gratis == "yes" else None,
    )
    return limpio(p)


# Sin rubro, solo se muestran los que por el nombre le sirven a alguien de viaje.
SIRVE_VIAJERO = re.compile(r"wi-?fi|turis|cultural|aeropuerto|terminal|parque|club|caba[ñn]a|apart|quiosco|kiosco|panader|cervecer|ciber|teatro|museo", re.IGNORECASE)


def poner_cercania(lugares, pueblos):
    """Agrega "cerca": la localidad más próxima, para los que no tienen dirección con ciudad."""
    for p in lugares:
        def km(q):
            dx = (p["lon"] - q[2]) * math.cos(math.radians(p["lat"]))
            return math.hypot(p["lat"] - q[1], dx) * 111.2
        pueblo = min(pueblos, key=km)
        p["cerca"] = pueblo[0]


def clave(nombre):
    plano = unicodedata.normalize("NFD", nombre.lower())
    return re.sub(r"[^a-z0-9]", "", plano)


def sin_repetidos(lista, distancia):
    """Un mismo lugar puede estar marcado como punto y como contorno: queda el que tiene más datos."""
    quedan = []
    for p in sorted(lista, key=len, reverse=True):
        repetido = any(
            clave(p.get("nombre", "")) == clave(q.get("nombre", ""))
            and abs(p["lat"] - q["lat"]) < distancia
            and abs(p["lon"] - q["lon"]) < distancia
            for q in quedan
        )
        if not repetido:
            quedan.append(p)
    return sorted(quedan, key=lambda p: (p["lat"], p["lon"]))


def main():
    respuesta = bajar()
    campings, estaciones, wifi, pueblos = [], [], [], []
    for e in respuesta["elements"]:
        t = e["tags"]
        if "place" in t:
            if t.get("name"):
                pueblos.append((t["name"], e["lat"], e["lon"]))
            continue
        if t.get("access") in NO_ES_PARA_VIAJEROS or any(k in t for k in ("disused", "abandoned")):
            continue
        if t.get("tourism") in ("camp_site", "caravan_site"):
            if not NO_SON_CAMPINGS.match(t.get("name", "").strip()):
                campings.append(camping(e))
        elif t.get("amenity") == "fuel":
            estaciones.append(estacion(e))
        elif t.get("name") and "contraseña" not in t["name"].lower():
            p = conwifi(e)
            if "rubro" in p or SIRVE_VIAJERO.search(p["nombre"]):
                wifi.append(p)
    salida = {
        "fecha": respuesta["osm3s"]["timestamp_osm_base"][:10],
        "campings": sin_repetidos(campings, 0.01),
        "estaciones": sin_repetidos(estaciones, 0.0005),
        "wifi": sin_repetidos(wifi, 0.0005),
    }
    # Teléfonos encontrados en la web, para los campings que en OpenStreetMap no lo tienen.
    with open("herramientas/telefonos.json", encoding="utf-8") as f:
        telefonos = json.load(f)
    for p in salida["campings"]:
        if "telefono" not in p:
            p.update(telefonos.get(p["id"], {}))
    for k in ("campings", "estaciones", "wifi"):
        poner_cercania(salida[k], pueblos)
    with open("lugares.js", "w", encoding="utf-8") as f:
        partes = [f'"fecha": {json.dumps(salida["fecha"])}']
        for k in ("campings", "estaciones", "wifi"):
            filas = ",\n".join(json.dumps(p, ensure_ascii=False, separators=(",", ":")) for p in salida[k])
            partes.append(f'"{k}": [\n{filas}\n]')
        f.write("// Datos de OpenStreetMap (licencia ODbL). Este archivo lo genera herramientas/importar.py: no hace falta tocarlo.\n")
        f.write("const LUGARES = {\n" + ",\n".join(partes) + "\n};\n")
    print({k: len(v) for k, v in salida.items() if k != "fecha"}, salida["fecha"])


if __name__ == "__main__":
    main()

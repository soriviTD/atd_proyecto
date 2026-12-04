import requests
import re
import json
from tienda.formateo_precio import precio_en_centimos

NOMBRE = 'Instant Gaming'
TIPOS = {'videojuego', 'dlc', 'moneda', 'otros'}
PLATAFORMAS = {'pc', 'ps', 'xbox', 'nintendo'}

# ---------------- Uso de IA (Claude)-----------------------------------------------------
# Nombres de monedas virtuales que suelen aparecer en los títulos
PATRON_MONEDAS = r'\b(v[- ]?bucks?|pavos|points|puntos|coins|minecoins|monedas|gemas|gems|robux)\b'

# Palabras que indican tarjetas regalo o suscripciones
PATRON_OTROS = r'\b(tarjeta|tarjetas|gift ?card|giftcard|wallet|saldo|recarga|suscripci[oó]n|subscription|membres[ií]a|membership|game pass|ps plus|playstation plus|switch online|ea play)\b'
# ----------------------------------------------------------------------------------------


def buscar(termino: str, tipos: tuple, plataformas: tuple) -> list:

    # Traducir -> 'Plataforma Instant Gaming': 'Plataforma de la interfaz'
    plataformas_ig = {'PC': 'pc', 'Mac': 'pc', 'Linux': 'pc', 'Switch': 'nintendo', 'Switch 2': 'nintendo',
                      'PlayStation 4': 'ps', 'PlayStation 5': 'ps', 'XBOX One': 'xbox', 'XBOX Series X|S': 'xbox'}

    # Conservar de la búsqueda del usuario únicamente los tipos que ofrece Instant Gaming
    tipos_ig = [t for t in tipos if t in TIPOS]

    if not tipos_ig:
        return []  # No se ofrecen los tipos que busca el usuario

    # Uso de headers para simular ser Google Chrome ejecutado desde Windows
    # ---------------- Uso de IA (Claude) ----------------------------------
    cabecera = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept-Language": "es-ES,es;q=0.9,en;q=0.8",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
        "Sec-Ch-Ua": '"Not_A Brand";v="8", "Chromium";v="120", "Google Chrome";v="120"',
        "Sec-Ch-Ua-Mobile": "?0",
        "Sec-Ch-Ua-Platform": '"Windows"',
        "Upgrade-Insecure-Requests": "1"
    }
    # ---------------------------------------------------------------------

    url = 'https://www.instant-gaming.com/es/busquedas/'

    try:
        respuesta = requests.get(
            url, params={'query': termino}, headers=cabecera, timeout=10)
        if respuesta.status_code != 200:
            return []

        patron_busqueda = r'\s*window\.searchResults\s*=\s*(\{.*\});'
        busqueda = re.search(patron_busqueda, respuesta.text)

        if busqueda is None:
            # No se encontró la variable JavaScript en el documento
            return []

        # Convertir el contenido a objetos nativos de Python (listas y diccionarios)
        datos = json.loads(busqueda.group(1))
        lista_productos = datos.get('hits')

        if not isinstance(lista_productos, list):
            return []

        # Lista para devolver los productos de Instant Gaming que encajan con la búsqueda del usuario.
        articulos = []

        for p in lista_productos:
            try:
                if p['has_stock'] == 0:
                    continue
                titulo = p['name']

                #  --- Descubrir qué tipo de producto es ---
                # Instant Gaming marca muchas monedas y tarjetas regalo como DLC (is_dlc = 1 y
                # is_prepaid = 0), por eso primero se busca en el título qué tipo de producto es
                if re.search(PATRON_MONEDAS, titulo.lower()):
                    tipo = 'moneda'
                elif re.search(PATRON_OTROS, titulo.lower()) or p['is_prepaid'] == 1 or p['is_subscription'] == 1:
                    tipo = 'otros'
                elif p['is_dlc'] == 1:
                    tipo = 'dlc'
                else:
                    tipo = 'videojuego'

                if tipo not in tipos_ig:
                    continue  # Saltar al siguiente producto

                precio = precio_en_centimos(p['price_eur'])
                plataforma = None

                for nombre in p['platform_names']:
                    plataforma_traducida = plataformas_ig.get(nombre)
                    if plataforma_traducida in plataformas:
                        plataforma = plataforma_traducida
                        break

                if plataforma is None or precio is None:
                    continue

                articulos.append({'titulo': titulo, 'tipo': tipo, 'precio': precio,
                                 'tienda': NOMBRE, 'plataforma': plataforma})

            except (KeyError, ValueError, TypeError):
                continue

        return articulos

    except (requests.RequestException, ValueError):
        # La página no se obtuvo en el tiempo establecido o no se capturaron adecuadamente los datos
        return []

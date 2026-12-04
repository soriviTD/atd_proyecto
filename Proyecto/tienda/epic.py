# =====================================================================
#
#   ChatGPT:Ayudó con la Configuración de Chrome (abrir_chrome), control de
#    carga (abrir_pagina)
#   y la búsqueda del contenedor de cada tarjeta para obtener su precio.
#
#   Claude:  mejora de la búsqueda y limpieza de resultados
#       incorrectos y la función buscar(), así como
#       el formato de su resultado para integrarlo en el árbol binario
#       (BSTPrecio).
#
#   Cada bloque está señalado con un comentario "USO DE IA" en su sitio.
# =====================================================================

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
from urllib.parse import quote
from decimal import Decimal
import re
import unicodedata


NOMBRE = 'Epic Games'
TIPOS = {'videojuego', 'dlc'}
PLATAFORMAS = {'pc'}

VER_NAVEGADOR = False
# ----------------------- USO DE IA ------------------------------
# ChatGPT ayudó a mejorar la detección y conversión
# de los precios.
# ----------------------------------------------------------------


def convertir_precio(texto):

    if 'gratis' in texto.lower():
        return 0

    coincidencia = re.search(
        r'(\d[\d.,]*)\s*€|€\s*(\d[\d.,]*)',
        texto
    )

    if coincidencia is None:
        return None

    precio_texto = coincidencia.group(1) or coincidencia.group(2)

    if ',' in precio_texto:
        precio_texto = precio_texto.replace('.', '')
        precio_texto = precio_texto.replace(',', '.')

    try:
        # Redondea el precio a céntimos.
        return round(Decimal(precio_texto) * 100)

    except Exception:
        return None


# ----------------------- USO DE IA (Claude) --------------------
# Claude ayudó a la limpieza de resultados incorrectos: normaliza el texto
# para poder comparar el término buscado con los
# títulos que devuelve Epic.
# ---------------------------------------------------------------


def normalizar_texto(texto):

    texto = unicodedata.normalize('NFD', texto.lower())
    texto = ''.join(c for c in texto if unicodedata.category(c) != 'Mn')
    texto = re.sub(r'[^a-z0-9]+', ' ', texto)
    return ' '.join(texto.split())


# ----------------------- USO DE IA (ChatGPT) -------------------------------------
# Reduce algunos problemas relacionados con la automatización mediante Selenium.
# ---------------------------------------------------------------------------------

def abrir_chrome():

    opciones = webdriver.ChromeOptions()

    if not VER_NAVEGADOR:
        opciones.add_argument('--headless=new')

    opciones.add_argument('--window-size=1920,1080')
    opciones.add_argument('--lang=es-ES')
    opciones.add_argument('--disable-notifications')

    opciones.add_experimental_option(
        'prefs',
        {'intl.accept_languages': 'es-ES,es'}
    )

    opciones.add_argument(
        '--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
        'AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
    )

    opciones.add_argument('--disable-blink-features=AutomationControlled')
    opciones.add_argument('--log-level=3')

    opciones.add_experimental_option(
        'excludeSwitches',
        ['enable-automation', 'enable-logging']
    )

    driver = webdriver.Chrome(options=opciones)
    driver.set_page_load_timeout(20)

    return driver


# ----------------------- USO DE IA (ChatGPT) --------------------
# Chatgpt ayudó a controlar los tiempos de carga y detener la página si supera
# el límite establecido para evitar esperas innecesarias.
# ----------------------------------------------------------------
def abrir_pagina(driver, url):

    try:
        driver.get(url)

    except TimeoutException:
        try:
            driver.execute_script('window.stop();')
        except Exception:
            pass


def cerrar_chrome(driver):

    if driver is not None:

        try:
            driver.quit()

        except Exception:
            pass


# ----------------------- USO DE IA (Claude) ---------------------------------
# Función buscar(): estructura general y formato de salida. Devuelve una lista
# de diccionarios con las claves obligatorias (titulo, tipo, precio, tienda,
# plataforma) y el precio como entero en céntimos, que es lo que se necesita
# para validar los resultados y construir el árbol BSTPrecio.
# ----------------------------------------------------------------------------
def buscar(busqueda, tipos, plataformas):
    '''
    Busca en la Epic Games Store y devuelve una LISTA de diccionarios
    con las claves {'titulo', 'tipo', 'precio', 'tienda', 'plataforma'}.
    Devuelve [] si Epic no vende lo pedido o si algo falla.
    '''

    resultados = []
    juegos = []
    driver = None

    # Epic solo vende para PC y ciertos tipos de artículo.
    if 'pc' not in plataformas or not any(t in TIPOS for t in tipos):
        return resultados

    busqueda_url = quote(busqueda)

    url = (
        'https://store.epicgames.com/es-ES/browse'
        '?count=30&sortBy=relevancy&sortDir=DESC'
        '&start=0&q=' + busqueda_url
    )

    try:

        driver = abrir_chrome()

        abrir_pagina(driver, url)

        WebDriverWait(driver, 20).until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, 'a[href*="/p/"]')
            )
        )

        juegos = driver.find_elements(
            By.CSS_SELECTOR, 'a[href*="/p/"]'
        )

        vistos = []

        # ----------------------- USO DE IA (Claude) ----------------
        # Palabras del término de búsqueda (sin tildes ni símbolos).
        # Epic devuelve resultados aproximados, así que luego se
        # comprueba que cada título las contenga.
        # -----------------------------------------------------------
        palabras_busqueda = normalizar_texto(busqueda).split()

        # ----------------------- USO DE IA (ChatGPT) ------------
        # Chatgpt ayudó a buscar el contenedor del producto para obtener también
        # su precio y evita perder resultados si una tarjeta falla.
        # --------------------------------------------------------
        for juego in juegos:

            try:
                elemento = juego
                texto = ''

                # Subir por los elementos padre hasta encontrar
                # el contenedor que incluye el precio.
                for nivel in range(6):

                    texto = elemento.text.strip()

                    if '€' in texto or 'gratis' in texto.lower():
                        break

                    elemento = elemento.find_element(By.XPATH, '..')

                if not texto:
                    continue

            except Exception:
                continue

            lineas = [
                linea.strip()
                for linea in texto.split('\n')
                if linea.strip()
            ]

            if not lineas:
                continue

            nombre = ''

            etiquetas = [
                'juego', 'juegos', 'juego base',
                'dlc', 'complemento', 'complementos',
                'oferta', 'contenido adicional',
                'edición', 'edicion'
            ]

            for linea in lineas:

                linea_minuscula = linea.lower()

                if linea_minuscula in etiquetas:
                    continue

                if '%' in linea:
                    continue

                if '€' in linea or 'gratis' in linea_minuscula:
                    continue

                if linea_minuscula in ['epic games', 'ver más']:
                    continue

                nombre = linea
                break

            if not nombre:
                continue

            if nombre.lower() in vistos:
                continue

            # ----------------------- USO DE IA (Claude) -----------------------
            # Limpieza de resultados incorrectos: Epic devuelve resultados
            # aproximados, así que solo se aceptan los títulos que contienen
            # todas las palabras buscadas.
            # -------------------------------------------------------------------
            titulo_normalizado = normalizar_texto(nombre)

            if palabras_busqueda and not all(
                    p in titulo_normalizado for p in palabras_busqueda):
                continue

            # Clasificar el producto.
            tipo_articulo = 'videojuego'

            texto_completo = texto.lower()

            if (
                'dlc' in texto_completo
                or 'complemento' in texto_completo
                or 'contenido adicional' in texto_completo
            ):
                tipo_articulo = 'dlc'

            if 'soundtrack' in nombre.lower() or 'banda sonora' in nombre.lower():
                tipo_articulo = 'dlc'

            if tipo_articulo not in tipos:
                continue

            # Buscar el precio.
            precio = None

            for linea in reversed(lineas):

                precio_encontrado = convertir_precio(linea)

                if precio_encontrado is not None:
                    precio = precio_encontrado
                    break

            if precio is None:
                continue

            articulo = {
                'titulo': nombre,
                'tipo': tipo_articulo,
                'precio': precio,
                'tienda': NOMBRE,
                'plataforma': 'pc'
            }

            resultados.append(articulo)
            vistos.append(nombre.lower())

    except Exception as error:
        pass

    finally:
        cerrar_chrome(driver)

    return resultados

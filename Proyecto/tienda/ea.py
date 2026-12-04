
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.common.exceptions import TimeoutException
from urllib.parse import quote
from decimal import Decimal, ROUND_HALF_UP, InvalidOperation
from urllib.request import urlopen
import xml.etree.ElementTree as ET
import ssl
import certifi
import re
import unicodedata


# ----------------------- USO DE IA ------------------------------
# ChatGPT se ha utilizado para mejorar la automatización del código
# y optimizar la búsqueda y extracción de información de las tiendas.
#
# Claude se ha utilizado para facilitar la integración de este módulo
# de tienda en el árbol binario del proyecto (proyecto.py).
# ----------------------------------------------------------------

NOMBRE = 'EA'
TIPOS = {'videojuego', 'dlc', 'moneda'}
PLATAFORMAS = {'pc'}
CATEGORIAS = {
    'JUEGOS BASE': 'videojuego',
    'COMPLEMENTOS': 'dlc',
    'MONEDA': 'moneda',
    'EXPANSIONES': 'dlc'
}

_cambio_usd = None


# ----------------------- USO DE IA ------------------------------
# ChatGPT ayudó a mejorar la consulta y el almacenamiento
# del tipo de cambio del BCE.
# ----------------------------------------------------------------
def obtener_tipo_cambio():
    """
    Obtiene el cambio diario del BCE.
    Devuelve cuántos dólares equivalen a un euro.
    """
    global _cambio_usd

    if _cambio_usd is not None:
        return _cambio_usd

    url = 'https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml'

    contexto = ssl.create_default_context(cafile=certifi.where())

    with urlopen(url, timeout=5, context=contexto) as respuesta:
        arbol = ET.parse(respuesta)

    for elemento in arbol.iter():

        if elemento.attrib.get('currency') == 'USD':

            _cambio_usd = Decimal(elemento.attrib['rate'])
            return _cambio_usd

    raise Exception('No se ha encontrado el cambio USD en el BCE')


# ----------------------- USO DE IA ------------------------------
# ChatGPT ayudó a mejorar la detección y conversión
# de los precios.
# ----------------------------------------------------------------
def convertir_precio(texto, cambio_usd):
    """
    Convierte un precio en euros o dólares a céntimos de euro.
    """

    # Solo se considera gratis si toda la línea lo indica.
    if texto.strip().lower() in ('gratis', 'gratuito', 'free'):
        return 0

    coincidencia = re.search(
        r'(USD|US\$|\$|EUR|€)\s*(\d[\d.,]*)|(\d[\d.,]*)\s*(USD|US\$|EUR|€)',
        texto,
        re.IGNORECASE
    )

    if coincidencia is None:
        return None
    moneda = coincidencia.group(1) or coincidencia.group(4)
    precio_texto = coincidencia.group(2) or coincidencia.group(3)

    moneda = moneda.upper()

    precio_texto = precio_texto.rstrip('.,')

    try:

        if moneda in ['USD', 'US$', '$']:

            # Formato estadounidense: 49.99 o 1,299.99
            precio_texto = precio_texto.replace(',', '')
            precio = Decimal(precio_texto)

            if cambio_usd is None:
                return None

            # El BCE expresa el cambio como dólares por cada euro.
            precio = precio / cambio_usd

        else:
            # Formato europeo: 49,99 o 1.299,99
            if ',' in precio_texto:
                precio_texto = precio_texto.replace('.', '')
                precio_texto = precio_texto.replace(',', '.')

            precio = Decimal(precio_texto)

        # El comparador guarda los precios en céntimos.
        return int(
            (precio * 100).quantize(
                Decimal('1'),
                rounding=ROUND_HALF_UP
            )
        )

    except InvalidOperation:
        return None


# ----------------------- USO DE IA ------------------------------
# ChatGPT ayudó a reconocer búsquedas con tildes y símbolos diferentes.
# ----------------------------------------------------------------
def normalizar_texto(texto):

    texto = unicodedata.normalize('NFD', texto.lower())

    texto = ''.join(
        c for c in texto
        if unicodedata.category(c) != 'Mn'
    )

    texto = re.sub(r'[^a-z0-9]+', ' ', texto)

    return ' '.join(texto.split())


# ----------------------- USO DE IA ------------------------------
# ChatGPT ayudó a mejorar la configuración y automatización
# del navegador Selenium.
# ----------------------------------------------------------------
def abrir_chrome():

    opciones = webdriver.ChromeOptions()

    opciones.add_argument('--headless=new')
    opciones.add_argument('--window-size=1920,1080')
    opciones.add_argument('--lang=es-ES')
    opciones.add_argument('--disable-notifications')
    opciones.add_argument('--disable-blink-features=AutomationControlled')

    opciones.add_experimental_option(
        'excludeSwitches',
        ['enable-automation']
    )

    opciones.add_experimental_option(
        'useAutomationExtension',
        False
    )

    driver = webdriver.Chrome(options=opciones)

    driver.set_page_load_timeout(15)

    return driver


def abrir_pagina(driver, url):

    try:
        driver.get(url)

    except TimeoutException:
        pass


def cerrar_chrome(driver):

    if driver is not None:

        try:
            driver.quit()

        except Exception:
            pass


# ----------------------- USO DE IA ------------------------------
# ChatGPT ayudó a implementar la espera automática hasta que
# aparecen los productos y sus precios.
# ----------------------------------------------------------------
def hay_productos(driver):

    # Para WebDriverWait: comprueba si aparecen una categoría y un precio.

    try:

        texto = driver.find_element(By.TAG_NAME, 'body').text

        return (
            any(c in texto.upper() for c in CATEGORIAS)
            and re.search(
                r'(USD|US\$|\$|EUR|€)\s*\d|\d[\d.,]*\s*(USD|US\$|\$|EUR|€)',
                texto,
                re.IGNORECASE
            ) is not None
        )

    except Exception:
        return False


# ----------------------- USO DE IA ------------------------------
# Claude ayudó a adaptar la estructura del módulo para facilitar
# su integración en el árbol binario del proyecto (proyecto.py).
# ----------------------------------------------------------------
def buscar(busqueda, tipos, plataformas):
    '''
    Busca en la tienda oficial de EA y devuelve una LISTA de diccionarios
    con las claves {'titulo', 'tipo', 'precio', 'tienda', 'plataforma'}.
    Devuelve [] si EA no vende lo pedido o si algo falla.
    '''

    resultados = []

    # EA solo vende para PC y ciertos tipos de artículo.
    if 'pc' not in plataformas or not any(t in TIPOS for t in tipos):
        return resultados

    # Intentamos obtener el cambio actualizado del BCE.
    try:
        cambio_usd = obtener_tipo_cambio()

    except Exception:
        cambio_usd = None

    url = (
        'https://store.ea.com/commerce/app/products'
        '?search=' + quote(busqueda) + '&lang=es'
    )

    driver = None

    try:

        driver = abrir_chrome()

        abrir_pagina(driver, url)

        # Esperamos como máximo 15 segundos a que aparezcan los productos.
        try:
            WebDriverWait(driver, 15).until(hay_productos)

        except Exception:
            # Si se agota la espera, analizamos el contenido disponible.
            pass

        texto = driver.find_element(By.TAG_NAME, 'body').text

        lineas = [
            linea.strip()
            for linea in texto.split('\n')
            if linea.strip()
        ]

        categorias = CATEGORIAS

        # ----------------------- USO DE IA ----------------------
        # ChatGPT ayudó a mejorar la extracción de nombres y precios,
        # el filtrado de productos y la eliminación de duplicados.
        # --------------------------------------------------------
        i = 0
        vistos = []
        while i < len(lineas):

            categoria = lineas[i].upper()

            if categoria not in categorias:
                i += 1
                continue

            tipo_articulo = categorias[categoria]
            j = i + 1
            nombre = None

            # Buscamos el nombre del producto.
            while j < len(lineas):

                linea = lineas[j]

                if linea.upper() in categorias:
                    break

                if linea.startswith('-') and '%' in linea:
                    j += 1
                    continue

                if linea.upper() == 'COLLECTION':
                    j += 1
                    continue

                if re.search(
                    r'(USD|US\$|\$|EUR|€)\s*\d|\d[\d.,]*\s*(USD|US\$|\$|EUR|€)',
                    linea,
                    re.IGNORECASE
                ):
                    break

                if linea.lower() == 'view':
                    break

                if re.fullmatch(r'\d{4}', linea):
                    j += 1
                    continue

                nombre = linea
                break

            if nombre is None or j >= len(lineas):
                i += 1
                continue

            k = j + 1
            precio = None

            # Buscamos el precio del producto.
            while k < len(lineas):

                linea = lineas[k]

                if linea.upper() in categorias:
                    break

                if linea.lower() == 'view':
                    break

                precio_encontrado = convertir_precio(
                    linea,
                    cambio_usd
                )

                if precio_encontrado is not None:
                    precio = precio_encontrado

                k += 1

            if (
                normalizar_texto(busqueda) in normalizar_texto(nombre)
                and tipo_articulo in tipos
                and precio is not None
                and normalizar_texto(nombre) not in vistos
            ):

                articulo = {
                    'titulo': nombre,
                    'tipo': tipo_articulo,
                    'precio': precio,
                    'tienda': NOMBRE,
                    'plataforma': 'pc'
                }

                resultados.append(articulo)
                vistos.append(normalizar_texto(nombre))

            i = max(k, i + 1)

    except Exception:
        # Conservamos los resultados que ya se hayan encontrado.
        pass

    finally:
        cerrar_chrome(driver)

    return resultados

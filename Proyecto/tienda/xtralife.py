import re
import time
import unicodedata
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

NOMBRE = "Xtralife"
TIPOS = {"videojuego", "dlc", "moneda", "complemento", "otros"}
PLATAFORMAS = {"pc", "ps", "xbox", "nintendo"}

LIMITE_SEGUNDOS = 45       # duración máxima de la búsqueda en Xtralife
MAX_PAGINAS = 5            # páginas máximas de resultados de búsqueda a recorrer

URL_TIENDA = "https://www.xtralife.com/"

# Selectores de Xtralife
SEL = {
    "buscador": (
        'header input[type="search"], '
        'header input[type="text"], '
        'input[placeholder*="Buscar"], '
        'input[placeholder*="buscar"], '
        'input[aria-label*="Buscar"], '
        'input[aria-label*="buscar"]'
    ),
    "cookies": "/html/body/app-root/cookie/div/div[3]/div[1]/button[2]",
    "producto": ".tw-block.tw-h-full",
    "plataforma": ".tw-font-xtralife.tw-text-grey-80.tw-truncate",
    "precio": ".tw-font-xtralife-bold.tw-shrink-0",
    "pag_siguiente": "//listing-pagination//nav/div[2]/a[last()]",
}

# Palabras clave por tipo, en orden de prioridad (si no coincide ninguna: 'videojuego')
PALABRAS_TIPO = [
    ("moneda", ["gift", "points", "puntos", "monedas", "coins",
     "vc", "créditos", "creditos", "v-bucks", "pavos"]),
    ("dlc", ["dlc", "expansión", "expansion",
     "season pass", "pase de temporada"]),
    ("otros", ["club", "tarjeta", "suscripción", "suscripcion",
     "game pass", "ps plus", "membresía", "membresia"]),
    ("complemento", ["figura", "peluche", "auriculares",
     "mando", "flightstick", "guía", "guia", "funda"]),
]

# Chrome oculto, carga limitada y cierre seguro
VER_NAVEGADOR = False      # True solo para depurar: muestra la ventana de Chrome


def _abrir_chrome():
    """Abre Chrome SIN ventana (salvo VER_NAVEGADOR = True) y con límite de carga."""
    opciones = webdriver.ChromeOptions()
    if not VER_NAVEGADOR:
        opciones.add_argument("--headless=new")
    opciones.add_argument("--window-size=1920,1080")
    opciones.add_argument("--lang=es-ES")
    opciones.add_experimental_option(
        "prefs", {"intl.accept_languages": "es-ES,es"})
    opciones.add_argument(
        "--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    )
    opciones.add_argument("--disable-blink-features=AutomationControlled")
    opciones.add_argument("--log-level=3")
    opciones.add_experimental_option(
        "excludeSwitches", ["enable-automation", "enable-logging"])
    driver = webdriver.Chrome(options=opciones)
    driver.set_page_load_timeout(20)
    return driver


def _abrir_pagina(driver, url):
    """Abre la URL. Si tarda más de 20 s, se detiene la carga y se sigue con lo cargado."""
    try:
        driver.get(url)
    except Exception:
        try:
            driver.execute_script("window.stop();")
        except Exception:
            pass


def _cerrar_chrome(driver):
    """Cierra Chrome y chromedriver (quit, no close). Nunca lanza excepciones."""
    if driver is not None:
        try:
            driver.quit()
        except Exception:
            pass


def _precio_en_centimos(texto):
    """Texto de precio en euros -> céntimos (int). 0 si es gratis. None si no se puede leer."""
    if not texto:
        return None
    t = str(texto).strip().lower()
    if any(p in t for p in ("gratis", "gratuito", "free")):
        return 0
    if "$" in t or "usd" in t or "£" in t or "%" in t:
        return None
    m = re.search(r"\d[\d.,]*", t)
    if m is None:
        return None
    numero = m.group(0).rstrip(".,")
    m2 = re.fullmatch(r"(.*?)[.,](\d{1,2})", numero)
    if m2:
        enteros, decimales = m2.group(1), m2.group(2).ljust(2, "0")
    else:
        enteros, decimales = numero, "00"
    enteros = enteros.replace(".", "").replace(",", "")
    if not enteros.isdigit():
        return None
    return int(enteros) * 100 + int(decimales)


def _plataforma_xtralife(texto):
    """Texto de plataforma de la tarjeta -> 'pc', 'ps', 'xbox', 'nintendo' o None."""
    t = (texto or "").lower()
    if "ps4" in t or "ps5" in t or "playstation" in t:
        return "ps"
    if "xbox" in t:
        return "xbox"
    if "switch" in t or "nintendo" in t:
        return "nintendo"
    if re.search(r"\bpc\b", t):
        return "pc"
    return None


def _tipo_xtralife(titulo):
    """Deduce el tipo de artículo a partir del título en Xtralife."""
    principal = titulo.lower().split(" + ")[0]
    for tipo, palabras in PALABRAS_TIPO:
        if any(re.search(r"\b" + re.escape(p) + r"\b", principal) for p in palabras):
            return tipo
    return "videojuego"


def _normalizar(texto):
    sin_tildes = "".join(
        c for c in unicodedata.normalize("NFD", (texto or "").lower())
        if unicodedata.category(c) != "Mn"
    )
    return re.sub(r"\s+", " ", sin_tildes).strip()


def _cerrar_cookies(driver):
    try:
        boton = WebDriverWait(driver, 3).until(
            EC.element_to_be_clickable((By.XPATH, SEL["cookies"]))
        )
        boton.click()
    except Exception:
        pass


def _encontrar_buscador(driver):
    """Espera y devuelve el campo de búsqueda visible de Xtralife."""
    def _input_visible(drv):
        for el in drv.find_elements(By.CSS_SELECTOR, SEL["buscador"]):
            try:
                if el.is_displayed():
                    return el
            except Exception:
                continue
        return False

    return WebDriverWait(driver, 10).until(_input_visible)


def buscar_juegos(driver, juegos, vistos, tipos, plataformas):
    """Extrae los productos de la página actual de resultados de Xtralife."""
    try:
        WebDriverWait(driver, 6).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, SEL["producto"]))
        )
    except Exception:
        return

    sopa = BeautifulSoup(driver.page_source, "html.parser")
    for juego in sopa.select(SEL["producto"]):
        try:
            enlace = juego.find("a")
            etiqueta_precio = juego.select_one(SEL["precio"])
            etiqueta_plat = juego.select_one(SEL["plataforma"])
            if not enlace or not etiqueta_precio:
                continue

            tit = (enlace.get("aria-label")
                   or enlace.get_text(" ", strip=True)).strip()
            texto_precio = etiqueta_precio.get_text(strip=True)
            texto_plat = etiqueta_plat.get_text(
                strip=True) if etiqueta_plat else ""
        except Exception:
            continue

        prec = _precio_en_centimos(texto_precio)
        plat = _plataforma_xtralife(texto_plat)
        tipo = _tipo_xtralife(tit) if tit else None

        if not tit or prec is None or plat not in plataformas or tipo not in tipos:
            continue

        clave = (tit.lower(), tipo, plat, prec)
        if clave in vistos:
            continue
        vistos.add(clave)
        juegos.append({
            "titulo": tit,
            "tipo": tipo,
            "precio": prec,
            "tienda": NOMBRE,
            "plataforma": plat,
        })


def bucle_juegos(driver, juegos, vistos, tipos, plataformas, limite):
    """Recorre como máximo MAX_PAGINAS páginas de resultados de búsqueda."""
    html_anterior = driver.page_source
    buscar_juegos(driver, juegos, vistos, tipos, plataformas)

    pag = 2
    while pag <= MAX_PAGINAS and time.monotonic() < limite:
        try:
            primer_item = driver.find_element(By.CSS_SELECTOR, SEL["producto"])
            btn_sigpag = WebDriverWait(driver, 3).until(
                EC.element_to_be_clickable((By.XPATH, SEL["pag_siguiente"]))
            )
            driver.execute_script(
                "arguments[0].scrollIntoView({block: 'center'});", btn_sigpag)
            driver.execute_script("arguments[0].click();", btn_sigpag)
            try:
                WebDriverWait(driver, 5).until(EC.staleness_of(primer_item))
            except Exception:
                time.sleep(2)
        except Exception:
            break

        html_actual = driver.page_source
        if html_actual == html_anterior:
            break
        html_anterior = html_actual

        buscar_juegos(driver, juegos, vistos, tipos, plataformas)
        pag += 1


def buscar(termino: str, tipo: tuple, plataforma: tuple) -> list:
    juegos = []
    termino_limpio = (termino or "").strip()
    tipos_xtralife = [t for t in tipo if t in TIPOS]
    plataformas_xtralife = [p for p in plataforma if p in PLATAFORMAS]
    if not termino_limpio or not tipos_xtralife or not plataformas_xtralife:
        return juegos

    limite = time.monotonic() + LIMITE_SEGUNDOS
    vistos = set()
    driver = None
    try:
        driver = _abrir_chrome()
        _abrir_pagina(driver, URL_TIENDA)
        time.sleep(2)
        _cerrar_cookies(driver)

        busqueda = _encontrar_buscador(driver)
        busqueda.clear()
        busqueda.send_keys(termino_limpio + Keys.ENTER)
        time.sleep(2)

        bucle_juegos(driver, juegos, vistos, tipos_xtralife,
                     plataformas_xtralife, limite)
    except Exception:
        pass
    finally:
        _cerrar_chrome(driver)

    return juegos

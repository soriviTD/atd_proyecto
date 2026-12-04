# tienda.steam.py

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
import re
import time

NOMBRE = "Steam"
TIPOS = {"videojuego", "dlc", "complemento", "otros"}
PLATAFORMAS = {"pc"}


def busqueda_rep(concreto, dvalue: dict, juegos: list, label, driver) -> list:
    ant = '[data-value='
    post = ']'
    elemento = driver.find_element(
        By.CSS_SELECTOR, ant + dvalue[concreto] + post)
    elemento.click()
    time.sleep(3)
    tos_juegos = driver.find_elements(
        By.CSS_SELECTOR, ".responsive_search_name_combined")  # Cada bloque de juegos
    if len(tos_juegos) > 0:
        for j in tos_juegos:
            tit = j.find_element(By.CSS_SELECTOR, ".title")
            tit = tit.text.strip()

            try:
                prec = j.find_element(By.CSS_SELECTOR, ".discount_final_price")
                prec.text.strip()
            except:
                prec = 0
            else:
                prec = j.find_element(By.CSS_SELECTOR, ".discount_final_price")
                prec = prec.text.strip()
                if prec == 'Gratuito':
                    prec = 0
                else:
                    prec = int(re.sub(r"[€, ]", "", prec))
            juegos.append({"titulo": tit, "tipo": label,
                          "precio": prec, "tienda": NOMBRE, "plataforma": "pc"})
    elemento = driver.find_element(
        By.CSS_SELECTOR, ant + dvalue[concreto] + post)
    elemento.click()
    time.sleep(3)
    return juegos


def casillas_visibles(concreto, dvalue, juegos: list, label, driver) -> list:
    # Intenta clicar cada casilla, ya que algunas pueden no estar visibles para ciertas búsquedas
    try:
        juegos = busqueda_rep(concreto, dvalue, juegos, label, driver)
    except:
        pass
    finally:
        return juegos


def coincidir(label, dvalue: dict, juegos: list, driver) -> list:
    # Detecta cuáles son los tipos seleccionados
    match label:
        case "videojuego":
            juegos = casillas_visibles("Juego", dvalue, juegos, label, driver)
            juegos = casillas_visibles(
                "Early access", dvalue, juegos, label, driver)
            juegos = casillas_visibles("Demo", dvalue, juegos, label, driver)
        case "dlc":
            juegos = casillas_visibles(
                "Contenido descargable", dvalue, juegos, label, driver)
        case "complemento":
            juegos = casillas_visibles("Mod", dvalue, juegos, label, driver)
        case "otros":
            juegos = casillas_visibles(
                "Software", dvalue, juegos, label, driver)
            juegos = casillas_visibles(
                "Banda sonora", dvalue, juegos, label, driver)
            juegos = casillas_visibles("Vídeo", dvalue, juegos, label, driver)
    return juegos


def buscar(termino: str, tipo: tuple, plataforma: tuple) -> list:
    juegos = list()
    if "pc" in plataforma:
        driver = webdriver.Chrome()
        driver.maximize_window()
        driver.get('https://store.steampowered.com/')
        time.sleep(3)
        busqueda = driver.find_element(By.CSS_SELECTOR, ".rFKwchjD-WU-")
        busqueda.send_keys(termino + Keys.ENTER)

        time.sleep(4)
        try:
            btn_cookies = WebDriverWait(driver, 5).until(
                EC.element_to_be_clickable((By.ID, "acceptAllButton")))
            btn_cookies.click()
        except:
            pass
        try:
            no_pref = driver.find_element(By.CSS_SELECTOR, ".settings_tab")
            if no_pref.is_enabled():
                no_pref.click()
                time.sleep(3)
                no_pref = driver.find_element(
                    By.CSS_SELECTOR, ".btn_green_steamui.btn_medium")
                no_pref.click()
        except:
            pass
        time.sleep(3)

        # data-value para los tipos de elementos
        # El diccionario relaciona cada término con su correspondiente identificador
        dvalue = dict([('Juego', '"998"'), ('Software', '"994"'), ('Contenido descargable', '"21"'), ('Demo',
                      '"10"'), ('Banda sonora', '"990"'), ('Early access', '"989"'), ('Vídeo', '"992"'), ('Mod', '"997"')])

        # Desplegable con las categorías a clicar.
        boton_aux = driver.find_element(
            By.CSS_SELECTOR, '[data-collapse-name="category1"] div[role="button"]')
        if boton_aux.is_enabled():
            boton_aux.click()
            time.sleep(3)
        for label in tipo:
            coincidir(label, dvalue, juegos, driver)
        if len(juegos) == 0:
            coincidir(tipo, dvalue, juegos, driver)
        driver.quit()
        return juegos
    else:
        return juegos

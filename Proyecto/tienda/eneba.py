# tienda.eneba.py

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
import re
import time

NOMBRE = "Eneba"
# Eneba no diferencia entre dlc y complemento, por lo que aparecen en la misma categoría
TIPOS = {"videojuego", "dlc", "complemento", "moneda", "otros"}
PLATAFORMAS = {"pc", "ps", "xbox", "nintendo"}


def buscar_juegos(driver, juegos: list, label):
    # Juegos que sí tienen unidades para venderse
    try:
        WebDriverWait(driver, 5).until(EC.visibility_of_element_located(
            (By.CSS_SELECTOR, ".pFaGHa.WpvaUk.t8TnVR.ssdbYG")))
    except:
        pass
    else:
        tos_juegos = driver.find_elements(
            By.CSS_SELECTOR, ".pFaGHa.WpvaUk.t8TnVR.ssdbYG")
        for juego in tos_juegos:
            tit = juego.find_element(By.CSS_SELECTOR, ".YLosEL")
            tit = tit.text.strip()
            tit = max(tit.split('\n'), key=len).strip()
            try:
                prec = juego.find_element(By.CSS_SELECTOR, '[class="L5ErLT"]')
                prec.text.strip()
            except:
                prec = 0
            else:
                prec = prec.text.strip()
                prec = int(re.sub(r"[€.,]", "", prec))
            plat = juego.find_element(
                By.CSS_SELECTOR, '.uAsjsO').get_attribute("textContent")
            plat = plat.strip()
            match plat:
                case 'PSN':
                    plat = 'ps'
                case 'Xbox Live':
                    plat = 'xbox'
                case 'Nintendo':
                    plat = 'nintendo'
                case _:
                    plat = 'pc'
            juegos.append({'titulo': tit, 'tipo': label,
                          'precio': prec, 'tienda': NOMBRE, 'plataforma': plat})
    # Juegos que no se pueden comprar
    tos_juegos = driver.find_elements(By.CSS_SELECTOR, ".pFaGHa.WpvaUk.KRC33X")
    if tos_juegos is not None:
        for juego in tos_juegos:
            tit = juego.find_element(By.CSS_SELECTOR, ".YLosEL")
            tit = tit.text.strip()
            tit = max(tit.split('\n'), key=len).strip()
            prec = 0
            plat = juego.find_element(
                By.CSS_SELECTOR, '.uAsjsO').get_attribute("textContent")
            plat = plat.strip()
            match plat:
                case 'PSN':
                    plat = 'ps'
                case 'Xbox Live':
                    plat = 'xbox'
                case 'Nintendo':
                    plat = 'nintendo'
                case _:
                    plat = 'pc'
            juegos.append({'titulo': tit, 'tipo': label,
                          'precio': prec, 'tienda': NOMBRE, 'plataforma': plat})
    return juegos


def clicar_plataforma(plataformas, driver):
    ant = 'input#'
    # se podría agregar el default aquí, pero como es parte del identificador mejor mantenerlo en la parte variable
    dsps = ' + span.checkbox'
    aux = list()
    for plat in plataformas:
        match plat:
            case "pc":
                aux.append('os_windows_default')
                aux.append('os_mac_default')
                aux.append('os_linux_default')
            case "ps":
                aux.append('drms_psn_default')
            case "xbox":
                aux.append('drms_xbox_default')
            case "nintendo":
                aux.append('drms_nintendo_default')
    for e in aux:
        try:
            elemento = WebDriverWait(driver, 5).until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, ant+e+dsps)))
        except:
            pass
        else:
            elemento.click()
    return


def interactuar_tipo(driver, tipo, juegos: list, label):
    ant = 'input#'
    dsps = ' + span.checkbox'
    for t in tipo:
        try:
            aux = WebDriverWait(driver, 5).until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, ant+t+dsps)))
            aux.click()  # seleccionar
        except:
            pass
        else:
            juegos = buscar_juegos(driver, juegos, label)

            for t in tipo:
                aux = WebDriverWait(driver, 5).until(
                    EC.element_to_be_clickable((By.CSS_SELECTOR, ant+t+dsps)))
                aux.click()  # deseleccionar
    return juegos


def coincidir(label, juegos: list, driver, dlc_compl: bool) -> list:
    aux = list()
    match label:
        case "videojuego":
            aux.append('types_game_default')
            juegos = interactuar_tipo(driver, aux, juegos, label)
        case "dlc":
            if dlc_compl == False:  # Como hay dos categorías que son la misma hay que asegurarse de no buscar dos veces
                aux.append('types_dlc_default')
                juegos = interactuar_tipo(driver, aux, juegos, label)
                dlc_compl = True
        case "complemento":
            if dlc_compl == False:
                aux.append('types_dlc_default')
                juegos = interactuar_tipo(driver, aux, juegos, label)
                dlc_compl = True
        case "moneda":
            aux.append('types_top_up_default')
            aux.append('types_giftcard_default')
            aux.append('types_emoney_prepaid_default')
            aux.append('types_direct_top_up_default')
            juegos = interactuar_tipo(driver, aux, juegos, label)
        case "otros":
            aux.append('types_software_default')
            aux.append('types_subscription_default')
            juegos = interactuar_tipo(driver, aux, juegos, label)
    return juegos


def seleccionar_tipo(tipos, driver):
    juegos = list()
    dlc_compl = False
    for label in tipos:
        coincidir(label, juegos, driver, dlc_compl)
    if len(juegos) == 0:
        coincidir(tipos, juegos, driver, dlc_compl)
    return juegos


def buscar(termino: str, tipo: tuple, plataforma: tuple) -> list:
    driver = webdriver.Chrome()
    driver.maximize_window()
    driver.get("https://www.eneba.com/store/all")
    time.sleep(3)

    for i in range(2):  # Las categorías a expandir son las dos primeras
        mostrar_mas = WebDriverWait(driver, 5).until(EC.element_to_be_clickable(
            driver.find_element(By.CSS_SELECTOR, '[aria-label="Show all"]')))
        mostrar_mas.click()

    busqueda = driver.find_element(By.CSS_SELECTOR, ".s0H2qC")
    busqueda.send_keys(termino + Keys.ENTER)
    time.sleep(3)

    clicar_plataforma(plataforma, driver)
    juegos = seleccionar_tipo(tipo, driver)

    time.sleep(3)
    driver.quit()
    return juegos

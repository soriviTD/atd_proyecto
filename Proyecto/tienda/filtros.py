import re
import math
# Da información sobre los caracteres Unicode (qué tipo de caracter es c/u y cómo descomponerlo)
import unicodedata


# Considerar palabras que se repiten en la mayoría de los productos de videojuegos
PALABRAS_COMUNES = {
    'the', 'of', 'a', 'an', 'and', 'in', 'on', 'to', 'for',
    'el', 'la', 'los', 'las', 'de', 'del', 'y', 'en', 'un', 'una',
}


ROMANOS_A_DECIMALES = {
    'ii': '2', 'iii': '3', 'iv': '4', 'v': '5', 'vi': '6',
    'vii': '7', 'viii': '8', 'ix': '9', 'x': '10',
}


def normalizar(texto: str) -> list:
    '''
    Normaliza un texto. Lo pasa a minúsculas, elimina tildes y signos.

    Devuelve una lista con las palabras que componen "texto" ya normalizadas, y convirtiendo 
    números romanos a decimales, en caso de ser necesario. 
    '''
    # Normalizar el texto para poder compararlo
    texto = unicodedata.normalize('NFKD', texto.lower())
    # Se convierte todo a minúsculas, se separan letras y tildes, y se convierten
    # caracteres especiales en su equivalente normalizado.

    # Eliminar tildes y conservar únicamente caracteres normales
    texto = ''.join(car for car in texto if unicodedata.combining(car) == 0)
    # combining() recibe un caracter y devuelve un entero
    #     - 0 si es una letra, número, espacio, etc.
    #     - Número mayor que 0 si es algo que acompaña al caracter anterior (tilde)

    # Sustituir signos de puntuación por espacios
    texto = re.sub(r'[^\w\s]', ' ', texto)

    palabras = texto.split()
    lista_palabras_normalizadas = []

    for p in palabras:
        lista_palabras_normalizadas.append(ROMANOS_A_DECIMALES.get(p, p))
        # Convertimos numeros romanos a decimales para estandarizar

    return lista_palabras_normalizadas


def busqueda_coincide_con_titulo(termino: str, titulo: str) -> bool:
    '''
    Devuelve True si más de la mitad de palabras introducidas en la búsqueda del usuario ("termino")
    son el comienzo de alguna palabra del resultado de búsqueda ("titulo") 
    '''

    # No consideramos las palabras que suelen ser comunes entre títulos
    palabras_buscadas = [p for p in normalizar(
        termino) if p not in PALABRAS_COMUNES]
    if not palabras_buscadas:
        # Si solo hay palabras comunes no hay nada que filtrar
        return True

    palabras_titulo = normalizar(titulo)

    # Al normalizar ambas, ya es posible compararlas
    num_coincidencias = 0

    for pb in palabras_buscadas:
        for pt in palabras_titulo:
            if pt.startswith(pb):
                num_coincidencias += 1
                break

    if num_coincidencias >= math.ceil(len(palabras_buscadas) / 2):
        return True

    return False

import json
import math
from socket import *


# CONFIGURACIÓN GENERAL

# (valor que recibe la función, texto que recibe el usuario)
TIPOS_ARTICULOS = [
    ('videojuego', 'Videojuego'),
    ('dlc', 'Contenido Adicional (DLC) / Expansión'),
    ('moneda', 'Moneda Virtual'),
    ('complemento', 'Complemento'),
    ('otros', 'Otros (Suscripciones, tarjetas de regalo...)')
]

PLATAFORMAS = [
    ('pc', 'Ordenador'),
    ('ps', 'PlayStation'),
    ('xbox', 'Xbox'),
    ('nintendo', 'Nintendo')
]

# Tipos tal y como se muestran en la tabla
NOMBRES_TIPOS = {
    'videojuego': 'Videojuego',
    'dlc': 'DLC',
    'moneda': 'Moneda',
    'complemento': 'Complemento',
    'otros': 'Otros'
}

NOMBRES_PLATAFORMAS = dict(PLATAFORMAS)


# Conexión
SERVER_NAME = 'localhost'
SERVER_PORT = 12000


# ENTRADA DE DATOS

def elegir_opcion(titulo: str, opciones: tuple) -> str:
    # Se imprime un menú numerado, el usuario elige solo una opción
    print(f'\n {titulo}')

    for i, (_, texto) in enumerate(opciones, 1):
        print(f'    {i}) {texto}')

    while True:
        eleccion = input('Selecciona el número: ').strip()
        if (eleccion.isdigit()) and (int(eleccion) >= 1) and (int(eleccion) <= len(opciones)):
            return opciones[int(eleccion) - 1][0]

        print(
            f'Opción no válida. Introduce un número entre 1 y {len(opciones)}')


def elegir_varias_opciones(titulo, opciones) -> list:
    '''
    El usuario puede elegir varias opciones separadas por coma, a través de un menú.
    Si se pulsa enter sin escribir nada se seleccionan todas las opciones disponibles.
    Nunca se devuelve una lista vacía.
    '''
    print(f'\n{titulo}')
    for i, (_, texto) in enumerate(opciones, 1):
        print(f'    {i}) {texto}')
    print(f'\nPuedes elegir varias opciones separadas por comas (por ejemplo, 1,3).\nPulsa Enter si deseas seleccionarlas todas.\n')

    while True:
        entrada = input(
            'Selecciona aquella(s) que deseas incluir a tu búsqueda: ').strip()

        if entrada == '':
            return [opc for opc, _ in opciones]  # todas

        # limpieza
        seleccionadas = []
        for n in entrada.split(','):
            limpia = n.strip()
            if limpia:
                seleccionadas.append(limpia)
        if seleccionadas and all(n.isdigit() and int(n) >= 1 and int(n) <= len(opciones) for n in seleccionadas):  # IA
            unicos = set()
            for n in seleccionadas:
                unicos.add(int(n))
            indices = sorted(unicos)
            resultado = []
            for i in indices:
                resultado.append(opciones[i - 1][0])
            return resultado

        print(
            f'Entrada no valida. Usa numeros del 1 al {len(opciones)} separados por comas.')


def pedir_precio(mensaje, por_defecto) -> int:
    '''
    Pide un precio en euros (float) y lo devuelve en céntimos (int). Acepta coma o punto decimal para
    separar la parte fraccionaria.
    En caso de que no se introduzca nada (que el usuario pulse Enter), se devuelve "por_defecto" (0).
    '''
    while True:
        texto = input(mensaje).strip().replace(',', '.')

        if texto == '':
            return por_defecto
        try:
            valor = float(texto)
        except ValueError:
            print('Introduce un número valido (ej. 19,99) o pulsa enter.')
            continue
        if valor < 0:
            print('El precio no puede ser negativo. ')
            continue
        return round(valor * 100)


# FORMATEO RESULTADOS

def formatear_precio(centimos) -> str:
    # Formatea un precio para devolverlo como cadena.
    if centimos == math.inf:
        return 'sin limite'
    if centimos == 0:
        return 'Gratis'
    return f'{centimos / 100:.2f}€'.replace('.', ',')


def recortar(texto, ancho):
    # Si la longitud del texto supera la de la tabla, sustituye esa parte por puntos suspensivos
    texto = str(texto)
    if len(texto) <= ancho:
        return texto
    else:
        return texto[:ancho - 1] + '…'


# BASE

clientSocket = socket(AF_INET, SOCK_STREAM)

try:
    print('--- COMPARADOR DE PRECIOS DE VIDEOJUEGOS ---')
    clientSocket.connect((SERVER_NAME, SERVER_PORT))

    datos = b''
    # centinela para saber cuándo se ha enviado el mensaje
    while not datos.endswith(b'\n'):
        trozo = clientSocket.recv(1024)
        if not trozo:
            raise ConnectionError('El servidor cerró la conexión.')
        datos = datos + trozo

    nombres_tiendas = json.loads(datos.decode())
    print(f'Tiendas disponibles: {", ".join(nombres_tiendas)}')

    seguir = True
    while seguir:
        # Pide los datos de la nueva búsqueda y la ejecuta en todas las tiendas.
        # Pide un str, no acepta texto vacío.
        while True:
            termino = input(
                '\nIntroduce el artículo que quieres buscar: ').strip()
            if termino:  # no está vacía
                break
            print('El término de búsqueda no puede estar vacío.')

        tipos = elegir_varias_opciones('Tipo de artículo', TIPOS_ARTICULOS)
        plataformas = elegir_varias_opciones('Plataforma', PLATAFORMAS)

        # Envío de la información al servidor
        peticion = ('buscar', termino, tipos, plataformas)
        mensaje = json.dumps(peticion) + '\n'
        clientSocket.sendall(mensaje.encode())

        print(
            f'\n ---   Buscando {termino} en {len(nombres_tiendas)} tienda(s)...  ---\n')

        datos = b''
        while not datos.endswith(b'\n'):
            trozo = clientSocket.recv(1024)  # lee la información
            if not trozo:
                raise ConnectionError('El servidor cerró la conexión.')
            datos = datos + trozo
        respuesta = json.loads(datos.decode())

        print(f'\n Su búsqueda en {", ".join(nombres_tiendas)} ha finalizado.')

        if respuesta['num_articulos'] == 0:
            print('\n No se encontraron artículos')
            texto = '¿Qué quieres hacer?'
            opciones = [('buscar', 'Hacer otra búsqueda'), ('salir', 'Salir')]
            otra = elegir_opcion(texto, opciones)
            seguir = (otra == 'buscar')
            continue

        # Cuando la longitud es 0 entra en el bucle anterior y luego lo iniciaría de nuevo, por ello, aquí únicamente llega si hay al menos un elemento.
        print(
            f'\n{respuesta["num_articulos"]} articulo(s) encontrados, con {respuesta["num_precios"]} precio(s) distinto(s).')

        # Bucle de consultas por rangos de precios sobre una búsqueda
        while True:
            # Pide el rango de precios
            while True:
                minimo = pedir_precio('\nPrecio mínimo en € (enter = 0): ', 0)
                maximo = pedir_precio(
                    'Precio máximo en € (enter = sin límite): ', math.inf)

                if minimo <= maximo:
                    break
                print('El precio mínimo no puede superar al máximo.')

            # JSON no acepta math.inf, por lo que se envía None en su lugar
            if maximo == math.inf:
                maximo_enviado = None
            else:
                maximo_enviado = maximo

            # La información se envía al servidor
            peticion = ('rango', minimo, maximo_enviado)
            mensaje = json.dumps(peticion) + '\n'
            clientSocket.sendall(mensaje.encode())

            datos = b''
            while not datos.endswith(b'\n'):
                trozo = clientSocket.recv(1024)
                if not trozo:
                    raise ConnectionError('El servidor cerró la conexión.')
                datos = datos + trozo
            articulos = json.loads(datos.decode())

            print(
                f'Rango de precios considerado: [{formatear_precio(minimo)} - {formatear_precio(maximo)}]')
            print(f'Articulo(s) encontrados: {len(articulos)}')

            if articulos:  # Imprime los resultados en una tabla
                # ----------------------- Uso de IA -----------------------
                # (nombre de la columna, ancho en caracteres)
                columnas = [('n°', 4), ('Precio', 10), ('Título', 45),
                            ('Tipo', 11), ('Plataforma', 11), ('Tienda', 15)]

                # Cabecera
                cabecera = ' | '.join(nombre.ljust(ancho)
                                      for nombre, ancho in columnas)
                print('\n' + cabecera)
                print('-' * len(cabecera))

                for i, a in enumerate(articulos, 1):
                    # Iterar sobre los artículos para ir haciendo las filas de la tabla
                    fila = [str(i), formatear_precio(a['precio']), a['titulo'],
                            NOMBRES_TIPOS[a['tipo']], NOMBRES_PLATAFORMAS[a['plataforma']], a['tienda']]

                    # Imprimir la fila correspondiente al articulo
                    print(' | '.join(recortar(valor, ancho).ljust(ancho)  # ljust ajusta el ancho
                          # zip: empareja cada fila con su tupla (nombre, ancho) de columnas
                                     for valor, (_, ancho) in zip(fila, columnas)))
                # ---------------------------------------------------------

            texto = '¿Qué quieres hacer ahora?'
            opciones = [('rango', 'Probar otro rango de precios.'),
                        ('buscar', 'Hacer una búsqueda distinta.'), ('salir', 'Salir')]
            siguiente = elegir_opcion(texto, opciones)

            if siguiente == 'buscar':
                break
            elif siguiente == 'salir':
                seguir = False
                break
            else:
                continue

    # Ha salido del bucle
    peticion = ('salir',)
    mensaje = json.dumps(peticion) + '\n'
    clientSocket.sendall(mensaje.encode())

    print('\n¡Hasta pronto!')

except (KeyboardInterrupt, EOFError):
    # Salida forzada sin error
    print('\n\nPrograma interrumpido.')

except ConnectionError as e:
    # No se ha podido conectar
    print(f'\nError de conexión con el servidor: {e}')

clientSocket.close()

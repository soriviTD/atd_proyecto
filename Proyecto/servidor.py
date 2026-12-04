import importlib
import json
import math
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed, TimeoutError as FuturesTimeout
from socket import *


# ------ Claves que debe tener cada diccionario asociado a un producto -------
CLAVES_RESULTADO = {'titulo', 'tipo', 'precio', 'tienda', 'plataforma'}


# ------------- Uso de IA (opciones para la búsqueda concurrente) ------------------
TIMEOUT_GLOBAL = 60  # Tiempo máximo (segundos) que se espera a una búsqueda
MAX_HILOS = 7  # Número máximo de busquedas simultáneas (hilos)
# ----------------------------------------------------------------------------------

###################
#####   BST   #####
###################


class Nodo:
    '''
    Se crea un único nodo por precio. Todos los productos con el mismo precio
    se guardan en una lista.
    '''

    def __init__(self, precio, articulos):
        self._precio = precio       # clave: precio en céntimos (int)
        # valor: lista de diccionarios (artículos con el mismo precio)
        self._articulos = articulos
        self._izq = None
        self._der = None


class BSTPrecio:

    def __init__(self, resultados: list):
        '''
        Se constuye un BST equilibrado, a partir de una lista  con todos los productos (que son diccionarios)
        encontrados en las tiendas importadas.
        '''

        # Sugerencia de la IA -> Orden secundario por tienda y título (Ante precios iguales)
        ordenados = sorted(resultados, key=lambda r: (
            r["precio"], r["tienda"], r["titulo"]))

        # --------  Agrupar productos consecutivos con un mismo precio ----------------------
        # Se busca distinguir los nodos del BST

        # self._grupos = [(precio, [articulo, articulo, ...]), ... ]
        self._grupos = []  # Conserva el orden

        for articulo in ordenados:

            if self._grupos and self._grupos[-1][0] == articulo['precio']:
                # El precio de la última tupla (nodo) es igual al del artículo

                # Agregar el diccionario a su lista correspondiente
                self._grupos[-1][1].append(articulo)

            else:
                # Aún no existe tupla con ese precio
                self._grupos.append((articulo['precio'], [articulo]))

        # ----------- Atributos de la clase BST ----------------------------------------------------------
        self._raiz = self._construccion_equilibrada(0, len(self._grupos) - 1)
        self._num_nodos = len(self._grupos)
        self._num_articulos = len(ordenados)

    def _construccion_equilibrada(self, ini, fin):
        '''
        A partir de la ordenación por grupos (self._grupos), se construye un BST equilibrado,
        insertando como nodo el valor medio de cada sublista.
        '''
        if ini > fin:
            return None

        mediana = (ini + fin) // 2
        precio, lista_articulos = self._grupos[mediana]

        nodo = Nodo(precio, lista_articulos)

        nodo._izq = self._construccion_equilibrada(ini, mediana - 1)
        nodo._der = self._construccion_equilibrada(mediana + 1, fin)

        return nodo  # Se devuelve la raíz cuando se llama en el constructor, con todos los nodos ya enlazados

    def rango_busqueda(self, minimo, maximo) -> list:
        '''
        Devuelve una lista de todos los articulos cuyo precio este en [minimo, maximo],
        ordenados de menor a mayor gracias a un recorrido inorder.
        '''
        lista_articulos = []

        def recorrido_inorder_podando(nodo):

            if nodo is not None:
                if nodo._precio > minimo:
                    recorrido_inorder_podando(nodo._izq)

                if (nodo._precio >= minimo) and (nodo._precio <= maximo):
                    # nodo._articulos -> lista de diccionarios (articulos) con ese mismo precio
                    # Añadir cada diccionario a lista_articulos
                    lista_articulos.extend(nodo._articulos)

                if nodo._precio < maximo:
                    recorrido_inorder_podando(nodo._der)

        recorrido_inorder_podando(self._raiz)
        return lista_articulos


#################################
######   IMPORTAR TIENDAS   #####
#################################


# Se intenta cargar un módulo para cada tienda. Dentro de cada módulo se incluye una funcion que realiza
# la busqueda correspondiente en dicha tienda.

MODULOS_TIENDAS = [
    'tienda.steam',
    'tienda.epic',
    'tienda.gog',
    'tienda.ea',
    'tienda.instant_gaming',
    'tienda.eneba',
    'tienda.xtralife'
]


def importar_modulos_tiendas() -> list:
    '''
    Devuelve una lista con de las tiendas que se lograron importar y cumplen con lo 
    que este programa necesita (atributos y funciones). 
    '''
    modulos_validos = []

    for nombre_modulo in MODULOS_TIENDAS:

        try:
            # Importar módulo
            modulo = importlib.import_module(nombre_modulo)
        except Exception as e:
            print(f'AVISO: No se pudo cargar {nombre_modulo}: {e}')
            continue

        # Sugerencia de la IA -> Comprobar que el modulo tiene los atributos que el progama necesita

        elementos_faltantes = [atr for atr in (
            'NOMBRE', 'TIPOS', 'PLATAFORMAS', 'buscar') if not hasattr(modulo, atr)]
        # hasattr -> verifica si el modulo importado tiene un atributo (variable o funcion, en este caso) con ese nombre en concreto

        if elementos_faltantes:
            print(
                f'AVISO: {nombre_modulo} no tiene los atributos necesarios.')
            continue

        # El módulo presenta todo lo que se necesita
        modulos_validos.append(modulo)

    return modulos_validos


##############################################
######       FUNCIONES DE BÚSQUEDA       #####
##############################################

def buscar_en_tienda(tienda, termino, tipos, plataformas) -> tuple:
    '''
    - Realiza una llamada a la funcion de búsqueda de una tienda.

    - Devuelve una tupla (lista_articulos, segundos que demoro la busqueda)
    '''
    inicio = time.perf_counter()
    articulos = tienda.buscar(termino, tipos, plataformas)

    return articulos, time.perf_counter() - inicio


def validar_resultados(articulos, tipos, plataformas) -> list:
    '''
    Se conservan solo los productos bien formados y que corresponden a lo que pidio el usuario
    (tipos y plataformas).

    Sirve simplemente como un filtro adicional para verificar que cada tienda realizó su 
    búsqueda de manera adecuada. 

    Uso de la IA: 
        - La implementación de esta función fue una sugerencia de la IA para evitar posibles 
          errores al momento de construir el BST.
    '''
    if not isinstance(articulos, list):
        return []

    validos = []

    for articulo in articulos:

        if not (isinstance(articulo, dict) and CLAVES_RESULTADO <= articulo.keys()):
            continue

        precio = articulo['precio']

        precio_ok = isinstance(precio, int) and precio >= 0

        # Titulo y tienda deben ser texto
        textos_ok = (isinstance(articulo['titulo'], str) and articulo['titulo'].strip() != ''
                     and isinstance(articulo['tienda'], str))

        seleccion_ok = articulo['tipo'] in tipos and articulo['plataforma'] in plataformas

        if precio_ok and textos_ok and seleccion_ok:
            validos.append(articulo)

    return validos


##############################################
######   PROGRAMA PRINCIPAL (SERVIDOR)   #####
##############################################

try:
    print('--- SERVIDOR ---')

    print('\n Cargando tiendas...')
    # Lista de módulos que comparten algunos atributos
    tiendas = importar_modulos_tiendas()

    if not tiendas:
        print('No se ha podido importar ninguna tienda.')
        sys.exit()  # Detener la ejecución

    print(f'Tiendas disponibles: {", ".join(t.NOMBRE for t in tiendas)}')

    nombres_tiendas = [t.NOMBRE for t in tiendas]

    # ----- Creación del socket TCP del servidor ---------------
    SERVER_PORT = 12000
    serverSocket = socket(AF_INET, SOCK_STREAM)

    # Sugerencia de la IA -> Permite reutilizar el puerto al reiniciar el servidor
    # Evita bloqueos de tipo "dirección ya en uso"
    serverSocket.setsockopt(SOL_SOCKET, SO_REUSEADDR, 1)

    # Asociar al socket una dirección concreta
    serverSocket.bind(('', SERVER_PORT))

    serverSocket.listen(1)

    print('\nEl servidor está listo para recibir mensajes')
    # -----------------------------------------------------------

    while True:

        # Se esperan peticiones entrantes
        # Se crea otro socket para la comunicación con el cliente
        connectionSocket, addr = serverSocket.accept()

        print(f'\n -> Cliente conectado desde {addr[0]}:{addr[1]}')

        # Recién conectado no se ha construido ningún árbol (no se ha buscado nada)
        arbol = None

        # Manejo de errores de conexión con el cliente
        try:

            # Enviar las tiendas disponibles para la búsqueda
            mensaje_tiendas = json.dumps(nombres_tiendas) + '\n'

            # Sugerencia de la IA -> Incluir el salto de línea para delimitar dónde termina el mensaje y asegurar que el
            #                        cliente recibe la cadena JSON completa

            # Garantiza la entrega de todos los bytes
            connectionSocket.sendall(mensaje_tiendas.encode())

            conectado = True
            while conectado:
                # 1. Leer mensajes del usuario
                datos = b''

                while not datos.endswith(b'\n'):
                    # Se sigue leyendo hasta recibir el salto de línea que marca el final del mensaje
                    trozo = connectionSocket.recv(1024)

                    if not trozo:
                        # trozo = b''
                        raise ConnectionError('El cliente cerró la conexión')

                    datos = datos + trozo

                # [ accion_a_realizar, información para realizar la acción... ]
                peticion = json.loads(datos.decode())
                accion = peticion[0]

                if accion == 'buscar':
                    # petición = ['buscar', termino, tipos, plataformas]

                    termino = peticion[1]
                    tipos = tuple(peticion[2])
                    plataformas = tuple(peticion[3])

                    ########################
                    # Búsqueda concurrente #
                    ########################
                    # Todas las tiendas reciben (término, tipos, plataformas), y cada función se encarga de
                    # considerar únicamente lo que su tienda vende, adaptado a la consulta del usuario.

                    resultados = []  # Lista para guardar TODOS los artículos encontrados

                    print(
                        f'\n ---   Buscando {termino} en {len(tiendas)} tienda(s)...  ---\n')

                    # ///////////////////////  USO DE IA para la gestión de búsqueda concurrente /////////////////////////////////////

                    # Crear el grupo de hilos a los que se les puede encargar tareas
                    executor = ThreadPoolExecutor(
                        max_workers=min(MAX_HILOS, len(tiendas)))

                    # Diccionario de objetos 'Future', que básicamente representan un resultado que aun no existe, pero existirá
                    futuros = {executor.submit(
                        buscar_en_tienda, t, termino, tipos, plataformas): t.NOMBRE for t in tiendas}

                    # submit encarga a cada hilo a que ejecute la función buscar() para una tienda en concreto

                    try:
                        # Recoger resultados conforme van terminando
                        for futuro in as_completed(futuros, timeout=TIMEOUT_GLOBAL):
                            # Se entregan los futuros en el orden en el que van terminando
                            nombre_tienda = futuros[futuro]

                            try:
                                # Resultado de la búsqueda (buscar_en_tienda)
                                articulos, segundos = futuro.result()

                                validos = validar_resultados(
                                    articulos, tipos, plataformas)

                                linea = f'    Búsqueda en {nombre_tienda} finalizada: {len(validos)} articulo(s) en {segundos:.1f} s'
                                print(linea)

                                # Agregar los artículos validados de la pagina en cuestión a la lista resultados
                                resultados.extend(validos)

                            except Exception as e:
                                # Controlar posibles fallos de una tienda
                                print(
                                    f'    ERROR {nombre_tienda}: {type(e).__name__}: {e}')

                    except FuturesTimeout:
                        # Localizar tiendas que excedieron el tiempo de búsqueda
                        pendientes = [futuros[f]
                                      for f in futuros if not f.done()]

                        print(
                            f'    ERROR. Sin respuesta tras {TIMEOUT_GLOBAL} s: {", ".join(pendientes)}')

                    finally:
                        # Cerrar el grupo de hilos
                        executor.shutdown(wait=False, cancel_futures=True)
                    # ///////////////////////////////////////////////////////////////////////////////////////////////////////////////////

                    ######################
                    ## Construcción BST ##
                    ######################

                    if resultados:
                        # Se ha encontrado aunque sea un producto
                        arbol = BSTPrecio(resultados)
                        num_articulos = arbol._num_articulos
                        num_precios = arbol._num_nodos

                    else:
                        # No se encontró nada
                        arbol = None
                        num_articulos = 0
                        num_precios = 0

                    print(
                        f'\n{num_articulos} articulo(s) encontrados, con {num_precios} precio(s) distinto(s).')

                    # Informar al usuario sobre los resultados de la búsqueda
                    respuesta = {
                        'num_articulos': num_articulos,
                        'num_precios': num_precios
                    }

                    mensaje = json.dumps(respuesta) + '\n'
                    connectionSocket.sendall(mensaje.encode())

                elif accion == 'rango':
                    # peticion =  ['rango', minimo, maximo]
                    minimo = peticion[1]
                    maximo = peticion[2]

                    # JSON no puede representar math.inf, así que el cliente envía None
                    if maximo is None:
                        maximo = math.inf

                    # Devolver únicamente los artículos con precio dentro de [minimo, maximo]
                    articulos = arbol.rango_busqueda(minimo, maximo)
                    print(
                        f'    Consulta de rango [{minimo} - {maximo}] céntimos: {len(articulos)} articulo(s)')

                    # ---------- ENVIAR RESULTADOS DE BÚSQUEDA -----------------------------------------------------
                    # Se envía la lista de artículos con ese rango de precios
                    mensaje = json.dumps(articulos) + '\n'
                    connectionSocket.sendall(mensaje.encode())

                elif accion == 'salir':
                    conectado = False  # Salir del bucle

        except ConnectionError as e:
            print(f'    AVISO: Conexión perdida con el cliente: {e}')

        # Cerrar el socket de conexión
        connectionSocket.close()
        print(f'-> Cliente {addr[0]}:{addr[1]} desconectado')

except KeyboardInterrupt:
    # Ctrl+C
    print('\n\nServidor detenido.')

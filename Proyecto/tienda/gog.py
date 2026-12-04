import requests
from tienda.formateo_precio import precio_en_centimos
from tienda.filtros import busqueda_coincide_con_titulo

NOMBRE = 'GOG'
TIPOS = {'videojuego', 'dlc', 'otros'}
PLATAFORMAS = {'pc'}


def buscar(termino: str, tipos: tuple, plataformas: tuple) -> list:
    '''
    Realiza la búsqueda del usuario en el sitio web de GOG, y devuelve una lista de diccionarios, cada
    uno es un artículo, con las siguientes claves {'titulo', 'tipo', 'precio', 'tienda', 'plataforma'}

    Devuelve una lista vacía en el caso de que la tienda no venda artículos de interés para el 
    usuario.
    '''
    # Hacemos la selección de los tipos de productos ofertados, de acuerdo a cómo se solicitan a través de
    # la API REST de GOG
    tipos_gog = []
    for t in tipos:
        if t == 'videojuego':
            tipos_gog += ['game', 'pack']
        elif t == 'dlc':
            tipos_gog.append(t)
        elif t == 'otros':
            tipos_gog.append('extras')

    if 'pc' not in plataformas or not tipos_gog:
        # La tienda no vende esos artículos (GOG, solo vende juegos de ordenador)
        return []

    # --------------- Definición de parámetros de búsqueda para el método GET a la API REST de GOG -------------------------
    url = 'https://catalog.gog.com/v1/catalog'

    params_busqueda = {
        'query': f'like:{termino}',
        'productType': 'in:' + ','.join(tipos_gog),
        'order': 'desc:score',
        'limit': 48,
        'page': 1,
        'countryCode': 'ES',
        'locale': 'es-ES',
        'currencyCode': 'EUR',
    }

    try:
        respuesta = requests.get(url, params=params_busqueda, timeout=10)
        if respuesta.status_code != 200:
            return []

        # Convertir la respuesta a objetos nativos de Python
        coincidencias = respuesta.json()  # Obtener un diccionario

        # Lista de diccionarios -> c/u es un artículo concreto
        coincidencias = coincidencias.get('products', [])

        if not isinstance(coincidencias, list):
            return []

    except (requests.RequestException, ValueError, AttributeError):
        # Se excedió el timout, la respuesta no era JSON o coincidencias no era un diccionario
        return []

    # Recolectar de cada producto únicamente la información que nos interesa
    articulos = []

    # TRADUCTOR: producType de GOG -> tipos de producto establecidos en nuestro comparador de precios
    gog_a_tipos = {'game': 'videojuego',
                   'pack': 'videojuego', 'dlc': 'dlc', 'extras': 'otros'}

    for c in coincidencias:
        # c es un diccionario con toda la información de un artículo
        try:
            # Recolectar los datos con get() -> Si la clave no existe devuelve None
            titulo = c.get('title')
            tipo = gog_a_tipos.get(c.get('productType'))
            precio = precio_en_centimos((c.get('price') or {}).get('final'))

            if (not titulo) or (tipo is None) or (precio is None):
                # En caso de que falte cualquier dato, ese artículo no se considera -> Cambiar al siguiente producto
                continue

            if tipo not in tipos:
                # Se descartan tipos que no haya pedido explícitamente el usuario
                continue

            if not busqueda_coincide_con_titulo(termino, titulo):
                # Menos de la mitad de las palabras buscadas aparecen en el título
                continue  # Pasar al siguiente producto encontrado

            # Agregamos ese artículo a nuestra lista, con todas sus claves correspondientes
            articulos.append({
                'titulo': titulo,
                'tipo': tipo,
                'precio': precio,
                'tienda': NOMBRE,
                'plataforma': 'pc',
            })

        except (AttributeError, TypeError):
            continue

    return articulos

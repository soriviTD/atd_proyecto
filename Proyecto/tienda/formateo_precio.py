def precio_en_centimos(precio):
    '''
    Convierte un precio en euros a céntimos (int), venga en el formato que venga.

    Devuelve None si no se puede obtener un precio válido, para que la tienda
    descarte ese articulo.
    '''
    # 1. Sin precio
    if precio is None or isinstance(precio, bool):
        return None

    # 2. Ya es un numero solo hay que pasarlo a centimos
    if isinstance(precio, (int, float)):
        return round(precio * 100) if precio >= 0 else None

    # 3. Es un texto
    # limpiar la cadena
    texto = str(precio).strip().lower()
    if texto in ('gratis', 'free', 'gratuito'):
        return 0

    # Quedarse solo con los digitos y los separadores
    limpio = ''.join(car for car in texto if car.isdigit() or car in ',.')
    if not any(car.isdigit() for car in limpio):
        # no hay ningun numero
        return None

    # Decidir cual es el separador decimal
    if ',' in limpio and '.' in limpio:
        # Estan los dos: el que aparece ULTIMO es el decimal ('1.299,99' o '1,299.99')
        if limpio.rfind(',') > limpio.rfind('.'):
            limpio = limpio.replace('.', '').replace(',', '.')
        else:
            limpio = limpio.replace(',', '')
    elif ',' in limpio or '.' in limpio:
        separador = ',' if ',' in limpio else '.'
        enteros, _, decimales = limpio.rpartition(separador)
        if len(decimales) == 3:
            # '1.299' o '1,299': con 3 cifras detras es separador de miles
            limpio = limpio.replace(separador, '')
        else:
            limpio = limpio.replace(separador, '.')

    # Convertir a numero y luego a centimos
    try:
        return round(float(limpio) * 100)
    except ValueError:
        return None

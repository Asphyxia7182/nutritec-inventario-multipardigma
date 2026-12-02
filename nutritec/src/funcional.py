from functools import reduce
from src.modelos import Producto


def calcular_stock_neto(producto: Producto) -> int:
    return max(0, producto.stock_actual - producto.merma_mensual)


def calcular_valorizacion(producto: Producto) -> float:
    return round(calcular_stock_neto(producto) * producto.costo_unitario, 2)


def calcular_rotacion(producto: Producto) -> float:
    stock_neto = calcular_stock_neto(producto)
    if stock_neto == 0:
        return float(producto.salidas_mes)
    return round(producto.salidas_mes / stock_neto, 2)


def calcular_tasa_merma(producto: Producto) -> float:
    if producto.stock_actual == 0:
        return 0.0
    return round((producto.merma_mensual / producto.stock_actual) * 100, 2)


def generar_resumen_producto(producto: Producto) -> dict:
    return {
        "codigo": producto.codigo,
        "nombre": producto.nombre,
        "categoria": producto.categoria,
        "stock_neto": calcular_stock_neto(producto),
        "stock_minimo": producto.stock_minimo,
        "rotacion": calcular_rotacion(producto),
        "tasa_merma_pct": calcular_tasa_merma(producto),
        "valorizacion": calcular_valorizacion(producto),
    }


def procesar_inventario_funcional(productos: tuple[Producto, ...]) -> tuple[dict, ...]:
    return tuple(map(generar_resumen_producto, productos))


def filtrar_bajo_stock(productos: tuple[Producto, ...]) -> tuple[Producto, ...]:
    return tuple(
        filter(lambda p: calcular_stock_neto(p) <= p.stock_minimo, productos)
    )


def calcular_valor_total_inventario(productos: tuple[Producto, ...]) -> float:
    valorizaciones = map(calcular_valorizacion, productos)
    return round(reduce(lambda acc, val: acc + val, valorizaciones, 0.0), 2)


def valorizacion_por_categoria(productos: tuple[Producto, ...]) -> dict[str, float]:
    def acumular(acc: dict[str, float], producto: Producto) -> dict[str, float]:
        categoria = producto.categoria
        nuevo_valor = round(acc.get(categoria, 0.0) + calcular_valorizacion(producto), 2)
        return {**acc, categoria: nuevo_valor}

    return reduce(acumular, productos, {})

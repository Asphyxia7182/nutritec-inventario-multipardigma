"""
Version en Python de las mismas reglas que estan en reglas.pl.
Se usa de respaldo si SWI-Prolog no esta instalado y tambien para
comparar ambos enfoques en el informe.
"""
from src.funcional import calcular_stock_neto, calcular_tasa_merma
from src.modelos import Alerta, Producto, Proveedor


def es_proveedor_valido(proveedor: Proveedor, categoria: str) -> bool:
    return (
        proveedor.activo
        and proveedor.categoria_suministro == categoria
        and proveedor.calificacion >= 4.0
        and proveedor.tiempo_entrega_dias <= 5
    )


def buscar_proveedores_validos(
    proveedores: tuple[Proveedor, ...], categoria: str
) -> tuple[Proveedor, ...]:
    validos = filter(lambda p: es_proveedor_valido(p, categoria), proveedores)
    return tuple(sorted(validos, key=lambda p: (p.tiempo_entrega_dias, -p.calificacion)))


def seleccionar_mejor_proveedor(
    proveedores: tuple[Proveedor, ...], categoria: str
) -> Proveedor | None:
    validos = buscar_proveedores_validos(proveedores, categoria)
    return validos[0] if validos else None


def regla_reposicion_urgente(producto: Producto) -> bool:
    return calcular_stock_neto(producto) <= (producto.stock_minimo * 0.5)


def regla_reposicion_preventiva(producto: Producto) -> bool:
    stock_neto = calcular_stock_neto(producto)
    return (producto.stock_minimo * 0.5) < stock_neto <= producto.stock_minimo


def regla_riesgo_vencimiento(producto: Producto) -> bool:
    return producto.dias_vencimiento <= 15 and calcular_stock_neto(producto) > 0


def regla_merma_excesiva(producto: Producto) -> bool:
    return calcular_tasa_merma(producto) > 8.0


def inferir_cantidad_reposicion(producto: Producto, proveedor: Proveedor | None) -> int:
    stock_neto = calcular_stock_neto(producto)
    objetivo = int(producto.stock_minimo * 1.5)
    faltante = max(0, objetivo - stock_neto)
    if proveedor is None:
        return faltante
    return max(faltante, proveedor.pedido_minimo)


def detalle_alerta(tipo: str, producto: Producto) -> str:
    """Texto del detalle; lo comparten la version Prolog y la version Python."""
    neto = calcular_stock_neto(producto)
    if tipo == "REPOSICION_URGENTE":
        return f"Stock neto ({neto}) debajo del 50% del minimo ({producto.stock_minimo})"
    if tipo == "REPOSICION_PREVENTIVA":
        return f"Stock neto ({neto}) en zona de reorden (minimo {producto.stock_minimo})"
    if tipo == "RIESGO_VENCIMIENTO":
        return f"Lote vence en {producto.dias_vencimiento} dias con {neto} unidades en stock"
    return f"Merma mensual de {calcular_tasa_merma(producto)}% supera el umbral permitido del 8%"


def evaluar_producto(producto: Producto, proveedores: tuple[Proveedor, ...]) -> list[Alerta]:
    alertas: list[Alerta] = []
    mejor = seleccionar_mejor_proveedor(proveedores, producto.categoria)
    nombre_prov = (
        f"{mejor.razon_social} ({mejor.tiempo_entrega_dias}d)" if mejor else "Sin proveedor valido"
    )

    def nueva(tipo: str, prioridad: str, prov: str, cantidad: int) -> Alerta:
        return Alerta(producto.codigo, producto.nombre, tipo, prioridad,
                      detalle_alerta(tipo, producto), prov, cantidad)

    if regla_reposicion_urgente(producto):
        alertas.append(nueva("REPOSICION_URGENTE", "ALTA", nombre_prov,
                             inferir_cantidad_reposicion(producto, mejor)))
    elif regla_reposicion_preventiva(producto):
        alertas.append(nueva("REPOSICION_PREVENTIVA", "MEDIA", nombre_prov,
                             inferir_cantidad_reposicion(producto, mejor)))
    if regla_riesgo_vencimiento(producto):
        alertas.append(nueva("RIESGO_VENCIMIENTO", "ALTA", "Aplicar despacho FEFO", 0))
    if regla_merma_excesiva(producto):
        alertas.append(nueva("MERMA_EXCESIVA", "MEDIA", "Auditoria de almacenamiento", 0))
    return alertas


def ejecutar_motor_inferencia(
    productos: tuple[Producto, ...], proveedores: tuple[Proveedor, ...]
) -> tuple[Alerta, ...]:
    resultado: list[Alerta] = []
    for producto in productos:
        resultado.extend(evaluar_producto(producto, proveedores))
    return tuple(resultado)

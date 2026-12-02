import csv
from pathlib import Path
from src.modelos import Alerta, Producto, Proveedor


def cargar_productos(ruta: Path) -> tuple[Producto, ...]:
    productos: list[Producto] = []
    with ruta.open(mode="r", encoding="utf-8", newline="") as archivo:
        lector = csv.DictReader(archivo)
        for fila in lector:
            productos.append(
                Producto(
                    codigo=fila["codigo"],
                    nombre=fila["nombre"],
                    categoria=fila["categoria"],
                    stock_actual=int(fila["stock_actual"]),
                    stock_minimo=int(fila["stock_minimo"]),
                    merma_mensual=int(fila["merma_mensual"]),
                    salidas_mes=int(fila["salidas_mes"]),
                    costo_unitario=float(fila["costo_unitario"]),
                    dias_vencimiento=int(fila["dias_vencimiento"]),
                    proveedor_id=fila["proveedor_id"],
                )
            )
    return tuple(productos)


def cargar_proveedores(ruta: Path) -> tuple[Proveedor, ...]:
    proveedores: list[Proveedor] = []
    with ruta.open(mode="r", encoding="utf-8", newline="") as archivo:
        lector = csv.DictReader(archivo)
        for fila in lector:
            proveedores.append(
                Proveedor(
                    proveedor_id=fila["proveedor_id"],
                    razon_social=fila["razon_social"],
                    categoria_suministro=fila["categoria_suministro"],
                    tiempo_entrega_dias=int(fila["tiempo_entrega_dias"]),
                    calificacion=float(fila["calificacion"]),
                    activo=fila["activo"].strip().lower() == "true",
                    pedido_minimo=int(fila["pedido_minimo"]),
                )
            )
    return tuple(proveedores)


def guardar_alertas(ruta: Path, alertas: tuple[Alerta, ...]) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    campos = [
        "codigo_producto",
        "nombre_producto",
        "tipo_alerta",
        "prioridad",
        "detalle",
        "proveedor_sugerido",
        "cantidad_sugerida",
    ]
    with ruta.open(mode="w", encoding="utf-8", newline="") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=campos)
        escritor.writeheader()
        for alerta in alertas:
            escritor.writerow(alerta.__dict__)


def registrar_producto(ruta: Path, producto: Producto) -> None:
    campos = [
        "codigo",
        "nombre",
        "categoria",
        "stock_actual",
        "stock_minimo",
        "merma_mensual",
        "salidas_mes",
        "costo_unitario",
        "dias_vencimiento",
        "proveedor_id",
    ]
    with ruta.open(mode="a", encoding="utf-8", newline="") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=campos)
        escritor.writerow(producto.__dict__)

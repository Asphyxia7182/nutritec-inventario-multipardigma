"""
Motor logico de Nutritec.

Las reglas viven en reglas.pl (SWI-Prolog). Este modulo solo:
  1. convierte los productos y proveedores en hechos Prolog,
  2. lanza swipl y le pide las alertas,
  3. lee lo que Prolog imprime y lo convierte en objetos Alerta.

Si swipl no esta instalado, usa reglas_python.py (mismas reglas en Python).
"""
import shutil
import subprocess
import tempfile
from pathlib import Path

from src import reglas_python
from src.modelos import Alerta, Producto, Proveedor

RUTA_REGLAS = Path(__file__).resolve().parent / "reglas.pl"

# Dice que motor se uso en la ultima consulta ("SWI-Prolog" o "Python (respaldo)")
MOTOR_USADO = "sin consultar"


def prolog_disponible() -> bool:
    return shutil.which("swipl") is not None


def _atomo(texto: str) -> str:
    """Escribe un texto como atomo Prolog entre comillas simples."""
    limpio = texto.replace("\\", "\\\\").replace("'", "\\'")
    return f"'{limpio}'"


def _hechos(productos: tuple[Producto, ...], proveedores: tuple[Proveedor, ...]) -> str:
    lineas = [":- encoding(utf8)."]
    for p in productos:
        lineas.append(
            f"producto({_atomo(p.codigo)}, {_atomo(p.nombre)}, {_atomo(p.categoria)}, "
            f"{p.stock_actual}, {p.stock_minimo}, {p.merma_mensual}, {p.salidas_mes}, "
            f"{p.costo_unitario!r}, {p.dias_vencimiento}, {_atomo(p.proveedor_id)})."
        )
    for v in proveedores:
        lineas.append(
            f"proveedor({_atomo(v.proveedor_id)}, {_atomo(v.razon_social)}, "
            f"{_atomo(v.categoria_suministro)}, {v.tiempo_entrega_dias}, "
            f"{v.calificacion!r}, {'true' if v.activo else 'false'}, {v.pedido_minimo})."
        )
    return "\n".join(lineas) + "\n"


def _consultar_prolog(
    productos: tuple[Producto, ...], proveedores: tuple[Proveedor, ...]
) -> list[str]:
    """Escribe los hechos, ejecuta emitir_todo/0 y devuelve las lineas impresas."""
    with tempfile.TemporaryDirectory() as carpeta:
        ruta_hechos = Path(carpeta) / "hechos.pl"
        ruta_hechos.write_text(_hechos(productos, proveedores), encoding="utf-8")
        proceso = subprocess.run(
            ["swipl", "-q", "-g", "emitir_todo", "-t", "halt",
             str(RUTA_REGLAS), str(ruta_hechos)],
            capture_output=True, text=True, encoding="utf-8", timeout=30,
        )
    if proceso.returncode != 0:
        raise RuntimeError(f"swipl fallo: {proceso.stderr.strip() or proceso.stdout.strip()}")
    return proceso.stdout.splitlines()


def _alertas_desde_prolog(
    lineas: list[str], productos: tuple[Producto, ...], proveedores: tuple[Proveedor, ...]
) -> tuple[Alerta, ...]:
    por_codigo = {p.codigo: p for p in productos}
    por_id = {v.proveedor_id: v for v in proveedores}
    alertas: list[Alerta] = []
    for linea in lineas:
        if not linea.startswith("ALERTA|"):
            continue
        _, codigo, tipo, prioridad, prov_id, cantidad = linea.split("|")
        producto = por_codigo[codigo]
        if tipo == "RIESGO_VENCIMIENTO":
            sugerido = "Aplicar despacho FEFO"
        elif tipo == "MERMA_EXCESIVA":
            sugerido = "Auditoria de almacenamiento"
        elif prov_id == "NINGUNO":
            sugerido = "Sin proveedor valido"
        else:
            v = por_id[prov_id]
            sugerido = f"{v.razon_social} ({v.tiempo_entrega_dias}d)"
        alertas.append(Alerta(
            codigo_producto=codigo,
            nombre_producto=producto.nombre,
            tipo_alerta=tipo,
            prioridad=prioridad,
            detalle=reglas_python.detalle_alerta(tipo, producto),
            proveedor_sugerido=sugerido,
            cantidad_sugerida=int(cantidad),
        ))
    return tuple(alertas)


def ejecutar_motor_inferencia(
    productos: tuple[Producto, ...], proveedores: tuple[Proveedor, ...]
) -> tuple[Alerta, ...]:
    global MOTOR_USADO
    if prolog_disponible():
        try:
            lineas = _consultar_prolog(productos, proveedores)
            MOTOR_USADO = "SWI-Prolog"
            return _alertas_desde_prolog(lineas, productos, proveedores)
        except (RuntimeError, subprocess.SubprocessError, ValueError, KeyError) as error:
            print(f"[aviso] Fallo la consulta a Prolog ({error}). Se usa el respaldo en Python.")
    MOTOR_USADO = "Python (respaldo)"
    return reglas_python.ejecutar_motor_inferencia(productos, proveedores)


def buscar_proveedores_validos(
    proveedores: tuple[Proveedor, ...], categoria: str
) -> tuple[Proveedor, ...]:
    if prolog_disponible():
        try:
            lineas = _consultar_prolog((), proveedores)
            por_id = {v.proveedor_id: v for v in proveedores}
            for linea in lineas:
                if linea.startswith(f"VALIDOS|{categoria}|"):
                    ids = linea.split("|")[2]
                    return tuple(por_id[i] for i in ids.split(",") if i)
            return ()
        except (RuntimeError, subprocess.SubprocessError, ValueError, KeyError):
            pass
    return reglas_python.buscar_proveedores_validos(proveedores, categoria)

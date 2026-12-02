from dataclasses import dataclass


@dataclass(frozen=True)
class Producto:
    codigo: str
    nombre: str
    categoria: str
    stock_actual: int
    stock_minimo: int
    merma_mensual: int
    salidas_mes: int
    costo_unitario: float
    dias_vencimiento: int
    proveedor_id: str


@dataclass(frozen=True)
class Proveedor:
    proveedor_id: str
    razon_social: str
    categoria_suministro: str
    tiempo_entrega_dias: int
    calificacion: float
    activo: bool
    pedido_minimo: int


@dataclass(frozen=True)
class Alerta:
    codigo_producto: str
    nombre_producto: str
    tipo_alerta: str
    prioridad: str
    detalle: str
    proveedor_sugerido: str
    cantidad_sugerida: int

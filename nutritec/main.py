from pathlib import Path
from src import motor_logico
from src.analisis import ejecutar_analisis_estadistico
from src.funcional import (
    calcular_valor_total_inventario,
    filtrar_bajo_stock,
    procesar_inventario_funcional,
    valorizacion_por_categoria,
)
from src.modelos import Producto
from src.motor_logico import buscar_proveedores_validos, ejecutar_motor_inferencia
from src.persistencia import (
    cargar_productos,
    cargar_proveedores,
    guardar_alertas,
    registrar_producto,
)


class SistemaInventarioNutritec:
    def __init__(self, ruta_base: Path) -> None:
        self.ruta_inventario = ruta_base / "data" / "inventario.csv"
        self.ruta_proveedores = ruta_base / "data" / "proveedores.csv"
        self.carpeta_salida = ruta_base / "output"
        self.productos = cargar_productos(self.ruta_inventario)
        self.proveedores = cargar_proveedores(self.ruta_proveedores)

    def recargar_datos(self) -> None:
        self.productos = cargar_productos(self.ruta_inventario)
        self.proveedores = cargar_proveedores(self.ruta_proveedores)

    def mostrar_modulo_funcional(self) -> None:
        print("\n=== MODULO FUNCIONAL: STOCK, ROTACION Y VALORIZACION ===")
        resumen = procesar_inventario_funcional(self.productos)
        print(f"{'CODIGO':<8} {'PRODUCTO':<28} {'NETO':>5} {'MIN':>5} {'ROT':>6} {'MERMA%':>7} {'VALOR (S/)':>12}")
        print("-" * 78)
        for item in resumen:
            print(
                f"{item['codigo']:<8} {item['nombre']:<28} {item['stock_neto']:>5} "
                f"{item['stock_minimo']:>5} {item['rotacion']:>6.2f} "
                f"{item['tasa_merma_pct']:>6.2f}% {item['valorizacion']:>11.2f}"
            )

        total = calcular_valor_total_inventario(self.productos)
        por_cat = valorizacion_por_categoria(self.productos)
        bajo_stock = filtrar_bajo_stock(self.productos)

        print(f"\nValorizacion total del inventario: S/ {total:,.2f}")
        print(f"Productos bajo stock minimo: {len(bajo_stock)}")
        print("Valorizacion por categoria:")
        for cat, monto in por_cat.items():
            print(f"  - {cat}: S/ {monto:,.2f}")

    def mostrar_modulo_logico(self) -> None:
        print("\n=== MODULO LOGICO: REGLAS DE REPOSICION, PROVEEDORES Y ALERTAS ===")
        alertas = ejecutar_motor_inferencia(self.productos, self.proveedores)
        print(f"Motor usado: {motor_logico.MOTOR_USADO}")
        ruta_alertas = self.carpeta_salida / "alertas_reposicion.csv"
        guardar_alertas(ruta_alertas, alertas)

        for alerta in alertas:
            print(
                f"[{alerta.prioridad}] {alerta.tipo_alerta} | "
                f"{alerta.codigo_producto} - {alerta.nombre_producto}"
            )
            print(f"    Detalle: {alerta.detalle}")
            print(
                f"    Accion/Proveedor: {alerta.proveedor_sugerido} "
                f"| Cantidad sugerida: {alerta.cantidad_sugerida}"
            )

        print("\nProveedores validos por categoria (activos, calificacion >= 4.0, entrega <= 5d):")
        categorias = sorted({p.categoria for p in self.productos})
        for cat in categorias:
            validos = buscar_proveedores_validos(self.proveedores, cat)
            nombres = ", ".join(p.razon_social for p in validos) or "Ninguno"
            print(f"  - {cat}: {nombres}")

        print(f"\nAlertas exportadas a: {ruta_alertas}")

    def mostrar_analisis_datos(self) -> None:
        print("\n=== ANALISIS ESTADISTICO (NUMPY Y PANDAS) ===")
        resultado = ejecutar_analisis_estadistico(self.ruta_inventario, self.carpeta_salida)
        for clave, valor in resultado["kpis"].items():
            print(f"  - {clave}: {valor}")

        print("\nResumen agrupado por categoria:")
        print(resultado["resumen_categoria"].to_string(index=False))

        print("\nGraficos generados:")
        for ruta in resultado["graficos"]:
            print(f"  - {ruta}")

    def registrar_nuevo_producto(self) -> None:
        print("\n=== REGISTRO DE NUEVO PRODUCTO (PERSISTENCIA CSV) ===")
        try:
            nuevo = Producto(
                codigo=input("Codigo (ej. NUT-015): ").strip(),
                nombre=input("Nombre del producto: ").strip(),
                categoria=input("Categoria (Aves/Porcinos/Vacunos/Insumos/Suplementos): ").strip(),
                stock_actual=int(input("Stock actual: ")),
                stock_minimo=int(input("Stock minimo: ")),
                merma_mensual=int(input("Merma mensual: ")),
                salidas_mes=int(input("Salidas del mes: ")),
                costo_unitario=float(input("Costo unitario (S/): ")),
                dias_vencimiento=int(input("Dias para vencimiento: ")),
                proveedor_id=input("ID proveedor (ej. PRV-01): ").strip(),
            )
        except ValueError:
            print("Dato invalido: los campos numericos deben ser numeros. No se registro nada.")
            return
        registrar_producto(self.ruta_inventario, nuevo)
        self.recargar_datos()
        print("Producto registrado y persistido correctamente en inventario.csv.")

    def ejecutar_reporte_completo(self) -> None:
        self.mostrar_modulo_funcional()
        self.mostrar_modulo_logico()
        self.mostrar_analisis_datos()

    def iniciar_menu(self) -> None:
        opciones = {
            "1": self.mostrar_modulo_funcional,
            "2": self.mostrar_modulo_logico,
            "3": self.mostrar_analisis_datos,
            "4": self.registrar_nuevo_producto,
            "5": self.ejecutar_reporte_completo,
        }
        while True:
            print("\n========================================================")
            print(" CONTROL DE INVENTARIO Y ALERTAS - NUTRITEC E.I.R.L.")
            print("========================================================")
            print("1. Calculos funcionales (stock neto, rotacion, valorizacion)")
            print("2. Motor logico (alertas, reposicion y proveedores validos)")
            print("3. Analisis estadistico con NumPy/pandas y graficos")
            print("4. Registrar nuevo producto en CSV")
            print("5. Ejecutar reporte completo")
            print("0. Salir")

            opcion = input("Seleccione una opcion: ").strip()
            if opcion == "0":
                break
            accion = opciones.get(opcion)
            if accion:
                accion()
            else:
                print("Opcion no valida.")


if __name__ == "__main__":
    sistema = SistemaInventarioNutritec(Path(__file__).resolve().parent)
    sistema.iniciar_menu()

from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


def ejecutar_analisis_estadistico(ruta_csv: Path, carpeta_salida: Path) -> dict:
    carpeta_salida.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(ruta_csv)

    df["stock_neto"] = np.maximum(0, df["stock_actual"] - df["merma_mensual"])
    df["valorizacion"] = np.round(df["stock_neto"] * df["costo_unitario"], 2)
    df["rotacion"] = np.where(
        df["stock_neto"] > 0,
        np.round(df["salidas_mes"] / df["stock_neto"].replace(0, np.nan), 2),
        df["salidas_mes"].astype(float),
    )
    df["tasa_merma_pct"] = np.where(
        df["stock_actual"] > 0,
        np.round((df["merma_mensual"] / df["stock_actual"].replace(0, np.nan)) * 100, 2),
        0.0,
    )

    kpis_numpy = {
        "total_productos": int(df["codigo"].count()),
        "stock_neto_total": int(np.sum(df["stock_neto"])),
        "valorizacion_total": round(float(np.sum(df["valorizacion"])), 2),
        "valorizacion_media": round(float(np.mean(df["valorizacion"])), 2),
        "valorizacion_mediana": round(float(np.median(df["valorizacion"])), 2),
        "valorizacion_desv_std": round(float(np.std(df["valorizacion"], ddof=1)), 2),
        "rotacion_media": round(float(np.mean(df["rotacion"])), 2),
        "rotacion_p75": round(float(np.percentile(df["rotacion"], 75)), 2),
        "merma_promedio_pct": round(float(np.mean(df["tasa_merma_pct"])), 2),
    }

    resumen_categoria = (
        df.groupby("categoria", as_index=False)
        .agg(
            productos=("codigo", "count"),
            stock_neto_total=("stock_neto", "sum"),
            valorizacion_total=("valorizacion", "sum"),
            rotacion_promedio=("rotacion", "mean"),
        )
        .sort_values(by="valorizacion_total", ascending=False)
    )
    resumen_categoria["rotacion_promedio"] = resumen_categoria["rotacion_promedio"].round(2)

    ruta_graf_1 = carpeta_salida / "valorizacion_por_categoria.png"
    plt.figure(figsize=(8, 5))
    plt.bar(
        resumen_categoria["categoria"],
        resumen_categoria["valorizacion_total"],
        color="#2B6CB0",
    )
    plt.title("Valorizacion Total del Inventario por Categoria (S/)")
    plt.xlabel("Categoria")
    plt.ylabel("Valorizacion (S/)")
    plt.grid(axis="y", linestyle="--", alpha=0.5)
    plt.tight_layout()
    plt.savefig(ruta_graf_1, dpi=150)
    plt.close()

    ruta_graf_2 = carpeta_salida / "stock_neto_vs_minimo.png"
    indices = np.arange(len(df))
    ancho = 0.38
    plt.figure(figsize=(11, 5))
    plt.bar(indices - ancho / 2, df["stock_neto"], width=ancho, label="Stock Neto", color="#38A169")
    plt.bar(indices + ancho / 2, df["stock_minimo"], width=ancho, label="Stock Minimo", color="#E53E3E")
    plt.xticks(indices, df["codigo"], rotation=45)
    plt.title("Comparativa de Stock Neto vs Stock Minimo por Producto")
    plt.xlabel("Codigo de Producto")
    plt.ylabel("Unidades (Sacos)")
    plt.legend()
    plt.grid(axis="y", linestyle="--", alpha=0.5)
    plt.tight_layout()
    plt.savefig(ruta_graf_2, dpi=150)
    plt.close()

    ruta_graf_3 = carpeta_salida / "rotacion_por_producto.png"
    df_rot = df.sort_values(by="rotacion", ascending=True)
    plt.figure(figsize=(9, 6))
    plt.barh(df_rot["nombre"], df_rot["rotacion"], color="#D69E2E")
    plt.title("Indice de Rotacion Mensual por Producto")
    plt.xlabel("Rotacion (Salidas / Stock Neto)")
    plt.grid(axis="x", linestyle="--", alpha=0.5)
    plt.tight_layout()
    plt.savefig(ruta_graf_3, dpi=150)
    plt.close()

    return {
        "dataframe": df,
        "kpis": kpis_numpy,
        "resumen_categoria": resumen_categoria,
        "graficos": [ruta_graf_1, ruta_graf_2, ruta_graf_3],
    }

"""Proyecto EDA: campañas de marketing de una entidad bancaria portuguesa."""

from pathlib import Path
import unicodedata

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
FIGURES = ROOT / "figures"


def normalizar_fecha_es(serie: pd.Series) -> pd.Series:
    """Convierte fechas con nombres de meses españoles a datetime."""
    meses = {
        "enero": "01", "febrero": "02", "marzo": "03", "abril": "04",
        "mayo": "05", "junio": "06", "julio": "07", "agosto": "08",
        "septiembre": "09", "setiembre": "09", "octubre": "10",
        "noviembre": "11", "diciembre": "12",
    }

    def convertir(valor):
        if pd.isna(valor):
            return pd.NaT
        texto = unicodedata.normalize("NFKD", str(valor).lower())
        texto = "".join(c for c in texto if not unicodedata.combining(c))
        for mes, numero in meses.items():
            texto = texto.replace(mes, numero)
        return pd.to_datetime(texto, format="%d-%m-%Y", errors="coerce")

    return serie.map(convertir)


def cargar_datos() -> tuple[pd.DataFrame, pd.DataFrame]:
    banco = pd.read_csv(RAW / "bank-additional.csv")
    hojas = pd.read_excel(RAW / "customer-details.xlsx", sheet_name=None)
    clientes = []
    for anio, hoja in hojas.items():
        hoja = hoja.copy()
        hoja["cohorte_hoja"] = int(anio)
        clientes.append(hoja)
    return banco, pd.concat(clientes, ignore_index=True)


def limpiar_y_unir(banco: pd.DataFrame, clientes: pd.DataFrame) -> pd.DataFrame:
    # Se eliminan columnas índice creadas al exportar los archivos.
    banco = banco.drop(columns=["Unnamed: 0"], errors="ignore").drop_duplicates()
    clientes = clientes.drop(columns=["Unnamed: 0"], errors="ignore").drop_duplicates()

    # Estandarización de texto y fechas.
    categoricas = ["job", "marital", "education", "contact", "poutcome", "y"]
    for col in categoricas:
        banco[col] = banco[col].astype("string").str.strip().str.lower()
    banco["date"] = normalizar_fecha_es(banco["date"])
    clientes["Dt_Customer"] = pd.to_datetime(clientes["Dt_Customer"], errors="coerce")

    # Algunas magnitudes económicas usan coma decimal en el CSV.
    columnas_numericas = [
        "age", "duration", "campaign", "pdays", "previous", "emp.var.rate",
        "cons.price.idx", "cons.conf.idx", "euribor3m", "nr.employed",
        "latitude", "longitude",
    ]
    for col in columnas_numericas:
        banco[col] = pd.to_numeric(
            banco[col].astype("string").str.replace(",", ".", regex=False),
            errors="coerce",
        )

    # Los valores desconocidos se conservan como categoría para no inventar perfiles.
    for col in ["job", "marital", "education"]:
        banco[col] = banco[col].fillna("unknown")

    # Variables binarias: categoría -1 = dato no informado.
    for col in ["default", "housing", "loan"]:
        banco[col] = banco[col].fillna(-1).astype("int8")

    # Imputación robusta de variables continuas con su mediana.
    for col in ["age", "cons.price.idx", "euribor3m"]:
        banco[col] = banco[col].fillna(banco[col].median())

    # pdays=999 significa que no hubo contacto previo, no 999 días reales.
    banco["contacto_previo"] = np.where(banco["pdays"].eq(999), "no", "si")
    banco["pdays_limpio"] = banco["pdays"].mask(banco["pdays"].eq(999))
    banco["conversion"] = banco["y"].eq("yes").astype("int8")
    banco["grupo_edad"] = pd.cut(
        banco["age"], bins=[0, 29, 39, 49, 59, np.inf],
        labels=["<30", "30-39", "40-49", "50-59", "60+"],
    )
    banco["contact_year"] = banco["date"].dt.year.astype("Int64")
    banco["contact_month"] = banco["date"].dt.month.astype("Int64")
    clientes["antiguedad_cliente_dias"] = (
        banco["date"].max() - clientes["Dt_Customer"]
    ).dt.days

    # Validación de la relación: ID es único en ambos archivos.
    if banco["id_"].duplicated().any() or clientes["ID"].duplicated().any():
        raise ValueError("Hay identificadores duplicados; debe revisarse la unión.")
    datos = banco.merge(clientes, left_on="id_", right_on="ID", how="left", validate="one_to_one")
    return datos


def crear_graficos(datos: pd.DataFrame) -> None:
    sns.set_theme(style="whitegrid", palette="deep")
    FIGURES.mkdir(parents=True, exist_ok=True)

    fig, ax = plt.subplots(figsize=(7, 4))
    porcentajes = datos["y"].value_counts(normalize=True).mul(100).reindex(["no", "yes"])
    sns.barplot(x=porcentajes.index, y=porcentajes.values, ax=ax)
    ax.set(title="Resultado de la campaña", xlabel="Suscripción", ylabel="Porcentaje (%)")
    for i, valor in enumerate(porcentajes):
        ax.text(i, valor + 1, f"{valor:.1f}%", ha="center")
    fig.tight_layout(); fig.savefig(FIGURES / "01_conversion.png", dpi=150); plt.close(fig)

    tasas_job = datos.groupby("job", observed=True)["conversion"].agg(["mean", "count"])
    tasas_job = tasas_job[tasas_job["count"] >= 100].sort_values("mean")
    fig, ax = plt.subplots(figsize=(8, 6))
    sns.barplot(x=tasas_job["mean"] * 100, y=tasas_job.index, ax=ax)
    ax.set(title="Tasa de conversión por profesión", xlabel="Conversión (%)", ylabel="Profesión")
    fig.tight_layout(); fig.savefig(FIGURES / "02_conversion_profesion.png", dpi=150); plt.close(fig)

    fig, ax = plt.subplots(figsize=(8, 5))
    sns.boxplot(data=datos, x="y", y="duration", showfliers=False, ax=ax)
    ax.set(title="Duración de la llamada según resultado", xlabel="Suscripción", ylabel="Segundos")
    fig.tight_layout(); fig.savefig(FIGURES / "03_duracion_resultado.png", dpi=150); plt.close(fig)

    tasas_prev = datos.groupby("poutcome")["conversion"].mean().sort_values().mul(100)
    fig, ax = plt.subplots(figsize=(7, 4))
    sns.barplot(x=tasas_prev.index, y=tasas_prev.values, ax=ax)
    ax.set(title="Conversión según campaña anterior", xlabel="Resultado anterior", ylabel="Conversión (%)")
    fig.tight_layout(); fig.savefig(FIGURES / "04_resultado_anterior.png", dpi=150); plt.close(fig)

    numericas = ["age", "duration", "campaign", "previous", "emp.var.rate",
                 "cons.price.idx", "cons.conf.idx", "euribor3m", "nr.employed",
                 "Income", "Kidhome", "Teenhome", "NumWebVisitsMonth", "conversion"]
    fig, ax = plt.subplots(figsize=(12, 9))
    sns.heatmap(datos[numericas].corr(), cmap="coolwarm", center=0, ax=ax)
    ax.set_title("Matriz de correlaciones")
    fig.tight_layout(); fig.savefig(FIGURES / "05_correlaciones.png", dpi=150); plt.close(fig)


def guardar_resumenes(datos: pd.DataFrame) -> None:
    PROCESSED.mkdir(parents=True, exist_ok=True)
    datos.to_csv(PROCESSED / "bank_marketing_limpio.csv", index=False)
    datos.describe(include="all").transpose().to_csv(
        PROCESSED / "resumen_descriptivo.csv"
    )
    (datos.groupby("job")["conversion"].agg(registros="size", conversion="mean")
     .sort_values("conversion", ascending=False)
     .to_csv(PROCESSED / "conversion_por_profesion.csv"))


def main() -> None:
    banco, clientes = cargar_datos()
    print(f"Banco en bruto: {banco.shape}; clientes en bruto: {clientes.shape}")
    print("Nulos principales antes de limpiar:")
    print(banco.isna().sum().sort_values(ascending=False).head(10))
    datos = limpiar_y_unir(banco, clientes)
    print(f"Dataset final: {datos.shape}")
    print(f"Coincidencias de clientes: {datos['ID'].notna().sum():,} de {len(datos):,}")
    print(f"Tasa de conversión: {datos['conversion'].mean():.2%}")
    print(datos.groupby("y")[["duration", "campaign", "age", "Income"]].median())
    guardar_resumenes(datos)
    crear_graficos(datos)
    print("Análisis finalizado. Revisa data/processed y figures.")


if __name__ == "__main__":
    main()

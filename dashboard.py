"""Dashboard del mercado laboral peruano (Streamlit + Plotly).

Lee los archivos de la carpeta exportacion/ y muestra indicadores y gráficos.
Uso:  streamlit run dashboard.py
"""
from datetime import datetime

import pandas as pd
import plotly.express as px
import streamlit as st

import config

ARCHIVO_CONVOCATORIAS = config.DIR_EXPORTACION / "convocatorias.csv"
ARCHIVO_COMPETENCIAS = config.DIR_EXPORTACION / "competencias.csv"

RANGOS = ["Menos de 2 000", "2 000 a 3 999", "4 000 a 5 999", "6 000 a más"]
SIN_SALARIO = "No publicado"

st.set_page_config(page_title="Mercado laboral peruano", layout="wide")


# ---------------------------------------------------------------------------
# 1. Carga y transformación de los datos
# ---------------------------------------------------------------------------
def marca_de_archivos():
    """Fecha de modificación de los CSV: si cambian, los datos se leen otra vez."""
    return (ARCHIVO_CONVOCATORIAS.stat().st_mtime,
            ARCHIVO_COMPETENCIAS.stat().st_mtime)


@st.cache_data
def cargar_datos(marca):
    """Lee los CSV y prepara las columnas."""
    convocatorias = pd.read_csv(ARCHIVO_CONVOCATORIAS, encoding="utf-8-sig")
    competencias = pd.read_csv(ARCHIVO_COMPETENCIAS, encoding="utf-8-sig")

    # Tipos de datos
    for columna in ("salario_minimo", "salario_maximo"):
        convocatorias[columna] = pd.to_numeric(convocatorias[columna], errors="coerce")
    convocatorias["vacantes"] = (
        pd.to_numeric(convocatorias["vacantes"], errors="coerce").fillna(1).astype(int))
    fechas = pd.to_datetime(convocatorias["fecha_limite"], errors="coerce", utc=True)
    convocatorias["fecha_limite"] = fechas.dt.tz_localize(None).dt.normalize()

    # Valores vacíos en columnas de texto
    convocatorias["departamento"] = convocatorias["departamento"].fillna("No especificado")
    convocatorias["modalidad"] = convocatorias["modalidad"].fillna("No especificada")

    # Columnas derivadas
    convocatorias["tiene_salario"] = convocatorias["salario_minimo"].notna().map(
        {True: "Con salario", False: "Sin salario"})
    rango = pd.cut(convocatorias["salario_minimo"], bins=[0, 2000, 4000, 6000, float("inf")],
                   labels=RANGOS, right=False).astype("object")
    convocatorias["rango_salarial"] = rango.fillna(SIN_SALARIO)
    return convocatorias, competencias


# ---------------------------------------------------------------------------
# 2. Funciones para los gráficos
# ---------------------------------------------------------------------------
def miles(numero):
    """12345 -> '12 345'."""
    return f"{numero:,.0f}".replace(",", " ")


def barras_horizontales(tabla, columna, titulo, top=None):
    """Barras horizontales con el número de avisos de cada categoría."""
    conteo = tabla[columna].value_counts().reset_index()
    conteo.columns = [columna, "avisos"]
    if top:
        conteo = conteo.head(top)
    figura = px.bar(conteo, x="avisos", y=columna, orientation="h",
                    text="avisos", title=titulo)
    figura.update_yaxes(categoryorder="total ascending", title=None)
    figura.update_xaxes(title=None)
    return figura


def aplicar_filtro(tabla, columna, valores):
    """Si hay valores elegidos, deja solo esas filas; si no, no filtra."""
    return tabla[tabla[columna].isin(valores)] if valores else tabla


# ---------------------------------------------------------------------------
# 3. Verificación de los archivos
# ---------------------------------------------------------------------------
if not (ARCHIVO_CONVOCATORIAS.exists() and ARCHIVO_COMPETENCIAS.exists()):
    st.error("No se encontraron los CSV en la carpeta 'exportacion'. "
             "Genérelos con mongoexport (sección 4.9) y recargue la página.")
    st.stop()

# ---------------------------------------------------------------------------
# 4. Barra lateral: botón de recarga y filtros
# ---------------------------------------------------------------------------
st.sidebar.title("Mercado laboral peruano")

if st.sidebar.button("Recargar datos", type="primary"):
    st.cache_data.clear()                      # olvida los datos leídos
    for clave in ("f_area", "f_departamento", "f_modalidad"):
        st.session_state.pop(clave, None)      # y reinicia los filtros
    st.rerun()

convocatorias, competencias = cargar_datos(marca_de_archivos())
ultima = datetime.fromtimestamp(marca_de_archivos()[0])
st.sidebar.caption(f"CSV actualizado: {ultima:%d/%m/%Y %H:%M}")

st.sidebar.subheader("Filtros")
areas = st.sidebar.multiselect(
    "Área profesional", sorted(convocatorias["area_profesional"].unique()), key="f_area")
departamentos = st.sidebar.multiselect(
    "Departamento", sorted(convocatorias["departamento"].unique()), key="f_departamento")
modalidades = st.sidebar.multiselect(
    "Modalidad", sorted(convocatorias["modalidad"].unique()), key="f_modalidad")

filtrado = aplicar_filtro(convocatorias, "area_profesional", areas)
filtrado = aplicar_filtro(filtrado, "departamento", departamentos)
filtrado = aplicar_filtro(filtrado, "modalidad", modalidades)

# La relación entre las dos tablas es la columna url.
competencias_filtradas = competencias[competencias["url"].isin(filtrado["url"])]

if filtrado.empty:
    st.warning("Ningún aviso cumple con los filtros elegidos.")
    st.stop()

# ---------------------------------------------------------------------------
# 5. Indicadores
# ---------------------------------------------------------------------------
st.title("Demanda laboral en el Perú")
st.caption("Fuente: convocatoriasdetrabajo.com | Datos almacenados en MongoDB")

con_salario = filtrado["salario_minimo"].notna().sum()
columnas = st.columns(4)
columnas[0].metric("Total de avisos", miles(len(filtrado)))
columnas[1].metric("Total de vacantes", miles(filtrado["vacantes"].sum()))
columnas[2].metric("Entidades", miles(filtrado["entidad"].nunique()))
columnas[3].metric("Avisos con salario", f"{100 * con_salario / len(filtrado):.1f} %")

# ---------------------------------------------------------------------------
# 6. Páginas del dashboard
# ---------------------------------------------------------------------------
pestana_resumen, pestana_salarios, pestana_competencias, pestana_datos = st.tabs(
    ["Resumen", "Salarios", "Competencias", "Datos"])

with pestana_resumen:
    izquierda, derecha = st.columns(2)
    izquierda.plotly_chart(
        barras_horizontales(filtrado, "area_profesional", "Avisos por área profesional"),
        width="stretch")
    derecha.plotly_chart(
        barras_horizontales(filtrado, "departamento", "Top 10 de departamentos", top=10),
        width="stretch")

    izquierda, derecha = st.columns(2)
    modalidad = filtrado["modalidad"].value_counts().reset_index()
    modalidad.columns = ["modalidad", "avisos"]
    izquierda.plotly_chart(
        px.bar(modalidad, x="modalidad", y="avisos", text="avisos",
               title="Avisos por modalidad de contratación"),
        width="stretch")
    plazos = filtrado.groupby("fecha_limite").size().reset_index(name="avisos")
    derecha.plotly_chart(
        px.bar(plazos, x="fecha_limite", y="avisos", title="Avisos según su fecha límite"),
        width="stretch")

with pestana_salarios:
    izquierda, derecha = st.columns(2)
    izquierda.plotly_chart(
        px.pie(filtrado, names="tiene_salario", hole=0.5,
               title="¿Los avisos publican remuneración?"),
        width="stretch")

    promedio = (filtrado.groupby("area_profesional")["salario_minimo"].mean()
                .dropna().round(0).reset_index())
    figura = px.bar(promedio, x="salario_minimo", y="area_profesional", orientation="h",
                    text="salario_minimo", title="Salario mínimo promedio por área (S/)")
    figura.update_yaxes(categoryorder="total ascending", title=None)
    figura.update_xaxes(title=None)
    derecha.plotly_chart(figura, width="stretch")

    # Barras apiladas al 100 %: qué tramos salariales hay dentro de cada área.
    tramos = filtrado.groupby(["area_profesional", "rango_salarial"]).size().reset_index(name="avisos")
    figura = px.bar(tramos, x="avisos", y="area_profesional", color="rango_salarial",
                    orientation="h", title="Rangos salariales por área profesional",
                    category_orders={"rango_salarial": RANGOS + [SIN_SALARIO]})
    figura.update_layout(barnorm="percent")
    figura.update_yaxes(title=None)
    figura.update_xaxes(title="% de avisos")
    st.plotly_chart(figura, width="stretch")

with pestana_competencias:
    if competencias_filtradas.empty:
        st.info("No hay competencias detectadas para los avisos filtrados.")
    else:
        avisos_con_competencias = competencias_filtradas["url"].nunique()
        st.metric("Avisos con competencias detectadas",
                  f"{100 * avisos_con_competencias / len(filtrado):.1f} %")
        izquierda, derecha = st.columns(2)
        izquierda.plotly_chart(
            barras_horizontales(competencias_filtradas, "competencia",
                                "Top 10 de competencias más mencionadas", top=10),
            width="stretch")

        top = competencias_filtradas["competencia"].value_counts().head(10).index
        por_area = (competencias_filtradas[competencias_filtradas["competencia"].isin(top)]
                    .groupby(["competencia", "area_profesional"]).size().reset_index(name="menciones"))
        figura = px.bar(por_area, x="menciones", y="competencia", color="area_profesional",
                        orientation="h", title="Competencias del Top 10 según el área")
        figura.update_yaxes(categoryorder="total ascending", title=None)
        derecha.plotly_chart(figura, width="stretch")

with pestana_datos:
    columnas_tabla = ["titulo", "entidad", "area_profesional", "departamento", "modalidad",
                      "vacantes", "salario_minimo", "salario_maximo", "fecha_limite", "url"]
    st.dataframe(filtrado[columnas_tabla], width="stretch", hide_index=True)
    st.download_button("Descargar avisos filtrados (CSV)",
                       filtrado[columnas_tabla].to_csv(index=False).encode("utf-8-sig"),
                       file_name="avisos_filtrados.csv", mime="text/csv")

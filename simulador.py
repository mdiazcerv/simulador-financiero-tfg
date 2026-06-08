import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import os

# 1. CONFIGURACIÓN Y CARGA DE DATOS
st.set_page_config(page_title="Simulador TFG - Mercedes", layout="wide")

@st.cache_data 
def cargar_datos():
    directorio_actual = os.path.dirname(os.path.abspath(__file__))
    ruta_excel = os.path.join(directorio_actual, 'TFG3.xlsx')
    df = pd.read_excel(ruta_excel, sheet_name='Cálculos', header=1)
    return df[df['Edad'] <= 67].reset_index(drop=True)

df_base = cargar_datos()

st.title("Simulador Financiero Comparativo")

# 2. BARRA LATERAL
def get_parametros_perfil(perfil_nombre):
    if perfil_nombre == "Conservador":
        return 0.02, 0.01, "green"
    elif perfil_nombre == "Medio":
        return 0.04, 0.08, "orange"
    else:
        return 0.07, 0.17, "red"

def get_perfil_dinamico(edad_actual, edad_corte_1, perfil_t1, edad_corte_2, perfil_t2, perfil_t3):
    if edad_actual < edad_corte_1:
        return get_parametros_perfil(perfil_t1)
    elif edad_actual < edad_corte_2:
        return get_parametros_perfil(perfil_t2)
    else:
        return get_parametros_perfil(perfil_t3)

with st.sidebar:
    st.header("Configuración")
    perfil = st.selectbox(
        "Perfil de Inversión",
        ["Conservador", "Medio", "Agresivo", "Dinámico"]
    )
    
    info_perfiles = {
        "Conservador": "Rentabilidad esperada: 2% · Volatilidad: 1%",
        "Medio":       "Rentabilidad esperada: 4% · Volatilidad: 8%",
        "Agresivo":    "Rentabilidad esperada: 7% · Volatilidad: 17%",
        "Dinámico":    "⚙️ Configura tu propia estrategia por tramos de edad",
    }
    st.caption(info_perfiles[perfil])
    
    escenario_ui = st.selectbox(
        "Tipo de Escenario",
        ["Educación Pública", "Educación Privada", "Educación Pública Sin compra de vivienda"]
    )
    
    dict_escenarios = {
        "Educación Pública": "Ahorro (Ed Publica)",
        "Educación Privada": "Ahorro (Ed Privada)",
        "Educación Pública Sin compra de vivienda": "Ahorro sin comprar vivienda"
    }
    col_objetivo = dict_escenarios[escenario_ui]
    
    escenario_ui = st.selectbox(
        "Tipo de Escenario",
        ["Educación Pública", "Educación Privada", "Educación Pública Sin compra de vivienda"]
    )
    
    dict_escenarios = {
        "Educación Pública": "Ahorro (Ed Publica)",
        "Educación Privada": "Ahorro (Ed Privada)",
        "Educación Pública Sin compra de vivienda": "Ahorro sin comprar vivienda"
    }
    col_objetivo = dict_escenarios[escenario_ui]

    # Parámetros según perfil
    edad_corte_1 = edad_corte_2 = None
    perfil_t1 = perfil_t2 = perfil_t3 = None

    if perfil != "Dinámico":
        R, V, color = get_parametros_perfil(perfil)
    else:
        st.divider()
        st.subheader("⚙️ Estrategia Dinámica")
        st.caption("Define qué perfil usar en cada etapa de tu vida laboral.")

        # Tramo 1
        col_a, col_b = st.columns(2)
        with col_a:
            edad_corte_1 = st.number_input(
                "Hasta qué edad (tramo 1)",
                min_value=23, max_value=65, value=45,
                help="El tramo 1 va desde los 22 años hasta esta edad"
            )
        with col_b:
            perfil_t1 = st.selectbox(
                "Perfil tramo 1",
                ["Conservador", "Medio", "Agresivo"],
                index=2,
                key="t1"
            )

        # Tramo 2
        col_c, col_d = st.columns(2)
        with col_c:
            edad_corte_2 = st.number_input(
                "Hasta qué edad (tramo 2)",
                min_value=int(edad_corte_1) + 1,
                max_value=66,
                value=min(60, int(edad_corte_1) + 1),
                help=f"El tramo 2 va desde los {int(edad_corte_1)} años hasta esta edad"
            )
        with col_c:
            perfil_t2 = st.selectbox(
                "Perfil tramo 2",
                ["Conservador", "Medio", "Agresivo"],
                index=1,
                key="t2"
            )

       # Tramo 3 (siempre hasta 67)
        perfil_t3 = st.selectbox(
            f"Perfil de {int(edad_corte_2)} a 67 años (tramo 3)",
            ["Conservador", "Medio", "Agresivo"],
            index=1,  # Medio por defecto, sin forzar conservador
            key="t3"
        
        )

        # Resumen visual de la estrategia
        st.info(
            f"📋 **Tu estrategia:**\n\n"
            f"- 22 → {int(edad_corte_1)} años: **{perfil_t1}**\n"
            f"- {int(edad_corte_1)} → {int(edad_corte_2)} años: **{perfil_t2}**\n"
            f"- {int(edad_corte_2)} → 67 años: **{perfil_t3}**"
        )
        color = "purple"

    st.divider()
    st.header("Ajustes Generales")
    capital_ajustado = st.number_input(
        "Capital Inicial (€)",
        value=float(df_base.loc[0, col_objetivo])
    )

    st.divider()
    st.header("Esfuerzo de Ahorro Temporal")
    st.info("Configura un aumento de ahorro mensual para un periodo específico.")
    
    extra_mensual_euros = st.number_input("Cantidad extra a ahorrar al mes (€)", value=0, step=50)
    extra_anual = extra_mensual_euros * 12
    
    edad_min = int(df_base['Edad'].min())
    edad_max = int(df_base['Edad'].max())
    rango_edad = st.slider(
        "Periodo de aplicación (Edad)",
        edad_min, edad_max,
        (edad_min, edad_min + 4)
    )

# 3. PROCESAMIENTO (MONTE CARLO)
n_sim = 1000
pasos = len(df_base)
resultados = np.zeros((n_sim, pasos))

ahorro_final_por_año = []
for t in range(pasos):
    if t == 0:
        ahorro_anual = 0
    else:
        ahorro_neto_excel = df_base.loc[t, col_objetivo] - df_base.loc[t-1, col_objetivo]
        ahorro_anual = ahorro_neto_excel
        edad_actual = df_base.loc[t, 'Edad']
        if rango_edad[0] <= edad_actual <= rango_edad[1]:
            ahorro_anual += extra_anual
    ahorro_final_por_año.append(ahorro_anual)

for i in range(n_sim):
    patrimonio = capital_ajustado
    shocks = np.random.normal(0, 1, pasos)
    for t in range(1, pasos):
        edad_actual = df_base.loc[t, 'Edad']

        # Selección de parámetros según perfil estático o dinámico
        if perfil == "Dinámico":
            R_t, V_t, _ = get_perfil_dinamico(
                edad_actual,
                edad_corte_1, perfil_t1,
                edad_corte_2, perfil_t2,
                perfil_t3
            )
        else:
            R_t, V_t = R, V

        factor = np.exp((R_t - 0.5 * V_t**2) + V_t * shocks[t])
        patrimonio *= factor
        patrimonio += ahorro_final_por_año[t]
        resultados[i, t] = patrimonio

# 4. CÁLCULOS ESTADÍSTICOS
media = np.mean(resultados, axis=0)
p10 = np.percentile(resultados, 10, axis=0)
p90 = np.percentile(resultados, 90, axis=0)

col1, col2 = st.columns([1, 3])

with col1:
    st.metric("Patrimonio Medio Esperado", f"{media[-1]:,.2f} €")
    st.write(f"**Escenario:** {escenario_ui}")
    st.write(f"**Perfil:** {perfil}")
    
    if perfil == "Dinámico":
        st.caption(
            f"22→{int(edad_corte_1)}: {perfil_t1} · "
            f"{int(edad_corte_1)}→{int(edad_corte_2)}: {perfil_t2} · "
            f"{int(edad_corte_2)}→67: {perfil_t3}"
        )
    
    st.metric(label="Escenario Optimista (P90)", value=f"{p90[-1]:,.2f} €")
    st.metric(label="Escenario Pesimista (P10)", value=f"{p10[-1]:,.2f} €")
    
    st.divider()
    sin_inversion = capital_ajustado + sum(ahorro_final_por_año)
    st.warning(f"**Capital sin inversión:** {sin_inversion:,.2f} €.")
    diferencia = media[-1] - sin_inversion
    st.success(f"La inversión te aporta un extra de **{diferencia:,.2f} €**.")

with col2:
    plt.style.use('seaborn-v0_8-whitegrid')
    fig, ax = plt.subplots(figsize=(10, 5.5))
    
    for i in range(15):
        ax.plot(df_base['Edad'], resultados[i, :], color='gray', alpha=0.1, lw=0.8)

    ax.fill_between(df_base['Edad'], p10, p90, color=color, alpha=0.15, label="Rango Probabilístico")
    ax.plot(df_base['Edad'], media, color=color, lw=2.5, label=f"Media {perfil}")

    # Líneas verticales de cambio de tramo para perfil dinámico
    if perfil == "Dinámico":
        _, _, color_t1 = get_parametros_perfil(perfil_t1)
        _, _, color_t2 = get_parametros_perfil(perfil_t2)
        _, _, color_t3 = get_parametros_perfil(perfil_t3)

        ax.axvline(x=edad_corte_1, color='gray', linestyle='--', lw=1.2, alpha=0.7)
        ax.axvline(x=edad_corte_2, color='gray', linestyle='--', lw=1.2, alpha=0.7)

        y_max = ax.get_ylim()[1]
        mitad_t1 = (22 + edad_corte_1) / 2
        mitad_t2 = (edad_corte_1 + edad_corte_2) / 2
        mitad_t3 = (edad_corte_2 + 67) / 2

        ax.text(mitad_t1, y_max * 0.95, perfil_t1,
                ha='center', fontsize=9, color=color_t1, fontweight='bold')
        ax.text(mitad_t2, y_max * 0.95, perfil_t2,
                ha='center', fontsize=9, color=color_t2, fontweight='bold')
        ax.text(mitad_t3, y_max * 0.95, perfil_t3,
                ha='center', fontsize=9, color=color_t3, fontweight='bold')

    ax.yaxis.set_major_formatter(ticker.FuncFormatter(lambda x, p: f'{x/1e6:.1f}M€'))
    ax.set_title(
        f"Evolución: Perfil {perfil} | Escenario: {escenario_ui}",
        fontsize=14, fontweight='bold'
    )
    ax.set_xlabel("Edad (años)")
    ax.set_ylabel("Patrimonio")
    ax.grid(alpha=0.3, linestyle='--')
    ax.legend()
    st.pyplot(fig, clear_figure=True)

    # Mensajes de viabilidad
    min_media = np.min(media)
    min_p10 = np.min(p10)

    if min_media < 0:
        idx_neg = np.where(media < 0)[0][0]
        edad_neg = df_base.loc[idx_neg, 'Edad']
        st.error(
            f"**¡Ojo! Sin ayuda externa no puedes llevar a cabo este plan.** "
            f"Tu valor medio cae por debajo de cero ({min_media:,.2f} €) a los "
            f"{edad_neg} años. Esto indica que los gastos superan tu capacidad financiera actual."
        )
    elif min_p10 < 0:
        idx_neg_p10 = np.where(p10 < 0)[0][0]
        edad_neg_p10 = df_base.loc[idx_neg_p10, 'Edad']
        st.warning(
            f"**Ten en cuenta el escenario pesimista:** En condiciones de mercado "
            f"desfavorables, tu plan no sería viable a los {edad_neg_p10} años. "
            f"Aunque de media sales adelante, el 10% de las simulaciones muestran "
            f"que entrarías en números rojos ({min_p10:,.2f} €)."
        )

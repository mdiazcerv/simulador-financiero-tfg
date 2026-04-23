import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker

# 1. CONFIGURACIÓN Y CARGA DE DATOS
st.set_page_config(page_title="Simulador TFG - Mercedes", layout="wide")

@st.cache_data 
def cargar_datos():
    df = pd.read_excel('TFG3.xlsx', sheet_name='Cálculos', header=1)
    return df[df['Edad'] <= 67].reset_index(drop=True)

df_base = cargar_datos()

st.title("Simulador Financiero Comparativo")

# 2. BARRA LATERAL (SELECTORES)
with st.sidebar:
    st.header("Configuración")
    
    # Selector de Perfil
    perfil = st.selectbox("Perfil de Inversión", ["Conservador", "Medio", "Agresivo"])
    
    # Selector de Escenario (Vinculado a tus columnas de Excel)
    escenario_ui = st.selectbox("Tipo de Escenario", 
                                 ["Educación Pública", "Educación Privada", "Educación Pública Sin compra de vivienda"])
    
    # Mapeo de la selección a la columna real del Excel
    dict_escenarios = {
        "Educación Pública": "Ahorro (Ed Publica)",
        "Educación Privada": "Ahorro (Ed Privada)",
        "Educación Pública Sin compra de vivienda": "Ahorro sin comprar vivienda"
    }
    col_objetivo = dict_escenarios[escenario_ui]

    # Parámetros de mercado
    if perfil == "Conservador": R, V, color = 0.02, 0.01, "green"
    elif perfil == "Medio": R, V, color = 0.04, 0.08, "orange"
    else: R, V, color = 0.07, 0.17, "red"

    st.divider()
    st.header("Ajustes")
    capital_ajustado = st.number_input("Capital Inicial (€)", value=float(df_base.loc[0, col_objetivo]))
    variacion_ahorro = st.slider("Ajustar ahorro mensual (%)", -50, 50, 0)

# 3. PROCESAMIENTO (MONTE CARLO)
n_sim = 1000
pasos = len(df_base)
resultados = np.zeros((n_sim, pasos))

for i in range(n_sim):
    patrimonio = capital_ajustado
    shocks = np.random.normal(0, 1, pasos)
    
    for t in range(1, pasos):
        factor = np.exp((R - 0.5 * V**2) + V * shocks[t])
        patrimonio *= factor
        
        # Flujo de caja del Excel según escenario seleccionado
        ahorro_excel = df_base.loc[t, col_objetivo] - df_base.loc[t-1, col_objetivo]
        patrimonio += ahorro_excel * (1 + variacion_ahorro / 100)
        resultados[i, t] = patrimonio

# 4. CÁLCULOS ESTADÍSTICOS
media = np.mean(resultados, axis=0)
p10 = np.percentile(resultados, 10, axis=0)
p90 = np.percentile(resultados, 90, axis=0)

# Cálculo de "Sin Inversión" (Solo suma de flujos del Excel)
sin_inversion = capital_ajustado + (df_base[col_objetivo].iloc[-1] - df_base[col_objetivo].iloc[0]) * (1 + variacion_ahorro/100)

# 5. VISUALIZACIÓN
col1, col2 = st.columns([1, 3])

with col1:
    st.metric("Patrimonio Medio Esperado", f"{media[-1]:,.2f} €")
    st.write(f"**Escenario:** {escenario_ui}")
    st.write(f"**Perfil:** {perfil}")

    # Escenario Optimista (P90) - En verde
    st.metric(
        label="Escenario Optimista (Mejor caso)", 
        value=f"{p90[-1]:,.2f} €", 
        delta="Top 10% mejores", 
        delta_color="normal"
    )
    
    # Escenario Pesimista (P10) - En rojo
    st.metric(
        label="Escenario Pesimista (Peor caso)", 
        value=f"{p10[-1]:,.2f} €", 
        delta="Bottom 10% peores", 
        delta_color="inverse"
    )
    
    st.divider()
    # MENSAJE DE CAPITAL SIN INVERTIR
    st.warning(f"**Capital sin inversión:** Si no invirtieras nada y solo guardaras el dinero bajo el colchón, a los 67 años acabarías con **{sin_inversion:,.2f} €**.")
    
    diferencia = media[-1] - sin_inversion
    st.success(f"La inversión te aporta un extra de **{diferencia:,.2f} €** de media.")

with col2:
    fig, ax = plt.subplots(figsize=(10, 5.5))
    ax.fill_between(df_base['Edad'], p10, p90, color=color, alpha=0.1, label="Rango Probabilístico")
    ax.plot(df_base['Edad'], media, color=color, lw=2.5, label=f"Media {perfil}")
    
    ax.yaxis.set_major_formatter(ticker.FuncFormatter(lambda x, p: f'{x/1e6:.1f}M€'))
    
    # Título que combina todo
    ax.set_title(f"Evolución: Perfil {perfil} | Escenario: {escenario_ui}", fontsize=14)
    ax.set_xlabel("Edad (años)")
    ax.set_ylabel("Patrimonio")
    ax.grid(alpha=0.2)
    ax.legend()
    st.pyplot(fig)

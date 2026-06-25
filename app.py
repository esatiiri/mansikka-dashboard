import streamlit as st
import numpy as np
import matplotlib.pyplot as plt
from sklearn.linear_model import LinearRegression

# Säädetään sivun asettelu leveäksi heti alussa
st.set_page_config(layout="wide")

# =====================================================================
# 1. TIETEELLINEN VIETEDATA
# =====================================================================
lajike_kirjasto = {
    'Mara de Bois (Jatkuvasatoinen)': {
        'X': np.array([[18, 0.0], [18, 2.19], [12, 0.0], [16, 0.0]]),
        'y_sato': np.array([178.2, 153.3, 135.0, 155.0])
    },
    'Elsanta (Kerransatoava)': {
        'X': np.array([[18, 0.0], [18, 2.19], [12, 0.0], [16, 0.0]]),
        'y_sato': np.array([110.0, 120.0, 85.0, 100.0])
    }
}

def laske_sato(lajike, valotunnit, uva):
    X = lajike_kirjasto[lajike]['X']
    y = lajike_kirjasto[lajike]['y_sato']
    malli = LinearRegression().fit(X, y)
    return max(0.0, malli.predict([[valotunnit, uva]])[0])

# =====================================================================
# 2. VERKKOSIVUN RAKENNE JA SIVUPALKKI (SIDEBAR) SAAÄTIMILLE
# =====================================================================
st.title("🍓 Vertikaaliviljelyn Investointilaskuri & Skenaariotyökalu")
st.markdown("Tämä työkalu yhdistää vertaisarvioidun biologisen tutkimusdatan dynaamiseen 10 vuoden elinkaarikustannusmalliin sijoittaja-analyysia varten.")

st.sidebar.header("🕹️ Ohjausparametrit")

# Biologiset säätimet sivupalkissa
lajike = st.sidebar.selectbox('Valitse mansikkalajike:', list(lajike_kirjasto.keys()))
valotunnit = st.sidebar.slider('Valojakso (tuntia/vrk):', 10, 24, 16)
uva = st.sidebar.slider('UVA-valon osuus (%):', 0.0, 4.0, 1.0, 0.1)
kasvit = st.sidebar.slider('Laitoksen kasvikapasiteetti (kpl):', 1000, 50000, 5000, 1000)

st.sidebar.markdown("---")
st.sidebar.header("💶 Talous- ja riskiparametrit")

# Taloudelliset säätimet sivupalkissa
capex = st.sidebar.slider('Alkuinvestointi / CapEx (€):', 20000, 500000, 150000, 5000)
kiintea_opex = st.sidebar.slider('Kiinteä OpEx (€/vuosi):', 2000, 100000, 12000, 1000)
sahko_hinta = st.sidebar.slider('Sähkön keskihinta (€/kWh):', 0.05, 0.50, 0.12, 0.01)
myyntihinta = st.sidebar.slider('Mansikan tukkumyyntihinta (€/kg):', 5.0, 25.0, 14.0, 0.5)
korko_pct = st.sidebar.slider('Diskonttauskorko / WACC (%):', 0.0, 15.0, 6.0, 0.5)

# SIJOITTAJATASON LISÄYS: Satotappioriski (Crop Failure Margin)
tappioriski = st.sidebar.slider('⚠️ Biologinen satotappioriski (%):', 0, 50, 5, 1)

# =====================================================================
# 3. TALOUDELLINEN LASKENTAMOOTTORI
# =====================================================================
# Biologinen vaste ja riskikorjaus
raakasato_g = laske_sato(lajike, valotunnit, uva)
riskikorjattu_sato_g = raakasato_g * (1.0 - (tappioriski / 100.0))
kokonaissato_kg = (riskikorjattu_sato_g * kasvit) / 1000.0

# Kustannukset
led_teho_kW = (kasvit / 5000) * 15.0
kulutus_kWh = led_teho_kW * valotunnit * 300
energia_kulut = kulutus_kWh * sahko_hinta
vuosi_OpEx = kiintea_opex + energia_kulut
vuosi_tulo = kokonaissato_kg * myyntihinta
vuotuinen_liikevoitto = vuosi_tulo - vuosi_OpEx

# 10 vuoden elinkaari
vuodet = np.arange(0, 11)
kassavirta = np.zeros(11)
nykyarvo_kassavirta = np.zeros(11)

kassavirta[0] = -capex
nykyarvo_kassavirta[0] = -capex

r = korko_pct / 100.0
for v in range(1, 11):
    kassavirta[v] = vuotuinen_liikevoitto
    nykyarvo_kassavirta[v] = vuotuinen_liikevoitto / ((1 + r) ** v)
    
kumulatiivinen_kassavirta = np.cumsum(kassavirta)
npv = np.sum(nykyarvo_kassavirta)

# =====================================================================
# 4. TULOSTEN ESITTÄMINEN PÄÄSIVULLA (DASHBOARD-ASENTELU)
# =====================================================================
# Luodaan kolme vierekkäistä laatikkoa avaintunnusluvuille (KPI)
col1, col2, col3 = st.columns(3)

with col1:
    st.metric(label="Vuosituotanto (Riskikorjattu)", value=f"{kokonaissato_kg:.1f} kg", delta=f"-{tappioriski}% riskivaraus")
with col2:
    st.metric(label="Vuotuinen liikevoitto", value=f"{vuotuinen_liikevoitto:,.2f} €")
with col3:
    if npv > 0:
        st.metric(label="Nettonykyarvo (NPV)", value=f"{npv:,.2f} €", delta="✔️ Kannattava")
    else:
        st.metric(label="Nettonykyarvo (NPV)", value=f"{npv:,.2f} €", delta="❌ Epäkannattava", delta_color="inverse")

st.markdown("---")

# Jaetaan loppusivu kahteen sarakkeeseen: vasemmalle kuvaaja, oikealle kriittinen analyysi
graafi_col, teksti_col = st.columns([2, 1])

with graafi_col:
    st.subheader("📊 10 vuoden kumulatiivinen kassavirta (Payback-käyrä)")
    fig, ax = plt.subplots(figsize=(10, 4.5))
    ax.plot(vuodet, kumulatiivinen_kassavirta, color='forestgreen', marker='o', lw=2.5, label='Kertynyt kassavirta')
    ax.axhline(0, color='red', linestyle='--', alpha=0.7)
    ax.set_xlabel("Elinkaaren vuodet")
    ax.set_ylabel("Kertynyt raha (€)")
    ax.set_xticks(vuodet)
    ax.grid(True, linestyle=':', alpha=0.6)
    if kumulatiivinen_kassavirta[-1] > 0:
        ax.fill_between(vuodet, kumulatiivinen_kassavirta, 0, where=(kumulatiivinen_kassavirta >= 0), color='green', alpha=0.1)
    st.pyplot(fig)

with teksti_col:
    st.subheader("🔍 Sijoittaja-analyysi")
    break_even = vuon_OpEx = vuosi_OpEx / kokonaissato_kg if kokonaissato_kg > 0 else 0
    st.write(f"**Kriittinen Break-Even hinta:** {break_even:.2f} €/kg")
    st.write(f"**Sähkökustannusten osuus OpExista:** {(energia_kulut/vuosi_OpEx)*100:.1f} %")
    st.write(f"**Pääoman tuottovaatimus (WACC):** {korko_pct} %")
    
    if npv > 0:
        st.success("Malli osoittaa, että hanke on vakaalla pohjalla annetuilla riskiparametreilla ja kattaa pääomakustannukset.")
    else:
        st.error("Hanke ei täytä sijoittajan tuottovaatimusta. Suositellaan CapExin leikkaamista tai kasvikapasiteetin nostamista skaalaetujen saavuttamiseksi.")
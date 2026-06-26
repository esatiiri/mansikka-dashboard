import streamlit as st
import numpy as np
import matplotlib.pyplot as plt

st.set_page_config(layout="wide")

# =====================================================================
# 1. KÄYTTÖLIITTYMÄ / SIVUPALKKI
# =====================================================================
st.title("🍓 Strateginen Vertikaaliviljelyn Malli- ja Skaalautuvuuslaskuri")
st.markdown("Määritä testattavan mansikkalajikkeen parametrit ja laitolaitoksen kokoluokka. Ohjelma laskee automaattisesti skaalaedut ja vertilee neljää eri tuotantomallia.")

st.sidebar.header("📋 Testilajikkeen Biologiset Parametrit")
lajike_nimi = st.sidebar.text_input("Lajikkeen nimi:", "Koe-lajike X")
potenniaalinen_sato = st.sidebar.slider("Teoreettinen maksimisato (g/kasvi/vuosi):", 50, 300, 150)
valontarve_h = st.sidebar.slider("Optimaalinen valojakso (tuntia/vrk):", 12, 24, 16)
stressi_herkkyys = st.sidebar.slider("Herkkyys olosuhdemuutoksille (1=Kestävä, 5=Erittäin herkkä):", 1, 5, 3)

st.sidebar.markdown("---")
st.sidebar.header("🚀 TUOTANNON SKAALAUTUVUUS")

# UUSI KESKEINEN SÄÄDIN: Skaalataan tuotantolaitoksen kokoa
kasvimaara = st.sidebar.slider("Laitoksen kokonaiskasvimäärä (kpl):", 1000, 50000, 5000, 1000)

st.sidebar.markdown("---")
st.sidebar.header("💶 Markkinahinnat")
perus_sahko = st.sidebar.slider("Sähkön markkinahinta (€/kWh):", 0.05, 0.40, 0.12)
myyntihinta = st.sidebar.slider("Mansikan myyntihinta (€/kg):", 6.0, 24.0, 14.0)

# =====================================================================
# 2. MATEMAATTINEN SKAALAUTUVUUSMALLI (Williamsin sääntö teollisuuteen)
# =====================================================================
# Määritetään peruskustannukset 5 000 kasvin "referenssilaitokselle"
BASE_CAPEX = 100000
BASE_OPEX = 15000
BASE_PLANTS = 5000

# Skaalauskerroin (0.6 - 0.8 tarkoittaa, että kustannukset kasvavat hitaammin kuin koko)
# High Tech skaalautuu parhaiten automaation takia, Käsityövaltainen huonoiten (työvoima kasvaa lineaarisesti)
scaling_exponents = {
    "High Tech": 0.65,       # Erittäin hyvät skaalaedut suurena
    "Kiertotalous": 0.70,    # Hyvät skaalaedut energiasymbioosista
    "Huoltovarmuus": 0.75,   # Kohtalaiset skaalaedut
    "Käsityövaltainen": 0.90 # Huonot skaalaedut (ihmisten määrää pitää lisätä melkein suoraan)
}

vuodet = np.arange(0, 11)

def laske_mallin_elinkaari(malli_nimi, capex_kerroin, opex_kerroin, sahko_kerroin, sato_kerroin, riski_lisa):
    # Lasketaan skaalaussuhde suhteessa 5000 kasvin perustasoon
    skaalaussuhde = kasvimaara / BASE_PLANTS
    exp = scaling_exponents[malli_nimi]
    
    # Kustannukset muuttuvat epälineaarisesti: r = (koko2 / koko1)^exp
    m_capex = (BASE_CAPEX * capex_kerroin) * (skaalaussuhde ** exp)
    m_kiintea_opex = (BASE_OPEX * opex_kerroin) * (skaalaussuhde ** exp)
    m_sahko = perus_sahko * sahko_kerroin
    
    # Biologinen vaste riskikorjauksella
    kokonaisriski = (stressi_herkkyys * 0.04) + riski_lisa
    todellinen_yksikkosato = potenniaalinen_sato * sato_kerroin * (1.0 - kokonaisriski)
    kokonaissato_kg = (todellinen_yksikkosato * kasvimaara) / 1000.0
    
    # Sähkönkulutus (valaistus skaalautuu lineaarisesti kasvimäärän mukana)
    led_teho_kW = (kasvimaara / 5000) * (15.0 if malli_nimi == "High Tech" else 10.0)
    kulutus_kWh = led_teho_kW * valontarve_h * 300
    energia_kulut = kulutus_kWh * m_sahko
    
    m_kokonais_opex = m_kiintea_opex + energia_kulut
    vuosi_tulo = kokonaissato_kg * myyntihinta
    vuosikate = vuosi_tulo - m_kokonais_opex
    
    # 10 vuoden kassavirta
    kassavirta = np.zeros(11)
    kassavirta[0] = -m_capex
    for v in range(1, 11):
        kassavirta[v] = vuosikate
    kumulatiivinen = np.cumsum(kassavirta)
    
    # NPV (6% diskonttauskorko)
    nykyarvo = -m_capex + sum([vuosikate / ((1 + 0.06)**v) for v in range(1, 11)])
    
    return {
        'Sato': kokonaissato_kg,
        'CapEx': m_capex,
        'OpEx': m_kokonais_opex,
        'Vuosikate': vuosikate,
        'NPV': nykyarvo,
        'Kassavirta': kumulatiivinen,
        'BreakEven': m_kokonais_opex / kokonaissato_kg if kokonaissato_kg > 0 else 0
    }

# Ajetaan elinkaarilaskenta
high_tech = laske_mallin_elinkaari("High Tech", 2.5, 0.6, 1.0, 1.5, 0.02)
kiertotalous = laske_mallin_elinkaari("Kiertotalous", 1.2, 0.5, 0.3, 1.1, 0.05)
huoltovarmuus = laske_mallin_elinkaari("Huoltovarmuus", 1.8, 1.2, 1.1, 0.9, 0.01)
kasityo = laske_mallin_elinkaari("Käsityövaltainen", 0.4, 2.2, 0.8, 1.15, 0.08)

# =====================================================================
# 3. DASHBOARD-NÄKYMÄ
# =====================================================================
st.subheader(f"📊 Kokoluokan vaikutus talouteen ({kasvimaara:,} kasvia)")

# Avaintunnusluvut
c1, c2, c3, c4 = st.columns(4)
with c1:
    st.metric("🤖 High Tech NPV", f"{high_tech['NPV']:,.0f} €", f"CapEx: {high_tech['CapEx']:,.0f} €", delta_color="off")
with c2:
    st.metric("♻️ Kiertotalous NPV", f"{kiertotalous['NPV']:,.0f} €", f"CapEx: {kiertotalous['CapEx']:,.0f} €", delta_color="off")
with c3:
    st.metric("🛡️ Huoltovarmuus NPV", f"{huoltovarmuus['NPV']:,.0f} €", f"CapEx: {huoltovarmuus['CapEx']:,.0f} €", delta_color="off")
with c4:
    st.metric("🧑‍🌾 Käsityö NPV", f"{kasityo['NPV']:,.0f} €", f"CapEx: {kasityo['CapEx']:,.0f} €", delta_color="off")

st.markdown("---")

col_graafi, col_analyysi = st.columns([2, 1])

with col_graafi:
    st.subheader("📈 10 vuoden Payback-vertailu valitussa skaalassa")
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.plot(vuodet, high_tech['Kassavirta'], label='High Tech', color='dodgerblue', lw=2)
    ax.plot(vuodet, kiertotalous['Kassavirta'], label='Kiertotalous', color='limegreen', lw=2)
    ax.plot(vuodet, huoltovarmuus['Kassavirta'], label='Huoltovarmuus', color='darkorange', lw=2)
    ax.plot(vuodet, kasityo['Kassavirta'], label='Käsityövaltainen', color='purple', lw=2)
    ax.axhline(0, color='red', linestyle=':', alpha=0.5)
    ax.set_xlabel("Vuodet")
    ax.set_ylabel("Kertynyt kassavirta (€)")
    ax.set_xticks(vuodet)
    ax.grid(True, linestyle=':', alpha=0.5)
    ax.legend()
    st.pyplot(fig)

with col_analyysi:
    st.subheader("💡 Skaalautuvuusanalyysi")
    
    # Lasketaan kokonaistuotanto kaikille malleille
    kokonaissato_kaikki = high_tech['Sato']
    st.write(f"**Laitoksen kokonaistuotanto:** {kokonaissato_kaikki:,.1f} kg / vuosi")
    
    st.markdown("**Tuotantokustannukset per mansikkakilo (Break-Even):**")
    st.write(f"- High Tech: {high_tech['BreakEven']:.2f} €/kg")
    st.write(f"- Kiertotalous: {kiertotalous['BreakEven']:.2f} €/kg")
    st.write(f"- Huoltovarmuus: {huoltovarmuus['BreakEven']:.2f} €/kg")
    st.write(f"- Käsityö: {kasityo['BreakEven']:.2f} €/kg")
    
    # Dynaaminen sijoittajakommentti koon mukaan
    if kasvimaara <= 3000:
        st.info("ℹ️ **Pienen mittakaavan havainto:** Käsityövaltainen tai Kiertotalousmalli ovat vahvoilla, koska High Techin vaatimat automaation kiinteät investoinnit (CapEx) ovat liian raskaita näin pienelle sato-määrälle.")
    elif kasvimaara >= 20000:
        st.success("🚀 **Suuren mittakaavan havainto:** High Tech ja Kiertotalous erottuvat edukseen. Suuri kasvimäärä painaa High Techin kilokohtaiset tuotantokustannukset (Break-Even) erittäin alas, sillä kiinteät kulut jakautuvat massiivisen satomäärän kesken.")
    else:
        st.write("Laitos on keskikokoisessa skaalassa. Tasapaino investointien suuruuden ja operatiivisten kulujen välillä ratkaisee parhaan mallin.")
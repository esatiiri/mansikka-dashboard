import streamlit as st
import numpy as np
import matplotlib.pyplot as plt

st.set_page_config(layout="wide")

# =====================================================================
# 1. KÄYTTÖLIITTYMÄ / SIVUPALKKI (Dynaaminen lajikkeen parametrien syöttö)
# =====================================================================
st.title("🍓 Strateginen Vertikaaliviljelyn Mallivertailu")
st.markdown("Syötä testaamasi mansikkalajikkeen biologiset vaatimukset ja ominaisuudet. Ohjelma analysoi lennosta lajikkeen taloudellisen ja toiminnallisen yhteensopivuuden neljän eri tuotantomallin välillä.")

st.sidebar.header("📋 Testilajikkeen Biologiset Parametrit")

# Käyttäjä syöttää uuden lajikkeen tiedot suoraan dashboardissa
lajike_nimi = st.sidebar.text_input("Lajikkeen nimi:", "Koe-lajike X")
potenniaalinen_sato = st.sidebar.slider("Teoreettinen maksimisato (g/kasvi/vuosi):", 50, 300, 150)
valontarve_h = st.sidebar.slider("Optimaalinen valojakso (tuntia/vrk):", 12, 24, 16)
stressi_herkkyys = st.sidebar.slider("Herkkyys olosuhdemuutoksille (1=Kestävä, 5=Erittäin herkkä):", 1, 5, 3)

st.sidebar.markdown("---")
st.sidebar.header("💶 Yleiset Markkinaparametrit")
perus_capex = st.sidebar.slider("Perus-CapEx taso (5000 kasville) (€):", 50000, 300000, 100000)
perus_opex = st.sidebar.slider("Perus-Kiinteä OpEx (€/vuosi):", 5000, 50000, 15000)
perus_sahko = st.sidebar.slider("Sähkön markkinahinta (€/kWh):", 0.05, 0.40, 0.12)
myyntihinta = st.sidebar.slider("Mansikan myyntihinta (€/kg):", 6.0, 24.0, 14.0)

# =====================================================================
# 2. NELJÄN ERILAISEN MALLIN MATEMAATTINEN SKENAARIOLASKENTA
# =====================================================================
kasvit = 5000
vuodet = np.arange(0, 11)

def laske_mallin_elinkaari(malli_nimi, capex_kerroin, opex_kerroin, sahko_kerroin, sato_kerroin, riski_lisa):
    # Mallikohtaiset muuttujat kertoimien pohjalta
    m_capex = perus_capex * capex_kerroin
    m_kiintea_opex = perus_opex * opex_kerroin
    m_sahko = perus_sahko * sahko_kerroin
    
    # Biologinen vastemuotoilu riskit huomioiden
    # Jos lajike on herkkä (stressi_herkkyys korkea), riski lisää satotappiota malleissa, joissa tekniikka on yksinkertaisempaa
    kokonaisriski = (stressi_herkkyys * 0.04) + riski_lisa
    todellinen_yksikkosato = potenniaalinen_sato * sato_kerroin * (1.0 - kokonaisriski)
    kokonaissato_kg = (todellinen_yksikkosato * kasvit) / 1000.0
    
    # Energiankulutus valontarpeen mukaan (High Tech kuluttaa enemmän kW per kasvi)
    led_teho_kW = 15.0 if malli_nimi == "High Tech" else 10.0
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
    
    # Nettonykyarvo (NPV) 6% korolla
    nykyarvo = -m_capex + sum([vuosikate / ((1 + 0.06)**v) for v in range(1, 11)])
    
    return {
        'Sato': kokonaissato_kg,
        'OpEx': m_kokonais_opex,
        'Vuosikate': vuosikate,
        'NPV': nykyarvo,
        'Kassavirta': kumulatiivinen,
        'BreakEven': m_kokonais_opex / kokonaissato_kg if kokonaissato_kg > 0 else 0
    }

# Ajetaan laskenta neljälle eri skenaariolle [capex_k, opex_k, sahko_k, sato_k, riski_lisa]
high_tech = laske_mallin_elinkaari("High Tech", 2.5, 0.6, 1.0, 1.2, 0.02)
kiertotalous = laske_mallin_elinkaari("Kiertotalous", 1.2, 0.9, 0.4, 0.95, 0.05)
huoltovarmuus = laske_mallin_elinkaari("Huoltovarmuus", 1.8, 1.2, 1.1, 0.9, 0.01)
kasityo = laske_mallin_elinkaari("Käsityövaltainen", 0.4, 2.2, 0.8, 0.85, 0.08)

# =====================================================================
# 3. VISUALISOINTI JA VERTAILUMATRIISI PÄÄSIVULLA
# =====================================================================
st.subheader(f"📊 Taloudellinen yhteenveto lajikkeelle: {lajike_nimi}")

# Luodaan neljä saraketta tuloksille
c1, c2, c3, c4 = st.columns(4)
with c1:
    st.metric("🤖 High Tech NPV", f"{high_tech['NPV']:,.0f} €", f"Sato: {high_tech['Sato']:.0f} kg")
with c2:
    st.metric("♻️ Kiertotalous NPV", f"{kiertotalous['NPV']:,.0f} €", f"Sato: {kiertotalous['Sato']:.0f} kg")
with c3:
    st.metric("🛡️ Huoltovarmuus NPV", f"{huoltovarmuus['NPV']:,.0f} €", f"Sato: {huoltovarmuus['Sato']:.0f} kg")
with c4:
    st.metric("🧑‍🌾 Käsityö NPV", f"{kasityo['NPV']:,.0f} €", f"Sato: {kasityo['Sato']:.0f} kg")

st.markdown("---")

# Kuvaajasarake ja analyysisarake rinnakkain
col_graafi, col_analyysi = st.columns([2, 1])

with col_graafi:
    st.subheader("📈 10 vuoden Payback-vertailu tuotantomalleittain")
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.plot(vuodet, high_tech['Kassavirta'], label='High Tech', color='dodgerblue', lw=2)
    ax.plot(vuodet, kiertotalous['Kassavirta'], label='Kiertotalous', color='limegreen', lw=2)
    ax.plot(vuodet, huoltovarmuus['Kassavirta'], label='Huoltovarmuus', color='darkorange', lw=2)
    ax.plot(vuodet, kasityo['Kassavirta'], label='Käsityövaltainen', color='purple', lw=2)
    ax.axhline(0, color='red', linestyle=':', alpha=0.5)
    ax.set_xlabel("Vuodet")
    ax.set_ylabel("Kumulatiivinen kassavirta (€)")
    ax.set_xticks(vuodet)
    ax.grid(True, linestyle=':', alpha=0.5)
    ax.legend()
    st.pyplot(fig)

with col_analyysi:
    st.subheader("💡 Strateginen lajike-arvio")
    
    # Etsitään parhaiten tuottava malli (korkein NPV)
    mallit = {"High Tech": high_tech, "Kiertotalous": kiertotalous, "Huoltovarmuus": huoltovarmuus, "Käsityövaltainen": kasityo}
    paras_malli = max(mallit, key=lambda k: mallit[k]['NPV'])
    
    st.write(f"Syötettyjen parametrien perusteella lajikkeen **{lajike_nimi}** optimaalisin tuotantomuoto on **{paras_malli}**.")
    
    st.markdown("**Kriittiset Break-Even tuotantokustannukset:**")
    st.write(f"- High Tech: {high_tech['BreakEven']:.2f} €/kg")
    st.write(f"- Kiertotalous: {kiertotalous['BreakEven']:.2f} €/kg")
    st.write(f"- Huoltovarmuus: {huoltovarmuus['BreakEven']:.2f} €/kg")
    st.write(f"- Käsityö: {kasityo['BreakEven']:.2f} €/kg")
    
    if stressi_herkkyys >= 4 and paras_malli == "Käsityövaltainen":
        st.warning("⚠️ HUOMIO: Lajike on erittäin herkkä, mutta talousmalli suosii vähäteknistä käsityöviljelyä. Tämä lisää käytännön satoriskiä olosuhteiden heiluessa.")
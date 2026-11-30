import streamlit as st
import sqlite3
import json
import base64
from datetime import datetime, timedelta
import openai
from PIL import Image
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib import colors
import io

# ==========================================
# 1. DATABASE SETUP (Echte opslag & prijzen)
# ==========================================
def init_db():
    conn = sqlite3.connect("bouwai_enterprise.db")
    c = conn.cursor()
    
    c.execute('''CREATE TABLE IF NOT EXISTS materialen (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    artikelcode TEXT UNIQUE,
                    naam TEXT,
                    eenheid TEXT,
                    inkoopprijs REAL,
                    arbeidsuren_per_eenheid REAL
                )''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS projecten (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    datum TEXT,
                    klant_naam TEXT,
                    klant_adres TEXT,
                    status TEXT,
                    totaal_excl REAL,
                    winst_marge REAL,
                    calculatie_json TEXT
                )''')
    
    c.execute("SELECT COUNT(*) FROM materialen")
    if c.fetchone()[0] == 0:
        standaard_materialen = [
            ("BM-101", "Metal-stud wand geïsoleerd (incl. gipsplaten)", "m2", 28.50, 0.65),
            ("BM-102", "Sloopwerk bestaande niet-dragende wand (incl. afvoer)", "m2", 12.00, 0.50),
            ("BM-103", "Stucwerk sausklaar (gipsgebonden)", "m2", 9.50, 0.45),
            ("BM-104", "Hardhouten binnendeurkozijn + stompe deur (compleet)", "stuk", 345.00, 3.50),
            ("BM-105", "Vloerverwarming infrezen incl. verdeler & leidingen", "m2", 42.00, 0.40),
            ("BM-106", "Zandcement dekvloer aanbrengen (5cm)", "m2", 18.50, 0.35),
            ("BM-107", "Elektra punt uitbreiden (sleuven, buis, draad, WCD)", "stuk", 24.00, 1.25),
            ("BM-108", "Isolatieglas HR++ plaatsen in bestaand kozijn", "m2", 115.00, 1.10),
            ("BM-109", "Schilderwerk binnen (schuren, gronden, 2x aflakken)", "m2", 8.00, 0.55),
            ("BM-110", "Afvoercontainer bouw- en sloopafval (6m3)", "stuk", 310.00, 0.25)
        ]
        c.executemany("INSERT INTO materialen (artikelcode, naam, eenheid, inkoopprijs, arbeidsuren_per_eenheid) VALUES (?, ?, ?, ?, ?)", standaard_materialen)
    
    conn.commit()
    conn.close()

init_db()

# ==========================================
# 2. PDF GENERATOR (Officiële Klant-Offerte)
# ==========================================
def genereer_offerte_pdf(bedrijfsgegevens, klant_naam, klant_adres, regels, totaal_arbeid, totaal_materiaal, subtotaal, btw, totaal_incl):
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4

    c.setFillColor(colors.HexColor("#1E293B"))
    c.rect(0, height - 100, width, 100, fill=1, stroke=0)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 20)
    c.drawString(40, height - 50, bedrijfsgegevens["naam"])
    c.setFont("Helvetica", 10)
    c.drawString(40, height - 70, f"KvK: {bedrijfsgegevens['kvk']}  |  BTW: {bedrijfsgegevens['btw']}  |  IBAN: {bedrijfsgegevens['iban']}")

    c.setFillColor(colors.black)
    c.setFont("Helvetica-Bold", 12)
    c.drawString(40, height - 140, "OFFERTE VOOR:")
    c.setFont("Helvetica", 11)
    c.drawString(40, height - 158, klant_naam)
    c.drawString(40, height - 174, klant_adres)

    datum_vandaag = datetime.now().strftime("%d-%m-%Y")
    geldig_tot = (datetime.now() + timedelta(days=30)).strftime("%d-%m-%Y")
    c.drawString(380, height - 140, f"Offertedatum: {datum_vandaag}")
    c.drawString(380, height - 158, f"Geldig tot: {geldig_tot}")
    c.drawString(380, height - 174, f"Offertenummer: OFF-{datetime.now().strftime('%Y%m%d%H%M')}")

    y = height - 220
    c.setFillColor(colors.HexColor("#F1F5F9"))
    c.rect(40, y - 5, width - 80, 22, fill=1, stroke=0)
    c.setFillColor(colors.black)
    c.setFont("Helvetica-Bold", 9)
    c.drawString(45, y + 2, "Omschrijving werkzaamheden")
    c.drawString(290, y + 2, "Aantal")
    c.drawString(350, y + 2, "Arbeid")
    c.drawString(420, y + 2, "Materiaal")
    c.drawString(495, y + 2, "Totaal")

    y -= 25
    c.setFont("Helvetica", 9)
    for r in regels:
        if y < 120:
            c.showPage()
            y = height - 60
        c.drawString(45, y, r["naam"][:48])
        c.drawString(290, y, f"{r['aantal']} {r['eenheid']}")
        c.drawString(350, y, f"€ {r['arbeid_totaal']:.2f}")
        c.drawString(420, y, f"€ {r['materiaal_verkoop']:.2f}")
        c.drawString(495, y, f"€ {r['regel_totaal']:.2f}")
        y -= 20

    y -= 20
    c.line(340, y + 10, width - 40, y + 10)
    c.setFont("Helvetica", 10)
    c.drawString(350, y - 5, "Totaal Arbeid:")
    c.drawString(495, y - 5, f"€ {totaal_arbeid:.2f}")
    c.drawString(350, y - 22, "Totaal Materiaal:")
    c.drawString(495, y - 22, f"€ {totaal_materiaal:.2f}")
    
    c.setFont("Helvetica-Bold", 10)
    c.drawString(350, y - 42, "Subtotaal excl. BTW:")
    c.drawString(495, y - 42, f"€ {subtotaal:.2f}")
    c.setFont("Helvetica", 10)
    c.drawString(350, y - 58, "BTW (21%):")
    c.drawString(495, y - 58, f"€ {btw:.2f}")
    
    c.setFillColor(colors.HexColor("#1E293B"))
    c.rect(340, y - 85, width - 380, 22, fill=1, stroke=0)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 11)
    c.drawString(350, y - 78, "TOTAAL INCL. BTW:")
    c.drawString(495, y - 78, f"€ {totaal_incl:.2f}")

    c.setFillColor(colors.black)
    c.setFont("Helvetica", 9)
    c.drawString(40, 80, "Voor akkoord opdrachtgever:")
    c.line(40, 45, 220, 45)
    c.drawString(40, 32, "Naam & Handtekening")

    c.save()
    buffer.seek(0)
    return buffer

# ==========================================
# 3. PDF GENERATOR (Groothandel Bestelbon)
# ==========================================
def genereer_bestelbon_pdf(bedrijfsgegevens, klant_naam, klant_adres, regels, totaal_inkoop):
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4

    c.setFillColor(colors.HexColor("#0F766E"))
    c.rect(0, height - 90, width, 90, fill=1, stroke=0)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 18)
    c.drawString(40, height - 45, f"INKOOP- & BESTELBON | {bedrijfsgegevens['naam']}")
    c.setFont("Helvetica", 10)
    c.drawString(40, height - 65, f"Afleveradres bouwplaats: {klant_naam} - {klant_adres}")

    y = height - 130
    c.setFillColor(colors.HexColor("#F1F5F9"))
    c.rect(40, y - 5, width - 80, 22, fill=1, stroke=0)
    c.setFillColor(colors.black)
    c.setFont("Helvetica-Bold", 9)
    c.drawString(45, y + 2, "Art. Code")
    c.drawString(115, y + 2, "Materiaalomschrijving")
    c.drawString(380, y + 2, "Bestelaantal (+10% zaagverlies)")
    c.drawString(505, y + 2, "Inkoop Est.")

    y -= 25
    c.setFont("Helvetica", 9)
    for r in regels:
        bestel_aantal = round(r["aantal"] * 1.10, 1)
        inkoop_est = r["materiaal_inkoop"] * 1.10
        c.drawString(45, y, r["code"])
        c.drawString(115, y, r["naam"][:45])
        c.drawString(380, y, f"{bestel_aantal} {r['eenheid']}")
        c.drawString(505, y, f"€ {inkoop_est:.2f}")
        y -= 20

    y -= 20
    c.line(340, y + 10, width - 40, y + 10)
    c.setFont("Helvetica-Bold", 10)
    c.drawString(350, y - 10, "Geschatte Inkoopwaarde:")
    c.drawString(505, y - 10, f"€ {totaal_inkoop * 1.10:.2f}")

    c.save()
    buffer.seek(0)
    return buffer

# ==========================================
# 4. STREAMLIT UI & BEDRIJFSLOGICA
# ==========================================
st.set_page_config(page_title="BouwERP Pro | Enterprise AI", page_icon="🏗️", layout="wide")

with st.sidebar:
    st.title("🏗️ BouwERP Pro")
    menu = st.radio("Navigatie", ["1. Nieuwe AI-Calculatie", "2. Projecten & Offertes", "3. Groothandel Prijslijst"])
    st.markdown("---")
    api_key = st.text_input("OpenAI API Key", type="password")
    uurtarief = st.number_input("Uurtarief (€ excl. btw)", value=68.50, step=1.0)
    materiaal_opslag = st.slider("Winstopslag Materiaal (%)", 0, 50, 20)
    
    bedrijfsgegevens = {
        "naam": st.text_input("Bedrijfsnaam", "NoordBouw Totaal B.V."),
        "kvk": st.text_input("KvK-nummer", "84920192"),
        "btw": st.text_input("BTW-nummer", "NL863291042B01"),
        "iban": st.text_input("IBAN", "NL91RABO0123456789")
    }

# --- SCHERM 1: NIEUWE AI-CALCULATIE ---
if menu == "1. Nieuwe AI-Calculatie":
    st.header("Autonome AI-Projectleider & Calculatie")
    
    col1, col2 = st.columns([1, 1.2])
    with col1:
        klant_naam = st.text_input("Klantnaam", placeholder="Bijv. Familie De Jong")
        klant_adres = st.text_input("Projectadres", placeholder="Bijv. Voorstreek 42, Leeuwarden")
        foto = st.file_uploader("Upload bouwplaatsfoto / plattegrond", type=["jpg", "jpeg", "png"])
        if foto:
            st.image(Image.open(foto), use_container_width=True)

    with col2:
        opdracht_tekst = st.text_area(
            "Opname op locatie (spraak-naar-tekst of notities):",
            height=220,
            placeholder="Bijv: Woonkamer renovatie. Oude tussenmuur van 5m bij 2.6m slopen, afvoercontainer regelen. Nieuwe geïsoleerde metal-stud wand van 5m bij 2.6m plaatsen met 1 hardhouten deurkozijn. Daarna 35m2 wanden sausklaar stucen en 6 extra stopcontacten infrezen."
        )

    if st.button("⚡ Analyseer & Bereken met Database-prijzen", type="primary", use_container_width=True):
        if not api_key or not opdracht_tekst or not klant_naam:
            st.error("Vul API-key, klantnaam en opdrachtomschrijving in.")
        else:
            with st.spinner("AI koppelt opname aan actuele groothandelsprijzen..."):
                try:
                    conn = sqlite3.connect("bouwai_enterprise.db")
                    c = conn.cursor()

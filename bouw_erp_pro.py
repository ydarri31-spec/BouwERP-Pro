import streamlit as st
import sqlite3
import json
import base64
import smtplib
from email.message import EmailMessage
from datetime import datetime, timedelta
import openai
from PIL import Image
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib import colors
import io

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
                    klant_email TEXT,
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

def genereer_document_pdf(doc_type, bg, klant_naam, klant_adres, regels, t_arb, t_mat, sub, btw, tot_incl):
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=A4)
    w, h = A4
    kleur = "#1E293B" if doc_type == "OFFERTE" else "#1D4ED8"
    c.setFillColor(colors.HexColor(kleur))
    c.rect(0, h - 90, w, 90, fill=1, stroke=0)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 18)
    c.drawString(40, h - 45, f"{bg['naam']} | {doc_type}")
    c.setFont("Helvetica", 9)
    c.drawString(40, h - 65, f"KvK: {bg['kvk']} | BTW: {bg['btw']} | IBAN: {bg['iban']}")

    c.setFillColor(colors.black)
    c.setFont("Helvetica-Bold", 11)
    c.drawString(40, h - 130, f"{doc_type} VOOR:")
    c.setFont("Helvetica", 10)
    c.drawString(40, h - 145, f"{klant_naam} - {klant_adres}")
    c.drawString(380, h - 130, f"Datum: {datetime.now().strftime('%d-%m-%Y')}")

    y = h - 190
    c.setFillColor(colors.HexColor("#F1F5F9"))
    c.rect(40, y - 5, w - 80, 20, fill=1, stroke=0)
    c.setFillColor(colors.black)
    c.setFont("Helvetica-Bold", 9)
    c.drawString(45, y + 2, "Omschrijving")
    c.drawString(290, y + 2, "Aantal")
    c.drawString(350, y + 2, "Arbeid")
    c.drawString(420, y + 2, "Materiaal")
    c.drawString(495, y + 2, "Totaal")

    y -= 22
    c.setFont("Helvetica", 9)
    for r in regels:
        c.drawString(45, y, r["naam"][:45])
        c.drawString(290, y, f"{r['aantal']} {r['eenheid']}")
        c.drawString(350, y, f"€ {r['arbeid_totaal']:.2f}")
        c.drawString(420, y, f"€ {r['materiaal_verkoop']:.2f}")
        c.drawString(495, y, f"€ {r['regel_totaal']:.2f}")
        y -= 18

    y -= 15
    c.line(340, y + 10, w - 40, y + 10)
    c.drawString(350, y - 5, f"Subtotaal excl. BTW: € {sub:.2f}")
    c.drawString(350, y - 22, f"BTW (21%): € {btw:.2f}")
    c.setFont("Helvetica-Bold", 11)
    c.drawString(350, y - 42, f"TOTAAL INCL. BTW: € {tot_incl:.2f}")
    c.save()
    buffer.seek(0)
    return buffer

def genereer_bestelbon_pdf(bg, klant_naam, klant_adres, regels, totaal_inkoop):
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=A4)
    w, h = A4
    c.setFillColor(colors.HexColor("#0F766E"))
    c.rect(0, h - 80, w, 80, fill=1, stroke=0)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 16)
    c.drawString(40, h - 45, f"BESTELBON GROOTHANDEL | {bg['naam']}")
    c.setFont("Helvetica", 10)
    c.drawString(40, h - 62, f"Leveradres: {klant_naam} - {klant_adres}")

    y = h - 120
    c.setFillColor(colors.black)
    c.setFont("Helvetica-Bold", 9)
    c.drawString(45, y, "Code | Materiaal | Bestelaantal (+10%) | Inkoop")
    y -= 20
    c.setFont("Helvetica", 9)
    for r in regels:
        c.drawString(45, y, f"{r['code']} | {r['naam'][:40]} | {round(r['aantal']*1.1, 1)} {r['eenheid']} | € {r['materiaal_inkoop']*1.1:.2f}")
        y -= 18
    c.save()
    buffer.seek(0)
    return buffer

def verstuur_email_met_pdf(server, port, afzender, wachtwoord, ontvanger, onderwerp, bericht, pdf_buf, fname):
    msg = EmailMessage()
    msg["Subject"] = onderwerp
    msg["From"] = afzender
    msg["To"] = ontvanger
    msg.set_content(bericht)
    msg.add_attachment(pdf_buf.getvalue(), maintype="application", subtype="pdf", filename=fname)
    with smtplib.SMTP_SSL(server, port) as smtp:
        smtp.login(afzender, wachtwoord)
        smtp.send_message(msg)

st.set_page_config(page_title="BouwERP Pro 2.0", page_icon="🏗️", layout="wide")

with st.sidebar:
    st.title("🏗️ BouwERP Pro 2.0")
    menu = st.radio("Menu", ["1. AI-Calculatie", "2. Projecten & Facturen", "3. Prijslijst", "4. Instellingen"])
    api_key = st.text_input("OpenAI API Key", type="password")
    uurtarief = st.number_input("Uurtarief (€)", value=68.50)
    opslag = st.slider("Materiaalopslag (%)", 0, 50, 20)

if "bg" not in st.session_state:
    st.session_state.bg = {
        "naam": "NoordBouw Totaal B.V.", "kvk": "84920192", "btw": "NL863291042B01",
        "iban": "NL91RABO0123456789", "smtp_server": "://gmail.com", "smtp_port": 465,
        "email": "", "wachtwoord": "", "groothandel_email": "orders@bouwgroothandel.nl"
    }

if menu == "1. AI-Calculatie":
    st.header("🎙️ Autonome AI-Projectleider")
    col1, col2 = st.columns(2)
    with col1:
        klant_naam = st.text_input("Klantnaam", placeholder="Familie De Jong")
        klant_email = st.text_input("E-mail klant", placeholder="klant@voorbeeld.nl")
        klant_adres = st.text_input("Adres", placeholder="Voorstreek 42, Leeuwarden")
        foto = st.file_uploader("📸 Foto bouwplaats", type=["jpg", "jpeg", "png"])
        if foto:
            st.image(Image.open(foto), use_container_width=True)
    with col2:
        audio = st.audio_input("🎙️ Spreek klus in")
        tekst = st.text_area("Of typ beschrijving:", height=140, placeholder="Tussenmuur 5m bij 2.6m slopen, nieuwe metal-stud wand plaatsen met 1 deurkozijn en 35m2 stucen.")

    if st.button("⚡ Bereken & Maak Offerte", type="primary", use_container_width=True):
        if not api_key or not klant_naam or (not tekst and not audio):
            st.error("Vul API Key, klantnaam en omschrijving/spraak in.")
        else:
            with st.spinner("AI berekent..."):
                try:
                    client = openai.OpenAI(api_key=api_key)
                    opdracht = tekst
                    if audio:
                        tr = client.audio.transcriptions.create(model="whisper-1", file=audio)
                        st.info(f"🎙️ Herkend: {tr.text}")
                        opdracht = f"{tr.text}\n{tekst}".strip()

                    conn = sqlite3.connect("bouwai_enterprise.db")
                    c = conn.cursor()
                    c.execute("SELECT artikelcode, naam, eenheid, inkoopprijs, arbeidsuren_per_eenheid FROM materialen")
                    cat = c.fetchall()
                    conn.close()

                    cat_str = "\n".join([f"{m[0]}: {m[1]} (per {m[2]})" for m in cat])
                    cat_dict = {m[0]: m for m in cat}

                    prompt = f"Vertaal klus naar JSON-lijst uit catalogus:\n{cat_str}\nFormaat: [{{'artikelcode': 'BM-101', 'aantal': 13.0}}]"
                    content = [{"type": "text", "text": opdracht}]
                    if foto:
                        b64 = base64.b64encode(foto.getvalue()).decode("utf-8")
                        content.append({"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}"}})

                    res = client.chat.completions.create(model="gpt-4o", messages=[{"role": "system", "content": prompt}, {"role": "user", "content": content}], temperature=0)
                    items = json.loads(res.choices[0].message.content.strip().replace("```json", "").replace("```", ""))

                    regels, t_arb, t_mat_v, t_mat_i = [], 0.0, 0.0, 0.0
                    for it in items:
                        code = it["artikelcode"]
                        if code in cat_dict:
                            _, naam, eenh, ink, uren_e = cat_dict[code]
                            aant = float(it["aantal"])
                            arb_k = aant * uren_e * uurtarief
                            mat_i = aant * ink
                            mat_v = mat_i * (1 + opslag / 100)
                            t_arb += arb_k
                            t_mat_v += mat_v
                            t_mat_i += mat_i

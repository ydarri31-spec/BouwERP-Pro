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

# ==========================================
# 1. DATABASE SETUP (Materialen, Projecten & Facturen)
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

# ==========================================
# 2. PDF GENERATOREN (Offerte, Factuur & Bestelbon)
# ==========================================
def genereer_document_pdf(doc_type, bedrijfsgegevens, klant_naam, klant_adres, regels, totaal_arbeid, totaal_materiaal, subtotaal, btw, totaal_incl):
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4

    kleur_header = "#1E293B" if doc_type == "OFFERTE" else "#1D4ED8"
    c.setFillColor(colors.HexColor(kleur_header))
    c.rect(0, height - 100, width, 100, fill=1, stroke=0)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 20)
    c.drawString(40, height - 50, f"{bedrijfsgegevens['naam']} | {doc_type}")
    c.setFont("Helvetica", 10)
    c.drawString(40, height - 70, f"KvK: {bedrijfsgegevens['kvk']}  |  BTW: {bedrijfsgegevens['btw']}  |  IBAN: {bedrijfsgegevens['iban']}")

    c.setFillColor(colors.black)
    c.setFont("Helvetica-Bold", 12)
    c.drawString(40, height - 140, f"{doc_type} VOOR:")
    c.setFont("Helvetica", 11)
    c.drawString(40, height - 158, klant_naam)
    c.drawString(40, height - 174, klant_adres)

    datum_vandaag = datetime.now().strftime("%d-%m-%Y")
    verval_datum = (datetime.now() + timedelta(days=30 if doc_type == "OFFERTE" else 14)).strftime("%d-%m-%Y")
    prefix = "OFF" if doc_type == "OFFERTE" else "FAC"
    c.drawString(380, height - 140, f"Datum: {datum_vandaag}")
    c.drawString(380, height - 158, f"{'Geldig tot' if doc_type == 'OFFERTE' else 'Vervaldatum'}: {verval_datum}")
    c.drawString(380, height - 174, f"Nummer: {prefix}-{datetime.now().strftime('%Y%m%d%H%M')}")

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
    
    c.setFillColor(colors.HexColor(kleur_header))
    c.rect(340, y - 85, width - 380, 22, fill=1, stroke=0)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 11)
    c.drawString(350, y - 78, "TOTAAL INCL. BTW:")
    c.drawString(495, y - 78, f"€ {totaal_incl:.2f}")

    c.setFillColor(colors.black)
    c.setFont("Helvetica", 9)
    if doc_type == "OFFERTE":
        c.drawString(40, 80, "Voor akkoord opdrachtgever:")
        c.line(40, 45, 220, 45)
        c.drawString(40, 32, "Naam & Handtekening")
    else:
        c.drawString(40, 60, f"Gelieve het totaalbedrag binnen 14 dagen over te maken op IBAN {bedrijfsgegevens['iban']} t.n.v. {bedrijfsgegevens['naam']}.")

    c.save()
    buffer.seek(0)
    return buffer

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
# 3. E-MAIL VERZENDFUNCTIE (Automatisch mailen)
# ==========================================
def verstuur_email_met_pdf(smtp_server, smtp_port, afzender_email, afzender_wachtwoord, ontvanger_email, onderwerp, bericht, pdf_buffer, bestandsnaam):
    msg = EmailMessage()
    msg["Subject"] = onderwerp
    msg["From"] = afzender_email
    msg["To"] = ontvanger_email
    msg.set_content(bericht)
    msg.add_attachment(pdf_buffer.getvalue(), maintype="application", subtype="pdf", filename=bestandsnaam)

    with smtplib.SMTP_SSL(smtp_server, smtp_port) as smtp:
        smtp.login(afzender_email, afzender_wachtwoord)
        smtp.send_message(msg)

# ==========================================
# 4. STREAMLIT UI & VOLLEDIGE BEDRIJFSLOGICA
# ==========================================
st.set_page_config(page_title="BouwERP Pro 2.0 | All-in-One AI", page_icon="🏗️", layout="wide")

with st.sidebar:
    st.title("🏗️ BouwERP Pro 2.0")
    menu = st.radio("Navigatie", [
        "1. Spraak & Foto AI-Calculatie",
        "2. Projecten, Facturen & Winst",
        "3. Groothandel Prijslijst",
        "4. E-mail & Bedrijfsinstellingen"
    ])
    st.markdown("---")
    api_key = st.text_input("OpenAI API Key", type="password")
    uurtarief = st.number_input("Uurtarief (€ excl. btw)", value=68.50, step=1.0)
    materiaal_opslag = st.slider("Winstopslag Materiaal (%)", 0, 50, 20)

# Standaard sessie-instellingen
if "bedrijfsgegevens" not in st.session_state:
    st.session_state.bedrijfsgegevens = {
        "naam": "NoordBouw Totaal B.V.",
        "kvk": "84920192",
        "btw": "NL863291042B01",
        "iban": "NL91RABO0123456789",
        "smtp_server": "://gmail.com",
        "smtp_port": 465,
        "email": "",
        "wachtwoord": "",
        "groothandel_email": "orders@bouwgroothandel.nl"
    }


# --- SCHERM 1: SPRAAK & FOTO AI-CALCULATIE ---
if menu == "1. Spraak & Foto AI-Calculatie":
    st.header("🎙️ Autonome AI-Projectleider (Spraak, Foto & Auto-Mail)")
    
    col1, col2 = st.columns([1, 1.2])
    with col1:
        klant_naam = st.text_input("Klantnaam", placeholder="Bijv. Familie De Jong")
        klant_email = st.text_input("E-mailadres klant", placeholder="klant@voorbeeld.nl")
        klant_adres = st.text_input("Projectadres", placeholder="Bijv. Voorstreek 42, Leeuwarden")
        foto = st.file_uploader("📸 Upload bouwplaatsfoto / plattegrond", type=["jpg", "jpeg", "png"])
        if foto:
            st.image(Image.open(foto), use_container_width=True)

    with col2:
        st.subheader("Spreek de klus in óf typ notities:")
        audio_opname = st.audio_input("🎙️ Druk op opnemen en vertel wat er moet gebeuren")
        
        opdracht_tekst = st.text_area(
            "Of typ / vul aan:",
            height=150,
            placeholder="Bijv: Woonkamer renovatie. Oude tussenmuur van 5m bij 2.6m slopen, afvoercontainer regelen. Nieuwe geïsoleerde metal-stud wand plaatsen met 1 deurkozijn. Daarna 35m2 stucen en 6 stopcontacten infrezen."
        )

    if st.button("⚡ Bereken, Sla Op & Maak Documenten", type="primary", use_container_width=True):
        if not api_key or not klant_naam or (not opdracht_tekst and not audio_opname):
            st.error("Vul je OpenAI API Key, klantnaam en een spraakopname of tekst in.")
        else:
            with st.spinner("🤖 AI luistert, kijkt en berekent met actuele groothandelsprijzen..."):
                try:
                    client = openai.OpenAI(api_key=api_key)
                    
                    volledige_opdracht = opdracht_tekst
                    if audio_opname is not None:
                        transcriptie = client.audio.transcriptions.create(
                            model="whisper-1",
                            file=audio_opname
                        )
                        st.info(f"🎙️ **Ingesproken tekst herkend:** {transcriptie.text}")
                        volledige_opdracht = f"{transcriptie.text}\n{opdracht_tekst}".strip()

                    conn = sqlite3.connect("bouwai_enterprise.db")
                    c = conn.cursor()
                    c.execute("SELECT artikelcode, naam, eenheid, inkoopprijs, arbeidsuren_per_eenheid FROM materialen")
                    catalogus = c.fetchall()
                    conn.close()

                    catalogus_tekst = "\n".join([f"{m}: {m} (per {m})" for m in catalogus])
                    catalogus_dict = {m: m for m in catalogus}

                    prompt = f"""
                    Je bent een technische bouwcalculator. Analyseer de klusbeschrijving (en foto) en vertaal dit UITSLUITEND naar exacte hoeveelheden uit onderstaande artikelcatalogus.
                    
                    CATALOGUS:
                    {catalogus_tekst}
                    
                    Geef ALLEEN een valide JSON-lijst terug in exact dit formaat, zonder extra tekst:
                    [
                        {{"artikelcode": "BM-101", "aantal": 13.0, "toelichting": "5m x 2.6m wand"}}
                    ]
                    """

                    user_content = [{"type": "text", "text": volledige_opdracht}]
                    if foto:
                        b64 = base64.b64encode(foto.getvalue()).decode("utf-8")
                        user_content.append({"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}"}})

                    response = client.chat.completions.create(
                        model="gpt-4o",
                        messages=[
                            {"role": "system", "content": prompt},
                            {"role": "user", "content": user_content}
                        ],
                        temperature=0.0
                    )

                    raw_json = response.choices.message.content.strip().replace("```json", "").replace("```", "")
                    gekozen_items = json.loads(raw_json)

                    regels = []
                    totaal_arbeid = 0.0
                    totaal_materiaal_verkoop = 0.0
                    totaal_materiaal_inkoop = 0.0

                    for item in gekozen_items:
                        code = item["artikelcode"]
                        if code in catalogus_dict:
                            _, naam, eenheid, inkoop, uren_per_eenheid = catalogus_dict[code]
                            aantal = float(item["aantal"])
                            
                            arbeid_uren = aantal * uren_per_eenheid
                            arbeid_kosten = arbeid_uren * uurtarief
                            
                            mat_inkoop = aantal * inkoop
                            mat_verkoop = mat_inkoop * (1 + materiaal_opslag / 100)
                            regel_totaal = arbeid_kosten + mat_verkoop

                            totaal_arbeid += arbeid_kosten
                            totaal_materiaal_verkoop += mat_verkoop
                            totaal_materiaal_inkoop += mat_inkoop

                            regels.append({
                                "code": code,
                                "naam": naam,
                                "eenheid": eenheid,
                                "aantal": aantal,
                                "uren": arbeid_uren,
                                "arbeid_totaal": arbeid_kosten,
                                "materiaal_inkoop": mat_inkoop,
                                "materiaal_verkoop": mat_verkoop,
                                "regel_totaal": regel_totaal
                            })

                    subtotaal = totaal_arbeid + totaal_materiaal_verkoop
                    btw = subtotaal * 0.21
                    totaal_incl = subtotaal + btw
                    bruto_winst_materiaal = totaal_materiaal_verkoop - totaal_materiaal_inkoop

                    conn = sqlite3.connect("bouwai_enterprise.db")
                    c = conn.cursor()
                    c.execute('''INSERT INTO projecten (datum, klant_naam, klant_email, klant_adres, status, totaal_excl, winst_marge, calculatie_json)
                                 VALUES (?, ?, ?, ?, ?, ?, ?, ?)''',
                              (datetime.now().strftime("%Y-%m-%d %H:%M"), klant_naam, klant_email, klant_adres, "Offerte Verzonden", subtotaal, bruto_winst_materiaal, json.dumps(regels)))
                    conn.commit()
                    conn.close()

                    st.session_state.laatste_calculatie = {
                        "klant_naam": klant_naam,
                        "klant_email": klant_email,
                        "klant_adres": klant_adres,
                        "regels": regels,
                        "totaal_arbeid": totaal_arbeid,
                        "totaal_materiaal": totaal_materiaal_verkoop,
                        "totaal_inkoop": totaal_materiaal_inkoop,
                        "subtotaal": subtotaal,
                        "btw": btw,
                        "totaal_incl": totaal_incl,
                        "winst": bruto_winst_materiaal
                    }
                    st.success("✅ Calculatie afgerond en opgeslagen in je dashboard!")

                except Exception as e:
                    st.error(f"Er ging iets mis: {e}")

    if "laatste_calculatie" in st.session_state:
        calc = st.session_state.laatste_calculatie
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Offerte Excl. BTW", f"€ {calc['subtotaal']:,.2f}")
        m2.metric("Offerte Incl. BTW", f"€ {calc['totaal_incl']:,.2f}")
        m3.metric("Totaal Arbeidsuren", f"{sum(r['uren'] for r in calc['regels']):.1f} uur")
        m4.metric("Netto Materiaalwinst", f"€ {calc['winst']:,.2f}")

        st.dataframe(calc["regels"], use_container_width=True)

        pdf_offerte = genereer_document_pdf("OFFERTE", st.session_state.bedrijfsgegevens, calc["klant_naam"], calc["klant_adres"], calc["regels"], calc["totaal_arbeid"], calc["totaal_materiaal"], calc["subtotaal"], calc["btw"], calc["totaal_incl"])
        pdf_bestelbon = genereer_bestelbon_pdf(st.session_state.bedrijfsgegevens, calc["klant_naam"], calc["klant_adres"], calc["regels"], calc["totaal_inkoop"])

        c1, c2, c3 = st.columns(3)
        with c1:
            st.download_button("📄 Download Klant-Offerte (PDF)", data=pdf_offerte, file_name=f"Offerte_{calc['klant_naam']}.pdf", mime="application/pdf", use_container_width=True)
        with c2:
            st.download_button("🚚 Download Bestelbon (PDF)", data=pdf_bestelbon, file_name=f"Bestelbon_{calc['klant_naam']}.pdf", mime="application/pdf", use_container_width=True)
        with c3:
            if st.button("📧 Mail Offerte & Bestelbon Direct", type="primary", use_container_width=True):
                bg = st.session_state.bedrijfsgegevens
                if not bg["email"] or not bg["wachtwoord"]:
                    st.warning("Vul eerst je e-mailgegevens in bij tabblad '4. E-mail & Bedrijfsinstellingen'.")
                else:
                    try:
                        if calc["klant_email"]:
                            verstuur_email_met_pdf(bg["smtp_server"], bg["smtp_port"], bg["email"], bg["wachtwoord"], calc["klant_email"], f"Offerte renovatie - {bg['naam']}", f"Beste {calc['klant_naam']},\n\nHierbij ontvangt u onze offerte.\n\nMet vriendelijke groet,\n{bg['naam']}", pdf_offerte, f"Offerte_{calc['klant_naam']}.pdf")
                        verstuur_email_met_pdf(bg["smtp_server"], bg["smtp_port"], bg["email"], bg["wachtwoord"], bg["groothandel_email"], f"Bestelling project {calc['klant_naam']}", f"Beste,\n\nGraag leveren op {calc['klant_adres']}.\n\nGroet,\n{bg['naam']}", pdf_bestelbon, f"Bestelbon_{calc['klant_naam']}.pdf")

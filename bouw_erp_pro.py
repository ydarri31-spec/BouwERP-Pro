import streamlit as st
import sqlite3
import json
import base64
from datetime import datetime
import openai
from PIL import Image
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib import colors
import io

def init_db():
    conn = sqlite3.connect("bouwai.db")
    c = conn.cursor()
    c.execute("CREATE TABLE IF NOT EXISTS materialen (id INTEGER PRIMARY KEY, code TEXT UNIQUE, naam TEXT, eenheid TEXT, inkoop REAL, uren REAL)")
    c.execute("CREATE TABLE IF NOT EXISTS projecten (id INTEGER PRIMARY KEY, datum TEXT, klant TEXT, adres TEXT, status TEXT, excl REAL, winst REAL, regels TEXT)")
    c.execute("SELECT COUNT(*) FROM materialen")
    if c.fetchone()[0] == 0:
        data = [
            ("BM-101", "Metal-stud wand geïsoleerd", "m2", 28.50, 0.65),
            ("BM-102", "Sloopwerk wand incl. afvoer", "m2", 12.00, 0.50),
            ("BM-103", "Stucwerk sausklaar", "m2", 9.50, 0.45),
            ("BM-104", "Hardhouten deurkozijn + deur", "stuk", 345.00, 3.50),
            ("BM-105", "Vloerverwarming infrezen", "m2", 42.00, 0.40),
            ("BM-106", "Elektra punt uitbreiden", "stuk", 24.00, 1.25),
            ("BM-107", "Afvoercontainer 6m3", "stuk", 310.00, 0.25)
        ]
        c.executemany("INSERT INTO materialen (code, naam, eenheid, inkoop, uren) VALUES (?, ?, ?, ?, ?)", data)
    conn.commit()
    conn.close()

init_db()

def maak_pdf(titel, bg, klant, adres, regels, sub, btw, tot):
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    w, h = A4
    c.setFillColor(colors.HexColor("#1E293B"))
    c.rect(0, h - 80, w, 80, fill=1, stroke=0)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 18)
    c.drawString(40, h - 45, f"{bg['naam']} | {titel}")
    c.setFont("Helvetica", 9)
    c.drawString(40, h - 62, f"KvK: {bg['kvk']} | BTW: {bg['btw']} | IBAN: {bg['iban']}")
    c.setFillColor(colors.black)
    c.setFont("Helvetica-Bold", 11)
    c.drawString(40, h - 115, f"Klant: {klant} ({adres}) - Datum: {datetime.now().strftime('%d-%m-%Y')}")
    y = h - 150
    c.setFont("Helvetica-Bold", 9)
    c.drawString(40, y, "Omschrijving | Aantal | Arbeid | Materiaal | Totaal")
    y -= 20
    c.setFont("Helvetica", 9)
    for r in regels:
        c.drawString(40, y, f"{r['naam']} | {r['aantal']} {r['eenheid']} | €{r['arb']:.2f} | €{r['mat_v']:.2f} | €{r['tot']:.2f}")
        y -= 18
    y -= 15
    c.setFont("Helvetica-Bold", 10)
    c.drawString(40, y, f"Excl. BTW: €{sub:.2f}  |  BTW 21%: €{btw:.2f}  |  TOTAAL INCL. BTW: €{tot:.2f}")
    c.save()
    buf.seek(0)
    return buf
st.set_page_config(page_title="BouwERP Pro", page_icon="🏗️", layout="wide")

with st.sidebar:
    st.title("🏗️ BouwERP Pro")
    menu = st.radio("Menu", ["1. AI-Calculatie", "2. Projecten & Facturen", "3. Prijslijst", "4. Instellingen"])
    api_key = st.text_input("OpenAI API Key", type="password")
    uurtarief = st.number_input("Uurtarief (€)", value=68.50)
    opslag = st.slider("Materiaalopslag (%)", 0, 50, 20)

if "bg" not in st.session_state:
    st.session_state.bg = {"naam": "NoordBouw B.V.", "kvk": "84920192", "btw": "NL863291042B01", "iban": "NL91RABO0123456789"}

if menu == "1. AI-Calculatie":
    st.header("🎙️ Autonome AI-Projectleider")
    col1, col2 = st.columns(2)
    with col1:
        klant = st.text_input("Klantnaam", placeholder="Familie De Jong")
        adres = st.text_input("Adres", placeholder="Voorstreek 42, Leeuwarden")
        foto = st.file_uploader("📸 Foto bouwplaats", type=["jpg", "jpeg", "png"])
        if foto:
            st.image(Image.open(foto), use_container_width=True)
    with col2:
        audio = st.audio_input("🎙️ Spreek klus in")
        tekst = st.text_area("Of typ beschrijving:", height=120, placeholder="Tussenmuur 5m bij 2.6m slopen, nieuwe metal-stud wand plaatsen met 1 deurkozijn en 35m2 stucen.")

    if st.button("⚡ Bereken & Maak Offerte", type="primary", use_container_width=True):
        if not api_key or not klant or (not tekst and not audio):
            st.error("Vul API Key, klantnaam en omschrijving/spraak in.")
        else:
            with st.spinner("AI berekent..."):
                try:
                    client = openai.OpenAI(api_key=api_key)
                    opdracht = tekst
                    if audio:
                        tr = client.audio.transcriptions.create(model="whisper-1", file=audio)
                        opdracht = f"{tr.text}\n{tekst}".strip()
                    conn = sqlite3.connect("bouwai.db")
                    c = conn.cursor()
                    c.execute("SELECT code, naam, eenheid, inkoop, uren FROM materialen")
                    cat = c.fetchall()
                    conn.close()
                    cat_str = "\n".join([f"{m}: {m} ({m})" for m in cat])
                    cat_dict = {m: m for m in cat}
                    prompt = f"Vertaal klus naar JSON uit catalogus:\n{cat_str}\nAlleen JSON: [{{'code': 'BM-101', 'aantal': 13.0}}]"
                    content = [{"type": "text", "text": opdracht}]
                    if foto:
                        b64 = base64.b64encode(foto.getvalue()).decode("utf-8")
                        content.append({"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}"}})
                    res = client.chat.completions.create(model="gpt-4o", messages=[{"role": "system", "content": prompt}, {"role": "user", "content": content}], temperature=0)
                    items = json.loads(res.choices.message.content.strip().replace("```json", "").replace("```", ""))
                    regels, t_arb, t_mat_v, t_mat_i = [], 0.0, 0.0, 0.0
                    for it in items:
                        cd = it["code"]
                        if cd in cat_dict:
                            _, nm, eh, ink, ue = cat_dict[cd]
                            aa = float(it["aantal"])
                            ak = aa * ue * uurtarief
                            mi = aa * ink
                            mv = mi * (1 + opslag / 100)
                            t_arb += ak
                            t_mat_v += mv
                            t_mat_i += mi
                            regels.append({"code": cd, "naam": nm, "eenheid": eh, "aantal": aa, "arb": ak, "mat_i": mi, "mat_v": mv, "tot": ak + mv})
                    sub = t_arb + t_mat_v
                    btw = sub * 0.21
                    tot = sub + btw
                    winst = t_mat_v - t_mat_i
                    conn = sqlite3.connect("bouwai.db")
                    c = conn.cursor()
                    c.execute("INSERT INTO projecten (datum, klant, adres, status, excl, winst, regels) VALUES (?, ?, ?, ?, ?, ?, ?)", (datetime.now().strftime("%d-%m-%Y"), klant, adres, "Offerte", sub, winst, json.dumps(regels)))
                    conn.commit()
                    conn.close()
                    st.session_state.calc = {"klant": klant, "adres": adres, "regels": regels, "sub": sub, "btw": btw, "tot": tot, "winst": winst}
                    st.success("✅ Offerte berekend!")
                except Exception as e:
                    st.error(f"Fout: {e}")

    if "calc" in st.session_state:
        ca = st.session_state.calc
        m1, m2, m3 = st.columns(3)
        m1.metric("Excl. BTW", f"€{ca['sub']:,.2f}")
        m2.metric("Incl. BTW", f"€{ca['tot']:,.2f}")
        m3.metric("Materiaalwinst", f"€{ca['winst']:,.2f}")
        st.dataframe(ca["regels"], use_container_width=True)
        pdf = maak_pdf("OFFERTE", st.session_state.bg, ca["klant"], ca["adres"], ca["regels"], ca["sub"], ca["btw"], ca["tot"])
        st.download_button("📄 Download Offerte PDF", pdf, f"Offerte_{ca['klant']}.pdf", "application/pdf", use_container_width=True)

elif menu == "2. Projecten & Facturen":
    st.header("📊 Projecten & Facturen")
    conn = sqlite3.connect("bouwai.db")
    c = conn.cursor()
    c.execute("SELECT id, datum, klant, adres, status, excl, winst, regels FROM projecten ORDER BY id DESC")
    for r in c.fetchall():
        pid, dat, kn, ka, stt, ex, wi, rg = r
        with st.expander(f"#{pid} | {kn} — €{ex:,.2f}"):
            if st.button(f"🧾 Maak Factuur #{pid}", key=f"f_{pid}"):
                pf = maak_pdf("FACTUUR", st.session_state.bg, kn, ka, json.loads(rg), ex, ex*0.21, ex*1.21)
                st.download_button("Download Factuur", pf, f"Factuur_{kn}.pdf", "application/pdf", key=f"d_{pid}")
    conn.close()

elif menu == "3. Prijslijst":
    st.header("📦 Prijslijst")
    conn = sqlite3.connect("bouwai.db")
    c = conn.cursor()
    c.execute("SELECT code, naam, eenheid, inkoop, uren FROM materialen")
    st.dataframe([{"Code": m, "Naam": m, "Eenheid": m, "Inkoop": m, "Uren": m} for m in c.fetchall()], use_container_width=True)
    conn.close()

elif menu == "4. Instellingen":
    st.header("⚙️ Bedrijfsgegevens")
    bg = st.session_state.bg
    bg["naam"] = st.text_input("Bedrijfsnaam", bg["naam"])
    bg["kvk"] = st.text_input("KvK", bg["kvk"])
    bg["btw"] = st.text_input("BTW", bg["btw"])
    bg["iban"] = st.text_input("IBAN", bg["iban"])

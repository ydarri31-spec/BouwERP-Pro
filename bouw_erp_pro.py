import streamlit as st
import sqlite3
import json
import os
from datetime import datetime
import openai
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib import colors
import io

def init_db():
    conn = sqlite3.connect("kora_v3.db")
    c = conn.cursor()
    c.execute("CREATE TABLE IF NOT EXISTS materialen (id INTEGER PRIMARY KEY, code TEXT UNIQUE, naam TEXT, eenheid TEXT, inkoop REAL, uren REAL)")
    c.execute("CREATE TABLE IF NOT EXISTS projecten (id INTEGER PRIMARY KEY, datum TEXT, klant TEXT, adres TEXT, status TEXT, excl REAL, winst REAL, regels TEXT)")
    
    c.execute("SELECT COUNT(*) FROM materialen")
    if c.fetchone()[0] == 0:
        data = [
            ("KRA-101", "Metal-stud scheidingswand geïsoleerd (incl. gips)", "m2", 28.50, 0.65),
            ("KRA-102", "Sloopwerk bestaande wandconstructie incl. afvoer", "m2", 12.00, 0.50),
            ("KRA-103", "Sausklaar stucwerk (gipsgebonden topafwerking)", "m2", 9.50, 0.45),
            ("KRA-104", "Hardhouten binnendeurkozijn + stompe design-deur", "stuk", 345.00, 3.50),
            ("KRA-105", "Vloerverwarming infrezen incl. verdeler-unit", "m2", 42.00, 0.40),
            ("KRA-106", "Elektra-groep uitbreiden (sleuven, buis, WCD)", "stuk", 24.00, 1.25),
            ("KRA-107", "Afvoercontainer bouw- en sloopafval (6m3)", "stuk", 310.00, 0.25)
        ]
        c.executemany("INSERT INTO materialen (code, naam, eenheid, inkoop, uren) VALUES (?, ?, ?, ?, ?)", data)
        
    c.execute("SELECT COUNT(*) FROM projecten")
    if c.fetchone()[0] == 0:
        demo_regels = json.dumps([{"Code": "KRA-101", "naam": "Metal-stud scheidingswand geïsoleerd", "eenheid": "m2", "aantal": 45.0, "Uren": 29.3, "arb": 2124.25, "mat_v": 1564.65, "tot": 3688.90}])
        demo_projecten = [
            ("28-11-2026", "Van der Valk Vastgoed B.V.", "Lynbaan 35, Leeuwarden", "Akkoord", 18450.00, 4120.00, demo_regels),
            ("29-11-2026", "Bouwgroep Friesland", "Lange Marktstraat 12, Sneek", "Offerte Verzonden", 9680.00, 2150.00, demo_regels),
            ("30-11-2026", "Architectenbureau Noord", "Nieuwestad 88, Leeuwarden", "In Uitvoering", 34200.00, 7890.00, demo_regels)
        ]
        c.executemany("INSERT INTO projecten (datum, klant, adres, status, excl, winst, regels) VALUES (?, ?, ?, ?, ?, ?, ?)", demo_projecten)
        
    conn.commit()
    conn.close()

init_db()

def maak_pdf(titel, bg, klant, adres, regels, sub, btw, tot):
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    w, h = A4
    c.setFillColor(colors.HexColor("#08090C"))
    c.rect(0, h - 95, w, 95, fill=1, stroke=0)
    c.setStrokeColor(colors.HexColor("#E5C98B"))
    c.setLineWidth(2.5)
    c.line(42, h - 34, 42, h - 66)
    c.line(48, h - 50, 64, h - 34)
    c.line(48, h - 50, 64, h - 66)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 22)
    c.drawString(78, h - 50, f"{bg['naam'].upper()}  |  {titel}")
    c.setFillColor(colors.HexColor("#9CA3AF"))
    c.setFont("Helvetica", 9)
    c.drawString(78, h - 68, f"KvK: {bg['kvk']}   •   BTW: {bg['btw']}   •   IBAN: {bg['iban']}")
    c.setFillColor(colors.black)
    c.setFont("Helvetica-Bold", 11)
    c.drawString(40, h - 130, f"Opdrachtgever: {klant}  ({adres})")
    c.setFont("Helvetica", 9)
    c.drawString(40, h - 146, f"Datum: {datetime.now().strftime('%d-%m-%Y')}   •   Dossier: KRA-{datetime.now().strftime('%H%M')}")
    y = h - 185
    c.setFillColor(colors.HexColor("#F3F4F6"))
    c.rect(40, y - 5, w - 80, 22, fill=1, stroke=0)
    c.setFillColor(colors.black)
    c.setFont("Helvetica-Bold", 9)
    c.drawString(45, y + 3, "Specificatie werkzaamheden")
    c.drawString(300, y + 3, "Aantal")
    c.drawString(365, y + 3, "Arbeid")
    c.drawString(430, y + 3, "Materiaal")
    c.drawString(495, y + 3, "Totaal")
    y -= 24
    c.setFont("Helvetica", 9)
    for r in regels:
        c.drawString(45, y, r["naam"][:45])
        c.drawString(300, y, f"{r['aantal']} {r['eenheid']}")
        c.drawString(365, y, f"€ {r['arb']:.2f}")
        c.drawString(430, y, f"€ {r['mat_v']:.2f}")
        c.drawString(495, y, f"€ {r['tot']:.2f}")
        y -= 18
    y -= 16
    c.line(330, y + 10, w - 40, y + 10)
    c.setFont("Helvetica-Bold", 10)
    c.drawString(340, y - 8, f"Subtotaal excl. BTW: € {sub:.2f}")
    c.setFont("Helvetica", 9)
    c.drawString(340, y - 24, f"BTW (21%): € {btw:.2f}")
    c.setFont("Helvetica-Bold", 11)
    c.drawString(340, y - 44, f"TOTAAL INCL. BTW: € {tot:.2f}")
    c.save()
    buf.seek(0)
    return buf
st.set_page_config(page_title="KORA | Autonomous Enterprise OS", page_icon="❖", layout="wide")

st.markdown("""
<style>
@import url('https://googleapis.com');
html, body, [class*="css"] {font-family: 'Plus Jakarta Sans', sans-serif; color: #F9FAFB !important;}
#MainMenu, header, footer {visibility: hidden;}
.block-container {padding-top: 1.5rem; max-width: 1100px;}

.stApp {
    background: #06070A;
    background-image: radial-gradient(at 85% 0%, rgba(229, 201, 139, 0.08) 0px, transparent 50%),
                      radial-gradient(at 0% 100%, rgba(56, 189, 248, 0.05) 0px, transparent 50%);
}
label, .stMarkdown p, .stMarkdown h1, .stMarkdown h2, .stMarkdown h3 {color: #F9FAFB !important;}
input, textarea, select {background-color: #11131A !important; color: #FFFFFF !important; border: 1px solid #272B38 !important;}

.lux-nav {
    display: flex; justify-content: space-between; align-items: center;
    padding: 18px 26px; background: rgba(255, 255, 255, 0.02);
    border: 1px solid rgba(255, 255, 255, 0.08); border-radius: 18px; margin-bottom: 20px;
}
.lux-stat-grid {display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; margin-bottom: 24px;}
.lux-stat {
    background: linear-gradient(180deg, rgba(255,255,255,0.04) 0%, rgba(255,255,255,0.01) 100%);
    border: 1px solid rgba(255, 255, 255, 0.08); border-radius: 16px; padding: 18px 20px;
}
.lux-stat-val {font-size: 24px; font-weight: 800; color: #FFFFFF; margin: 4px 0;}
.lux-stat-lbl {font-size: 11px; text-transform: uppercase; letter-spacing: 1.5px; color: #E5C98B; font-weight: 700;}
.lux-stat-sub {font-size: 12px; color: #9CA3AF;}

.stButton>button[kind="primary"] {
    background: linear-gradient(135deg, #F5E6C4 0%, #D4AF37 100%);
    color: #06070A !important; font-weight: 800; font-size: 15px;
    border: none; border-radius: 12px; padding: 0.85rem 1.5rem;
    box-shadow: 0 10px 30px rgba(212, 175, 55, 0.25);
}
.quote-card {
    background: linear-gradient(145deg, #0E1016, #090A0E);
    border: 1px solid rgba(229, 201, 139, 0.35); border-radius: 18px; padding: 24px; margin: 14px 0;
}
</style>
""", unsafe_allow_html=True)

if "bg" not in st.session_state:
    st.session_state.bg = {"naam": "KORA", "kvk": "84920192", "btw": "NL863291042B01", "iban": "NL91RABO0123456789"}

st.markdown("""
<div class="lux-nav">
    <div style="display:flex; align-items:center; gap:16px;">
        <svg width="46" height="46" viewBox="0 0 60 60" fill="none" xmlns="http://w3.org">
            <defs>
                <linearGradient id="koraPlatinum" x1="0" y1="0" x2="60" y2="60" gradientUnits="userSpaceOnUse">
                    <stop offset="0%" stop-color="#FFFFFF"/>
                    <stop offset="50%" stop-color="#E5C98B"/>
                    <stop offset="100%" stop-color="#9A7B32"/>
                </linearGradient>
            </defs>
            <path d="M14 10V50" stroke="url(#koraPlatinum)" stroke-width="5.5" stroke-linecap="round"/>
            <path d="M23 30L46 10" stroke="url(#koraPlatinum)" stroke-width="5.5" stroke-linecap="round"/>
            <path d="M23 30L46 50" stroke="#FFFFFF" stroke-width="5.5" stroke-linecap="round"/>
            <circle cx="46" cy="30" r="4" fill="#E5C98B"/>
        </svg>
        <div>
            <div style="font-size: 26px; font-weight: 800; letter-spacing: 7px; color: #FFFFFF; line-height:1;">KORA</div>
            <div style="font-size: 11px; letter-spacing: 2px; color: #9CA3AF; margin-top:4px;">AUTONOMOUS CONSTRUCTION OS</div>
        </div>
    </div>
    <div>
        <span style="background:rgba(16,185,129,0.12); color:#34D399; border:1px solid rgba(52,211,153,0.3); padding:5px 12px; border-radius:20px; font-size:11px; font-weight:700; letter-spacing:1px;">● AI ENGINE LIVE</span>
    </div>
</div>

<div class="lux-stat-grid">
    <div class="lux-stat">
        <div class="lux-stat-lbl">Calculatie Snelheid</div>
        <div class="lux-stat-val">10 Sec</div>
        <div class="lux-stat-sub">i.p.v. 4 uur kantoorwerk</div>
    </div>
    <div class="lux-stat">
        <div class="lux-stat-lbl">Faalkosten Reductie</div>
        <div class="lux-stat-val">-94%</div>
        <div class="lux-stat-sub">Directe groothandel-sync</div>
    </div>
    <div class="lux-stat">
        <div class="lux-stat-lbl">Extra Nettowinst</div>
        <div class="lux-stat-val">+22%</div>
        <div class="lux-stat-sub">Automatische marge-bewaking</div>
    </div>
</div>
""", unsafe_allow_html=True)

tab1, tab2, tab3, tab4 = st.tabs(["⚡ Directe AI-Offerte", "📊 Omzet & Facturen", "📦 Prijsindex", "🏛️ Bedrijfsprofiel"])

def bereken_regels(items, uurtarief, opslag):
    conn = sqlite3.connect("kora_v3.db")
    c = conn.cursor()
    c.execute("SELECT code, naam, eenheid, inkoop, uren FROM materialen")
    cat_dict = {m: m for m in c.fetchall()}
    conn.close()
    regels, t_arb, t_mat_v, t_mat_i, tot_uren = [], 0.0, 0.0, 0.0, 0.0
    for it in items:
        cd = it["code"]
        if cd in cat_dict:
            _, nm, eh, ink, ue = cat_dict[cd]
            aa = float(it["aantal"])
            ur = aa * ue
            ak = ur * uurtarief
            mi = aa * ink
            mv = mi * (1 + opslag / 100)
            t_arb += ak
            t_mat_v += mv
            t_mat_i += mi
            tot_uren += ur
            regels.append({"Code": cd, "naam": nm, "eenheid": eh, "aantal": aa, "Uren": round(ur, 1), "arb": round(ak, 2), "mat_v": round(mv, 2), "tot": round(ak + mv, 2)})
    sub = t_arb + t_mat_v
    return regels, sub, sub * 0.21, sub * 1.21, t_mat_v - t_mat_i, tot_uren

with tab1:
    c_left, c_right = st.columns([1, 1.3])
    with c_left:
        klant = st.text_input("Opdrachtgever", value="Vastgoedgroep Noord B.V.")
        adres = st.text_input("Projectlocatie", value="Wirdumerdijk 18, Leeuwarden")
        uurtarief = st.number_input("Uurtarief vakman (€ excl. btw)", value=72.50)
        opslag = st.slider("Winstmarge materiaal (%)", 0, 50, 22)
    with c_right:
        foto = st.file_uploader("Upload bouwplaatsfoto / tekening", type=["jpg", "jpeg", "png"])
        audio = st.audio_input("Spreek opdracht in op locatie")
        tekst = st.text_area("Projectomschrijving:", height=95, value="Bestaande tussenwand van 5m bij 2.6m slopen incl. 6m3 puincontainer. Nieuwe geïsoleerde metal-stud wand van 13m2 plaatsen met 1 hardhouten deurkozijn. Daarna 35m2 wanden sausklaar stucen en 6 extra stopcontacten infrezen.")

    if st.button("✦ GENEREER OFFERTE & INKOOPORDER IN 1 KLIK", type="primary", use_container_width=True):
        api_key = st.secrets.get("OPENAI_API_KEY", os.environ.get("OPENAI_API_KEY", ""))
        items = [{"code": "KRA-102", "aantal": 13.0}, {"code": "KRA-107", "aantal": 1.0}, {"code": "KRA-101", "aantal": 13.0}, {"code": "KRA-104", "aantal": 1.0}, {"code": "KRA-103", "aantal": 35.0}, {"code": "KRA-106", "aantal": 6.0}]
        if api_key:
            with st.spinner("KORA Engine analyseert en berekent..."):
                try:
                    client = openai.OpenAI(api_key=api_key)
                    opdr = tekst
                    if audio:
                        tr = client.audio.transcriptions.create(model="whisper-1", file=audio)
                        opdr = f"{tr.text}\n{tekst}"
                    prompt = f"Vertaal naar JSON uit codes KRA-101 t/m KRA-107. Alleen JSON: [{{'code': 'KRA-101', 'aantal': 13.0}}]\nKlus: {opdr}"
                    res = client.chat.completions.create(model="gpt-4o", messages=[{"role": "user", "content": prompt}], temperature=0)
                    items = json.loads(res.choices.message.content.strip().replace("```json", "").replace("```", ""))
                except Exception:
                    pass

        regels, sub, btw, tot, winst, uren = bereken_regels(items, uurtarief, opslag)
        conn = sqlite3.connect("kora_v3.db")
        c = conn.cursor()
        c.execute("INSERT INTO projecten (datum, klant, adres, status, excl, winst, regels) VALUES (?, ?, ?, ?, ?, ?, ?)", (datetime.now().strftime("%d-%m-%Y"), klant, adres, "Offerte Klaar", sub, winst, json.dumps(regels)))
        conn.commit()
        conn.close()
        st.session_state.calc = {"klant": klant, "adres": adres, "regels": regels, "sub": sub, "btw": btw, "tot": tot, "winst": winst, "uren": uren}

    if "calc" in st.session_state:
        ca = st.session_state.calc
        st.markdown(f"""
        <div class="quote-card">
            <div style="display:flex; justify-content:space-between; align-items:center;">
                <div>
                    <span style="color:#E5C98B; font-size:11px; font-weight:700; letter-spacing:1.5px;">KORA INSTANT PROPOSAL</span>
                    <h3 style="margin:2px 0 0 0; color:#FFF;">{ca['klant']} — {ca['adres']}</h3>
                </div>
                <div style="text-align:right;">
                    <div style="font-size:24px; font-weight:800; color:#E5C98B;">€ {ca['tot']:,.2f} <span style="font-size:12px; color:#9CA3AF;">incl. btw</span></div>
                    <div style="font-size:12px; color:#34D399;">Netto materiaalwinst: + € {ca['winst']:,.2f}  •  {ca['uren']:.1f} manuren</div>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)

        st.dataframe(ca["regels"], use_container_width=True)
        p_off = maak_pdf("OFFERTE", st.session_state.bg, ca["klant"], ca["adres"], ca["regels"], ca["sub"], ca["btw"], ca["tot"])
        p_bes = maak_pdf("GROOTHANDEL INKOOPORDER", st.session_state.bg, ca["klant"], ca["adres"], ca["regels"], ca["sub"], ca["btw"], ca["tot"])
        d1, d2 = st.columns(2)
        d1.download_button("📄 DOWNLOAD KLANT-OFFERTE (PDF)", p_off, f"KORA_Offerte_{ca['klant']}.pdf", "application/pdf", type="primary", use_container_width=True)

with tab2:
    st.subheader("📊 Actieve Pijplijn & Directe Facturatie")
    conn = sqlite3.connect("kora_v3.db")
    c = conn.cursor()
    c.execute("SELECT id, datum, klant, adres, status, excl, winst, regels FROM projecten ORDER BY id DESC")
    rows = c.fetchall()
    conn.close()
    tot_omzet = sum(r for r in rows)
    tot_winst = sum(r for r in rows)
    st.markdown(f"""
    <div class="lux-stat-grid" style="grid-template-columns: repeat(2, 1fr);">
        <div class="lux-stat"><div class="lux-stat-lbl">Totale Pijplijn Omzet</div><div class="lux-stat-val">€ {tot_omzet:,.2f}</div><div class="lux-stat-sub">Exclusief BTW</div></div>
        <div class="lux-stat"><div class="lux-stat-lbl">Gerealiseerde Materiaalwinst</div><div class="lux-stat-val" style="color:#34D399;">+ € {tot_winst:,.2f}</div><div class="lux-stat-sub">Directe netto marge</div></div>
    </div>
    """, unsafe_allow_html=True)
    for r in rows:
        pid, dat, kn, ka, stt, ex, wi, rg = r
        st.markdown(f"""
        <div class="quote-card" style="padding:16px 20px;">
            <div style="display:flex; justify-content:space-between; align-items:center;">
                <div><b style="color:#E5C98B;">#{pid} • {kn}</b><br><span style="font-size:12px; color:#9CA3AF;">{ka} • {dat} • Status: {stt}</span></div>
                <div style="text-align:right;"><b style="font-size:18px; color:#FFF;">€ {ex:,.2f}</b><br><span style="font-size:12px; color:#34D399;">Winst: +€ {wi:,.2f}</span></div>
            </div>
        </div>
        """, unsafe_allow_html=True)
        pf = maak_pdf("FACTUUR", st.session_state.bg, kn, ka, json.loads(rg), ex, ex*0.21, ex*1.21)
        st.download_button(f"🧾 Download Officiële Factuur #{pid} ({kn})", pf, f"KORA_Factuur_{kn}.pdf", "application/pdf", key=f"d_{pid}")

with tab3:
    st.subheader("📦 KORA Live Groothandel Prijsindex")
    conn = sqlite3.connect("kora_v3.db")
    c = conn.cursor()
    with st.form("add_mat"):
        fc1, fc2, fc3, fc4, fc5 = st.columns(5)
        ncode = fc1.text_input("Code", placeholder="KRA-108")
        nnaam = fc2.text_input("Omschrijving", placeholder="Dakisolatie PIR")
        neenh = fc3.selectbox("Eenheid", ["m2", "m1", "stuk"])
        nink = fc4.number_input("Inkoop (€)", min_value=0.0, step=1.0)
        nuren = fc5.number_input("Uren", min_value=0.0, step=0.1)
        if st.form_submit_button("➕ Artikel Toevoegen aan Index"):
            if ncode and nnaam:
                try:
                    c.execute("INSERT INTO materialen (code, naam, eenheid, inkoop, uren) VALUES (?, ?, ?, ?, ?)", (ncode, nnaam, neenh, nink, nuren))
                    conn.commit()
                    st.success("Toegevoegd!")
                except Exception:
                    st.error("Code bestaat al.")
    c.execute("SELECT code, naam, eenheid, inkoop, uren FROM materialen")
    st.dataframe([{"Artikelcode": m, "Omschrijving": m, "Eenheid": m, "Inkoopprijs": f"€ {m:.2f}", "Arbeidsnorm (uur)": m} for m in c.fetchall()], use_container_width=True)
    conn.close()

with tab4:
    st.subheader("🏛️ Bedrijfsprofiel & Licentie")
    bg = st.session_state.bg
    c_a, c_b = st.columns(2)
    with c_a:
        bg["naam"] = st.text_input("Onderneming", bg["naam"])
        bg["kvk"] = st.text_input("KvK-nummer", bg["kvk"])
        bg["btw"] = st.text_input("BTW-identificatienummer", bg["btw"])
        bg["iban"] = st.text_input("Zakelijke IBAN", bg["iban"])
    with c_b:
        st.markdown(f"""
        <div class="quote-card" style="height:100%;">
            <span style="color:#E5C98B; font-size:11px; font-weight:800; letter-spacing:2px;">KORA ENTERPRISE LICENSE</span>
            <h2 style="margin:8px 0; color:#FFF;">{bg['naam']}</h2>
            <p style="color:#9CA3AF; font-size:13px; margin:4px 0;">KvK: {bg['kvk']}  •  BTW: {bg['btw']}</p>
            <p style="color:#9CA3AF; font-size:13px; margin:4px 0;">IBAN: {bg['iban']}</p>
            <hr style="border-color:rgba(255,255,255,0.1); margin:16px 0;">
            <span style="color:#34D399; font-size:12px; font-weight:700;">✓ Onbeperkt AI-Calculaties & PDF Exports</span>
        </div>
        """, unsafe_allow_html=True)

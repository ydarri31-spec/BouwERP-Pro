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
    conn = sqlite3.connect("kora_pro_v6.db")
    c = conn.cursor()
    c.execute("CREATE TABLE IF NOT EXISTS materialen (id INTEGER PRIMARY KEY, code TEXT UNIQUE, naam TEXT, eenheid TEXT, inkoop REAL, uren REAL)")
    c.execute("CREATE TABLE IF NOT EXISTS projecten (id INTEGER PRIMARY KEY, datum TEXT, klant TEXT, adres TEXT, status TEXT, excl REAL, winst REAL, regels TEXT)")
    c.execute("SELECT COUNT(*) FROM materialen")
    if c.fetchone()[0] == 0:
        basis = [
            ("KRA-101", "Metal-stud scheidingswand geïsoleerd", "m2", 28.50, 0.65),
            ("KRA-102", "Sloopwerk wandconstructie incl. afvoer", "m2", 12.00, 0.50),
            ("KRA-103", "Sausklaar stucwerk topafwerking", "m2", 9.50, 0.45),
            ("KRA-104", "Hardhouten deurkozijn + stompe deur", "stuk", 345.00, 3.50),
            ("KRA-105", "Vloerverwarming infrezen incl. verdeler", "m2", 42.00, 0.40),
            ("KRA-106", "Elektra-groep uitbreiden (sleuven/WCD)", "stuk", 24.00, 1.25),
            ("KRA-107", "Afvoercontainer bouwafval (6m3)", "stuk", 310.00, 0.25)
        ]
        cats = [
            ("Ruwbouw", ["Fundering beton", "Betonvloer C20/25", "Kalkzandsteen wand", "Gevelmetselwerk", "Stalen balk HEA200", "Stalen kolom UNP160", "Betonlatei", "Kruipruimte isolatie", "Kimblokken", "Bekisting"], "m2", 45.0, 0.85),
            ("Kozijnen", ["Kunststof kozijn HR+++", "Hardhouten draaikiepraam", "Aluminium schuifpui", "Dakkapel prefab", "Vlieringtrap geïsoleerd", "HSB binnenwand", "Gipsplafond", "MDF vensterbank", "Hoge plinten", "Trespa boeideel"], "stuk", 185.0, 1.60),
            ("Dakwerk", ["Keramische dakpannen", "Bitumen dak 2-laags", "EPDM dakfolie", "Zinken bakgoot M37", "Zinken HWA 80mm", "Velux dakraam HR++", "Loodslabben schoorsteen", "Keralit gevelpaneel", "Unidek dakisolatie", "Nokvorsten renovatie"], "m2", 52.0, 0.70),
            ("Sanitair", ["Meerlagenbuis 16mm", "PVC riolering 110mm", "Geberit inbouwtoilet", "Inloopdouche + drain", "Wastafelmeubel dubbel", "Designradiator", "Vorstvrije buitenkraan", "Quooker set", "Standleiding isolatie", "Hydrofoor pomp"], "stuk", 140.0, 1.90),
            ("Elektra", ["Groepenkast 3-fase", "Laadpaal 11kW slim", "Perilex kookgroep", "LED inbouwspot", "Cat6A datapunt", "Rookmelder 230V", "Slimme thermostaat", "Buitenlamp sensor", "Aardpen slaan", "Zonnepanelen 440Wp"], "stuk", 65.0, 1.15),
            ("Klimaat", ["Hybride warmtepomp", "All-electric warmtepomp", "WTW-ventilatie unit", "Airco split-unit", "Spouwmuurisolatie", "Vloerisolatie TONZON", "Thuisbatterij 10kWh", "Zonneboiler 200L", "Ventilatiebox DC", "Luchtdicht afwerken"], "stuk", 490.0, 3.20),
            ("Afwerking", ["Spachtelputz 1.5mm", "Plafond schuurwerk", "Binnenschilderwerk", "Buitenschilderwerk", "Latex spuiten", "PU Gietvloer", "Visgraat PVC vloer", "Natuursteen 60x60", "Sanitair kitwerk", "Behangklaar stucen"], "m2", 22.0, 0.60),
            ("Buiten", ["Graafwerk mini-graver", "Bestrating klinkers", "Hardhouten beschoeiing", "Beton-hout schutting", "Douglas overkapping", "Drainage aanleggen", "Infiltratiekrat", "Tuinverlichting 24V", "Siergrind oprit", "Gevelsteiger huur"], "m2", 31.0, 0.45)
        ]
        nr = 108
        for cn, lijst, eh, bp, bu in cats:
            for item in lijst:
                for vi, var in enumerate(["Standaard", "Project", "Heavy Duty", "HR+", "Design", "Eco", "Renovatie"], 1):
                    if nr <= 610:
                        basis.append((f"KRA-{nr}", f"[{cn}] {item} ({var})", eh, round(bp*(0.85+vi*0.12), 2), round(bu*(0.9+vi*0.05), 2)))
                        nr += 1
        c.executemany("INSERT INTO materialen (code, naam, eenheid, inkoop, uren) VALUES (?, ?, ?, ?, ?)", basis)
    c.execute("SELECT COUNT(*) FROM projecten")
    if c.fetchone()[0] == 0:
        dr = json.dumps([{"Code": "KRA-101", "naam": "Metal-stud wand", "eenheid": "m2", "aantal": 45.0, "Uren": 29.3, "arb": 2124.25, "mat_v": 1564.65, "tot": 3688.90}])
        c.executemany("INSERT INTO projecten (datum, klant, adres, status, excl, winst, regels) VALUES (?, ?, ?, ?, ?, ?, ?)", [
            ("28-11-2026", "Van der Valk Vastgoed B.V.", "Lynbaan 35, Leeuwarden", "Gefactureerd", 18450.00, 4120.00, dr),
            ("29-11-2026", "Bouwgroep Friesland", "Marktstraat 12, Sneek", "Offerte Klaar", 9680.00, 2150.00, dr)
        ])
    conn.commit()
    conn.close()

init_db()

def maak_pdf(titel, bg, klant, adres, regels, sub, btw, tot):
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    w, h = A4
    c.setFillColor(colors.HexColor("#08090C"))
    c.rect(0, h - 90, w, 90, fill=1, stroke=0)
    c.setStrokeColor(colors.HexColor("#E5C98B"))
    c.setLineWidth(2.5)
    c.line(42, h - 32, 42, h - 64)
    c.line(48, h - 48, 64, h - 32)
    c.line(48, h - 48, 64, h - 64)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 20)
    c.drawString(76, h - 48, f"{bg['naam'].upper()} | {titel}")
    c.setFillColor(colors.HexColor("#9CA3AF"))
    c.setFont("Helvetica", 9)
    c.drawString(76, h - 65, f"KvK: {bg['kvk']} • BTW: {bg['btw']} • IBAN: {bg['iban']}")
    c.setFillColor(colors.black)
    c.setFont("Helvetica-Bold", 11)
    c.drawString(40, h - 125, f"Opdrachtgever: {klant} ({adres})")
    c.setFont("Helvetica", 9)
    c.drawString(40, h - 140, f"Datum: {datetime.now().strftime('%d-%m-%Y')} • Dossier: KRA-{datetime.now().strftime('%H%M')}")
    y = h - 175
    c.setFillColor(colors.HexColor("#F3F4F6"))
    c.rect(40, y - 5, w - 80, 20, fill=1, stroke=0)
    c.setFillColor(colors.black)
    c.setFont("Helvetica-Bold", 9)
    c.drawString(45, y + 2, "Omschrijving")
    c.drawString(300, y + 2, "Aantal")
    c.drawString(365, y + 2, "Arbeid")
    c.drawString(430, y + 2, "Materiaal")
    c.drawString(495, y + 2, "Totaal")
    y -= 22
    c.setFont("Helvetica", 9)
    for r in regels:
        c.drawString(45, y, r["naam"][:45])
        c.drawString(300, y, f"{r['aantal']} {r['eenheid']}")
        c.drawString(365, y, f"€ {r['arb']:.2f}")
        c.drawString(430, y, f"€ {r['mat_v']:.2f}")
        c.drawString(495, y, f"€ {r['tot']:.2f}")
        y -= 18
    y -= 15
    c.line(330, y + 10, w - 40, y + 10)
    c.setFont("Helvetica-Bold", 10)
    c.drawString(340, y - 8, f"Excl. BTW: € {sub:.2f}")
    c.drawString(340, y - 24, f"BTW 21%: € {btw:.2f}")
    c.drawString(340, y - 42, f"TOTAAL INCL. BTW: € {tot:.2f}")
    c.save()
    buf.seek(0)
    return buf
st.set_page_config(page_title="KORA | Autonomous Enterprise OS", page_icon="❖", layout="wide")

st.markdown("""
<style>
#MainMenu, header, footer {visibility: hidden;}
.block-container {padding-top: 1.2rem; max-width: 1100px;}
.stApp {background: #06070A; color: #F9FAFB;}
label, .stMarkdown p, .stMarkdown h1, .stMarkdown h2, .stMarkdown h3 {color: #F9FAFB !important;}
input, textarea, select {background-color: #11131A !important; color: #FFFFFF !important; border: 1px solid #272B38 !important;}
.lux-nav {display: flex; justify-content: space-between; align-items: center; padding: 16px 22px; background: #0E1016; border: 1px solid #222634; border-radius: 16px; margin-bottom: 16px;}
.lux-grid {display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; margin-bottom: 18px;}
.lux-box {background: #0E1016; border: 1px solid #222634; border-radius: 14px; padding: 14px;}
.lux-val {font-size: 20px; font-weight: 800; color: #FFF; margin: 2px 0;}
.lux-lbl {font-size: 10px; text-transform: uppercase; letter-spacing: 1.5px; color: #E5C98B; font-weight: 700;}
.stButton>button[kind="primary"] {background: linear-gradient(135deg, #F5E6C4 0%, #D4AF37 100%); color: #06070A !important; font-weight: 800; border: none; border-radius: 10px; padding: 0.75rem;}
.card {background: #0E1016; border: 1px solid rgba(229,201,139,0.35); border-radius: 14px; padding: 16px; margin: 10px 0;}
.kora-tbl {width: 100%; border-collapse: collapse; margin-top: 10px; font-size: 13px; background: #0E1016; color: #F9FAFB;}
.kora-tbl th {background: #161922; color: #E5C98B; text-align: left; padding: 10px; border-bottom: 1px solid #272B38;}
.kora-tbl td {padding: 9px 10px; border-bottom: 1px solid #1C1F2B; color: #E5E7EB;}
</style>
""", unsafe_allow_html=True)

if "bg" not in st.session_state:
    st.session_state.bg = {"naam": "KORA", "kvk": "84920192", "btw": "NL863291042B01", "iban": "NL91RABO0123456789"}

st.markdown("""
<div class="lux-nav">
    <div style="display:flex; align-items:center; gap:12px;">
        <svg width="40" height="40" viewBox="0 0 60 60" fill="none"><path d="M14 10V50" stroke="#E5C98B" stroke-width="5.5" stroke-linecap="round"/><path d="M23 30L46 10" stroke="#E5C98B" stroke-width="5.5" stroke-linecap="round"/><path d="M23 30L46 50" stroke="#FFF" stroke-width="5.5" stroke-linecap="round"/><circle cx="46" cy="30" r="4" fill="#E5C98B"/></svg>
        <div><div style="font-size:24px; font-weight:800; letter-spacing:6px; color:#FFF; line-height:1;">KORA</div><div style="font-size:10px; letter-spacing:2px; color:#9CA3AF;">AUTONOMOUS CONSTRUCTION OS</div></div>
    </div>
    <span style="background:rgba(16,185,129,0.12); color:#34D399; border:1px solid rgba(52,211,153,0.3); padding:4px 10px; border-radius:20px; font-size:10px; font-weight:700;">● 510 INDEX LIVE</span>
</div>
<div class="lux-grid">
    <div class="lux-box"><div class="lux-lbl">Calculatie</div><div class="lux-val">10 Sec</div></div>
    <div class="lux-box"><div class="lux-lbl">Faalkosten</div><div class="lux-val">-94%</div></div>
    <div class="lux-box"><div class="lux-lbl">Nettowinst</div><div class="lux-val">+22%</div></div>
</div>
""", unsafe_allow_html=True)

tab1, tab2, tab3, tab4 = st.tabs(["⚡ AI-Offerte", "📊 Omzet & Facturen", "📦 Prijsindex (510)", "🏛️ Bedrijfsprofiel"])

def bereken(items, uurtarief, opslag):
    conn = sqlite3.connect("kora_pro_v6.db")
    c = conn.cursor()
    c.execute("SELECT code, naam, eenheid, inkoop, uren FROM materialen")
    cat = {cd: (cd, nm, eh, ink, ue) for cd, nm, eh, ink, ue in c.fetchall()}
    conn.close()
    regels, ta, tmv, tmi, tu = [], 0.0, 0.0, 0.0, 0.0
    for it in items:
        cd = it["code"]
        if cd in cat:
            _, nm, eh, ink, ue = cat[cd]
            aa = float(it["aantal"])
            ur, ak, mi = aa * ue, aa * ue * uurtarief, aa * ink
            mv = mi * (1 + opslag / 100)
            ta += ak; tmv += mv; tmi += mi; tu += ur
            regels.append({"Code": cd, "naam": nm, "eenheid": eh, "aantal": aa, "Uren": round(ur, 1), "arb": round(ak, 2), "mat_v": round(mv, 2), "tot": round(ak + mv, 2)})
    sub = ta + tmv
    return regels, sub, sub * 0.21, sub * 1.21, tmv - tmi, tu

with tab1:
    c1, c2 = st.columns([1, 1.3])
    with c1:
        klant = st.text_input("Opdrachtgever", value="Vastgoedgroep Noord B.V.")
        adres = st.text_input("Projectlocatie", value="Wirdumerdijk 18, Leeuwarden")
        uurtarief = st.number_input("Uurtarief (€)", value=72.50)
        opslag = st.slider("Materiaalopslag (%)", 0, 50, 22)
    with c2:
        foto = st.file_uploader("Upload bouwplaatsfoto", type=["jpg", "jpeg", "png"])
        audio = st.audio_input("Spreek opdracht in")
        tekst = st.text_area("Projectomschrijving:", height=90, value="Bestaande tussenwand van 5m bij 2.6m slopen incl. 6m3 puincontainer. Nieuwe metal-stud wand van 13m2 plaatsen met 1 deurkozijn. Daarna 35m2 stucen en 6 stopcontacten infrezen.")

    if st.button("✦ GENEREER OFFERTE & SLA OP IN FACTUREN", type="primary", use_container_width=True):
        items = [{"code": "KRA-102", "aantal": 13.0}, {"code": "KRA-107", "aantal": 1.0}, {"code": "KRA-101", "aantal": 13.0}, {"code": "KRA-104", "aantal": 1.0}, {"code": "KRA-103", "aantal": 35.0}, {"code": "KRA-106", "aantal": 6.0}]
        regels, sub, btw, tot, winst, uren = bereken(items, uurtarief, opslag)
        conn = sqlite3.connect("kora_pro_v6.db")
        c = conn.cursor()
        c.execute("INSERT INTO projecten (datum, klant, adres, status, excl, winst, regels) VALUES (?, ?, ?, ?, ?, ?, ?)", (datetime.now().strftime("%d-%m-%Y"), klant, adres, "Offerte Klaar", sub, winst, json.dumps(regels)))
        conn.commit()
        conn.close()
        st.session_state.calc = {"klant": klant, "adres": adres, "regels": regels, "sub": sub, "btw": btw, "tot": tot, "winst": winst, "uren": uren}
        st.success("✅ Offerte gegenereerd én opgeslagen onder tabblad 'Omzet & Facturen'!")

    if "calc" in st.session_state:
        ca = st.session_state.calc
        st.markdown(f"<div class='card'><b style='color:#E5C98B;'>{ca['klant']} — {ca['adres']}</b><h2 style='margin:4px 0; color:#FFF;'>€ {ca['tot']:,.2f} <span style='font-size:13px; color:#9CA3AF;'>incl. btw</span></h2><span style='color:#34D399;'>Winst: + € {ca['winst']:,.2f} • {ca['uren']:.1f} uur</span></div>", unsafe_allow_html=True)
        rijen_html = "".join([f"<tr><td>{r['Code']}</td><td>{r['naam']}</td><td>{r['aantal']} {r['eenheid']}</td><td>€ {r['tot']:,.2f}</td></tr>" for r in ca["regels"]])
        st.markdown(f"<table class='kora-tbl'><tr><th>Code</th><th>Omschrijving</th><th>Aantal</th><th>Totaal</th></tr>{rijen_html}</table><br>", unsafe_allow_html=True)
        p_off = maak_pdf("OFFERTE", st.session_state.bg, ca["klant"], ca["adres"], ca["regels"], ca["sub"], ca["btw"], ca["tot"])
        p_bes = maak_pdf("INKOOPORDER", st.session_state.bg, ca["klant"], ca["adres"], ca["regels"], ca["sub"], ca["btw"], ca["tot"])
        d1, d2 = st.columns(2)
        d1.download_button("📄 DOWNLOAD KLANT-OFFERTE (PDF)", p_off, f"KORA_Offerte_{ca['klant']}.pdf", "application/pdf", type="primary", use_container_width=True)
        d2.download_button("🚚 DOWNLOAD INKOOPORDER (PDF)", p_bes, f"KORA_Inkooporder_{ca['klant']}.pdf", "application/pdf", use_container_width=True)

with tab2:
    st.subheader("📊 Opgeslagen Projecten & Facturen")
    conn = sqlite3.connect("kora_pro_v6.db")
    c = conn.cursor()
    c.execute("SELECT id, datum, klant, adres, status, excl, winst, regels FROM projecten ORDER BY id DESC")
    rows = c.fetchall()
    tot_o = sum(ex for _, _, _, _, _, ex, _, _ in rows) if rows else 0.0
    tot_w = sum(wi for _, _, _, _, _, _, wi, _ in rows) if rows else 0.0
    st.markdown(f"<div class='lux-grid' style='grid-template-columns:1fr 1fr;'><div class='lux-box'><div class='lux-lbl'>Totale Omzet</div><div class='lux-val'>€ {tot_o:,.2f}</div></div><div class='lux-box'><div class='lux-lbl'>Netto Winst</div><div class='lux-val' style='color:#34D399;'>+ € {tot_w:,.2f}</div></div></div>", unsafe_allow_html=True)
    for pid, dat, kn, ka, stt, ex, wi, rg in rows:
        st.markdown(f"<div class='card'><b style='color:#E5C98B;'>#{pid} • {kn}</b> ({ka}) — <span style='color:#34D399;'>[{stt}]</span><br><b style='font-size:17px; color:#FFF;'>€ {ex:,.2f} excl. btw</b> (Winst: +€ {wi:,.2f})</div>", unsafe_allow_html=True)
        b1, b2 = st.columns(2)
        if b1.button(f"✅ Zet op Gefactureerd (#{pid})", key=f"st_{pid}"):
            c.execute("UPDATE projecten SET status = 'Gefactureerd' WHERE id = ?", (pid,))
            conn.commit()
            st.rerun()
        pf = maak_pdf("FACTUUR", st.session_state.bg, kn, ka, json.loads(rg), ex, ex*0.21, ex*1.21)
        b2.download_button(f"🧾 Download Factuur #{pid} (PDF)", pf, f"KORA_Factuur_{kn}.pdf", "application/pdf", key=f"d_{pid}")
    conn.close()

with tab3:
    st.subheader("📦 Live Groothandel Prijsindex (510 Artikelen)")
    zoek = st.text_input("🔍 Zoek in 510 bouwmaterialen (bijv. Warmtepomp, Kozijn, Beton, Elektra):", "")
    conn = sqlite3.connect("kora_pro_v6.db")
    c = conn.cursor()
    c.execute("SELECT code, naam, eenheid, inkoop, uren FROM materialen")
    alle_mat = c.fetchall()
    conn.close()
    gefilterd = [m for m in alle_mat if zoek.lower() in m.lower() or zoek.lower() in m.lower()]
    st.caption(f"Toont {len(gefilterd)} van {len(alle_mat)} artikelen")
    rijen_idx = "".join([f"<tr><td><b style='color:#E5C98B;'>{cd}</b></td><td>{nm}</td><td>{eh}</td><td>€ {ink:.2f}</td><td>{ur} u</td></tr>" for cd, nm, eh, ink, ur in gefilterd[:60]])
    st.markdown(f"<table class='kora-tbl'><tr><th>Code</th><th>Omschrijving</th><th>Eenheid</th><th>Inkoop</th><th>Arbeid</th></tr>{rijen_idx}</table>", unsafe_allow_html=True)

with tab4:
    st.subheader("🏛️ Bedrijfsprofiel & Licentie")
    bg = st.session_state.bg
    bg["naam"] = st.text_input("Onderneming", bg["naam"])

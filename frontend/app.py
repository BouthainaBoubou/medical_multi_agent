"""
MEDIAI — Night Clinic  |  Frontend Streamlit COMPLET
Couvre 100% des endpoints et fonctionnalités backend :
  POST /consultation/start  (alias /sessions/start)
  POST /consultation/{id}/answer
  POST /consultation/{id}/resume  (physician approve/reject)
  GET  /consultation/{id}/report
  GET  /health
  MCP tools : get_medical_guidelines, check_red_flags, generate_interim_care_plan
  LangGraph tools : ask_patient (5 questions), recommend_interim_care
  Red flags display, interim care plan, urgency badge, legal notice
  Antécédents médicaux, données brutes JSON, téléchargement rapport TXT
  Nouvelle consultation / reset complet
"""

import streamlit as st
import requests
import time
from datetime import datetime
import io
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT
from reportlab.platypus import ( SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable, KeepTogether )
from reportlab.lib.colors import HexColor


st.set_page_config(
    page_title="MEDIAI — Consultation IA",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="collapsed",
)

API_BASE = "http://localhost:8500"

# ── CSS ───────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;500&family=Syne:wght@700;800&display=swap');
*,*::before,*::after{box-sizing:border-box;margin:0;padding:0}
html,body,[data-testid="stAppViewContainer"]{background:#080c14!important;color:#e2e8f0!important;font-family:'Space Grotesk',sans-serif!important}
[data-testid="stAppViewContainer"]{background:radial-gradient(ellipse at 20% 20%,#0d1f3c 0%,#080c14 50%,#050810 100%)!important}
#MainMenu,footer,header,[data-testid="stToolbar"],[data-testid="stDecoration"],[data-testid="stStatusWidget"]{display:none!important}
[data-testid="stSidebar"]{display:none!important}
.block-container{padding:0!important;max-width:100%!important}
::-webkit-scrollbar{width:4px}::-webkit-scrollbar-track{background:#0d1117}::-webkit-scrollbar-thumb{background:#1e90ff44;border-radius:2px}
.nc-header{display:flex;align-items:center;justify-content:space-between;padding:16px 36px;background:rgba(10,15,28,.97);border-bottom:1px solid #1e293b;backdrop-filter:blur(20px);position:sticky;top:0;z-index:100}
.nc-logo{font-family:'Syne',sans-serif;font-weight:800;font-size:1.4rem;letter-spacing:.12em;background:linear-gradient(135deg,#38bdf8 0%,#818cf8 100%);-webkit-background-clip:text;-webkit-text-fill-color:transparent}
.nc-badge{font-family:'JetBrains Mono',monospace;font-size:.65rem;padding:4px 12px;background:rgba(56,189,248,.1);border:1px solid rgba(56,189,248,.3);border-radius:100px;color:#38bdf8;letter-spacing:.15em;text-transform:uppercase}
.nc-time{font-family:'JetBrains Mono',monospace;font-size:.72rem;color:#475569}
.hdot{display:inline-block;width:8px;height:8px;border-radius:50%;margin-right:6px;vertical-align:middle}
.hdot.up{background:#22c55e;box-shadow:0 0 8px rgba(34,197,94,.6)}.hdot.down{background:#ef4444;box-shadow:0 0 8px rgba(239,68,68,.6)}
.nc-progress{padding:18px 36px;background:rgba(8,12,20,.85);border-bottom:1px solid #0f172a}
.nc-steps{display:flex;align-items:center;max-width:860px;margin:0 auto}
.nc-step{display:flex;align-items:center;flex:1}
.nc-circle{width:30px;height:30px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-family:'JetBrains Mono',monospace;font-size:.72rem;font-weight:700;flex-shrink:0;transition:all .4s ease}
.nc-circle.done{background:linear-gradient(135deg,#22c55e,#16a34a);color:#fff;box-shadow:0 0 18px rgba(34,197,94,.4)}
.nc-circle.active{background:linear-gradient(135deg,#38bdf8,#818cf8);color:#fff;box-shadow:0 0 18px rgba(56,189,248,.5);animation:pulse-nc 2s infinite}
.nc-circle.pending{background:#1e293b;color:#475569;border:1px solid #334155}
@keyframes pulse-nc{0%,100%{box-shadow:0 0 18px rgba(56,189,248,.5)}50%{box-shadow:0 0 32px rgba(56,189,248,.85)}}
.nc-slabel{font-size:.68rem;font-weight:500;margin-left:7px;white-space:nowrap}
.nc-slabel.done{color:#22c55e}.nc-slabel.active{color:#38bdf8}.nc-slabel.pending{color:#475569}
.nc-line{flex:1;height:1px;margin:0 10px;transition:all .4s ease}
.nc-line.done{background:linear-gradient(90deg,#22c55e,#38bdf8)}.nc-line.pending{background:#1e293b}
.card{background:rgba(15,23,42,.8);border:1px solid #1e293b;border-radius:12px;padding:22px;margin-bottom:18px;transition:border-color .3s ease}
.card:hover{border-color:#334155}
.card.accent{border-color:rgba(56,189,248,.3)}
.card.success{border-color:rgba(34,197,94,.3)}
.card.warning{border-color:rgba(251,191,36,.3)}
.card.danger{border-color:rgba(239,68,68,.3)}
.card.mcp{border-color:rgba(129,140,248,.3)}
.ctitle{font-family:'JetBrains Mono',monospace;font-size:.63rem;letter-spacing:.2em;text-transform:uppercase;color:#475569;margin-bottom:14px;display:flex;align-items:center;gap:7px}
.ctitle::before{content:'';display:inline-block;width:6px;height:6px;border-radius:50%;background:#38bdf8;flex-shrink:0}
.welcome-hero{text-align:center;padding:52px 20px}
.welcome-icon{font-size:2.8rem;margin-bottom:18px;display:block;filter:drop-shadow(0 0 28px rgba(56,189,248,.5))}
.welcome-title{font-family:'Syne',sans-serif;font-size:2.3rem;font-weight:800;background:linear-gradient(135deg,#e2e8f0 0%,#94a3b8 100%);-webkit-background-clip:text;-webkit-text-fill-color:transparent;margin-bottom:10px}
.welcome-sub{font-size:.95rem;color:#64748b;max-width:480px;margin:0 auto 36px;line-height:1.7}
.disclaimer-box{background:rgba(251,191,36,.06);border:1px solid rgba(251,191,36,.2);border-radius:10px;padding:14px 18px;font-size:.78rem;color:#fbbf24;text-align:left;max-width:520px;margin:0 auto 28px;line-height:1.6}
.chat-wrap{display:flex;flex-direction:column;gap:14px;max-width:700px}
.msg-ai{display:flex;gap:11px;align-items:flex-start}
.msg-user{display:flex;gap:11px;align-items:flex-start;flex-direction:row-reverse}
.avatar{width:34px;height:34px;border-radius:9px;display:flex;align-items:center;justify-content:center;font-size:.85rem;flex-shrink:0}
.avatar.ai{background:linear-gradient(135deg,#38bdf8,#818cf8);box-shadow:0 0 14px rgba(56,189,248,.3)}
.avatar.hu{background:linear-gradient(135deg,#1e293b,#334155)}
.bubble{background:rgba(30,41,59,.9);border:1px solid #334155;border-radius:4px 14px 14px 14px;padding:13px 16px;font-size:.88rem;color:#cbd5e1;line-height:1.65;max-width:560px}
.msg-user .bubble{background:rgba(56,189,248,.08);border-color:rgba(56,189,248,.22);border-radius:14px 4px 14px 14px;color:#e2e8f0}
.qcounter{font-family:'JetBrains Mono',monospace;font-size:.62rem;color:#38bdf8;margin-bottom:6px;letter-spacing:.1em}
.synth-block{border:1px solid #1e293b;border-left:3px solid #38bdf8;border-radius:8px;padding:18px;margin-bottom:14px}
.synth-block .slabel{font-family:'JetBrains Mono',monospace;font-size:.62rem;letter-spacing:.15em;color:#38bdf8;margin-bottom:7px;text-transform:uppercase}
.synth-block .svalue{font-size:.88rem;color:#e2e8f0;line-height:1.7}
.redflag-item{display:flex;align-items:center;gap:10px;padding:9px 14px;border:1px solid rgba(239,68,68,.2);border-radius:8px;margin-bottom:7px;font-size:.84rem;color:#fca5a5}
.conf-bar{height:5px;border-radius:3px;background:#1e293b;overflow:hidden;margin-top:8px}
.conf-fill{height:100%;border-radius:3px;background:linear-gradient(90deg,#38bdf8,#818cf8);transition:width 1s ease}
.srow{display:flex;align-items:center;justify-content:space-between;padding:9px 0;border-bottom:1px solid #0a0f1e;font-size:.8rem}
.srow:last-child{border-bottom:none}
.sdot{width:7px;height:7px;border-radius:50%;flex-shrink:0;margin-right:9px}
.sdot.green{background:#22c55e;box-shadow:0 0 7px rgba(34,197,94,.5)}
.sdot.blue{background:#38bdf8;box-shadow:0 0 7px rgba(56,189,248,.5);animation:blink-dot 1.5s infinite}
.sdot.red{background:#ef4444;box-shadow:0 0 7px rgba(239,68,68,.5)}
.sdot.gray{background:#334155}
.sdot.yellow{background:#fbbf24;box-shadow:0 0 7px rgba(251,191,36,.5)}
@keyframes blink-dot{0%,100%{opacity:1}50%{opacity:.3}}
.slabel-row{color:#94a3b8;display:flex;align-items:center}
.sval{color:#475569;font-family:'JetBrains Mono',monospace;font-size:.68rem}
.sval.active{color:#38bdf8}.sval.done{color:#22c55e}.sval.err{color:#ef4444}
.agent-card{background:rgba(10,15,30,.8);border:1px solid #0f172a;border-radius:8px;padding:11px 13px;margin-bottom:7px;display:flex;align-items:center;gap:9px;font-size:.78rem;transition:all .3s ease}
.agent-card.running{border-color:rgba(56,189,248,.3);background:rgba(56,189,248,.05)}
.agent-card.done{border-color:rgba(34,197,94,.2)}
.aname{color:#94a3b8;font-weight:500}.astatus{font-size:.68rem;margin-top:2px}
.astatus.running{color:#38bdf8}.astatus.done{color:#22c55e}.astatus.wait{color:#475569}
.mcp-tool{background:rgba(10,15,30,.8);border:1px solid rgba(129,140,248,.15);border-radius:8px;padding:10px 14px;margin-bottom:7px;font-size:.78rem}
.mcp-name{color:#818cf8;font-family:'JetBrains Mono',monospace;font-size:.68rem;margin-bottom:4px}
.mcp-result{color:#94a3b8;line-height:1.55}
.rbadge{padding:7px 14px;border-radius:8px;font-family:'JetBrains Mono',monospace;font-size:.68rem;letter-spacing:.1em;font-weight:600}
.rbadge.u1{background:rgba(239,68,68,.15);border:1px solid rgba(239,68,68,.4);color:#ef4444}
.rbadge.u2{background:rgba(251,191,36,.15);border:1px solid rgba(251,191,36,.4);color:#fbbf24}
.rbadge.u3{background:rgba(34,197,94,.15);border:1px solid rgba(34,197,94,.4);color:#22c55e}
.qarow{display:grid;grid-template-columns:1fr 2fr;gap:12px;padding:11px 0;border-bottom:1px solid #0f172a;font-size:.84rem}
.qarow .qq{color:#64748b;font-style:italic}.qarow .qa{color:#e2e8f0}
.legal{background:rgba(15,23,42,.6);border:1px solid #1e293b;border-radius:8px;padding:13px 16px;font-size:.73rem;color:#475569;line-height:1.7;margin-top:20px;font-style:italic}
.stitle{font-family:'JetBrains Mono',monospace;font-size:.62rem;letter-spacing:.2em;text-transform:uppercase;color:#334155;margin-bottom:13px;padding-bottom:8px;border-bottom:1px solid #0f172a}
.stTextInput>div>div>input,.stNumberInput>div>div>input{background:rgba(15,23,42,.9)!important;border:1px solid #1e293b!important;border-radius:10px!important;color:#e2e8f0!important;font-family:'Space Grotesk',sans-serif!important;font-size:.88rem!important;padding:11px 15px!important;transition:border-color .3s ease!important}
.stTextInput>div>div>input:focus,.stNumberInput>div>div>input:focus{border-color:rgba(56,189,248,.5)!important;box-shadow:0 0 0 3px rgba(56,189,248,.08)!important;outline:none!important}
.stTextArea>div>div>textarea{background:rgba(15,23,42,.9)!important;border:1px solid #1e293b!important;border-radius:10px!important;color:#e2e8f0!important;font-family:'Space Grotesk',sans-serif!important;font-size:.88rem!important;transition:border-color .3s ease!important}
.stTextArea>div>div>textarea:focus{border-color:rgba(56,189,248,.5)!important;box-shadow:0 0 0 3px rgba(56,189,248,.08)!important}
.stSelectbox>div>div>div{background:rgba(15,23,42,.9)!important;border:1px solid #1e293b!important;border-radius:10px!important;color:#e2e8f0!important}
.stTextInput label,.stTextArea label,.stSelectbox label,.stNumberInput label{color:#64748b!important;font-size:.77rem!important;font-family:'JetBrains Mono',monospace!important;letter-spacing:.05em!important}
.stButton>button{background:linear-gradient(135deg,#1e40af,#1d4ed8)!important;color:#fff!important;border:none!important;border-radius:10px!important;font-family:'Space Grotesk',sans-serif!important;font-weight:600!important;font-size:.88rem!important;padding:11px 26px!important;transition:all .3s ease!important;letter-spacing:.02em!important}
.stButton>button:hover{background:linear-gradient(135deg,#1d4ed8,#2563eb)!important;box-shadow:0 0 22px rgba(37,99,235,.4)!important;transform:translateY(-1px)!important}
.stButton>button:active{transform:translateY(0)!important}
.stSuccess,.stInfo,.stWarning,.stError{border-radius:10px!important}
.stSuccess{background:rgba(34,197,94,.07)!important;border:1px solid rgba(34,197,94,.22)!important;color:#86efac!important}
.stInfo{background:rgba(56,189,248,.07)!important;border:1px solid rgba(56,189,248,.22)!important;color:#7dd3fc!important}
.stWarning{background:rgba(251,191,36,.07)!important;border:1px solid rgba(251,191,36,.22)!important;color:#fde68a!important}
.stError{background:rgba(239,68,68,.07)!important;border:1px solid rgba(239,68,68,.22)!important;color:#fca5a5!important}
.stDownloadButton>button{background:rgba(30,64,175,.15)!important;border:1px solid rgba(56,189,248,.3)!important;color:#38bdf8!important;font-family:'JetBrains Mono',monospace!important;font-size:.77rem!important}
.stDownloadButton>button:hover{background:rgba(56,189,248,.1)!important;box-shadow:0 0 14px rgba(56,189,248,.2)!important}
[data-testid="column"]{padding:0 6px!important}
@keyframes fadeUp{from{opacity:0;transform:translateY(14px)}to{opacity:1;transform:translateY(0)}}
.fi{animation:fadeUp .45s ease forwards}
</style>
""", unsafe_allow_html=True)


# ── State ─────────────────────────────────────────────────────────────────────
def _init():
    defs = {
        "step": "welcome",
        "session_id": None,
        "patient": {},
        "questions": [],
        "current_question": None,
        "q_index": 0,
        "synthesis": None,
        "diagnosis": None,
        "red_flags": [],
        "interim_care": None,
        "guidelines": None,
        "mcp_tools_used": [],
        "report": None,
        "agents": {"supervisor":"pending","diagnostic":"pending","physician":"pending","report":"pending"},
        "api_health": None,
        "show_json": False,
    }
    for k,v in defs.items():
        if k not in st.session_state:
            st.session_state[k] = v

_init()
ss = st.session_state


# ── API ───────────────────────────────────────────────────────────────────────
def _get(url):
    try:
        r = requests.get(f"{API_BASE}{url}", timeout=10)
        return r.json() if r.status_code == 200 else None
    except Exception:
        return None

def _post(url, payload, timeout=35):
    try:
        r = requests.post(f"{API_BASE}{url}", json=payload, timeout=timeout)
        if r.status_code in (200,201):
            return r.json()
    except Exception:
        pass
    return None

def api_health():
    return _get("/health")

def api_start(patient):
    for route in ["/consultation/start","/sessions/start"]:
        r = _post(route, {"patient_info": patient}, timeout=20)
        if r: return r
    return None

def api_answer(sid, answer):
    for route in [f"/consultation/{sid}/answer", f"/consultation/{sid}"]:
        r = _post(route, {"answer": answer})
        if r: return r
    return None

def api_resume(sid, approved, note=""):
    for route in [f"/consultation/{sid}/resume", f"/consultation/{sid}/review"]:
        r = _post(route, {"approved": approved, "physician_note": note})
        if r: return r
    return None

def api_report(sid):
    return _get(f"/consultation/{sid}/report")

def _extract_mcp(res: dict):
    used = []
    for k in ["mcp_tools","mcp_results","tools_used"]:  
        if res.get(k): used = res[k]; break
    rf = res.get("red_flags") or res.get("flags") or []
    ic = res.get("interim_care") or res.get("care_plan") or res.get("interim_care_plan") or ""
    gd = res.get("guidelines") or res.get("medical_guidelines") or ""
    return used, rf, ic, gd


# Check health once
if ss.api_health is None:
    ss.api_health = "up" if api_health() else "down"


# ── Header ────────────────────────────────────────────────────────────────────
now_str = datetime.now().strftime("%H:%M — %d/%m/%Y")
hdot = "up" if ss.api_health == "up" else "down"
st.markdown(f"""
<div class="nc-header">
  <div class="nc-logo">MEDIAI</div>
  <div style="display:flex;align-items:center;gap:14px;">
    <div style="font-size:.7rem;color:#475569;font-family:'JetBrains Mono',monospace;">
      <span class="hdot {hdot}"></span>API {'EN LIGNE' if hdot=='up' else 'HORS LIGNE'}
    </div>
    <div class="nc-badge">🔒 SESSION SÉCURISÉE</div>
  </div>
  <div class="nc-time">{now_str}</div>
</div>
""", unsafe_allow_html=True)


# ── Progress bar ──────────────────────────────────────────────────────────────
STEPS   = ["patient_info","questions","physician","report"]
SLABELS = ["Informations","5 Questions","Revue Médecin","Rapport Final"]
cur_idx = STEPS.index(ss.step) if ss.step in STEPS else -1

def _sc(i):
    if i < cur_idx: return "done"
    if i == cur_idx: return "active"
    return "pending"

if ss.step != "welcome":
    html = '<div class="nc-steps">'
    for i,(s,lb) in enumerate(zip(STEPS,SLABELS)):
        st8 = _sc(i); ico = "✓" if st8=="done" else str(i+1)
        html += f'<div class="nc-step"><div class="nc-circle {st8}">{ico}</div><span class="nc-slabel {st8}">{lb}</span></div>'
        if i < len(STEPS)-1:
            lc = "done" if i < cur_idx else "pending"
            html += f'<div class="nc-line {lc}"></div>'
    html += '</div>'
    st.markdown(f'<div class="nc-progress">{html}</div>', unsafe_allow_html=True)


# ── Layout ────────────────────────────────────────────────────────────────────
if ss.step != "welcome":
    main_col, side_col = st.columns([3,1], gap="small")
else:
    main_col = st.container()
    side_col = None


# ── Side panel ────────────────────────────────────────────────────────────────
def side_panel():
    if not side_col: return
    with side_col:
        st.markdown('<div style="padding:20px 6px;">', unsafe_allow_html=True)

        # Agents
        AGENTS = [
            ("🧠","Supervisor",ss.agents["supervisor"]),
            ("🔬","DiagnosticAgent",ss.agents["diagnostic"]),
            ("👨‍⚕️","PhysicianReview",ss.agents["physician"]),
            ("📋","ReportAgent",ss.agents["report"]),
        ]
        st.markdown('<div class="stitle">— AGENTS IA</div>', unsafe_allow_html=True)
        for icon,name,status in AGENTS:
            sc  = "running" if status=="running" else ("done" if status=="done" else "")
            st8 = {"pending":"En attente","running":"En cours...","done":"Terminé"}.get(status,status)
            sc2 = {"pending":"wait","running":"running","done":"done"}.get(status,"wait")
            st.markdown(f"""<div class="agent-card {sc}">
              <div style="font-size:1rem;flex-shrink:0">{icon}</div>
              <div><div class="aname">{name}</div><div class="astatus {sc2}">{st8}</div></div>
            </div>""", unsafe_allow_html=True)

        # Session
        st.markdown('<br><div class="stitle">— SESSION</div>', unsafe_allow_html=True)
        rows = [
            ("ID",       ss.session_id[:8]+"…" if ss.session_id else "—", bool(ss.session_id)),
            ("Étape",    {"welcome":"Accueil","patient_info":"Patient","questions":"Questions","physician":"Médecin","report":"Rapport"}.get(ss.step,"—"), True),
            ("Questions",f"{ss.q_index}/5", True),
            ("API",      "EN LIGNE" if ss.api_health=="up" else "HORS LIGNE", ss.api_health=="up"),
        ]

        # Patient
        if ss.patient:
            p = ss.patient
            st.markdown('<br><div class="stitle">— PATIENT</div>', unsafe_allow_html=True)
            for k,v in [("Prénom",p.get("prenom","—")),("Âge",f"{p.get('age','—')} ans"),("Sexe",p.get("sexe","—"))]:
                st.markdown(f"""<div class="srow">
                  <span class="slabel-row"><span class="sdot gray"></span>{k}</span>
                  <span class="sval">{v}</span>
                </div>""", unsafe_allow_html=True)

        # Red flags summary
        if ss.red_flags:
            st.markdown('<br><div class="stitle">— RED FLAGS</div>', unsafe_allow_html=True)
            for rf in ss.red_flags[:3]:
                rf_t = rf if isinstance(rf,str) else rf.get("flag",str(rf))
                st.markdown(f'<div style="font-size:.72rem;color:#fca5a5;padding:4px 0;border-bottom:1px solid #0f172a;">🚨 {rf_t[:50]}</div>', unsafe_allow_html=True)

        st.markdown('</div>', unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# WELCOME
# ══════════════════════════════════════════════════════════════════════════════
if ss.step == "welcome":
    with main_col:
        st.markdown("""
        <div class="welcome-hero fi">
          <span class="welcome-icon">🏥</span>
          <div class="welcome-title">Consultation IA Médicale</div>
          <div class="welcome-sub">Système multi-agents d'orientation clinique préliminaire.<br>
          Analyse symptomatique assistée par IA avec revue médicale supervisée.</div>
          <div class="disclaimer-box">⚠️ <strong>Avertissement médical :</strong> Ce système est un outil
          d'orientation préliminaire uniquement. Il ne remplace pas une consultation médicale.
          En cas d'urgence : <strong>15 (SAMU)</strong> ou <strong>112</strong>.</div>
        </div>""", unsafe_allow_html=True)

        if ss.api_health == "down":
            st.error("⚠️ Backend non accessible sur le port 8000. Lancez : `uvicorn app.api:app --reload`")

        c1,c2,c3 = st.columns([1,1.4,1])
        with c2:
            if st.button("▶  Démarrer la consultation", use_container_width=True):
                ss.step = "patient_info"; st.rerun()

        st.markdown("""
        <div style="display:flex;gap:20px;justify-content:center;margin-top:44px;flex-wrap:wrap;">
          <div style="text-align:center;padding:18px 24px;background:rgba(15,23,42,.6);border:1px solid #1e293b;border-radius:12px;min-width:148px;">
            <div style="font-size:1.4rem;margin-bottom:7px;">🤖</div>
            <div style="font-size:.72rem;color:#64748b;font-family:'JetBrains Mono',monospace;">4 AGENTS IA</div>
            <div style="font-size:.67rem;color:#334155;margin-top:3px;">LangGraph</div>
          </div>
          <div style="text-align:center;padding:18px 24px;background:rgba(15,23,42,.6);border:1px solid #1e293b;border-radius:12px;min-width:148px;">
            <div style="font-size:1.4rem;margin-bottom:7px;">🔗</div>
            <div style="font-size:.72rem;color:#64748b;font-family:'JetBrains Mono',monospace;">MCP SERVER</div>
            <div style="font-size:.67rem;color:#334155;margin-top:3px;">3 outils actifs</div>
          </div>
          <div style="text-align:center;padding:18px 24px;background:rgba(15,23,42,.6);border:1px solid #1e293b;border-radius:12px;min-width:148px;">
            <div style="font-size:1.4rem;margin-bottom:7px;">👨‍⚕️</div>
            <div style="font-size:.72rem;color:#64748b;font-family:'JetBrains Mono',monospace;">HUMAN-IN-LOOP</div>
            <div style="font-size:.67rem;color:#334155;margin-top:3px;">interrupt_before</div>
          </div>
          <div style="text-align:center;padding:18px 24px;background:rgba(15,23,42,.6);border:1px solid #1e293b;border-radius:12px;min-width:148px;">
            <div style="font-size:1.4rem;margin-bottom:7px;">📋</div>
            <div style="font-size:.72rem;color:#64748b;font-family:'JetBrains Mono',monospace;">RAPPORT FINAL</div>
            <div style="font-size:.67rem;color:#334155;margin-top:3px;">Export TXT</div>
          </div>
        </div>""", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# PATIENT INFO
# ══════════════════════════════════════════════════════════════════════════════
elif ss.step == "patient_info":
    with main_col:
        st.markdown("""<div class="card accent fi">
          <div class="ctitle">DOSSIER PATIENT</div>
          <div style="font-family:'Syne',sans-serif;font-size:1.3rem;font-weight:700;color:#e2e8f0;margin-bottom:5px;">Admission</div>
          <div style="font-size:.83rem;color:#64748b;">Renseignez les informations du patient pour démarrer l'analyse multi-agents</div>
        </div>""", unsafe_allow_html=True)

        with st.form("pf"):
            c1,c2 = st.columns(2)
            with c1:
                prenom = st.text_input("Prénom *", placeholder="Ex : Marie")
                age    = st.number_input("Âge *", min_value=0, max_value=120, value=35)
            with c2:
                nom  = st.text_input("Nom", placeholder="Ex : Dupont")
                sexe = st.selectbox("Sexe", ["Femme","Homme"])

            symptomes = st.text_area(
                "Symptômes principaux *",
                placeholder="Décrivez vos symptômes (ex : fièvre 3 jours, maux de tête, fatigue...)",
                height=110,
            )
            antecedents = st.text_area(
                "Antécédents médicaux (optionnel)",
                placeholder="Maladies chroniques, allergies, médicaments en cours...",
                height=75,
            )
            ca,cb,_ = st.columns([1,1,2])
            with ca:
                sub = st.form_submit_button("Démarrer l'analyse →", use_container_width=True)

        if sub:
            if not prenom.strip() or not symptomes.strip():
                st.error("Prénom et symptômes sont obligatoires.")
            else:
                patient = {
                    "prenom": prenom.strip(), "nom": nom.strip(),
                    "age": int(age), "sexe": sexe,
                    "symptomes": symptomes.strip(),
                    "antecedents": antecedents.strip(),
                }
                ss.patient = patient
                ss.agents["supervisor"] = "running"
                with st.spinner("Initialisation de la session multi-agents..."):
                    res = api_start(patient)

                if res:
                    ss.session_id       = res.get("session_id") or res.get("id")
                    ss.current_question = res.get("question") or res.get("first_question")
                    used,rf,ic,gd = _extract_mcp(res)
                    if used: ss.mcp_tools_used.extend(used)
                    if rf:   ss.red_flags.extend(rf)
                    if ic:   ss.interim_care = ic
                    if gd:   ss.guidelines   = gd
                    ss.agents["supervisor"] = "done"
                    ss.agents["diagnostic"] = "running"
                    ss.step = "questions"
                    st.rerun()
                else:
                    ss.agents["supervisor"] = "pending"
                    st.error("Impossible de joindre le backend. Vérifiez que l'API FastAPI tourne sur le port 8000.")

    side_panel()


# ══════════════════════════════════════════════════════════════════════════════
# 5 QUESTIONS (tool ask_patient)
# ══════════════════════════════════════════════════════════════════════════════
elif ss.step == "questions":
    with main_col:
        st.markdown("""<div class="card accent fi">
          <div class="ctitle">ANAMNÈSE IA — TOOL ask_patient</div>
          <div style="font-family:'Syne',sans-serif;font-size:1.3rem;font-weight:700;color:#e2e8f0;margin-bottom:5px;">Interrogatoire clinique</div>
          <div style="font-size:.83rem;color:#64748b;">L'agent DiagnosticAgent pose 5 questions ciblées pour affiner l'orientation</div>
        </div>""", unsafe_allow_html=True)

        st.markdown('<div class="chat-wrap">', unsafe_allow_html=True)
        for i,qa in enumerate(ss.questions):
            st.markdown(f"""
            <div class="msg-ai fi">
              <div class="avatar ai">🤖</div>
              <div><div class="qcounter">QUESTION {i+1}/5</div><div class="bubble">{qa['question']}</div></div>
            </div>
            <div class="msg-user fi">
              <div class="avatar hu">👤</div>
              <div class="bubble">{qa['answer']}</div>
            </div>""", unsafe_allow_html=True)

        if ss.current_question and ss.q_index < 5:
            st.markdown(f"""
            <div class="msg-ai fi">
              <div class="avatar ai">🤖</div>
              <div><div class="qcounter">QUESTION {ss.q_index+1}/5</div><div class="bubble">{ss.current_question}</div></div>
            </div>""", unsafe_allow_html=True)
        st.markdown('</div><br>', unsafe_allow_html=True)

        if ss.q_index < 5 and ss.current_question:
            with st.form(f"af_{ss.q_index}"):
                ans = st.text_area("Votre réponse", placeholder="Répondez ici...", height=80, key=f"ans_{ss.q_index}")
                ca,cb,_ = st.columns([1,1,2])
                with ca:
                    sendit = st.form_submit_button("Envoyer →", use_container_width=True)

            if sendit:
                if not ans.strip():
                    st.warning("Veuillez saisir une réponse.")
                else:
                    if not ss.questions or ss.questions[-1]["answer"] != ans.strip():
                        ss.questions.append({"question":ss.current_question,"answer":ans.strip()})
                    ss.q_index += 1
                    with st.spinner("Analyse de la réponse..."):
                        res = api_answer(ss.session_id, ans.strip())

                    if res:
                        used,rf,ic,gd = _extract_mcp(res)
                        if used: ss.mcp_tools_used.extend(used)
                        if rf:   ss.red_flags.extend(rf)
                        if ic:   ss.interim_care = ic
                        if gd:   ss.guidelines   = gd
                        synth = res.get("synthesis") or res.get("diagnostic_summary") or res.get("clinical_summary")
                        if synth: ss.synthesis = synth
                        diag = res.get("diagnosis") or res.get("orientation")
                        if diag: ss.diagnosis = diag
                        next_q = res.get("question") or res.get("next_question")
                        status = res.get("status","")
                        go = ss.q_index>=5 or status in ("physician_review","awaiting_review","completed","interrupt","paused") or not next_q
                        if go:
                            ss.agents["diagnostic"] = "done"
                            ss.agents["physician"]  = "running"
                            ss.step = "physician"
                        else:
                            ss.current_question = next_q
                    else:
                        if ss.q_index >= 5:
                            ss.agents["diagnostic"] = "done"
                            ss.agents["physician"]  = "running"
                            ss.step = "physician"
                        else:
                            st.error("Erreur de communication avec le backend.")
                    st.rerun()

    side_panel()


# ══════════════════════════════════════════════════════════════════════════════
# PHYSICIAN REVIEW (LangGraph human-in-the-loop)
# ══════════════════════════════════════════════════════════════════════════════
elif ss.step == "physician":
    with main_col:
        st.markdown("""<div class="card warning fi">
          <div style="display:flex;align-items:center;gap:12px;margin-bottom:4px;">
            <div style="width:44px;height:44px;border-radius:11px;background:rgba(251,191,36,.12);border:1px solid rgba(251,191,36,.3);display:flex;align-items:center;justify-content:center;font-size:1.2rem;">👨‍⚕️</div>
            <div>
              <div style="font-family:'Syne',sans-serif;font-size:1.15rem;font-weight:700;color:#fbbf24;">Revue Médicale — Human-in-the-Loop</div>
              <div style="font-size:.78rem;color:#78716c;margin-top:2px;">LangGraph interrupt_before["physician_review"] · MemorySaver checkpoint</div>
            </div>
          </div>
        </div>""", unsafe_allow_html=True)

        # Synthèse
        st.markdown('<div class="card fi"><div class="ctitle">SYNTHÈSE DIAGNOSTIQUE IA</div>', unsafe_allow_html=True)
        if ss.synthesis or ss.diagnosis:
            synth = ss.synthesis or {}
            if isinstance(synth, dict):
                orientation = synth.get("orientation") or synth.get("diagnostic") or ss.diagnosis or "N/A"
                confidence  = synth.get("confidence") or synth.get("confiance") or 3
                summary     = synth.get("summary") or synth.get("resume") or synth.get("synthese") or ""
            else:
                orientation = ss.diagnosis or str(synth)
                confidence  = 3
                summary     = str(synth)
            try: cp = int((int(confidence)/5)*100)
            except Exception: cp = 60
            st.markdown(f"""<div class="synth-block">
              <div class="slabel">ORIENTATION CLINIQUE</div>
              <div class="svalue" style="font-size:1.05rem;font-weight:600;">{orientation}</div>
              <div class="conf-bar"><div class="conf-fill" style="width:{cp}%"></div></div>
              <div style="font-size:.67rem;color:#475569;margin-top:6px;font-family:'JetBrains Mono',monospace;">CONFIANCE : {confidence}/5 ({cp}%)</div>
            </div>""", unsafe_allow_html=True)
            if summary:
                st.markdown(f"""<div class="synth-block">
                  <div class="slabel">SYNTHÈSE CLINIQUE</div>
                  <div class="svalue">{summary}</div>
                </div>""", unsafe_allow_html=True)
        else:
            st.markdown("""<div class="synth-block">
              <div class="slabel">SYNTHÈSE</div>
              <div class="svalue">5 questions complétées. Synthèse en attente de validation.</div>
            </div>""", unsafe_allow_html=True)

        # Red flags (MCP check_red_flags)
        if ss.red_flags:
            st.markdown('<div class="ctitle" style="margin-top:18px;">🚨 RED FLAGS — MCP check_red_flags</div>', unsafe_allow_html=True)
            for rf in ss.red_flags:
                rf_t = rf if isinstance(rf,str) else rf.get("flag",str(rf))
                st.markdown(f'<div class="redflag-item">🚨 {rf_t}</div>', unsafe_allow_html=True)

        # Interim care (MCP generate_interim_care_plan + tool recommend_interim_care)
        if ss.interim_care:
            st.markdown(f"""<div class="synth-block" style="border-left-color:#22c55e;margin-top:12px;">
              <div class="slabel" style="color:#22c55e;">SOINS INTERMÉDIAIRES — MCP generate_interim_care_plan</div>
              <div class="svalue">{ss.interim_care}</div>
            </div>""", unsafe_allow_html=True)

        # Guidelines (MCP get_medical_guidelines)
        if ss.guidelines:
            st.markdown(f"""<div class="card mcp" style="margin-top:12px;">
              <div class="ctitle" style="color:#818cf8;">RECOMMANDATIONS — MCP get_medical_guidelines</div>
              <div style="font-size:.83rem;color:#a5b4fc;line-height:1.7;">{ss.guidelines}</div>
            </div>""", unsafe_allow_html=True)

        # Q&A recap
        if ss.questions:
            st.markdown('<div class="ctitle" style="margin-top:18px;">RÉCAPITULATIF — 5 QUESTIONS</div>', unsafe_allow_html=True)
            for i,qa in enumerate(ss.questions):
                st.markdown(f"""<div class="qarow">
                  <div class="qq">Q{i+1}. {qa['question']}</div>
                  <div class="qa">{qa['answer']}</div>
                </div>""", unsafe_allow_html=True)

        st.markdown('</div>', unsafe_allow_html=True)  # close card

        # Actions médecin
        st.markdown("""<div class="card" style="margin-top:18px;">
          <div class="ctitle">ACTION MÉDECIN SUPERVISEUR</div>
          <div style="font-size:.82rem;color:#64748b;margin-bottom:14px;">
            Validez pour générer le rapport final (POST /consultation/{id}/resume approved=true)<br>
            ou rejetez pour relancer l'interrogatoire (approved=false).
          </div>
        </div>""", unsafe_allow_html=True)

        physician_note = st.text_area(
            "Note du médecin (optionnelle)",
            placeholder="Observations cliniques, corrections, recommandations...",
            height=100,
        )
        c1,c2 = st.columns(2)
        with c1:
            if st.button("✅  Valider — Générer le rapport", use_container_width=True):
                ss.agents["physician"] = "done"
                ss.agents["report"]    = "running"
                with st.spinner("Génération du rapport clinique final..."):
                    res = api_resume(ss.session_id, True, physician_note)
                    time.sleep(0.8)
                    if not res:
                        res = api_report(ss.session_id)

                if res:
                    ss.report = res
                    used,rf,ic,gd = _extract_mcp(res)
                    if used: ss.mcp_tools_used.extend(used)
                    if rf:   ss.red_flags.extend(rf)
                    if ic and not ss.interim_care: ss.interim_care = ic
                    if gd and not ss.guidelines:   ss.guidelines   = gd
                    ss.agents["report"] = "done"
                    ss.step = "report"
                    st.rerun()
                else:
                    st.error("Erreur lors de la génération du rapport. Vérifiez le backend.")

        with c2:
            if st.button("❌  Rejeter — Relancer les questions", use_container_width=True):
                ss.questions=[];ss.q_index=0;ss.current_question=None
                ss.synthesis=None;ss.diagnosis=None
                ss.red_flags=[];ss.interim_care=None;ss.guidelines=None
                ss.mcp_tools_used=[]
                ss.agents["diagnostic"]="running";ss.agents["physician"]="pending"
                with st.spinner("Réinitialisation du flux..."):
                    res = api_resume(ss.session_id, False, physician_note)
                if res:
                    ss.current_question = res.get("question") or res.get("first_question")
                    ss.step = "questions"
                    st.rerun()
                else:
                    st.warning("Impossible de relancer via l'API. Essayez une nouvelle consultation.")

    side_panel()


# ══════════════════════════════════════════════════════════════════════════════
# RAPPORT FINAL (GET /consultation/{id}/report)
# ══════════════════════════════════════════════════════════════════════════════
elif ss.step == "report":
    with main_col:
        report = ss.report or {}
        p      = ss.patient
        now_r  = datetime.now().strftime("%d/%m/%Y à %H:%M")
        urg    = report.get("urgency_level") or report.get("niveau_urgence") or report.get("urgency") or 3
        try: urg = int(urg)
        except Exception: urg = 3
        UL = {1:"URGENCE CRITIQUE",2:"CONSULTATION URGENTE",3:"CONSULTATION PROGRAMMÉE"}
        UC = {1:"u1",2:"u2",3:"u3"}
        p_name = f"{p.get('prenom','')} {p.get('nom','')}".strip() or "Patient"

        # Header
        st.markdown(f"""<div class="card success fi">
          <div style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:12px;">
            <div>
              <div style="font-family:'Syne',sans-serif;font-size:1.5rem;font-weight:800;color:#e2e8f0;">Rapport Clinique Final</div>
              <div style="font-family:'JetBrains Mono',monospace;font-size:.67rem;color:#475569;margin-top:4px;">
                Généré le {now_r} · Session {str(ss.session_id or '')[:8]}
              </div>
            </div>
            <div class="rbadge {UC.get(urg,'u3')}">{UL.get(urg,'CONSULTATION')}</div>
          </div>
        </div>""", unsafe_allow_html=True)

        # Patient
        st.markdown('<div class="card fi"><div class="ctitle">INFORMATIONS PATIENT</div>', unsafe_allow_html=True)
        st.markdown(f"""<div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:14px;margin-bottom:14px;">
          <div><div style="font-size:.67rem;color:#475569;font-family:'JetBrains Mono',monospace;margin-bottom:4px;">NOM COMPLET</div>
               <div style="font-size:.88rem;color:#e2e8f0;font-weight:500;">{p_name}</div></div>
          <div><div style="font-size:.67rem;color:#475569;font-family:'JetBrains Mono',monospace;margin-bottom:4px;">ÂGE</div>
               <div style="font-size:.88rem;color:#e2e8f0;">{p.get('age','—')} ans</div></div>
          <div><div style="font-size:.67rem;color:#475569;font-family:'JetBrains Mono',monospace;margin-bottom:4px;">SEXE</div>
               <div style="font-size:.88rem;color:#e2e8f0;">{p.get('sexe','—')}</div></div>
        </div>""", unsafe_allow_html=True)
        if p.get("symptomes"):
            st.markdown(f"""<div><div style="font-size:.67rem;color:#475569;font-family:'JetBrains Mono',monospace;margin-bottom:5px;">MOTIF</div>
              <div style="font-size:.85rem;color:#94a3b8;">{p.get('symptomes')}</div></div>""", unsafe_allow_html=True)
        if p.get("antecedents"):
            st.markdown(f"""<div style="margin-top:12px;"><div style="font-size:.67rem;color:#475569;font-family:'JetBrains Mono',monospace;margin-bottom:5px;">ANTÉCÉDENTS</div>
              <div style="font-size:.85rem;color:#94a3b8;">{p.get('antecedents')}</div></div>""", unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)

        # Diagnostic
        diag_txt = report.get("diagnostic") or report.get("orientation") or report.get("diagnosis") or \
                   (ss.synthesis.get("orientation") if isinstance(ss.synthesis,dict) else None) or ss.diagnosis or "Voir synthèse"

        # ── FIX 2 : extraction sécurisée de synth_txt (gère le cas dict) ──
        _synth_raw = report.get("synthesis") or report.get("synthese") or report.get("clinical_summary") or \
                     (ss.synthesis.get("summary") if isinstance(ss.synthesis,dict) else str(ss.synthesis or "")) or ""
        if isinstance(_synth_raw, dict):
            synth_txt = _synth_raw.get("summary") or _synth_raw.get("resume") or _synth_raw.get("clinical_summary") or ""
        else:
            synth_txt = str(_synth_raw) if _synth_raw else ""

        conf_raw  = report.get("confidence") or (ss.synthesis.get("confidence") if isinstance(ss.synthesis,dict) else None) or 3
        try: cp2 = int((int(conf_raw)/5)*100)
        except Exception: cp2 = 60

        st.markdown(f"""<div class="card fi">
          <div class="ctitle">DIAGNOSTIC & ORIENTATION</div>
          <div style="font-size:1.05rem;font-weight:600;color:#e2e8f0;margin-bottom:10px;">{diag_txt}</div>
          <div class="conf-bar"><div class="conf-fill" style="width:{cp2}%"></div></div>
          <div style="font-size:.67rem;color:#475569;font-family:'JetBrains Mono',monospace;margin-top:6px;margin-bottom:12px;">INDICE DE CONFIANCE IA : {conf_raw}/5</div>
          {'<div style="font-size:.86rem;color:#94a3b8;line-height:1.75;">'+synth_txt+'</div>' if synth_txt else ''}
        </div>""", unsafe_allow_html=True)

        # Red flags (MCP check_red_flags)
        rf_final = report.get("red_flags") or report.get("flags") or ss.red_flags or []
        if rf_final:
            st.markdown('<div class="card danger fi"><div class="ctitle" style="color:#ef4444;">🚨 RED FLAGS — MCP check_red_flags</div>', unsafe_allow_html=True)
            for rf in rf_final:
                rf_t = rf if isinstance(rf,str) else rf.get("flag",str(rf))
                st.markdown(f'<div class="redflag-item">🚨 {rf_t}</div>', unsafe_allow_html=True)
            st.markdown('</div>', unsafe_allow_html=True)

        # Soins intermédiaires (MCP generate_interim_care_plan + tool recommend_interim_care)
        interim = report.get("interim_care") or report.get("care_plan") or report.get("interim_care_plan") or \
                  ss.interim_care or (ss.synthesis.get("interim_care") if isinstance(ss.synthesis,dict) else None) or ""
        if interim:
            st.markdown(f"""<div class="card fi" style="border-left:3px solid #22c55e;">
              <div class="ctitle" style="color:#22c55e;">💊 SOINS INTERMÉDIAIRES — MCP generate_interim_care_plan</div>
              <div style="font-size:.86rem;color:#86efac;line-height:1.75;">{interim}</div>
            </div>""", unsafe_allow_html=True)

        # Guidelines (MCP get_medical_guidelines)
        gd_final = report.get("guidelines") or report.get("medical_guidelines") or ss.guidelines or ""
        if gd_final:
            st.markdown(f"""<div class="card mcp fi">
              <div class="ctitle" style="color:#818cf8;">📚 RECOMMANDATIONS CLINIQUES — MCP get_medical_guidelines</div>
              <div style="font-size:.86rem;color:#a5b4fc;line-height:1.75;">{gd_final}</div>
            </div>""", unsafe_allow_html=True)

        # Q&A (tool ask_patient)
        if ss.questions:
            st.markdown('<div class="card fi"><div class="ctitle">ANAMNÈSE — 5 QUESTIONS (tool ask_patient)</div>', unsafe_allow_html=True)
            for i,qa in enumerate(ss.questions):
                st.markdown(f"""<div class="qarow">
                  <div class="qq">Q{i+1}. {qa['question']}</div>
                  <div class="qa">{qa['answer']}</div>
                </div>""", unsafe_allow_html=True)
            st.markdown('</div>', unsafe_allow_html=True)

        # Note médecin
        phys_note = report.get("physician_note") or report.get("note_medecin") or ""
        if phys_note:
            st.markdown(f"""<div class="card fi" style="border-left:3px solid #fbbf24;">
              <div class="ctitle" style="color:#fbbf24;">📝 NOTE DU MÉDECIN SUPERVISEUR</div>
              <div style="font-size:.86rem;color:#fde68a;line-height:1.75;">{phys_note}</div>
            </div>""", unsafe_allow_html=True)

        # Mention légale (exigée par cahier des charges)
        st.markdown("""<div class="legal fi">
          ⚠️ <strong>Mention légale :</strong> Ce rapport a été généré par un système d'intelligence
          artificielle à titre informatif uniquement. Il ne constitue pas un diagnostic médical et ne remplace
          en aucun cas une consultation avec un professionnel de santé qualifié. En cas de doute ou de
          symptômes graves, consultez immédiatement un médecin ou appelez le <strong>15 (SAMU)</strong>
          ou le <strong>112</strong>.<br><br>
          Système MEDIAI — Multi-Agent Medical AI System · LangGraph + FastAPI + MCP Server
          (get_medical_guidelines · check_red_flags · generate_interim_care_plan)
        </div>""", unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)

        # ── Palette ──
        C_BG        = HexColor("#080c14")
        C_ACCENT    = HexColor("#38bdf8")
        C_PURPLE    = HexColor("#818cf8")
        C_GREEN     = HexColor("#22c55e")
        C_RED       = HexColor("#ef4444")
        C_YELLOW    = HexColor("#fbbf24")
        C_DARK      = HexColor("#0f172a")
        C_SLATE     = HexColor("#1e293b")
        C_TEXT      = HexColor("#e2e8f0")
        C_MUTED     = HexColor("#64748b")
        C_LIGHT     = HexColor("#94a3b8")

        URGENCY_COLORS = {
            1: (HexColor("#ef4444"), HexColor("#7f1d1d"), "URGENCE CRITIQUE"),
            2: (HexColor("#fbbf24"), HexColor("#78350f"), "CONSULTATION URGENTE"),
            3: (HexColor("#22c55e"), HexColor("#14532d"), "CONSULTATION PROGRAMMÉE"),
        }
        urg_fg, urg_bg, urg_label = URGENCY_COLORS.get(urg, URGENCY_COLORS[3])

        # ── Styles ──
        def S(name, **kw):
            return ParagraphStyle(name, **kw)

        sTitle = S("sTitle",
            fontName="Helvetica-Bold", fontSize=22, textColor=C_TEXT,
            spaceAfter=2, leading=26)
        sSubTitle = S("sSubTitle",
            fontName="Helvetica", fontSize=9, textColor=C_MUTED,
            spaceAfter=14, leading=12)
        sSectionHead = S("sSectionHead",
            fontName="Helvetica-Bold", fontSize=7.5, textColor=C_ACCENT,
            spaceBefore=10, spaceAfter=5, leading=10,
            borderPad=0, leftIndent=0)
        sLabel = S("sLabel",
            fontName="Helvetica-Bold", fontSize=7, textColor=C_MUTED,
            spaceAfter=1, leading=9)
        sValue = S("sValue",
            fontName="Helvetica", fontSize=9.5, textColor=C_TEXT,
            spaceAfter=6, leading=13)
        sBody = S("sBody",
            fontName="Helvetica", fontSize=9, textColor=C_LIGHT,
            spaceAfter=4, leading=14)
        sBodyGreen = S("sBodyGreen",
            fontName="Helvetica", fontSize=9, textColor=C_GREEN,
            spaceAfter=4, leading=14)
        sBodyPurple = S("sBodyPurple",
            fontName="Helvetica", fontSize=9, textColor=C_PURPLE,
            spaceAfter=4, leading=14)
        sRedFlag = S("sRedFlag",
            fontName="Helvetica", fontSize=9, textColor=HexColor("#fca5a5"),
            spaceAfter=3, leading=12)
        sLegal = S("sLegal",
            fontName="Helvetica-Oblique", fontSize=7.5, textColor=C_MUTED,
            spaceAfter=0, leading=11)
        sQLabel = S("sQLabel",
            fontName="Helvetica-Oblique", fontSize=8.5, textColor=C_MUTED,
            spaceAfter=1, leading=12)
        sQAnswer = S("sQAnswer",
            fontName="Helvetica", fontSize=9, textColor=C_TEXT,
            spaceAfter=5, leading=13)
        sNote = S("sNote",
            fontName="Helvetica", fontSize=9, textColor=HexColor("#fde68a"),
            spaceAfter=4, leading=14)

        def section_header(text, color=C_ACCENT):
            style = S(f"sh_{text[:8]}",
                fontName="Helvetica-Bold", fontSize=7, textColor=color,
                spaceBefore=14, spaceAfter=6, leading=9,
                leftIndent=0)
            return [
                Paragraph(f"— {text.upper()}", style),
                HRFlowable(width="100%", thickness=0.5, color=color, spaceAfter=6),
            ]

        def info_row(label, value):
            return [Paragraph(label, sLabel), Paragraph(str(value), sValue)]

        # ── Build story ──
        buf = io.BytesIO()
        doc = SimpleDocTemplate(
            buf, pagesize=A4,
            leftMargin=18*mm, rightMargin=18*mm,
            topMargin=16*mm, bottomMargin=16*mm,
        )

        story = []

        # ── HEADER BAND : logo + session + badge urgence ──
        header_data = [
            [
                Paragraph("<b>MEDIAI</b>", S("logo",
                    fontName="Helvetica-Bold", fontSize=18,
                    textColor=C_ACCENT, leading=22)),
                Paragraph(
                    f"Rapport Clinique Final<br/>"
                    f"<font size='7' color='#475569'>Généré le {now_r} · Session {str(ss.session_id or '')[:8]}</font>",
                    S("hdr", fontName="Helvetica-Bold", fontSize=11,
                      textColor=C_TEXT, leading=15)),
                Paragraph(f"<b>{urg_label}</b>",
                    S("badge", fontName="Helvetica-Bold", fontSize=8,
                      textColor=urg_fg, leading=10, alignment=TA_CENTER)),
            ]
        ]
        header_tbl = Table(header_data, colWidths=["20%","55%","25%"])
        header_tbl.setStyle(TableStyle([
            ("BACKGROUND",    (0,0), (-1,-1), C_DARK),
            ("BACKGROUND",    (2,0), (2,0),   urg_bg),
            ("ROUNDEDCORNERS",(0,0), (-1,-1), [6]),
            ("VALIGN",        (0,0), (-1,-1), "MIDDLE"),
            ("LEFTPADDING",   (0,0), (-1,-1), 10),
            ("RIGHTPADDING",  (0,0), (-1,-1), 10),
            ("TOPPADDING",    (0,0), (-1,-1), 10),
            ("BOTTOMPADDING", (0,0), (-1,-1), 10),
            ("BOX",           (0,0), (-1,-1), 0.5, C_SLATE),
        ]))
        story.append(header_tbl)
        story.append(Spacer(1, 10))

        # ── INFORMATIONS PATIENT ──
        story += section_header("Informations Patient", C_ACCENT)
        patient_data = [
            [Paragraph("NOM COMPLET", sLabel),
             Paragraph("ÂGE", sLabel),
             Paragraph("SEXE", sLabel)],
            [Paragraph(p_name, sValue),
             Paragraph(f"{p.get('age','—')} ans", sValue),
             Paragraph(p.get('sexe','—'), sValue)],
        ]
        if p.get("symptomes"):
            patient_data += [
                [Paragraph("MOTIF CONSULTATION", sLabel), "", ""],
                [Paragraph(p.get("symptomes",""), sBody), "", ""],
            ]
        if p.get("antecedents"):
            patient_data += [
                [Paragraph("ANTÉCÉDENTS MÉDICAUX", sLabel), "", ""],
                [Paragraph(p.get("antecedents",""), sBody), "", ""],
            ]
        pt = Table(patient_data, colWidths=["40%","20%","40%"])

        # ── CORRECTION : construction dynamique du TableStyle ──
        _pt_style = [
            ("BACKGROUND",    (0,0), (-1,-1), C_DARK),
            ("SPAN",          (0,2), (2,2)),
            ("SPAN",          (0,3), (2,3)),
            ("VALIGN",        (0,0), (-1,-1), "TOP"),
            ("LEFTPADDING",   (0,0), (-1,-1), 8),
            ("RIGHTPADDING",  (0,0), (-1,-1), 8),
            ("TOPPADDING",    (0,0), (-1,-1), 5),
            ("BOTTOMPADDING", (0,0), (-1,-1), 5),
            ("BOX",           (0,0), (-1,-1), 0.5, C_SLATE),
            ("LINEBELOW",     (0,1), (-1,1),  0.3, C_SLATE),
        ]
        if len(patient_data) > 4:
            _pt_style.append(("SPAN", (0,4), (2,4)))
        if len(patient_data) > 5:
            _pt_style.append(("SPAN", (0,5), (2,5)))
        pt.setStyle(TableStyle(_pt_style))
        # ── FIN CORRECTION ──

        story.append(pt)
        story.append(Spacer(1, 6))

        # ── DIAGNOSTIC & ORIENTATION ──
        story += section_header("Diagnostic & Orientation", C_ACCENT)

        diag_block_items = []
        diag_block_items.append(Paragraph("ORIENTATION CLINIQUE", sLabel))
        diag_block_items.append(
            Paragraph(f"<b>{diag_txt}</b>",
                S("dtx", fontName="Helvetica-Bold", fontSize=12,
                  textColor=C_TEXT, leading=16, spaceAfter=4)))
        diag_block_items.append(
            Paragraph(f"Indice de confiance IA : {conf_raw}/5  ({cp2}%)", sLabel))
        diag_block_items.append(Spacer(1, 4))
        if synth_txt:
            diag_block_items.append(Paragraph("SYNTHÈSE CLINIQUE", sLabel))
            diag_block_items.append(Paragraph(synth_txt, sBody))

        diag_container = Table(
            [[item] for item in diag_block_items],
            colWidths=["100%"]
        )
        diag_container.setStyle(TableStyle([
            ("BACKGROUND",   (0,0), (-1,-1), C_DARK),
            ("LEFTPADDING",  (0,0), (-1,-1), 10),
            ("RIGHTPADDING", (0,0), (-1,-1), 10),
            ("TOPPADDING",   (0,0), (-1,-1), 4),
            ("BOTTOMPADDING",(0,0), (-1,-1), 4),
            ("BOX",          (0,0), (-1,-1), 0.5, C_SLATE),
            ("LINEBEFORE",   (0,0), (0,-1), 3, C_ACCENT),
        ]))
        story.append(diag_container)
        story.append(Spacer(1, 6))

        # ── RED FLAGS ──
        if rf_final:
            story += section_header("Red Flags — MCP check_red_flags", C_RED)
            rf_rows = []
            for rf in rf_final:
                rf_t = rf if isinstance(rf, str) else rf.get("flag", str(rf))
                rf_rows.append([Paragraph(f"🚨  {rf_t}", sRedFlag)])
            rf_tbl = Table(rf_rows, colWidths=["100%"])
            rf_tbl.setStyle(TableStyle([
                ("BACKGROUND",   (0,0), (-1,-1), HexColor("#1c0a0a")),
                ("LEFTPADDING",  (0,0), (-1,-1), 10),
                ("RIGHTPADDING", (0,0), (-1,-1), 10),
                ("TOPPADDING",   (0,0), (-1,-1), 5),
                ("BOTTOMPADDING",(0,0), (-1,-1), 5),
                ("BOX",          (0,0), (-1,-1), 0.5, HexColor("#7f1d1d")),
                ("LINEBEFORE",   (0,0), (0,-1), 3, C_RED),
                ("LINEBELOW",    (0,0), (-1,-2), 0.3, HexColor("#3f1212")),
            ]))
            story.append(rf_tbl)
            story.append(Spacer(1, 6))

        # ── SOINS INTERMÉDIAIRES ──
        if interim:
            story += section_header("Soins Intermédiaires — MCP generate_interim_care_plan", C_GREEN)
            interim_tbl = Table([[Paragraph(str(interim), sBodyGreen)]], colWidths=["100%"])
            interim_tbl.setStyle(TableStyle([
                ("BACKGROUND",   (0,0), (-1,-1), HexColor("#071a0e")),
                ("LEFTPADDING",  (0,0), (-1,-1), 10),
                ("RIGHTPADDING", (0,0), (-1,-1), 10),
                ("TOPPADDING",   (0,0), (-1,-1), 8),
                ("BOTTOMPADDING",(0,0), (-1,-1), 8),
                ("BOX",          (0,0), (-1,-1), 0.5, HexColor("#14532d")),
                ("LINEBEFORE",   (0,0), (0,-1), 3, C_GREEN),
            ]))
            story.append(interim_tbl)
            story.append(Spacer(1, 6))

        # ── RECOMMANDATIONS CLINIQUES ──
        if gd_final:
            story += section_header("Recommandations Cliniques — MCP get_medical_guidelines", C_PURPLE)
            gd_tbl = Table([[Paragraph(str(gd_final), sBodyPurple)]], colWidths=["100%"])
            gd_tbl.setStyle(TableStyle([
                ("BACKGROUND",   (0,0), (-1,-1), HexColor("#0d0f1f")),
                ("LEFTPADDING",  (0,0), (-1,-1), 10),
                ("RIGHTPADDING", (0,0), (-1,-1), 10),
                ("TOPPADDING",   (0,0), (-1,-1), 8),
                ("BOTTOMPADDING",(0,0), (-1,-1), 8),
                ("BOX",          (0,0), (-1,-1), 0.5, HexColor("#312e81")),
                ("LINEBEFORE",   (0,0), (0,-1), 3, C_PURPLE),
            ]))
            story.append(gd_tbl)
            story.append(Spacer(1, 6))

        # ── ANAMNÈSE — 5 QUESTIONS ──
        if ss.questions:
            story += section_header("Anamnèse — 5 Questions (tool ask_patient)", C_ACCENT)
            qa_rows = []
            for i, qa in enumerate(ss.questions):
                qa_rows.append([
                    Paragraph(f"Q{i+1}.  {qa['question']}", sQLabel),
                    Paragraph(qa['answer'], sQAnswer),
                ])
            qa_tbl = Table(qa_rows, colWidths=["40%","60%"])
            qa_tbl.setStyle(TableStyle([
                ("BACKGROUND",   (0,0), (-1,-1), C_DARK),
                ("BACKGROUND",   (0,0), (0,-1), HexColor("#0a1020")),
                ("VALIGN",       (0,0), (-1,-1), "TOP"),
                ("LEFTPADDING",  (0,0), (-1,-1), 8),
                ("RIGHTPADDING", (0,0), (-1,-1), 8),
                ("TOPPADDING",   (0,0), (-1,-1), 6),
                ("BOTTOMPADDING",(0,0), (-1,-1), 6),
                ("BOX",          (0,0), (-1,-1), 0.5, C_SLATE),
                ("LINEBELOW",    (0,0), (-1,-2), 0.3, C_SLATE),
                ("LINEAFTER",    (0,0), (0,-1), 0.3, C_SLATE),
            ]))
            story.append(qa_tbl)
            story.append(Spacer(1, 6))

        # ── NOTE MÉDECIN ──
        if phys_note:
            story += section_header("Note du Médecin Superviseur", C_YELLOW)
            note_tbl = Table([[Paragraph(phys_note, sNote)]], colWidths=["100%"])
            note_tbl.setStyle(TableStyle([
                ("BACKGROUND",   (0,0), (-1,-1), HexColor("#1a1000")),
                ("LEFTPADDING",  (0,0), (-1,-1), 10),
                ("RIGHTPADDING", (0,0), (-1,-1), 10),
                ("TOPPADDING",   (0,0), (-1,-1), 8),
                ("BOTTOMPADDING",(0,0), (-1,-1), 8),
                ("BOX",          (0,0), (-1,-1), 0.5, HexColor("#78350f")),
                ("LINEBEFORE",   (0,0), (0,-1), 3, C_YELLOW),
            ]))
            story.append(note_tbl)
            story.append(Spacer(1, 8))

        # ── MENTION LÉGALE ──
        story.append(HRFlowable(width="100%", thickness=0.5, color=C_SLATE))
        story.append(Spacer(1, 6))
        legal_text = (
            "<b>Mention légale :</b> Ce rapport a été généré par un système d'intelligence artificielle "
            "à titre informatif uniquement. Il ne constitue pas un diagnostic médical et ne remplace en "
            "aucun cas une consultation avec un professionnel de santé qualifié. En cas de doute ou de "
            "symptômes graves, consultez immédiatement un médecin ou appelez le <b>15 (SAMU)</b> ou le "
            "<b>112</b>.<br/>Système MEDIAI — LangGraph + FastAPI + MCP Server "
            "(get_medical_guidelines · check_red_flags · generate_interim_care_plan)"
        )
        story.append(Paragraph(legal_text, sLegal))

        # ── Build PDF ──
        doc.build(story)
        pdf_bytes = buf.getvalue()

        # ── Garde aussi le .txt pour compatibilité ──
        rf_lines  = "\n".join(f"  - {rf if isinstance(rf,str) else rf.get('flag',str(rf))}" for rf in rf_final) if rf_final else "  Aucun"
        qa_lines  = "\n".join(f"  Q{i+1}. {qa['question']}\n  R  : {qa['answer']}" for i,qa in enumerate(ss.questions))
        mcp_lines = "\n".join(f"  - {t if isinstance(t,str) else t.get('name',str(t))}" for t in ss.mcp_tools_used) if ss.mcp_tools_used else "  Aucun"

        c1,c2 = st.columns(2)
        with c1:
            st.download_button(
                "⬇  Télécharger le rapport (.pdf)",
                data=pdf_bytes,
                file_name=f"rapport_mediai_{datetime.now().strftime('%Y%m%d_%H%M')}.pdf",
                mime="application/pdf",
                use_container_width=True,
            )
        with c2:
            if st.button("🔄  Nouvelle consultation", use_container_width=True):
                for k in list(ss.keys()): del ss[k]
                _init(); st.rerun()

    side_panel()
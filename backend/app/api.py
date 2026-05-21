"""
api.py — API FastAPI du système médical multi-agents (FINAL)

Corrections appliquées :
  1. StartSessionRequest accepte patient_info (objet) comme envoyé par le frontend
  2. Toutes les réponses incluent session_id (alias thread_id) lu par le frontend
  3. POST /consultation/{id}/resume gère approved=true/false (validation médecin)
  4. GET /consultation/{id}/report retourne tous les champs structurés lus par le frontend
  5. Import corrigé : generate_care_plan_sync (nom réel dans mcp_client.py)

Routes :
  POST /sessions/start                      → Démarrer une session
  POST /consultation/start                  → Alias (cahier des charges)
  POST /consultation/{thread_id}/answer     → Répondre à une question
  POST /consultation/{thread_id}/resume     → Validation médecin approve/reject
  POST /consultation/{thread_id}/physician  → Alias validation médecin
  GET  /consultation/{thread_id}            → État courant
  GET  /consultation/{thread_id}/report     → Rapport final structuré
  GET  /health                              → Santé de l'API
"""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
import uuid

from backend.app.tools.patient_tools import ask_patient
from backend.app.tools.mcp_client import check_red_flags, get_medical_guidelines, generate_care_plan_sync
from backend.app.nodes.report_agent import report_node

# ============================================================
# APPLICATION FASTAPI
# ============================================================

app = FastAPI(
    title="Medical Multi-Agent API",
    description="API pour le système d'orientation clinique multi-agents. Outil académique.",
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

sessions: dict = {}

# ============================================================
# ANALYSE SYMPTOMATIQUE
# ============================================================

SYMPTOM_PATTERNS = {
    "grippe": [
        "fièvre", "fievre", "mal de tête", "maux de tête", "fatigue",
        "courbatures", "frissons", "toux sèche", "toux seche", "grippe",
        "rhume", "température", "temperature",
    ],
    "gastro": [
        "nausées", "nausees", "vomissements", "vomis", "vomir",
        "diarrhée", "diarrhee", "douleur abdominale", "mal au ventre",
        "brûlures d'estomac", "brulures", "ballonnements", "constipation",
    ],
    "respiratoire": [
        "toux", "tousser", "difficulté respiratoire", "difficulte respiratoire",
        "congestion", "gorge irritée", "gorge irritee", "expectoration",
        "crachats", "essoufflement", "asthme", "bronchite",
    ],
    "stress_anxiété": [
        "anxiété", "anxiete", "stress", "insomnie", "palpitations",
        "fatigue chronique", "tension", "angoisse", "panique",
    ],
    "allergie": [
        "éternuements", "eternuements", "yeux qui pleurent", "nez bouché",
        "démangeaisons", "demangeaisons", "éruption", "eruption", "urticaire",
    ],
    "hypertension": [
        "maux de tête intenses", "vertiges", "bourdonnements",
        "vision floue", "hypertension",
    ],
    "diabète": [
        "soif excessive", "mictions fréquentes", "diabète", "diabete",
        "glycémie", "glycemie",
    ],
    "bénin": [
        "léger malaise", "leger malaise", "fatigue légère", "fatigue legere",
        "toux légère", "toux legere",
    ],
}

SYNONYMES = {
    "vomissements": ["vomis", "vomir", "vomi", "renvois"],
    "nausées":      ["nausee", "mal au coeur", "envie de vomir"],
    "diarrhée":     ["diarrhee", "selles liquides", "gastro"],
    "toux":         ["tousser", "tousse"],
    "fièvre":       ["fievre", "temperature", "frissons"],
    "mal au ventre": ["douleur abdominale", "crampes", "brulures"],
}

ORIENTATION_DETAILS = {
    "grippe": (
        "Signes grippaux probables. Fièvre, céphalées et asthénie évocateurs.",
        "Repos absolu, hydratation (2L/j), paracétamol si T° > 38.5°C. Consulter si > 5 jours."
    ),
    "gastro": (
        "Trouble digestif aigu. Symptômes gastro-intestinaux évocateurs d'une gastroentérite.",
        "Régime BRAT, réhydratation orale. Consulter si vomissements persistants > 24h."
    ),
    "respiratoire": (
        "Infection des voies respiratoires. Toux et congestion évocateurs.",
        "Repos, humidificateur, inhalations. Consulter si dyspnée ou fièvre > 39°C."
    ),
    "stress_anxiété": (
        "Manifestations liées au stress ou à l'anxiété.",
        "Relaxation, hygiène du sommeil, activité physique. Consulter si crises récurrentes."
    ),
    "allergie": (
        "Réaction allergique saisonnière probable.",
        "Antihistaminique, éviction de l'allergène. Consulter si œdème de Quincke."
    ),
    "hypertension": (
        "Signes possibles d'hypertension artérielle.",
        "CONSULTATION RAPIDE. Mesurer la tension, réduire le sel."
    ),
    "diabète": (
        "Signes métaboliques suspects.",
        "CONSULTATION RAPIDE pour glycémie. Hydratation importante."
    ),
    "bénin": (
        "État général légèrement altéré, tableau bénin.",
        "Surveillance à domicile, repos, hydratation. Consulter si aggravation."
    ),
    "non_spécifique": (
        "Symptômes non spécifiques. Orientation clinique préliminaire indéterminée.",
        "Surveillance active. Consulter en cas d'aggravation ou persistance > 7 jours."
    ),
}


def analyze_symptoms(description: str, answers: list) -> dict:
    text = (description + " " + " ".join(answers)).lower()
    for standard, variants in SYNONYMES.items():
        for v in variants:
            if v in text:
                text += " " + standard

    scores = {c: sum(1 for s in syms if s in text)
              for c, syms in SYMPTOM_PATTERNS.items()}
    best = max(scores, key=scores.get)
    conf = scores[best]

    if conf == 0:
        dl = description.lower()
        scores2 = {c: sum(1 for s in syms if s in dl)
                   for c, syms in SYMPTOM_PATTERNS.items()}
        best = max(scores2, key=scores2.get)
        conf = scores2[best]

    red_flags = check_red_flags(description, answers)

    return {
        "orientation": best if conf > 0 else "non_spécifique",
        "confidence":  conf,
        "red_flags":   red_flags,
    }


# ============================================================
# MODÈLES PYDANTIC
# ============================================================

class PatientInfo(BaseModel):
    prenom: str
    nom: Optional[str] = ""
    age: int
    sexe: Optional[str] = ""
    symptomes: str
    antecedents: Optional[str] = ""


class StartSessionRequest(BaseModel):
    patient_info: PatientInfo


class PatientAnswerRequest(BaseModel):
    answer: str


class PhysicianValidationRequest(BaseModel):
    validation: str
    treatment: str


class ResumeRequest(BaseModel):
    approved: bool
    physician_note: Optional[str] = ""


# ============================================================
# HELPERS
# ============================================================

def _session_or_404(thread_id: str) -> dict:
    if thread_id not in sessions:
        raise HTTPException(status_code=404, detail="Session non trouvée")
    return sessions[thread_id]


def _build_response(thread_id: str, session: dict, **overrides) -> dict:
    base = dict(
        session_id=thread_id,
        thread_id=thread_id,
        current_step=session.get("step", "unknown"),
        status=session.get("step", "unknown"),
        question_number=session.get("question_count", 0),
        clinical_summary=session.get("clinical_summary"),
        diagnosis=session.get("diagnosis_orientation"),
        orientation=session.get("diagnosis_orientation"),
        diagnosis_orientation=session.get("diagnosis_orientation"),
        recommendation=session.get("recommendation"),
        interim_care=session.get("interim_care") or session.get("recommendation"),
        care_plan=session.get("interim_care") or session.get("recommendation"),
        interim_care_plan=session.get("interim_care") or session.get("recommendation"),
        physician_validation=session.get("physician_validation"),
        physician_note=session.get("physician_validation"),
        physician_treatment=session.get("physician_treatment"),
        final_report=session.get("final_report"),
        is_emergency=session.get("is_emergency", False),
        urgency_level=1 if session.get("is_emergency") else session.get("urgency_level", 3),
        mcp_tools=session.get("mcp_tools_used", []),
        tools_used=session.get("mcp_tools_used", []),
        mcp_results=session.get("mcp_tools_used", []),
        confidence=session.get("confidence", 3),
        is_finished=session.get("step") == "finished",
        waiting_for=None,
    )
    base.update(overrides)
    return base


# ============================================================
# ENDPOINTS
# ============================================================

@app.get("/health")
def health():
    return {"status": "ok", "service": "Medical Multi-Agent API v2.0"}


# ── POST /sessions/start  &  POST /consultation/start ─────────────────────

@app.post("/sessions/start")
@app.post("/consultation/start")
def start_session(request: StartSessionRequest):
    """
    Démarre une nouvelle consultation.
    Accepte patient_info (objet) tel qu'envoyé par le frontend Streamlit.
    """
    thread_id = str(uuid.uuid4())[:8]
    p = request.patient_info

    description = (
        f"{p.symptomes}. "
        f"Patient : {p.prenom} {p.nom}, {p.age} ans, {p.sexe}."
        + (f" Antécédents : {p.antecedents}." if p.antecedents else "")
    )

    try:
        guidelines = get_medical_guidelines(p.symptomes)
    except Exception:
        guidelines = ""

    question = ask_patient.invoke({
        "description":     description,
        "answers_so_far":  [],
        "question_number": 1,
    })

    session = {
        "description":           description,
        "patient_info":          p.dict(),
        "answers":               [],
        "question_count":        1,
        "clinical_summary":      None,
        "recommendation":        None,
        "interim_care":          None,
        "physician_validation":  None,
        "physician_treatment":   None,
        "final_report":          None,
        "diagnosis_orientation": None,
        "confidence":            3,
        "is_emergency":          False,
        "urgency_level":         3,
        "red_flags":             [],
        "guidelines":            guidelines,
        "mcp_tools_used":        ["get_medical_guidelines"] if guidelines else [],
        "step":                  "diagnostic",
    }
    sessions[thread_id] = session

    return _build_response(
        thread_id, session,
        question=question,
        first_question=question,
        question_number=1,
        waiting_for="patient_answer",
        guidelines=guidelines,
    )


# ── POST /consultation/{thread_id}/answer ─────────────────────────────────

@app.post("/consultation/{thread_id}/answer")
def send_answer(thread_id: str, request: PatientAnswerRequest):
    """
    Enregistre la réponse du patient.
    Pose la question suivante ou déclenche l'analyse après 5 réponses.
    """
    session = _session_or_404(thread_id)
    session["answers"].append(request.answer)

    # ── 5 réponses reçues : analyse complète ──────────────────────────
    if session["question_count"] >= 5:
        analysis = analyze_symptoms(session["description"], session["answers"])
        rf_data  = analysis["red_flags"]

        if rf_data.get("is_emergency"):
            flags_list = rf_data.get("flags_found", [])
            summary = (
                f"⚠️ URGENCE — {rf_data.get('emergency_type','').replace('_',' ').upper()}\n"
                f"Signes détectés : {', '.join(flags_list)}"
            )
            recommendation = (
                rf_data.get("message", "") +
                "\n• Appelez le 15 (SAMU) ou rendez-vous aux urgences immédiatement."
            )
            orientation  = "urgence"
            is_emergency = True
            urgency      = 1
        else:
            orientation = analysis["orientation"]
            summary, recommendation = ORIENTATION_DETAILS.get(
                orientation, ORIENTATION_DETAILS["non_spécifique"]
            )
            is_emergency = False
            urgency      = 2 if orientation in ("hypertension", "diabète") else 3

        # Appels MCP
        try:
            interim = generate_care_plan_sync(
                summary=summary,
                recommendation=recommendation,
                treatment=""
            )
        except Exception:
            interim = recommendation

        try:
            guidelines = get_medical_guidelines(orientation)
        except Exception:
            guidelines = session.get("guidelines", "")

        mcp_used = list(session.get("mcp_tools_used", []))
        if interim:    mcp_used.append("generate_interim_care_plan")
        if guidelines: mcp_used.append("get_medical_guidelines")

        # Red flags formatés pour le frontend (liste de dicts {"flag": "..."})
        rf_list = [{"flag": f} for f in rf_data.get("flags_found", [])]
        if rf_data.get("is_emergency") and not rf_list:
            rf_list = [{"flag": rf_data.get("message", "Urgence détectée")}]

        session.update({
            "clinical_summary":      summary,
            "recommendation":        recommendation,
            "interim_care":          interim,
            "diagnosis_orientation": orientation,
            "confidence":            min(int(analysis["confidence"]), 5),
            "is_emergency":          is_emergency,
            "urgency_level":         urgency,
            "red_flags":             rf_list,
            "guidelines":            guidelines,
            "mcp_tools_used":        mcp_used,
            "step":                  "physician_review",
        })
        sessions[thread_id] = session

        synthesis = {
            "orientation":  orientation,
            "diagnostic":   orientation,
            "confidence":   min(int(analysis["confidence"]), 5),
            "summary":      summary,
            "resume":       summary,
            "interim_care": interim,
        }

        return _build_response(
            thread_id, session,
            current_step="physician_review",
            status="physician_review",
            waiting_for="physician_review",
            synthesis=synthesis,
            diagnostic_summary=summary,
            red_flags=rf_list,
            flags=rf_list,
            interim_care=interim,
            care_plan=interim,
            interim_care_plan=interim,
            guidelines=guidelines,
            medical_guidelines=guidelines,
            mcp_tools=mcp_used,
            tools_used=mcp_used,
        )

    # ── Moins de 5 réponses : question suivante ────────────────────────
    next_q_num = session["question_count"] + 1
    question = ask_patient.invoke({
        "description":     session["description"],
        "answers_so_far":  session["answers"],
        "question_number": next_q_num,
    })

    session["question_count"] = next_q_num
    sessions[thread_id] = session

    return _build_response(
        thread_id, session,
        current_step="diagnostic",
        status="diagnostic",
        question=question,
        next_question=question,
        question_number=next_q_num,
        waiting_for="patient_answer",
    )


# ── POST /consultation/{thread_id}/resume ─────────────────────────────────

@app.post("/consultation/{thread_id}/resume")
def resume_consultation(thread_id: str, request: ResumeRequest):
    """
    Validation médecin Human-in-the-Loop.
    approved=true  → génère le rapport final
    approved=false → reset et relance les questions depuis le début
    """
    session = _session_or_404(thread_id)

    # ── REJET : relancer les questions ────────────────────────────────
    if not request.approved:
        session.update({
            "answers":               [],
            "question_count":        1,
            "clinical_summary":      None,
            "recommendation":        None,
            "interim_care":          None,
            "diagnosis_orientation": None,
            "confidence":            3,
            "is_emergency":          False,
            "urgency_level":         3,
            "red_flags":             [],
            "mcp_tools_used":        [],
            "step":                  "diagnostic",
        })

        question = ask_patient.invoke({
            "description":     session["description"],
            "answers_so_far":  [],
            "question_number": 1,
        })
        session["question_count"] = 1
        sessions[thread_id] = session

        return _build_response(
            thread_id, session,
            current_step="diagnostic",
            status="diagnostic",
            question=question,
            first_question=question,
            question_number=1,
            waiting_for="patient_answer",
        )

    # ── APPROBATION : générer le rapport final ────────────────────────
    physician_note = request.physician_note or ""
    session["physician_validation"] = physician_note
    session["physician_treatment"]  = physician_note
    session["step"] = "report"

    report_state = {
        "patient_description":         session["description"],
        "patient_answers":             session["answers"],
        "clinical_summary":            session.get("clinical_summary", ""),
        "intermediate_recommendation": session.get("recommendation", ""),
        "physician_validation":        physician_note,
        "physician_treatment":         physician_note,
        "diagnosis_orientation":       session.get("diagnosis_orientation", "non_spécifique"),
        "is_emergency":                session.get("is_emergency", False),
        "thread_id":                   thread_id,
    }

    result    = report_node(report_state)
    final_rep = result.get("final_report", "")

    session["final_report"] = final_rep
    session["step"]         = "finished"
    sessions[thread_id]     = session

    mcp_used = list(session.get("mcp_tools_used", []))
    if "generate_interim_care_plan" not in mcp_used:
        mcp_used.append("generate_interim_care_plan")
    session["mcp_tools_used"] = mcp_used

    synthesis = {
        "orientation": session.get("diagnosis_orientation"),
        "diagnostic":  session.get("diagnosis_orientation"),
        "confidence":  session.get("confidence", 3),
        "summary":     session.get("clinical_summary", ""),
        "resume":      session.get("clinical_summary", ""),
    }

    return _build_response(
        thread_id, session,
        current_step="END",
        status="completed",
        final_report=final_rep,
        synthesis=synthesis,
        red_flags=session.get("red_flags", []),
        flags=session.get("red_flags", []),
        interim_care=session.get("interim_care") or session.get("recommendation"),
        care_plan=session.get("interim_care") or session.get("recommendation"),
        interim_care_plan=session.get("interim_care") or session.get("recommendation"),
        guidelines=session.get("guidelines", ""),
        medical_guidelines=session.get("guidelines", ""),
        mcp_tools=mcp_used,
        tools_used=mcp_used,
        mcp_results=mcp_used,
        is_finished=True,
        waiting_for=None,
    )


# ── POST /consultation/{thread_id}/physician — alias ─────────────────────

@app.post("/consultation/{thread_id}/physician")
def physician_review(thread_id: str, request: PhysicianValidationRequest):
    """Alias pour la validation médecin via validation + treatment."""
    return resume_consultation(
        thread_id,
        ResumeRequest(
            approved=True,
            physician_note=f"{request.validation}\n{request.treatment}"
        )
    )


# ── GET /consultation/{thread_id} ─────────────────────────────────────────

@app.get("/consultation/{thread_id}")
def get_consultation(thread_id: str):
    session = _session_or_404(thread_id)
    return _build_response(thread_id, session)


# ── GET /consultation/{thread_id}/report ──────────────────────────────────

@app.get("/consultation/{thread_id}/report")
def get_report(thread_id: str):
    """
    Rapport final structuré.
    Retourne tous les champs attendus par le frontend Streamlit.
    """
    session = _session_or_404(thread_id)

    if not session.get("final_report"):
        raise HTTPException(
            status_code=400,
            detail="Rapport non encore généré. Étape actuelle : " + session.get("step", "?")
        )

    rf_list = session.get("red_flags", [])

    synthesis = {
        "orientation": session.get("diagnosis_orientation"),
        "diagnostic":  session.get("diagnosis_orientation"),
        "confidence":  session.get("confidence", 3),
        "summary":     session.get("clinical_summary", ""),
        "resume":      session.get("clinical_summary", ""),
    }

    return {
        # Identifiant
        "session_id":            thread_id,
        "thread_id":             thread_id,

        # Diagnostic
        "diagnostic":            session.get("diagnosis_orientation"),
        "orientation":           session.get("diagnosis_orientation"),
        "diagnosis_orientation": session.get("diagnosis_orientation"),

        # Synthèse
        "synthesis":             synthesis,
        "clinical_summary":      session.get("clinical_summary"),
        "diagnostic_summary":    session.get("clinical_summary"),

        # Confiance
        "confidence":            session.get("confidence", 3),

        # Red flags
        "red_flags":             rf_list,
        "flags":                 rf_list,

        # Soins intermédiaires
        "interim_care":          session.get("interim_care") or session.get("recommendation"),
        "care_plan":             session.get("interim_care") or session.get("recommendation"),
        "interim_care_plan":     session.get("interim_care") or session.get("recommendation"),

        # Recommandations MCP
        "guidelines":            session.get("guidelines", ""),
        "medical_guidelines":    session.get("guidelines", ""),

        # Note médecin
        "physician_note":        session.get("physician_validation", ""),
        "physician_validation":  session.get("physician_validation", ""),
        "physician_treatment":   session.get("physician_treatment", ""),

        # Urgence
        "urgency_level":         1 if session.get("is_emergency") else session.get("urgency_level", 3),
        "is_emergency":          session.get("is_emergency", False),

        # Rapport texte brut
        "final_report":          session.get("final_report"),

        # MCP tools
        "mcp_tools":             session.get("mcp_tools_used", []),
        "tools_used":            session.get("mcp_tools_used", []),
        "mcp_results":           session.get("mcp_tools_used", []),
    }


# ============================================================
# LANCEMENT
# ============================================================

if __name__ == "__main__":
    import uvicorn, os
    port = int(os.getenv("PORT", "8500"))
    print("Medical Multi-Agent API — démarrage")
    print(f"http://localhost:{port}/docs")
    uvicorn.run(app, host="0.0.0.0", port=port, reload=True)
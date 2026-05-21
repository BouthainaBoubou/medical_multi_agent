"""
DiagnosticAgent — Pose 5 questions au patient, analyse les symptômes
et produit une synthèse clinique préliminaire + recommandation intermédiaire.
"""
from backend.app.tools.patient_tools import ask_patient
from backend.app.tools.care_tools import recommend_interim_care, generate_clinical_summary
from backend.app.tools.mcp_client import check_red_flags

# ============================================================
# CATALOGUE DE PATTERNS SYMPTOMATIQUES
# ============================================================

SYMPTOM_PATTERNS = {
    "grippe": [
        "fièvre", "fievre", "mal de tête", "maux de tête", "fatigue",
        "courbatures", "frissons", "toux sèche", "toux seche", "grippe", "rhume",
        "température", "temperature"
    ],
    "gastro": [
        "nausées", "nausees", "vomissements", "vomis", "vomir",
        "diarrhée", "diarrhee", "douleur abdominale", "mal au ventre",
        "brûlures d'estomac", "brulures", "ballonnements", "constipation",
        "crampes abdominales"
    ],
    "respiratoire": [
        "toux", "tousser", "difficulté respiratoire", "difficulte respiratoire",
        "congestion", "gorge irritée", "gorge irritee", "expectoration",
        "crachats", "essoufflement", "asthme", "bronchite",
        "nez bouché", "nez bouche", "sifflement"
    ],
    "stress_anxiété": [
        "anxiété", "anxiete", "stress", "insomnie", "palpitations",
        "fatigue chronique", "tension", "angoisse", "panique",
        "nervosité", "nervosite", "irritabilité"
    ],
    "allergie": [
        "éternuements", "eternuements", "yeux qui pleurent", "nez bouché",
        "démangeaisons", "demangeaisons", "éruption", "eruption",
        "urticaire", "rhume des foins", "allergie"
    ],
    "hypertension": [
        "maux de tête intenses", "maux de tête forts", "vertiges",
        "bourdonnements", "vision floue", "tension artérielle",
        "hypertension", "saignement du nez"
    ],
    "diabète": [
        "soif excessive", "mictions fréquentes", "fatigue intense",
        "perte de poids inexpliquée", "diabète", "diabete",
        "glycémie", "glycemie", "sucre dans le sang"
    ],
    "bénin": [
        "léger malaise", "leger malaise", "fatigue légère", "fatigue legere",
        "toux légère", "toux legere", "petit rhume", "légère fièvre",
        "legere fievre", "courbature légère"
    ],
}

SYNONYMES = {
    "vomissements": ["vomis", "vomir", "vomi", "renvois"],
    "nausées":      ["nausee", "mal au coeur", "envie de vomir"],
    "diarrhée":     ["diarrhee", "selles liquides", "gastro"],
    "toux":         ["tousser", "tousse", "toux seche", "toux grasse"],
    "fièvre":       ["fievre", "temperature", "frissons"],
    "mal au ventre":["douleur abdominale", "crampes", "brulures"],
}


def analyze_symptoms(description: str, answers: list) -> dict:
    """
    Analyse les symptômes par pattern matching et détecte les red flags via MCP.

    Returns:
        dict avec orientation, confidence, all_scores, red_flags
    """
    # Enrichir le texte avec les synonymes normalisés
    text = (description + " " + " ".join(answers)).lower()
    for standard, variants in SYNONYMES.items():
        for variant in variants:
            if variant in text:
                text += " " + standard

    # Calculer les scores par catégorie
    scores = {}
    for condition, symptoms in SYMPTOM_PATTERNS.items():
        score = sum(1 for sym in symptoms if sym in text)
        scores[condition] = score

    best_match = max(scores, key=scores.get)
    confidence = scores[best_match]

    # Si aucun score > 0, chercher uniquement dans la description initiale
    if confidence == 0:
        desc_lower = description.lower()
        for condition, symptoms in SYMPTOM_PATTERNS.items():
            score = sum(1 for sym in symptoms if sym in desc_lower)
            if score > scores.get(condition, 0):
                scores[condition] = score
        best_match = max(scores, key=scores.get)
        confidence = scores[best_match]

    # Vérification des red flags via le client MCP
    red_flags = check_red_flags(description, answers)

    return {
        "orientation": best_match if confidence > 0 else "non_spécifique",
        "confidence": confidence,
        "all_scores": scores,
        "red_flags": red_flags,
    }


def get_orientation_details(orientation: str, confidence: int) -> tuple[str, str]:
    """
    Retourne (synthèse_clinique, recommandation_intermédiaire) selon l'orientation.
    """
    details = {
        "grippe": (
            f"Signes grippaux probables (confiance: {confidence}/5). "
            "Fièvre, céphalées et asthénie évocateurs d'un syndrome grippal.",
            "• Repos absolu 2-3 jours\n"
            "• Hydratation abondante (2L/j)\n"
            "• Paracétamol si température > 38.5°C\n"
            "• Consulter si persistance > 5 jours ou fièvre > 39.5°C"
        ),
        "gastro": (
            f"Trouble digestif aigu (confiance: {confidence}/5). "
            "Symptômes gastro-intestinaux évocateurs d'une gastroentérite.",
            "• Régime BRAT (banane, riz, compote, toast)\n"
            "• Réhydratation orale progressive\n"
            "• Éviter les aliments gras\n"
            "• Consulter si vomissements persistants > 24h ou sang dans les selles"
        ),
        "respiratoire": (
            f"Infection des voies respiratoires (confiance: {confidence}/5). "
            "Toux et congestion évocateurs d'une atteinte respiratoire haute.",
            "• Repos, humidificateur d'air\n"
            "• Inhalations vapeur, lavage nasal\n"
            "• Hydratation abondante\n"
            "• Consulter si dyspnée, fièvre > 39°C ou expectorations sanglantes"
        ),
        "stress_anxiété": (
            f"Manifestations liées au stress ou à l'anxiété (confiance: {confidence}/5). "
            "Tableau fonctionnel évocateur d'un état anxieux.",
            "• Techniques de relaxation (respiration, cohérence cardiaque)\n"
            "• Hygiène du sommeil, horaires réguliers\n"
            "• Activité physique modérée\n"
            "• Consulter si crises récurrentes ou impact sur la vie quotidienne"
        ),
        "allergie": (
            f"Réaction allergique saisonnière probable (confiance: {confidence}/5). "
            "Symptômes évocateurs d'une rhinite allergique.",
            "• Antihistaminique H1 (loratadine, cétirizine)\n"
            "• Éviction de l'allergène suspecté\n"
            "• Rinçage nasal au sérum physiologique\n"
            "• Consulter si œdème de Quincke ou signes d'asthme"
        ),
        "hypertension": (
            f"Signes possibles d'hypertension artérielle (confiance: {confidence}/5). "
            "Céphalées et vertiges nécessitant une évaluation tensionnelle.",
            "• CONSULTATION MÉDICALE RAPIDE recommandée\n"
            "• Mesurer la tension artérielle\n"
            "• Réduction de la consommation de sel\n"
            "• Activité physique modérée, arrêt du tabac"
        ),
        "diabète": (
            f"Signes métaboliques suspects (confiance: {confidence}/5). "
            "Symptômes pouvant évoquer un déséquilibre glycémique.",
            "• CONSULTATION MÉDICALE RAPIDE pour bilan glycémique\n"
            "• Hydratation importante\n"
            "• Éviter les sucres rapides\n"
            "• Surveillance des symptômes (confusion, odeur acétonée)"
        ),
        "bénin": (
            f"État général légèrement altéré, tableau bénin (confiance: {confidence}/5). "
            "Symptômes peu sévères ne nécessitant pas de consultation immédiate.",
            "• Surveillance à domicile\n"
            "• Repos et hydratation\n"
            "• Consulter si aggravation ou persistance > 7 jours"
        ),
        "non_spécifique": (
            "Symptômes non spécifiques. Orientation clinique préliminaire indéterminée.",
            "• Surveillance active des symptômes\n"
            "• Repos, hydratation\n"
            "• Consulter en cas d'aggravation ou persistance > 7 jours"
        ),
    }

    return details.get(orientation, details["non_spécifique"])


# ============================================================
# NŒUD PRINCIPAL DU DIAGNOSTIC AGENT
# ============================================================

def diagnostic_node(state: dict) -> dict:
    """
    DiagnosticAgent :
      - Pose 5 questions successives au patient (via tool ask_patient)
      - Après la 5e réponse, génère la synthèse et la recommandation intermédiaire
      - Alerte urgence si red flags détectés
    """
    question_count   = state.get("question_count", 0)
    patient_answers  = state.get("patient_answers", [])
    patient_desc     = state.get("patient_description", "")

    print(f"\n DIAGNOSTIC AGENT — question {question_count}/5")

    # ── Phase 1 : poser les questions (une par passage) ──────────────────
    if question_count < 5:
        next_q = ask_patient.invoke({
            "description": patient_desc,
            "answers_so_far": patient_answers,
            "question_number": question_count + 1
        })

        return {
            **state,
            "current_question": next_q,
            "question_count": question_count + 1,   # +1 déjà posée
            "current_step": "diagnostic",
            "next_agent": "supervisor",
        }

    # ── Phase 2 : générer la synthèse après 5 réponses ───────────────────
    if question_count >= 5 and not state.get("clinical_summary"):
        print("\n DIAGNOSTIC AGENT — Génération de la synthèse clinique")

        analysis = analyze_symptoms(patient_desc, patient_answers)
        red_flags = analysis["red_flags"]

        if red_flags["is_emergency"]:
            # Cas urgence : synthèse d'alerte
            summary = (
                f" URGENCE DÉTECTÉE — {red_flags['emergency_type'].replace('_', ' ').upper()}\n"
                f"Signes détectés : {', '.join(red_flags['flags_found'])}"
            )
            recommendation = (
                red_flags["message"] +
                "\n\n• Appelez le 15 (SAMU) ou rendez-vous immédiatement aux urgences.\n"
                "• Ne prenez aucun médicament sans avis médical.\n"
                "• Restez accompagné."
            )
            orientation = "urgence"
            is_emergency = True
        else:
            orientation = analysis["orientation"]
            summary, recommendation = get_orientation_details(orientation, analysis["confidence"])
            is_emergency = False

        print(f" Synthèse : {summary[:80]}...")
        print(f" Recommandation : {recommendation[:80]}...")

        return {
            **state,
            "clinical_summary": summary,
            "intermediate_recommendation": recommendation,
            "diagnosis_orientation": orientation,
            "is_emergency": is_emergency,
            "current_step": "diagnostic",
            "next_agent": "supervisor",
        }

    # Sinon : état cohérent, laisser le supervisor décider
    return {**state, "next_agent": "supervisor"}
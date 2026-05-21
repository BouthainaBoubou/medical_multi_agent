"""
MCP Server — Medical Tools
Serveur d'outils médicaux pour les agents du système multi-agents.
Protocole : stdio (JSON-RPC 2.0 via FastMCP)
"""
from mcp.server.fastmcp import FastMCP
from typing import Dict, Any, List

mcp = FastMCP("medical-tools")

# ============================================================
# OUTIL 1 : GET_MEDICAL_GUIDELINES
# ============================================================

@mcp.tool()
def get_medical_guidelines(symptom: str) -> str:
    """
    Retourne les recommandations médicales générales pour un symptôme donné.
    Simule une base de connaissances médicale.

    Args:
        symptom : Nom du symptôme (ex: "fièvre", "toux", "maux de tête")

    Returns:
        Recommandations générales pour ce symptôme
    """
    guidelines = {
        "fièvre": (
            "Recommandations : Repos, hydratation abondante (2L/j), "
            "paracétamol si T° > 38.5°C. Surveiller l'apparition de signes d'alerte. "
            "Consulter si fièvre > 39.5°C ou persistance > 3 jours."
        ),
        "toux": (
            "Recommandations : Hydratation, humidifier l'air, éviter les irritants. "
            "Miel et citron peuvent soulager. "
            "Consulter si toux persistante > 3 semaines, sanglante ou avec dyspnée."
        ),
        "fatigue": (
            "Recommandations : Repos suffisant, alimentation équilibrée, hydratation. "
            "Limiter les stimulants. "
            "Consulter si fatigue intense persistante > 2 semaines ou avec autres symptômes."
        ),
        "maux de tête": (
            "Recommandations : Repos dans le calme et le noir, hydratation, "
            "paracétamol si besoin. "
            "Consulter si céphalée brutale, avec fièvre > 38.5°C, ou troubles visuels."
        ),
        "nausées": (
            "Recommandations : Petits repas fractionnés, hydratation progressive, "
            "éviter les aliments gras. Gingembre peut aider. "
            "Consulter si vomissements répétés > 24h ou sang."
        ),
        "vertiges": (
            "Recommandations : S'asseoir ou s'allonger, éviter les mouvements brusques, "
            "hydratation. "
            "Consulter si vertiges récurrents, avec perte d'équilibre ou acouphènes."
        ),
        "douleur abdominale": (
            "Recommandations : Repos, alimentation légère, chaleur locale modérée. "
            "Consulter si douleur intense, persistante > 6h, avec fièvre ou saignement."
        ),
        "essoufflement": (
            "Recommandations : Repos en position demi-assise, air frais. "
            "URGENCE si essoufflement sévère, soudain ou avec douleur thoracique — appeler le 15."
        ),
        "palpitations": (
            "Recommandations : Repos, éviter caféine, alcool et stress. "
            "Consulter si rapides, irrégulières, ou avec douleur thoracique ou malaise."
        ),
    }

    sym_lower = symptom.lower().strip()
    for key, value in guidelines.items():
        if key in sym_lower or sym_lower in key:
            return value

    return (
        "Recommandations générales : Repos, hydratation (1.5-2L/j), "
        "surveillance des symptômes. Consulter un médecin si persistance ou aggravation."
    )


# ============================================================
# OUTIL 2 : CHECK_RED_FLAGS
# ============================================================

@mcp.tool()
def check_red_flags(symptoms: str) -> Dict[str, Any]:
    """
    Vérifie la présence de signes d'alerte (red flags) dans les symptômes.
    Retourne une analyse structurée des signes d'alerte détectés.

    Args:
        symptoms : Texte libre décrivant les symptômes

    Returns:
        dict avec has_red_flags, detected_flags, urgency_level, recommendation, action_required
    """
    red_flags_list = [
        # Cardio-vasculaire
        "difficulté à respirer", "essoufflement soudain", "dyspnée",
        "douleur thoracique", "douleur poitrine", "oppression thoracique",
        "pression poitrine", "palpitations intenses",
        # Neurologique
        "perte de connaissance", "évanouissement", "syncope",
        "paralysie", "faiblesse soudaine", "trouble de la parole",
        "confusion soudaine", "désorientation",
        # Hémorragie
        "saignement abondant", "hémorragie", "sang dans les selles",
        "sang dans les urines", "vomissements de sang",
        # Fièvre grave
        "fièvre très élevée", "température > 40", "frissons violents",
        # Neurologique grave
        "maux de tête brutaux", "céphalée explosive", "pire mal de tête",
        # Digestif grave
        "vomissements répétés", "vomissements incoercibles",
        "douleur abdominale sévère", "ventre très dur",
        # Traumatisme
        "traumatisme crânien", "chute importante", "accident",
    ]

    syms_lower = symptoms.lower()
    detected   = [flag for flag in red_flags_list if flag in syms_lower]
    is_urgent  = len(detected) > 0

    return {
        "has_red_flags":    is_urgent,
        "detected_flags":   detected,
        "urgency_level":    "HAUTE" if is_urgent else "NORMALE",
        "recommendation":   (
            " CONSULTATION URGENTE RECOMMANDÉE — appelez le 15 (SAMU) ou rendez-vous aux urgences"
            if is_urgent else
            "Pas de signe d'alerte majeur détecté. Surveillance recommandée."
        ),
        "action_required":  (
            "Appeler les urgences (15 / 112)" if is_urgent
            else "Continuer l'orientation clinique standard"
        ),
    }


# ============================================================
# OUTIL 3 : CALCULATE_BMI
# ============================================================

@mcp.tool()
def calculate_bmi(weight_kg: float, height_m: float) -> Dict[str, Any]:
    """
    Calcule l'IMC (Indice de Masse Corporelle) et retourne une interprétation.

    Args:
        weight_kg : Poids en kilogrammes
        height_m  : Taille en mètres

    Returns:
        dict avec bmi, category, advice
    """
    if height_m <= 0 or weight_kg <= 0:
        return {"error": "Le poids et la taille doivent être positifs"}

    bmi = round(weight_kg / (height_m ** 2), 1)

    if bmi < 18.5:
        cat    = "Insuffisance pondérale"
        advice = "Consulter pour un bilan nutritionnel."
    elif bmi < 25:
        cat    = "Poids normal"
        advice = "Maintenir une alimentation équilibrée et une activité physique régulière."
    elif bmi < 30:
        cat    = "Surpoids"
        advice = "Activité physique et alimentation équilibrée recommandées."
    else:
        cat    = "Obésité"
        advice = "Consultation médicale recommandée pour bilan et suivi."

    return {"bmi": bmi, "category": cat, "advice": advice}


# ============================================================
# OUTIL 4 : DRUG_INTERACTION_CHECKER
# ============================================================

@mcp.tool()
def drug_interaction_checker(drugs: str) -> str:
    """
    Vérifie les interactions médicamenteuses basiques (base simulée).

    Args:
        drugs : Noms des médicaments (texte libre)

    Returns:
        Avertissements sur les interactions connues
    """
    interactions = {
        "aspirine":    "Risque hémorragique accru avec anticoagulants. Éviter avec alcool.",
        "paracétamol": "Ne pas dépasser 4g/jour. Attention avec l'alcool (risque hépatique).",
        "ibuprofène":  "Prendre pendant les repas. Contre-indiqué si ulcère ou insuffisance rénale.",
        "amoxicilline":"Allergie pénicilline = contre-indication absolue. Risque de diarrhée.",
        "warfarine":   "Nombreuses interactions médicamenteuses. Surveillance INR obligatoire.",
        "metformine":  "Risque d'acidose lactique si insuffisance rénale. Contrôle régulier.",
    }

    drugs_lower = drugs.lower()
    warnings    = [
        f"• {drug.capitalize()} : {warn}"
        for drug, warn in interactions.items()
        if drug in drugs_lower
    ]

    if warnings:
        return "\n".join(warnings)

    return (
        "Aucune interaction majeure connue pour les médicaments mentionnés. "
        "Consultez toujours un pharmacien ou un médecin avant toute association."
    )


# ============================================================
# OUTIL 5 : GENERATE_INTERIM_CARE_PLAN
# ============================================================

@mcp.tool()
def generate_interim_care_plan(clinical_summary: str, red_flags: bool) -> str:
    """
    Génère un plan de soins intermédiaire basé sur la synthèse clinique.

    Args:
        clinical_summary : Synthèse clinique préliminaire
        red_flags        : True si des signes d'alerte ont été détectés

    Returns:
        Plan de soins structuré en texte
    """
    if red_flags:
        return """ RECOMMANDATION INTERMÉDIAIRE — URGENCE

Compte tenu des signes d'alerte détectés :
• Consulter IMMÉDIATEMENT les urgences (15 / 112)
• Ne pas attendre une amélioration spontanée
• Surveiller les signes vitaux (respiration, pouls, conscience)
• Ne pas prendre d'initiatives médicamenteuses sans avis médical
• Rester accompagné jusqu'à la prise en charge

 Ce système ne remplace pas une consultation médicale."""

    return """🩺 RECOMMANDATION INTERMÉDIAIRE

Sur la base de la synthèse clinique :
• Repos à domicile recommandé
• Hydratation abondante (1.5 à 2L d'eau par jour)
• Alimentation légère et facile à digérer
• Surveiller l'évolution des symptômes (noter les changements)
• Si aggravation dans les 24-48h : consulter un médecin
• Si pas d'amélioration sous 5-7 jours : consultation médicale systématique
• Éviter l'auto-médication sans avis médical

 Ce système ne remplace pas une consultation médicale."""


# ============================================================
# LANCEMENT DU SERVEUR MCP
# ============================================================

if __name__ == "__main__":
    print(" Démarrage du serveur MCP Medical Tools...")
    print("Outils disponibles :")
    print("  • get_medical_guidelines")
    print("  • check_red_flags")
    print("  • calculate_bmi")
    print("  • drug_interaction_checker")
    print("  • generate_interim_care_plan")
    mcp.run(transport="stdio")
"""
MCP Client — connexion au serveur MCP medical-tools
Appelle les outils du mcp_server/server.py via subprocess stdio.
Fallback local si le serveur MCP n'est pas disponible.
"""
import subprocess
import json
import sys
import os

# ============================================================
# RED FLAGS — catalogue des signaux d'alerte médicaux
# ============================================================

RED_FLAGS_CATALOG = {
    "urgence_cardiaque": [
        "douleur thoracique", "douleur poitrine", "oppression thoracique",
        "essoufflement soudain", "palpitations intenses", "sueurs froides"
    ],
    "urgence_neurologique": [
        "perte de conscience", "paralysie", "confusion soudaine",
        "trouble de la parole", "vision double", "céphalée explosive"
    ],
    "hémorragie": [
        "saignement abondant", "vomissements de sang", "selles noires",
        "hémoptysie", "sang dan!s les urines"
    ],
    "anaphylaxie": [
        "difficulté respiratoire sévère", "gonflement du visage",
        "urticaire généralisée", "choc allergique"
    ],
    "sepsis": [
        "fièvre >40", "frissons violents", "tachycardie",
        "hypotension", "confusion fébrile"
    ],
    "urgence_diabétique": [
        "soif intense soudaine", "polyurie", "odeur acétone",
        "confusion diabétique"
    ],
}


def check_red_flags(description: str, answers: list) -> dict:
    """
    Vérifie la présence de red flags dans les symptômes du patient.
    Essaie d'abord via le serveur MCP, sinon fallback local.

    Returns:
        dict avec is_emergency, emergency_type, flags_found, message, severity
    """
    # Essayer via le serveur MCP
    try:
        result = _call_mcp_tool(
            "check_red_flags",
            {"symptoms": description + " " + " ".join(answers)}
        )
        if result and "has_red_flags" in result:
            return {
                "is_emergency": result["has_red_flags"],
                "emergency_type": result.get("urgency_level", ""),
                "flags_found": result.get("detected_flags", []),
                "message": result.get("recommendation", ""),
                "severity": "critical" if result["has_red_flags"] else "low"
            }
    except Exception as e:
        print(f"  MCP indisponible, fallback local : {e}")

    # Fallback local si MCP non disponible
    return _check_red_flags_local(description, answers)


def _check_red_flags_local(description: str, answers: list) -> dict:
    """Détection locale des red flags sans le serveur MCP."""
    text = (description + " " + " ".join(answers)).lower()

    for emergency_type, symptoms in RED_FLAGS_CATALOG.items():
        found = [sym for sym in symptoms if sym in text]
        if found:
            return {
                "is_emergency": True,
                "emergency_type": emergency_type,
                "flags_found": found,
                "message": (
                    f" ALERTE : Signes d'{emergency_type.replace('_', ' ')} "
                    f"détectés ({', '.join(found)}). Consultez immédiatement."
                ),
                "severity": "critical"
            }

    return {
        "is_emergency": False,
        "emergency_type": None,
        "flags_found": [],
        "message": "Aucun red flag détecté.",
        "severity": "low"
    }


def get_medical_guidelines(symptom: str) -> str:
    """
    Récupère les recommandations médicales pour un symptôme via MCP.

    Returns:
        Texte de recommandations générales
    """
    try:
        result = _call_mcp_tool("get_medical_guidelines", {"symptom": symptom})
        if result and isinstance(result, str):
            return result
    except Exception as e:
        print(f"  MCP get_medical_guidelines indisponible : {e}")

    # Fallback
    return (
        "Recommandations générales : repos, hydratation (1.5-2L/j), "
        "surveillance des symptômes. Consulter un médecin si persistance ou aggravation."
    )


def generate_care_plan_sync(summary: str, recommendation: str, treatment: str = "") -> str:
    """
    Génère un plan de soins structuré via MCP.

    Returns:
        Plan de soins texte formaté
    """
    try:
        has_red_flags = "urgence" in summary.lower() or " "  in summary
        result = _call_mcp_tool(
            "generate_interim_care_plan",
            {"clinical_summary": summary, "red_flags": has_red_flags}
        )
        if result and isinstance(result, str):
            # Enrichir avec le traitement médecin
            if treatment:
                result += f"\n\nTRAITEMENT PRESCRIT PAR LE MÉDECIN :\n{treatment}"
            return result
    except Exception as e:
        print(f"  MCP generate_care_plan indisponible : {e}")

    # Fallback local structuré
    return _generate_care_plan_local(summary, recommendation, treatment)


def _generate_care_plan_local(summary: str, recommendation: str, treatment: str) -> str:
    """Génère un plan de soins localement sans MCP."""
    return f"""PLAN DE SOINS PERSONNALISÉ
══════════════════════════

SYNTHÈSE CLINIQUE :
{summary}

RECOMMANDATIONS INTERMÉDIAIRES :
{recommendation}

TRAITEMENT PROPOSÉ PAR LE MÉDECIN :
{treatment if treatment else "Non spécifié"}

SUIVI RECOMMANDÉ :
• Jour 1-2  : Surveillance des symptômes et application du traitement
• Jour 3-5  : Réévaluation si pas d'amélioration nette
• Au-delà   : Consultation médicale systématique obligatoire

  Ce plan est généré par un outil académique.
    Il ne remplace pas l'avis d'un professionnel de santé."""


# ============================================================
# APPEL MCP VIA SUBPROCESS STDIO
# ============================================================

def _call_mcp_tool(tool_name: str, arguments: dict):
    """
    Appelle un outil du serveur MCP via stdio (subprocess).
    Respecte le protocole JSON-RPC MCP.
    """
    # Chemin vers le serveur MCP
    mcp_server_path = os.path.join(
        os.path.dirname(__file__), "../../../../mcp_server/server.py"
    )
    mcp_server_path = os.path.abspath(mcp_server_path)

    if not os.path.exists(mcp_server_path):
        raise FileNotFoundError(f"Serveur MCP non trouvé : {mcp_server_path}")

    # Message JSON-RPC pour appeler l'outil
    request = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {
            "name": tool_name,
            "arguments": arguments
        }
    }

    # Lancer le serveur MCP en subprocess et envoyer la requête
    proc = subprocess.run(
        [sys.executable, mcp_server_path],
        input=json.dumps(request) + "\n",
        capture_output=True,
        text=True,
        timeout=10
    )

    if proc.returncode != 0 or not proc.stdout.strip():
        raise RuntimeError(f"MCP server error: {proc.stderr}")

    # Parser la réponse JSON-RPC
    for line in proc.stdout.strip().split("\n"):
        try:
            response = json.loads(line)
            if "result" in response:
                content = response["result"].get("content", [])
                if content and len(content) > 0:
                    text = content[0].get("text", "")
                    # Essayer de parser en JSON si possible
                    try:
                        return json.loads(text)
                    except json.JSONDecodeError:
                        return text
        except json.JSONDecodeError:
            continue

    raise RuntimeError("Aucune réponse valide du serveur MCP")
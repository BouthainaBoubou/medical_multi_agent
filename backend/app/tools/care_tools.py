from langchain_core.tools import tool
from langchain_core.prompts import ChatPromptTemplate
from backend.app.llm import llm

# ============================================================
# TOOL : RECOMMEND_INTERIM_CARE
# Génère la recommandation intermédiaire prudente
# ============================================================

@tool
def recommend_interim_care(description: str, answers: list) -> str:
    """
    Génère une recommandation intermédiaire prudente basée sur les symptômes.
    Ne donne JAMAIS de diagnostic définitif.

    Args:
        description : Description initiale du patient
        answers     : Les 5 réponses du patient

    Returns:
        Recommandation intermédiaire (repos, hydratation, surveillance, quand consulter)
    """
    prompt = ChatPromptTemplate.from_messages([
        ("system", """Tu es un assistant médical académique.
Génère une recommandation intermédiaire PRUDENTE et GÉNÉRALE.
- Ne donne PAS de diagnostic définitif.
- Reste dans : repos, hydratation, surveillance, automédication prudente.
- Indique TOUJOURS quand consulter un médecin rapidement.
- Termine TOUJOURS par : "Ce système ne remplace pas une consultation médicale."
- Réponds en français, en 3-5 points clairs."""),

        ("human", """Description du patient : {description}

Les {nb} réponses du patient :
{answers}

Génère la recommandation intermédiaire.""")
    ])

    chain = prompt | llm
    response = chain.invoke({
        "description": description,
        "nb": len(answers),
        "answers": "\n".join([f"{i+1}. {a}" for i, a in enumerate(answers)])
    })

    recommendation = response.content.strip()
    print(f" Recommandation générée : {recommendation[:100]}...")
    return recommendation


# ============================================================
# TOOL : GENERATE_CLINICAL_SUMMARY
# Génère la synthèse clinique préliminaire via LLM
# ============================================================

@tool
def generate_clinical_summary(description: str, answers: list) -> str:
    """
    Génère la synthèse clinique préliminaire à partir des symptômes.

    Args:
        description : Description initiale du patient
        answers     : Les 5 réponses du patient

    Returns:
        Synthèse clinique concise (2-3 phrases)
    """
    prompt = ChatPromptTemplate.from_messages([
        ("system", """Tu es un assistant médical académique.
Fais une synthèse clinique préliminaire CONCISE (2-3 phrases maximum).
- Résume les symptômes principaux.
- Mentionne la durée et l'intensité si connues.
- Ne donne PAS de diagnostic définitif.
- Utilise le terme "orientation clinique préliminaire".
- Réponds en français."""),

        ("human", """Description initiale : {description}

Réponses aux 5 questions :
{answers}

Fais la synthèse clinique préliminaire.""")
    ])

    chain = prompt | llm
    response = chain.invoke({
        "description": description,
        "answers": "\n".join([f"{i+1}. {a}" for i, a in enumerate(answers)])
    })

    summary = response.content.strip()
    print(f" Synthèse : {summary[:100]}...")
    return summary
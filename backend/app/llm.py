from langchain_ollama import ChatOllama

# ============================================================
# CONNEXION AU MODÈLE LOCAL via Ollama
# Modèle : qwen2.5:7b  (léger, rapide, bon en français)
# ============================================================

llm = ChatOllama(
    model="qwen2.5:7b",
    temperature=0.2,           # Réponses stables et cohérentes
    base_url="http://localhost:11434",
)

# Test rapide
if __name__ == "__main__":
    response = llm.invoke("Dis bonjour en une phrase en français.")
    print(response.content)
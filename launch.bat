@echo off
chcp 65001 >nul
echo ============================================
echo  MEDIAI - Lancement Complet
echo ============================================
echo.

:: Vérifier si on est dans le bon dossier
if not exist "pyproject.toml" (
    echo  ERREUR: Vous devez etre dans le dossier du projet
    echo  Exemple: cd C:\Users\VotreNom\medical_multi_agent
    pause
    exit /b 1
)

if not exist "backend\app\api.py" (
    echo  ERREUR: Structure du projet incorrecte.
    echo  Le fichier backend\app\api.py est introuvable.
    pause
    exit /b 1
)

if not exist "frontend\app.py" (
    echo  ERREUR: Le fichier frontend\app.py est introuvable.
    pause
    exit /b 1
)

echo [1/3] Verification et installation des dependances...
uv add streamlit requests fastapi uvicorn langchain langgraph >nul 2>&1
echo     OK

echo.
echo [2/3] Demarrage du Backend FastAPI sur le port 8500...
start "MEDIAI - Backend" cmd /k "echo Backend MEDIAI en cours de demarrage... && uv run uvicorn backend.app.api:app --host 0.0.0.0 --port 8500 --reload"

echo     Attente du demarrage du backend (6 secondes)...
timeout /t 6 /nobreak >nul

:: Vérifier que le backend répond
curl -s http://localhost:8500/health >nul 2>&1
if %errorlevel% neq 0 (
    echo.
    echo  AVERTISSEMENT: Le backend ne repond pas encore sur le port 8500.
    echo  Attendez quelques secondes supplementaires avant d'utiliser le frontend.
    echo.
)

echo.
echo [3/3] Demarrage du Frontend Streamlit sur le port 8501...
start "MEDIAI - Frontend" cmd /k "echo Frontend MEDIAI en cours de demarrage... && uv run streamlit run frontend\app.py --server.port 8501 --server.headless false"

echo.
echo ============================================
echo  MEDIAI est lance !
echo ============================================
echo.
echo  Backend API   : http://localhost:8500
echo  Documentation : http://localhost:8500/docs
echo  Frontend      : http://localhost:8501
echo.
echo  Pour arreter : fermez les deux fenetres de commande ouvertes.
echo.
pause
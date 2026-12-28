@echo off
setlocal
cd /d "%~dp0"

echo ==========================================
echo  Lancement de Croq'Volt
echo ==========================================

where python >nul 2>nul
if errorlevel 1 (
    echo [ERREUR] Python est introuvable. Installez Python 3.10+ et cochez "Add Python to PATH".
    pause
    exit /b 1
)

if not exist venv (
    echo [1/3] Creation de l'environnement virtuel ^(premier lancement^)...
    python -m venv venv
    if errorlevel 1 goto erreur
)

call venv\Scripts\activate.bat
if errorlevel 1 goto erreur

echo [2/3] Verification des dependances...
pip install -q -r requirements.txt
if errorlevel 1 (
    echo [ATTENTION] Installation des dependances impossible ^(connexion ?^).
    echo Tentative de lancement avec les paquets deja installes...
)

echo [3/3] Demarrage de l'application...
python lancer.py
if errorlevel 1 goto erreur

exit /b 0

:erreur
echo.
echo [ERREUR] L'application s'est arretee avec une erreur. Voir les messages ci-dessus.
pause
exit /b 1

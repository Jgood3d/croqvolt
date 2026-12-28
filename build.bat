@echo off
setlocal
cd /d "%~dp0"

echo ==========================================
echo  Build Croq'Volt (Windows)
echo ==========================================

where python >nul 2>nul
if errorlevel 1 (
    echo [ERREUR] Python est introuvable. Installez Python 3.10+ et cochez "Add Python to PATH".
    pause
    exit /b 1
)

if not exist venv (
    echo [1/4] Creation de l'environnement virtuel...
    python -m venv venv
    if errorlevel 1 goto erreur
)

echo [2/4] Activation de l'environnement virtuel...
call venv\Scripts\activate.bat
if errorlevel 1 goto erreur

echo [3/4] Installation des dependances...
python -m pip install --upgrade pip
pip install -r requirements-dev.txt
if errorlevel 1 goto erreur

echo [4/4] Compilation avec PyInstaller...
pyinstaller --noconfirm --clean CroqVolt.spec
if errorlevel 1 goto erreur

echo.
echo ==========================================
echo  Build termine avec succes
echo  Executable : dist\CroqVolt\CroqVolt.exe
echo ==========================================
pause
exit /b 0

:erreur
echo.
echo [ERREUR] Le build a echoue. Voir les messages ci-dessus.
pause
exit /b 1

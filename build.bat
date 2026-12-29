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

rem Installateur : seulement si Inno Setup est present sur ce PC.
set "ISCC="
for %%d in ("%ProgramFiles(x86)%\Inno Setup 6" "%ProgramFiles%\Inno Setup 6" "%LocalAppData%\Programs\Inno Setup 6" "%ProgramFiles%\Inno Setup 7" "%ProgramFiles(x86)%\Inno Setup 7" "%LocalAppData%\Programs\Inno Setup 7") do if exist "%%~d\ISCC.exe" set "ISCC=%%~d\ISCC.exe"
if not defined ISCC (
    echo [INFO] Inno Setup introuvable : pas d'installateur. Voir https://jrsoftware.org/isdl.php
    goto fini
)
for /f %%v in ('python -c "import plan_elec.version as v; print(v.VERSION)"') do set "VERSION=%%v"
echo Creation de l'installateur %VERSION% dans dist...
"%ISCC%" /Qp /DAppVersion=%VERSION% packaging\windows\setup.iss
if errorlevel 1 goto erreur

:fini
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

# Compilation et déploiement — Croq'Volt

## 1. Structure du projet

```text
CroqVolt/
├── lancer.py             # point d'entrée de l'application
├── plan_elec/            # code (domaine / rendu / exports / gui) et ressources (logo)
├── exemples/demo_pdf.py  # exemple : génère Dossier_Maison.pdf
├── docs/                 # captures d'écran du README
├── tests/                # tests pytest (même découpage que plan_elec/)
├── requirements.txt      # dépendances d'exécution
├── requirements-dev.txt  # + pyinstaller, pytest
├── CroqVolt.spec   # configuration PyInstaller
├── build.bat             # build Windows en un clic
├── build.sh              # build Linux en un clic
├── LICENSE               # GPL-3.0
├── README.md
├── Architecture.md
└── Build.md
```

## Publier une version (automatique)

1. Changer `VERSION` dans `plan_elec/version.py` (exemple : `1.1.0`), puis commit et push sur `main`.
2. Sur GitHub : **Actions > Publier une version > Run workflow**.
3. GitHub lance les tests, compile pour Windows et Linux, crée l'installateur Windows (Inno Setup, `packaging/windows/setup.iss`), vérifie que chaque logiciel s'ouvre et exporte un PDF et un DXF, puis crée la release `v<version>` en **brouillon** avec les deux fichiers.
4. Dans **Releases**, relire le brouillon et cliquer sur **Publish release**.

Relancer avec le même numéro remplace le brouillon. Une version déjà publiée n'est jamais remplacée : il faut changer le numéro.
Le texte commun des releases est dans `.github/notes-version.md`.

La suite décrit la compilation sur son propre ordinateur.

## 2. Dépendances

- `requirements.txt` : PyQt6, matplotlib, reportlab, ezdxf (exécution).
- `requirements-dev.txt` : inclut le précédent + PyInstaller et pytest.

## 3. Windows

Prérequis : Python 3.10+ (cocher « Add Python to PATH »).

**Méthode rapide** : double-cliquer sur `build.bat`. Il crée le `venv`, installe les dépendances et compile.

**Méthode manuelle** :

```cmd
python -m venv venv
venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements-dev.txt
pyinstaller --noconfirm --clean CroqVolt.spec
```

Résultat : `dist\CroqVolt\CroqVolt.exe`. Si Inno Setup est installé, `build.bat` crée aussi `dist\CroqVolt_Setup-<version>-Windows.exe`.

## 4. Linux (Ubuntu / Mint / Debian)

**Méthode rapide** : `chmod +x build.sh && ./build.sh` (crée le venv, installe les dépendances et compile).

**Méthode manuelle** :

```bash
sudo apt update && sudo apt install -y python3 python3-pip python3-venv
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements-dev.txt
python3 lancer.py                                    # lancement en mode script
pyinstaller --noconfirm --clean CroqVolt.spec  # compilation
./dist/CroqVolt/CroqVolt
```

## 5. Tests

```bash
pytest
```

## 6. Préférences

La taille de la fenêtre et la largeur des panneaux sont mémorisées (`QSettings`) et restaurées au démarrage.

## 7. Taille et vitesse de démarrage

- Mode **`--onedir`** (dossier) : démarre bien plus vite que `--onefile`, qui doit décompresser l'application à chaque lancement. Pour distribuer un seul fichier, zipper `dist\CroqVolt` ou créer un installateur (Inno Setup).
- **UPX désactivé** dans le `.spec` : il ralentit le démarrage et peut corrompre les DLL Qt.
- **Exclusions** dans le `.spec` : tkinter, PyQt5/PySide, backends Matplotlib inutiles, scipy, pandas…
- **Imports différés** : `reportlab` et `ezdxf` ne sont chargés qu'au premier export PDF / DXF.
- Toujours compiler dans un `venv` propre : PyInstaller n'embarque que ce qu'il y trouve.
- **Filtre Qt/Matplotlib** dans le `.spec` (`MOTIFS_INUTILES`) : retire QML, Quick, Qt PDF, traductions, OpenGL logiciel, jeux de données d'exemple. Si l'appli ne démarre plus sur une machine sans GPU, retirer `opengl32sw` et `d3dcompiler` de cette liste.
- Pour voir ce qui pèse : `Get-ChildItem dist\CroqVolt -Recurse -File | Sort-Object Length -Descending | Select-Object -First 25 FullName,@{n='Mo';e={[int]($_.Length/1MB)}}` (PowerShell).

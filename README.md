# Croq'Volt

**Croquez le plan électrique de votre logement, pièce par pièce.**

[![ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/jb3dlaser)
![Licence GPL-3.0](https://img.shields.io/badge/licence-GPL--3.0-blue)
![Windows et Linux](https://img.shields.io/badge/syst%C3%A8mes-Windows%20%7C%20Linux-lightgrey)

Où mettre les prises ? Quels points regrouper sur le même circuit ? Combien de mètres de câble prévoir ? Croq'Volt vous aide à poser tout cela à plat avant d'ouvrir les murs.

Dessinez vos pièces, placez à la souris les prises, les interrupteurs, les points lumineux et les points d'eau, puis assemblez le tout par niveau. Croq'Volt dresse la liste du matériel, estime les longueurs de câble et produit un dossier PDF clair, à garder sous la main ou à montrer à votre électricien.

Que vous construisiez, rénoviez ou vouliez simplement garder une trace de votre installation, le logiciel est gratuit, libre et entièrement en français. Il fonctionne sur votre ordinateur, sans compte à créer.

![Plan d'une pièce dans Croq'Volt](docs/apercu-piece.png)

> [!WARNING]
> **Croq'Volt est une aide au dessin de plans. Il ne se substitue pas aux règles en vigueur de la norme NF C 15-100.**
>
> - Il n'est ni un guide d'application de la norme, ni une attestation de conformité.
> - Ses contrôles sont indicatifs et incomplets : volumes d'eau simplifiés, nombre de points, section et calibre par circuit selon des valeurs usuelles.
> - Il ne vérifie pas, entre autres, le nombre minimal d'équipements par pièce, les puissances, les chutes de tension ni les protections différentielles. **L'absence d'alerte ne garantit pas la conformité.**
> - Avant tous travaux, faites vérifier le plan au regard de la version en vigueur de la norme, par un professionnel qualifié. Vous restez responsable de l'usage des documents produits.
>
> Une installation électrique mal réalisée expose à un risque d'électrocution et d'incendie.

L'avertissement figure aussi dans le logiciel (au démarrage, sous le plan et dans le menu Aide), sur chaque page du PDF et dans le DXF.

## Ce que fait Croq'Volt

### Dessiner

- Pièces rectangulaires avec portes, fenêtres et baies vitrées
- Prises, interrupteurs, va-et-vient, points lumineux, sorties de câble, tableau, arrivées d'alimentation, douches, baignoires et lavabos
- Tout se place et se déplace à la souris, avec accroche aux murs et arrondi à 5 cm (Maj : placement libre, Échap : abandonner)
- Cotations automatiques, hauteurs de pose affichées, étiquettes placées sans se chevaucher
- Annuler et rétablir (Ctrl+Z, Ctrl+Y)

### Voir le logement entier

- Plan d'ensemble : les pièces s'assemblent à la souris, niveau par niveau
- Vue des circuits : nombre de points, disjoncteur, section et longueur de câble jusqu'au tableau

| Plan d'ensemble | Circuits du logement |
|---|---|
| ![Plan d'ensemble](docs/apercu-ensemble.png) | ![Circuits du logement](docs/apercu-circuits.png) |

### Repérer les oublis (à titre indicatif)

- Alerte si un appareil est trop près d'un point d'eau, selon un modèle de volumes simplifié
- Alerte si un circuit dépasse le nombre de points, le calibre ou la section usuels
- Signalement des éléments hors de la pièce ou incohérents avec ses dimensions

### Préparer le chantier

- Liste du matériel et estimation des longueurs de câble par section, marge comprise
- Dossier PDF : matériel, sources d'alimentation et plan de chaque pièce
- Export DXF d'une pièce ou du logement entier, pour un logiciel de CAO
- Projets enregistrés dans un simple fichier JSON

## Télécharger

Les versions prêtes à l'emploi sont sur la page [Releases](https://github.com/Jgood3d/croqvolt/releases/latest), sans Python à installer :

- **Windows** (10 ou 11, 64 bits) : lancez `CroqVolt_Setup-<version>-Windows.exe` et suivez l'installation, sans droits administrateur. Pour mettre à jour, lancez simplement le nouvel installateur. Le logiciel n'est pas signé : si Windows affiche un avertissement, cliquez sur « Informations complémentaires », puis « Exécuter quand même ».
- **Linux** (64 bits, Ubuntu 22.04, Debian 12 ou plus récent) : `tar xzf CroqVolt-<version>-Linux.tar.gz`, puis `./CroqVolt/CroqVolt`.

La suite concerne l'installation depuis les sources.

## Prérequis

- Python 3.10 ou supérieur
- Sur Linux : `python3`, `python3-venv`, `python3-pip` (et dépendances système pour PyQt6 si nécessaire)

```bash
# Debian / Ubuntu / Linux Mint
sudo apt update
sudo apt install -y python3 python3-venv python3-pip
```

## Installation

```bash
git clone https://github.com/Jgood3d/croqvolt.git
cd croqvolt
python3 -m venv venv
source venv/bin/activate          # Windows : venv\Scripts\activate
pip install -r requirements-dev.txt
```

Lancer l’interface :

```bash
python lancer.py          # ou : python -m plan_elec
```

Sous Windows, `run.bat` (double-clic) fait tout : il crée l’environnement virtuel au premier lancement, installe les dépendances de `requirements.txt` puis démarre l’application.

Script de démonstration (génère un PDF d’exemple) :

```bash
python exemples/demo_pdf.py
```

## Publier une version

GitHub compile les versions Windows et Linux : changez le numéro dans `plan_elec/version.py`, envoyez, puis lancez **Actions > Publier une version > Run workflow**. Détails dans [Build.md](Build.md).

## Compilation (exécutable autonome)

### Linux

```bash
chmod +x build.sh
./build.sh
# ou manuellement :
# source venv/bin/activate
# pyinstaller --noconfirm --clean CroqVolt.spec
```

Résultat : `dist/CroqVolt/CroqVolt`

### Windows

Double-cliquer sur `build.bat` (crée le venv, installe les dépendances et compile).

Résultat : `dist\CroqVolt\CroqVolt.exe`, plus l'installateur `dist\CroqVolt_Setup-<version>-Windows.exe` si [Inno Setup](https://jrsoftware.org/isdl.php) est installé.

Voir [Build.md](Build.md) pour les détails (taille, optimisations, exclusions Qt/Matplotlib…).

## Tests

```bash
pytest
```

## Structure

| Dossier / fichier | Rôle |
|---|---|
| `lancer.py` | Point d’entrée (aussi : `python -m plan_elec`) |
| `plan_elec/domaine/` | Cœur métier sans dépendance graphique : catalogue des types, entités, validation, règles d’eau, matériel et câblage, JSON, historique |
| `plan_elec/rendu/` | Tracé Matplotlib : plan, éléments, symboles, cotations |
| `plan_elec/exports/` | Dossier PDF (ReportLab) et DXF (ezdxf) |
| `plan_elec/gui/` | Interface PyQt6 : fenêtre, onglets de saisie, panneau du plan, actions de fichier |
| `plan_elec/ressources/` | Icône et image du bouton « Buy me a coffee » |
| `packaging/windows/` | Installateur Windows (Inno Setup) |
| `plan_elec/version.py` | Numéro de version |
| `plan_elec/avertissement.py` | Texte d’avertissement (interface, PDF, DXF) |
| `exemples/` | Script de démonstration |
| `docs/` | Captures d'écran de ce README |
| `tests/` | Tests pytest, même découpage que le code |
| `CroqVolt.spec`, `build.*` | Compilation PyInstaller |

Documentation d’architecture : [Architecture.md](Architecture.md)

## Soutenir le projet

Si le logiciel vous est utile et que vous voulez soutenir son développement, vous pouvez [offrir un café](https://ko-fi.com/jb3dlaser). Merci ! Le même lien est dans le logiciel : bouton en haut à droite et menu Aide.

Du même auteur : [Laser Studio Pro](https://github.com/Jgood3d/laser-studio-pro), pilotage de graveur et découpeuse laser GRBL.

## Licence

Croq'Volt est un logiciel libre, distribué selon les termes de la [GNU General Public License](LICENSE), version 3 ou (au choix) toute version ultérieure (GPL-3.0-or-later). Il est distribué dans l'espoir d'être utile, mais SANS AUCUNE GARANTIE.

## Auteur

Julien ([@Jgood3d](https://github.com/Jgood3d))

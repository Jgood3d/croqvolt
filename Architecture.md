# Architecture — Croq'Volt

Application de bureau (Python / PyQt6) pour dessiner le plan électrique d'un logement pièce par pièce, contrôler de façon simplifiée les volumes des salles d'eau, estimer le matériel et exporter un dossier PDF ou un DXF.

> **Portée.** Outil d'aide au dessin de plans, pas un guide de la norme NF C 15-100 : voir `plan_elec/avertissement.py` (texte unique repris par l'interface, le PDF et le DXF).

> État documenté : paquet `plan_elec` de 4 sous-paquets (~4500 lignes), 280 tests pytest.

---

## 1. Vue d'ensemble

```mermaid
flowchart TD
    LANCER["lancer.py / python -m plan_elec"]
    GUI["gui/<br/>Interface PyQt6"]
    EXP["exports/<br/>PDF (ReportLab) + DXF (ezdxf)"]
    REND["rendu/<br/>Tracé Matplotlib + cotations"]
    DOM["domaine/<br/>Entités, validation, règles, JSON, historique"]
    DEMO["exemples/demo_pdf.py"]

    LANCER --> GUI
    GUI --> DOM
    GUI --> REND
    GUI -. "import différé" .-> EXP
    EXP --> DOM
    EXP --> REND
    REND --> DOM
    DEMO --> DOM
    DEMO --> EXP
```

Règle de dépendance : on ne remonte jamais. `domaine` n'importe rien d'autre (ni Qt, ni Matplotlib : un test le vérifie), `rendu` ne dépend que de `domaine`, `exports` de `domaine` et `rendu`, `gui` de tous. Le dessin est fait avec Matplotlib, aussi bien dans la fenêtre (canvas Qt) que dans le PDF (image PNG en mémoire).

## 2. Arborescence

| Chemin | Rôle |
|---|---|
| `lancer.py` | Point d'entrée (PyInstaller) ; `python -m plan_elec` fait de même |
| `run.bat` | Lancement Windows en un clic : venv au premier lancement, dépendances, puis `lancer.py` |
| `plan_elec/version.py` | Numéro de version (titre de la fenêtre, nom des fichiers publiés) |
| `plan_elec/verification.py` | `CroqVolt --verifier journal.txt` : contrôle du logiciel compilé |
| `.github/workflows/version.yml` | Tests, compilation Windows et Linux, release en brouillon |
| `plan_elec/avertissement.py` | Textes d'avertissement (interface, PDF, DXF) |
| **`plan_elec/domaine/`** | **Cœur métier, sans dépendance graphique** |
| `catalogue.py` | Types d'appareils, de points d'eau et d'ouvertures : libellé, hauteur, symbole, règles. **Seul fichier à modifier pour ajouter un type** (sauf nouveau symbole : `rendu/symboles.py`) |
| `entites.py` | Dataclasses (`Piece`, `PointElectrique`, `PointEau`, `Ouverture`, `ProjetLogement`) et constantes (murs, sources ; les listes de types viennent du catalogue) |
| `placement.py` | Accroche aux murs et arrondi des positions visées à la souris |
| `pieces.py` | Ajout, duplication et déplacement de pièces |
| `validation.py` | `ErreurSaisie`, `lire_nombre`, `valider_*`, `verifier_coherence` |
| `regles_eau.py` | Rayons de volumes et contrôle simplifié des volumes d'eau |
| `assemblage.py` | Plan d'ensemble : niveaux, accroche entre pièces, chevauchements, murs percés aux ouvertures |
| `circuits.py` | Bilan des circuits du logement : points, usage, calibre, section, longueur de câble, alertes |
| `materiel.py` | Nomenclature, ordre de câblage, estimation de longueur de câble |
| `persistance.py` | Sauvegarde / chargement JSON |
| `historique.py` | Pile annuler / rétablir par instantanés |
| **`plan_elec/rendu/`** | **Tracé Matplotlib** |
| `plan.py` | `dessiner_sur_axe` (GUI et PDF), `dessiner_piece` (PNG) |
| `elements.py` | Orientation, ouvertures, volumes d'eau, liaisons de circuits |
| `symboles.py` | Symboles de l'appareillage (prise, interrupteur, point lumineux, arrivée, tableau) ; renvoient l'étiquette à placer |
| `etiquettes.py` | Placement automatique des étiquettes (évite cotations, textes, symboles, murs et autres étiquettes) et pointillé noir optionnel vers l'élément |
| `ensemble.py` | Plan d'ensemble d'un niveau (GUI et PDF) |
| `cotations.py` | Lignes de cote automatiques |
| **`plan_elec/exports/`** | **Fichiers produits** |
| `pdf.py` | Dossier PDF : nomenclature globale + une page par pièce, avertissement en encadré et en pied de page |
| `dxf.py` | DXF R2010 |
| **`plan_elec/gui/`** | **Interface PyQt6** |
| `fenetre.py` | `FenetrePrincipale` : agencement, menus, historique, liste des pièces |
| `onglet_base.py` | `OngletBase` (contrat commun) et `OngletElements` (liste, sélection, ajout et déplacement d'éléments) |
| `souris.py` | Gestes sur le plan : sélectionner, déplacer, placer ; aperçu par-dessus l'image du plan |
| `onglet_dimensions.py`, `onglet_ouvertures.py`, `onglet_electricite.py`, `onglet_eau.py` | Un onglet = un formulaire + sa liste + ses actions |
| `panneau_plan.py` | Canvas Matplotlib, zoom molette, cotations, statut, avertissement |
| `toile.py` | `Toile` : canvas Matplotlib, zoom, marges et aperçu, base des deux plans |
| `panneau_ensemble.py` | Onglet « Plan d'ensemble » : pièces d'un niveau à glisser |
| `panneau_circuits.py` | Onglet « Circuits du logement » : réglages, longueurs, alertes |
| `actions.py` | Actions du menu Fichier : projet JSON, exports PDF et DXF |
| `soutien.py` | Adresse Ko-fi (`URL_KOFI`) et `BoutonCafe`, à droite de la barre de menus ; aussi menu Aide |
| **`plan_elec/ressources/`** | Icône et image du bouton « Buy me a coffee » (embarquées par le `.spec`) |
| `packaging/windows/` | `setup.iss` (Inno Setup) et `avertissement.txt`, copie de `avertissement.py` affichée à l'installation (un test compare les deux) |
| `exemples/demo_pdf.py` | Construit deux pièces et génère un PDF |
| `tests/` | Mêmes sous-dossiers que le code : `domaine/`, `rendu/`, `exports/`, `gui/` |
| `CroqVolt.spec`, `build.bat`, `build.sh`, `Build.md` | Compilation PyInstaller (voir §7) |
| `requirements.txt` / `requirements-dev.txt` | Exécution (PyQt6, matplotlib, reportlab, ezdxf) / + pyinstaller, pytest |

## 3. Domaine (`plan_elec/domaine/`)

```
ProjetLogement
 ├─ nom : str
 ├─ circuits : dict[str, ReglageCircuit]   usage, calibre, section, liaison (vide = automatique)
 ├─ marge_cable (10 % par défaut), hauteur_etage (2,8 m par défaut)
 └─ pieces : list[Piece]
      ├─ nom, largeur (axe X), longueur (axe Y), hauteur_plafond (2,5 par défaut) — en mètres
      ├─ niveau (0 = rez-de-chaussée), origine (coin sud-ouest dans le logement, None = à placer)
      ├─ ouvertures : list[Ouverture]     type, mur, position, largeur
      ├─ electricite : list[PointElectrique]
      │                 type, position (x, y), label, hauteur, circuit_id, est_arrivee, provenance
      └─ eau : list[PointEau]             type, position (x, y), label
```

Conventions :
- Repère de la pièce : origine en bas à gauche, X vers l'est, Y vers le nord. Mur **sud** = `y = 0`, **nord** = `y = longueur`, **ouest** = `x = 0`, **est** = `x = largeur`.
- `Ouverture.position` = distance depuis le coin (ouest ou sud) le long du mur ; `largeur` = taille de l'ouverture.
- Les listes de types valides (`TYPES_ELEC`, `TYPES_EAU`, `TYPES_OUVERTURE`, `MURS`, `PROVENANCES`) sont définies une seule fois (`catalogue.py` pour les types, `entites.py` pour le reste) et reprises par l'interface, le dessin et les règles. Les clés des types sont écrites dans les fichiers JSON : ne pas les renommer.

Les entités sont des données pures ; les règles sont des fonctions qui prennent une `Piece` :

| Fonction | Module | Rôle |
|---|---|---|
| `verifier_volumes(piece)` | `regles_eau` | Pour chaque point d'eau, un rayon de volume 1 (douche 1,2 m / baignoire 0,9 m ; un lavabo n'en crée pas) et de volume 2 (+0,6 m), via `rayons_volumes()` (aussi utilisé par le dessin). Tout appareillage dans le volume 1 est signalé, tableau compris ; prises, interrupteurs et tableau le sont aussi dans le volume 2 (`interdit_volume2` du catalogue). Un point posé à plus de 2,25 m est hors volumes. Modèle **circulaire et simplifié** (voir §8). |
| `calculer_nomenclature(piece)` | `materiel` | Décompte par type de point électrique |
| `lister_arrivees(projet)` | `materiel` | Arrivées d'alimentation de tout le projet (pour le tableau des sources du PDF) |
| `ordonner_circuit()` / `circuits_ordonnes(piece)` | `materiel` | Ordre de câblage : départ à l'arrivée d'alimentation (sinon premier point saisi), puis plus proche voisin (Manhattan). Indépendant de l'ordre de saisie ; le dessin des liaisons utilise le même ordre. |
| `estimer_longueur_cables(piece)` | `materiel` | Par segment : distance Manhattan + `(H − h1) + (H − h2)` (H = hauteur sous plafond, h = hauteur de pose ; cheminement supposé au plafond, sans chutes ni raccordements). Indicatif. |
| `bilan_circuits(projet)` | `circuits` | Un `BilanCircuit` par nom de circuit, toutes pièces confondues. Limites dans `USAGES_CIRCUIT` et `CALIBRE_MAX_SECTION` (`catalogue.py`), relevées dans le tableau 10-1F publié par Nexans et les guides Legrand. Longueur = (trajets dans les pièces + liaison) × marge ; la liaison part du tableau et va de pièce en pièce, la plus proche d'abord ; elle est calculée si ces pièces sont placées dans le plan d'ensemble (ou si tout est dans la pièce du tableau), sinon saisie. |
| `verifier_coherence(piece)` | `validation` | Éléments hors de la pièce, hauteur supérieure au plafond, ouverture plus large que le mur |

Validation : `lire_nombre()` (virgule décimale acceptée, refuse vide / NaN / infini), `valider_dimensions()` (0,5–50 m ; plafond 1,8–6 m), `valider_position()`, `valider_hauteur()`, `valider_ouverture()` ; toutes lèvent `ErreurSaisie` avec un message destiné à l'utilisateur.

Persistance : `sauvegarder_json(projet, chemin)` (via `asdict`) et `charger_json(chemin)` (reconstruction champ par champ ; un fichier invalide, un type inconnu ou une position non numérique lève `ErreurSaisie`, un ancien fichier sans `hauteur_plafond` reste lisible).

Historique : `Historique` empile des copies profondes d'un état quelconque ; l'appelant enregistre avant chaque modification.

## 4. Rendu et exports

`rendu/` — fonctions de tracé qui prennent un `ax` Matplotlib et une `Piece` :

| Fonction | Module | Dessine |
|---|---|---|
| `tracer_orientation_murs` | `elements` | Libellés NORD/SUD/EST/OUEST et flèche « N » |
| `tracer_ouvertures` | `elements` | Brèche dans le mur + trait de fenêtre ou arc de débattement de porte |
| `tracer_volumes_eau` | `elements` | Cercles de volume 1 (rouge) et 2 (orange) autour des points d'eau |
| `tracer_liaisons_circuits` | `elements` | Traits pointillés reliant les points d'un circuit, dans l'ordre de câblage |
| `tracer_appareillage` | `symboles` | Symbole d'un point ; disque rouge translucide s'il est signalé ; renvoie son `Etiquette` (avec hauteur de pose pour prises, interrupteurs et va-et-vient) |
| `placer_etiquettes(ax, etiquettes, reperes, interieur)` | `etiquettes` | Choisit pour chaque étiquette la position la moins chevauchante parmi 20 candidates (mesure des textes en mètres) ; `reperes` ajoute le pointillé noir fin |
| `dessiner_sur_axe(ax, piece, avec_cotes, reperes)` | `plan` | Pièce complète sur un axe (GUI et PDF) avec axes X (est) et Y (nord) gradués en mètres depuis le coin sud-ouest ; retourne les anomalies ; cotations si demandé |
| `dessiner_piece(piece, sortie, avec_cotes, reperes)` | `plan` | `dessiner_sur_axe` en PNG 300 dpi (chemin ou `BytesIO`), figure de 7,2 po de large à la hauteur adaptée aux proportions de la pièce |

Symboles : prise = demi-cercle + traits ; interrupteur = cercle + trait ; point lumineux = cercle barré ; arrivée = carré rouge avec étoile.

`exports/dxf.py` : DXF R2010 en mètres, une pièce ou le logement (niveaux côte à côte) ; calques `MURS`, `OUVERTURES`, `ELEC`, `EAU`, `VOLUMES_EAU`, `CIRCUITS`, `TEXTES`, `NOTES` ; un bloc par symbole. `exports/pdf.py` : voir §6.

## 5. Interface (`plan_elec/gui/`)

`FenetrePrincipale(QMainWindow)` — trois zones dans un `QSplitter` :

1. **Gauche** : liste des pièces, ajout de pièce, Annuler / Rétablir, nom du projet, duplication, suppression, ordre des pièces.
2. **Centre** : 4 onglets (`OngletDimensions`, `OngletOuvertures`, `OngletElectricite`, `OngletEau`), dérivés de `OngletBase` ou, pour les trois derniers, de `OngletElements`.
3. **Droite** : `PanneauPlan` — canvas Matplotlib (`FigureCanvasQTAgg` + barre de navigation + zoom molette), case « Afficher les cotations », bandeau de statut, rappel permanent de l'avertissement.

État : `fenetre.projet`, `fenetre.piece_active` (référence vers l'une de ses pièces) et `fenetre.chemin_projet` (None si jamais enregistré). `est_modifie` compare le projet à sa dernière version enregistrée. Contrat entre la fenêtre et un onglet :
- l'onglet lit `fenetre.piece_active` et valide sa saisie (`ErreurSaisie` → boîte de dialogue, rien n'est modifié) ;
- il appelle `fenetre.enregistrer()` juste avant de modifier le modèle (instantané pour l'historique), puis `fenetre.piece_modifiee()` (redessin et statut) ;
- `rafraichir()` recharge ses champs et sa liste depuis la pièce active (appelé au changement de pièce, à l'annulation, au chargement).

Annuler / Rétablir : menu Édition (Ctrl+Z, Ctrl+Y / Ctrl+Maj+Z) et boutons ; ouvrir ou créer un projet vide l'historique, après une question si le projet courant est modifié. Avertissement : fenêtre au démarrage (masquable via `QSettings`), menu Aide > Avertissement. Préférences : `QSettings("CroqVolt", "CroqVolt")` (géométrie, splitter, avertissement masqué).

## 6. Flux principaux

**Édition** — saisie dans un onglet → validation → `enregistrer()` → mutation de `piece_active` → rafraîchissement de la liste → `piece_modifiee()` (efface l'axe, retrace tout, met à jour le statut).

**Souris** — `Souris` demande à l'onglet `viser()` (emplacement après accroche, sert aussi à l'aperçu), puis `deplacer()` au relâchement ou `placer()` au clic : même chemin `enregistrer()` → mutation → `piece_modifiee()`, donc une étape d'historique par geste. Le zoom est gardé tant que la pièce et ses dimensions ne changent pas.

**Génération du PDF** — `actions.generer_pdf` → choix du fichier → `generer_dossier_pdf(projet, "Dossier_Elec_<nom>.pdf")` :
1. page 1 : avertissement encadré, tableau de nomenclature agrégée + longueur de câble estimée, tableau des arrivées d'alimentation (pièce, circuit, libellé, source, position, hauteur) ;
2. pour chaque pièce : anomalies détectées, `dessiner_piece()` en mémoire (cotations, repères pointillés selon `reperes`), image agrandie à la zone utile (515 pt de large max, proportions gardées, marges de page de 40 pt) ;
3. rappel de l'avertissement et numéro de page en pied de chaque page ;
4. ouverture du PDF avec le lecteur système (`startfile` / `open` / `xdg-open`).

**Export DXF** — `actions.exporter_dxf` → boîte de dialogue → `exporter_dxf_piece(piece_active, fichier)`.

**Sauvegarde / chargement** — JSON UTF-8 indenté, une seule pièce active affichée à la fois.

## 7. Packaging

PyInstaller en mode `--onedir --windowed` à partir de `lancer.py` (`pathex=['.']`, voir `Build.md`). Un seul fichier `.spec` ; `build.bat` / `build.sh` automatisent le build. Seule donnée embarquée : `plan_elec/ressources/`.

## 8. Points d'attention connus

Restent à traiter :
- Les limites des circuits viennent de documents de fabricants, à faire valider ; puissances, chutes de tension et différentiels ne sont pas contrôlés.
- Le modèle de volumes (cercles) est une approximation de la NF C 15-100 à faire valider.
- L'estimation de câble suppose un cheminement au plafond et un plus-proche-voisin (pas le trajet optimal).
- Les tests de `gui/` utilisent de vrais widgets PyQt6 sans affichage ; les boîtes de choix de fichier y sont simulées. L'export DXF n'est testé que si `ezdxf` est installé.

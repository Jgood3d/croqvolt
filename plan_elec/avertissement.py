"""Textes d'avertissement affichés par l'interface, le PDF et le DXF."""

TITRE = "Avertissement : outil d'aide à la réalisation de plans"

TEXTE_COURT = (
    "Outil d'aide au dessin de plans électriques : il ne se substitue pas aux règles "
    "en vigueur de la norme NF C 15-100. Contrôles indicatifs, à faire valider "
    "par un professionnel qualifié."
)

PARAGRAPHES = (
    "Ce logiciel est un outil d'aide à la réalisation de plans électriques "
    "dont le dessin s'inspire de la norme NF C 15-100. Il n'est pas un guide "
    "d'application de cette norme et ne se substitue ni à son texte ni aux règles "
    "en vigueur, pas plus qu'il ne remplace les règles de l'art ou l'avis d'un "
    "professionnel qualifié (électricien, bureau d'études).",
    "Les contrôles proposés sont indicatifs et non exhaustifs : volumes des salles "
    "d'eau selon un modèle circulaire simplifié, nombre de points, section et calibre "
    "par circuit selon des valeurs usuelles, estimation approximative de longueur de "
    "câble. Le logiciel ne vérifie pas, entre autres, le nombre minimal d'équipements "
    "par pièce, les puissances, les chutes de tension, les protections différentielles "
    "et la répartition des circuits. L'absence d'alerte ne garantit donc pas la conformité de l'installation.",
    "Avant toute réalisation, l'utilisateur doit vérifier son plan au regard de la "
    "version en vigueur de la norme et reste responsable de l'usage des documents "
    "produits.",
)

TEXTE_LONG = "\n\n".join(PARAGRAPHES)

# Note courte inscrite dans les exports DXF
TEXTE_DXF = "Plan d'aide - non valide NF C 15-100 - a verifier par un professionnel"

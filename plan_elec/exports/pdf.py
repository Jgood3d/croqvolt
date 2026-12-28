from io import BytesIO
from xml.sax.saxutils import escape  # Paragraph lit du balisage : « < » et « & » à protéger

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import (
    CondPageBreak,
    Image,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)
from ..avertissement import PARAGRAPHES, TEXTE_COURT, TITRE
from ..domaine import (
    ProjetLogement,
    bilan_circuits,
    cable_par_section,
    calculer_nomenclature,
    format_nombre,
    libelle_niveau,
    pieces_placees,
    libelle,
    lister_arrivees,
    remarques,
    verifier_volumes,
)
from ..rendu import dessiner_ensemble_png, dessiner_piece

LARGEUR_IMAGE_MAX = 515  # pt : largeur utile d'une page A4 avec marges de 40 pt


def _pied_de_page(canvas, doc):
    """Rappel de l'avertissement et numéro de page sur chaque page."""
    canvas.saveState()
    canvas.setFont("Helvetica", 7)
    canvas.setFillColor(colors.HexColor("#555555"))
    largeur, _ = A4
    # Découpe sur deux lignes pour tenir dans la largeur utile
    milieu = TEXTE_COURT.index("Contrôles")
    canvas.drawCentredString(largeur / 2, 28, TEXTE_COURT[:milieu].strip())
    canvas.drawCentredString(largeur / 2, 19, TEXTE_COURT[milieu:].strip())
    canvas.drawRightString(largeur - 40, 19, f"p. {doc.page}")
    canvas.restoreState()


def _image(buf: BytesIO, hauteur_max: float) -> Image:
    """PNG 300 dpi agrandi au maximum de la zone utile (A4 : 515 pt de large), proportions gardées."""
    buf.seek(0)
    w_px, h_px = ImageReader(buf).getSize()
    buf.seek(0)
    w_nat, h_nat = w_px / 300 * 72, h_px / 300 * 72
    echelle = min(LARGEUR_IMAGE_MAX / w_nat, hauteur_max / h_nat)
    return Image(buf, width=w_nat * echelle, height=h_nat * echelle)


def _circuits(projet: ProjetLogement, bilans, styles):
    """Tableau des circuits du logement, alertes et remarques."""
    notes = remarques(projet, bilans)
    # Page suivante si la section ne tient pas en entier (sauf si elle dépasse une page).
    hauteur = 90 + 24 * len(bilans) + 14 * (len(notes) + sum(len(b.alertes) for b in bilans))
    elements = [CondPageBreak(min(hauteur, 700)), Paragraph("<b>3. Circuits du logement</b>", styles["Heading2"])]
    if not bilans:
        return elements + [Paragraph("Aucun circuit saisi.", styles["Normal"])]
    petit = ParagraphStyle("cellule", parent=styles["Normal"], fontSize=8, leading=9.5)
    lignes = [["Circuit", "Usage", "Points", "Disj.", "Section", "Pièces", "Câble (m)"]]
    for b in bilans:
        maxi = f" / {b.usage.points_max}" if b.usage.points_max is not None else ""
        lignes.append([
            Paragraph(escape(b.id), petit),
            Paragraph(escape(b.usage.libelle), petit),
            f"{b.nb_points}{maxi}",
            f"{b.calibre} A",
            f"{format_nombre(b.section)} mm²",
            Paragraph(escape(", ".join(b.pieces)), petit),
            ("" if b.liaison is not None else "min. ") + f"{b.longueur_totale:.0f}",
        ])
    style = [
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2c3e50")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]
    style += [
        ("BACKGROUND", (0, i), (-1, i), colors.HexColor("#fde7e5"))
        for i, b in enumerate(bilans, start=1) if b.alertes
    ]
    table = Table(lignes, colWidths=[50, 125, 45, 35, 50, 145, 55], repeatRows=1)
    table.setStyle(TableStyle(style))
    elements += [table, Spacer(1, 6)]
    for b in bilans:
        for alerte in b.alertes:
            elements.append(Paragraph(
                f"<font color='red'><b>{escape(b.id)}</b> : {escape(alerte)}</font>", styles["Normal"]
            ))
    for note in notes:
        elements.append(Paragraph(escape(note), styles["Normal"]))
    elements.append(Paragraph(
        "<i>Contrôle indicatif du nombre de points, de la section et du calibre ; ne vérifie ni"
        " les puissances, ni les chutes de tension, ni les différentiels.</i>", styles["Normal"],
    ))
    return elements


def generer_dossier_pdf(projet: ProjetLogement, chemin_pdf: str, reperes: bool = True):
    """Génère le dossier PDF. `reperes` relie chaque étiquette à son élément (pointillé)."""
    doc = SimpleDocTemplate(
        chemin_pdf, pagesize=A4,
        leftMargin=40, rightMargin=40, topMargin=40, bottomMargin=45,
    )
    story = []
    styles = getSampleStyleSheet()

    # Titre principal
    story.append(
        Paragraph(
            "<b>Dossier d'aide au plan électrique (réf. NF C 15-100)</b>", styles["Title"]
        )
    )
    story.append(
        Paragraph(f"Projet : <b>{escape(projet.nom)}</b>", styles["Heading2"])
    )
    story.append(Spacer(1, 10))

    # Avertissement (encadré)
    cadre = [Paragraph(f"<b>{TITRE}</b>", styles["Normal"])] + [
        Paragraph(p, styles["BodyText"]) for p in PARAGRAPHES
    ]
    boite = Table([[cadre]], colWidths=[450])
    boite.setStyle(
        TableStyle(
            [
                ("BOX", (0, 0), (-1, -1), 1, colors.HexColor("#c0392b")),
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#fdf2f0")),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    story.append(boite)
    story.append(Spacer(1, 15))

    # --- PAGE 1: RÉCAPITULATIF MATÉRIEL (BOM) ---
    story.append(
        Paragraph(
            "<b>1. Nomenclature Global du Matériel (BOM)</b>", styles["Heading2"]
        )
    )

    total_mat = {}

    for p in projet.pieces:
        for k, v in calculer_nomenclature(p).items():
            total_mat[k] = total_mat.get(k, 0) + v

    data_table = [["Désignation Matériel", "Quantité Totale"]]
    for mat, qty in total_mat.items():
        data_table.append([libelle(mat), str(qty)])

    bilans = bilan_circuits(projet)
    for section, metres in cable_par_section(bilans).items():
        data_table.append([f"Câble {format_nombre(section)} mm² (estimation)", f"~ {metres:.0f} m"])

    t = Table(data_table, colWidths=[250, 150])
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2c3e50")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("GRID", (0, 0), (-1, -1), 1, colors.grey),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(t)
    story.append(Spacer(1, 6))
    story.append(
        Paragraph(
            "<i>Nomenclature : points saisis uniquement. Câble : estimation avec"
            " cheminement supposé au plafond, marge de"
            f" {format_nombre(projet.marge_cable)}\u00a0% comprise ; détail au paragraphe 3.</i>",
            styles["Normal"],
        )
    )
    story.append(Spacer(1, 20))

    # --- ARRIVÉES D'ALIMENTATION ---
    story.append(
        Paragraph("<b>2. Arrivées d'alimentation et source</b>", styles["Heading2"])
    )
    arrivees = lister_arrivees(projet)
    if arrivees:
        lignes = [["Pièce", "Circuit", "Libellé", "Source", "Position (x ; y) m", "Hauteur (m)"]]
        for piece, el in arrivees:
            lignes.append(
                [
                    piece.nom,
                    el.circuit_id or "-",
                    el.label or "-",
                    el.provenance or "non précisée",
                    f"{el.position[0]:g} ; {el.position[1]:g}",
                    f"{el.hauteur:g}",
                ]
            )
        ta = Table(lignes, colWidths=[75, 45, 85, 95, 95, 55], repeatRows=1)
        ta.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2c3e50")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        story.append(ta)
    else:
        story.append(
            Paragraph("Aucune arrivée d'alimentation saisie.", styles["Normal"])
        )
    story.append(Spacer(1, 20))
    story.extend(_circuits(projet, bilans, styles))

    # Page break pour les plans
    story.append(PageBreak())

    # --- PLAN D'ENSEMBLE ---
    if len(pieces_placees(projet)) > 1:
        absentes = [p.nom for p in projet.pieces if p.origine is None]
        for niveau in sorted({p.niveau for p, _ in pieces_placees(projet)}):
            story.append(Paragraph(f"<b>Plan d'ensemble : {libelle_niveau(niveau)}</b>", styles["Heading2"]))
            if absentes:
                story.append(Paragraph(
                    f"Pièces non placées, absentes de ce plan : {escape(', '.join(absentes))}", styles["Normal"]
                ))
            buf = BytesIO()
            dessiner_ensemble_png(projet, niveau, buf)
            story.append(_image(buf, 600))
            story.append(PageBreak())

    # --- PAGES PIÈCES ---
    for p in projet.pieces:
        story.append(Paragraph(f"<b>Pièce : {escape(p.nom)}</b>", styles["Heading2"]))

        # Rapport d'anomalies
        anomalies = verifier_volumes(p)
        if anomalies:
            story.append(
                Paragraph(
                    f"<font color='red'><b>Anomalies détectées par le contrôle"
                    " simplifié des volumes :</b></font>",
                    styles["Normal"],
                )
            )
            for el, txt in anomalies:
                story.append(
                    Paragraph(
                        f"- <b>{escape(el.label or libelle(el.type))}</b> ({el.position}) :"
                        f" {txt}",
                        styles["Normal"],
                    )
                )
            story.append(Spacer(1, 10))

        buf = BytesIO()
        dessiner_piece(p, buf, avec_cotes=True, reperes=reperes)
        story.append(_image(buf, max(300, 650 - 15 * len(anomalies))))
        story.append(PageBreak())

    doc.build(story, onFirstPage=_pied_de_page, onLaterPages=_pied_de_page)
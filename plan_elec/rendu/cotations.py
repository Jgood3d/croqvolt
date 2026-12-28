def tracer_ligne_cote(
    ax,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    texte: str,
    offset: float = 0.15,
    vertical: bool = False,
    couleur: str = "#333333",
):
    """Trace une ligne de cote avec lignes d'attache et texte."""
    if vertical:
        x_cote = x1 + offset
        ax.annotate(
            "",
            xy=(x_cote, y1),
            xytext=(x_cote, y2),
            arrowprops=dict(
                arrowstyle="<->", color=couleur, lw=1, mutation_scale=8
            ),
        )
        ax.plot([x1, x_cote + 0.05], [y1, y1], color=couleur, lw=0.5, ls=":")
        ax.plot([x2, x_cote + 0.05], [y2, y2], color=couleur, lw=0.5, ls=":")
        y_milieu = (y1 + y2) / 2
        ax.text(
            x_cote + 0.05,
            y_milieu,
            texte,
            color=couleur,
            fontsize=7,
            va="center",
            ha="left",
            rotation=90,
            weight="bold",
            bbox=dict(
                boxstyle="square,pad=0.1", fc="white", ec="none", alpha=0.8
            ),
        )
    else:
        y_cote = y1 + offset
        ax.annotate(
            "",
            xy=(x1, y_cote),
            xytext=(x2, y_cote),
            arrowprops=dict(
                arrowstyle="<->", color=couleur, lw=1, mutation_scale=8
            ),
        )
        ax.plot([x1, x1], [y1, y_cote + 0.05], color=couleur, lw=0.5, ls=":")
        ax.plot([x2, x2], [y2, y_cote + 0.05], color=couleur, lw=0.5, ls=":")
        x_milieu = (x1 + x2) / 2
        ax.text(
            x_milieu,
            y_cote + 0.03,
            texte,
            color=couleur,
            fontsize=7,
            ha="center",
            va="bottom",
            weight="bold",
            bbox=dict(
                boxstyle="square,pad=0.1", fc="white", ec="none", alpha=0.8
            ),
        )


def ajouter_cotations_piece(ax, piece):
    """Ajoute les cotations automatiques globales, ouvertures et réseaux."""
    nb_textes_avant = len(ax.texts)

    # 1. Cotations globales
    tracer_ligne_cote(
        ax,
        0,
        -0.2,
        piece.largeur,
        -0.2,
        f"{piece.largeur:.2f} m",
        offset=-0.35,
        vertical=False,
    )
    tracer_ligne_cote(
        ax,
        -0.2,
        0,
        -0.2,
        piece.longueur,
        f"{piece.longueur:.2f} m",
        offset=-0.35,
        vertical=True,
    )

    # 2. Cotations des ouvertures
    for ouv in getattr(piece, "ouvertures", []):
        p, l = ouv.position, ouv.largeur
        if ouv.mur == "sud":
            if p > 0:
                tracer_ligne_cote(
                    ax, 0, 0, p, 0, f"{p:.2f} m", offset=-0.15, vertical=False
                )
            tracer_ligne_cote(
                ax,
                p,
                0,
                p + l,
                0,
                f"L={l:.2f} m",
                offset=-0.15,
                vertical=False,
                couleur="blue",
            )

        elif ouv.mur == "nord":
            if p > 0:
                tracer_ligne_cote(
                    ax,
                    0,
                    piece.longueur,
                    p,
                    piece.longueur,
                    f"{p:.2f} m",
                    offset=0.15,
                    vertical=False,
                )
            tracer_ligne_cote(
                ax,
                p,
                piece.longueur,
                p + l,
                piece.longueur,
                f"L={l:.2f} m",
                offset=0.15,
                vertical=False,
                couleur="blue",
            )

        elif ouv.mur == "ouest":
            if p > 0:
                tracer_ligne_cote(
                    ax, 0, 0, 0, p, f"{p:.2f} m", offset=-0.15, vertical=True
                )
            tracer_ligne_cote(
                ax,
                0,
                p,
                0,
                p + l,
                f"L={l:.2f} m",
                offset=-0.15,
                vertical=True,
                couleur="blue",
            )

        elif ouv.mur == "est":
            if p > 0:
                tracer_ligne_cote(
                    ax,
                    piece.largeur,
                    0,
                    piece.largeur,
                    p,
                    f"{p:.2f} m",
                    offset=0.15,
                    vertical=True,
                )
            tracer_ligne_cote(
                ax,
                piece.largeur,
                p,
                piece.largeur,
                p + l,
                f"L={l:.2f} m",
                offset=0.15,
                vertical=True,
                couleur="blue",
            )

    # 3. Cotations réseaux élec
    for el in getattr(piece, "electricite", []):
        x, y = el.position
        ax.plot([x, x], [0, y], color="red", ls=":", lw=0.8, alpha=0.6)
        ax.plot([0, x], [y, y], color="red", ls=":", lw=0.8, alpha=0.6)
        ax.text(
            x,
            y - 0.12,
            f"X:{x:.2f}m / Y:{y:.2f}m",
            fontsize=6,
            color="red",
            ha="center",
            va="top",
            bbox=dict(
                boxstyle="round,pad=0.1", fc="white", ec="red", lw=0.5, alpha=0.9
            ),
        )

    # 4. Cotations réseaux eau
    for eau in getattr(piece, "eau", []):
        x, y = eau.position
        ax.plot([x, x], [0, y], color="blue", ls=":", lw=0.8, alpha=0.6)
        ax.plot([0, x], [y, y], color="blue", ls=":", lw=0.8, alpha=0.6)
        ax.text(
            x,
            y + 0.12,
            f"X:{x:.2f}m / Y:{y:.2f}m",
            fontsize=6,
            color="blue",
            ha="center",
            va="bottom",
            bbox=dict(
                boxstyle="round,pad=0.1",
                fc="white",
                ec="blue",
                lw=0.5,
                alpha=0.9,
            ),
        )

    # Les cotes doivent rester lisibles au-dessus des ouvertures (rectangles blancs).
    for texte in ax.texts[nb_textes_avant:]:
        texte.set_zorder(10)

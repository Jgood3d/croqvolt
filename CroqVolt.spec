# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['lancer.py'],
    pathex=['.'],
    binaries=[],
    datas=[('plan_elec/ressources', 'plan_elec/ressources')],  # icône et logo « Buy me a coffee »
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        # Bibliothèques graphiques / outils inutiles ici (allègent le dossier dist)
        'tkinter', 'PyQt5', 'PySide2', 'PySide6', 'wx', 'gi',
        'IPython', 'jupyter', 'notebook', 'pytest',
        'scipy', 'pandas', 'sphinx',
        'matplotlib.backends.backend_tkagg', 'matplotlib.backends.backend_tkcairo',
        'matplotlib.backends.backend_webagg', 'matplotlib.backends.backend_nbagg',
        'matplotlib.backends.backend_wx', 'matplotlib.backends.backend_wxagg',
        'matplotlib.backends.backend_gtk3', 'matplotlib.backends.backend_gtk4',
    ],
    noarchive=False,
    optimize=0,
)
# --- Allègement : retire des composants Qt / Matplotlib jamais utilisés par l'appli ---
# (le rendu passe par Matplotlib Agg : ni QML, ni Quick, ni PDF Qt, ni OpenGL logiciel)
MOTIFS_INUTILES = [
    'qt6quick', 'qt6qml', 'qt6pdf', 'qt6virtualkeyboard',
    '/qml/', '/translations/',
    'opengl32sw', 'd3dcompiler',      # si l'appli ne s'ouvre plus sur une VM sans GPU, retirer ces 2 lignes
    'sample_data', 'baseline_images',
]


def _inutile(nom):
    n = nom.replace('\\', '/').lower()
    return any(m in n for m in MOTIFS_INUTILES)


a.binaries = [b for b in a.binaries if not _inutile(b[0])]
a.datas = [d for d in a.datas if not _inutile(d[0])]

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='CroqVolt',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    icon='plan_elec/ressources/croqvolt.ico',
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name='CroqVolt',
)

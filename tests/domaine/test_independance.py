import os
import subprocess
import sys

RACINE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def test_domaine_sans_dependance_graphique():
    """Le cœur métier ne doit importer ni Qt, ni Matplotlib, ni ReportLab, ni ezdxf."""
    code = (
        "import sys, plan_elec.domaine;"
        "print([m for m in ('PyQt6', 'matplotlib', 'reportlab', 'ezdxf') if m in sys.modules])"
    )
    res = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=RACINE)
    assert res.returncode == 0, res.stderr
    assert res.stdout.strip() == "[]"

"""Sicherheitspruefer (Prueferplan 13.12.2026, Schritt 11): Regressionstests fuer die Angriffsflaeche.

Loipennamen kommen aus fremden Quellen und landen in PHP-Dateien, die der Webspace mit `require` ausfuehrt
(abo/ziele.php, zaehler/ziele.php, mithilfe/ziele.php). Ein Name darf dort nie aus dem String ausbrechen.
"""

import shutil
import subprocess

import pytest

from loipen.generator.abo import php_array, php_str
from loipen.generator.zaehler import php_json

BOESE = ["x'; system('id'); '", "a\\", "a\\'; phpinfo(); //", "?><?php echo 1; ?>", "Ä'\\\\'ö\n<script>"]


def test_php_str_bricht_nicht_aus():
    for s in BOESE:
        p = php_str(s)
        assert p.startswith("'") and p.endswith("'")
        innen = p[1:-1]
        # jedes einfache Anfuehrungszeichen ist maskiert, kein Backslash steht allein vor dem Ende
        i = 0
        while i < len(innen):
            if innen[i] == "\\":
                assert innen[i + 1] in "\\'"
                i += 2
                continue
            assert innen[i] != "'"
            i += 1


@pytest.mark.skipif(not shutil.which("php"), reason="PHP nicht installiert (CI hat es fuer test_meldungen_php)")
def test_php_dateien_geben_namen_unveraendert_zurueck(tmp_path):
    import json

    d = {f"k{i}": s for i, s in enumerate(BOESE)}
    (tmp_path / "a.php").write_text(php_array(d), encoding="utf-8")
    (tmp_path / "j.php").write_text(php_json({"loipen": d}), encoding="utf-8")
    for datei, erwartet in (("a.php", d), ("j.php", {"loipen": d})):
        out = subprocess.run(["php", "-r", f"echo json_encode(require '{tmp_path / datei}');"],
                             capture_output=True, text=True, timeout=30)
        assert out.returncode == 0, out.stderr
        assert json.loads(out.stdout) == erwartet

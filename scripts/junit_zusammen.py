"""Fuehrt mehrere JUnit-Dateien zu einer zusammen (CI: paralleler Lauf + Laufzeit-Tests), damit ReqSeq eine Datei bekommt.

    python scripts/junit_zusammen.py ziel.xml teil1.xml teil2.xml
"""

import sys
import xml.etree.ElementTree as ET
from pathlib import Path


def zusammen(ziel: str, teile: list[str]) -> None:
    wurzel = ET.Element("testsuites")
    for t in teile:
        if not Path(t).exists():
            continue
        w = ET.parse(t).getroot()
        wurzel.extend([w] if w.tag == "testsuite" else list(w))
    ET.ElementTree(wurzel).write(ziel, encoding="utf-8", xml_declaration=True)


if __name__ == "__main__":
    zusammen(sys.argv[1], sys.argv[2:])

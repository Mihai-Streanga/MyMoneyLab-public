"""Un dosar temporar numai cu fișierele xlsx ale autorului: cifrele analizei manuale se refac pe ele."""
import shutil
import tempfile
from pathlib import Path

from mymoneylab import istoric_bvb


def dosar() -> tempfile.TemporaryDirectory:
    d = tempfile.TemporaryDirectory()
    for p in istoric_bvb.DOSAR.glob("*.xlsx"):
        shutil.copy(p, Path(d.name) / p.name)
    return d

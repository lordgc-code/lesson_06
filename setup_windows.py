"""Установка локальных библиотек Pango из официальной сборки WeasyPrint."""
import hashlib
import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path

URL = "https://github.com/Kozea/WeasyPrint/releases/download/v70.0/weasyprint-windows-onedir.zip"
DIGEST = "ab1151f210b4e6bb7aa7a79e91a67e8ddb760094c107bfda55241b6aaefe7d53"


def setup():
    env = Path(sys.prefix)
    if not (env / "pyvenv.cfg").exists():
        sys.exit("Запустите start.cmd")
    if not (env / "weasy/onedir/weasyprint/_internal/libpango-1.0-0.dll").exists():
        print("Загрузка компонентов WeasyPrint для Windows…")
        archive = env / "weasyprint.zip"
        urllib.request.urlretrieve(URL, archive)
        if hashlib.sha256(archive.read_bytes()).hexdigest() != DIGEST:
            sys.exit("Контрольная сумма архива WeasyPrint не совпадает.")
        with zipfile.ZipFile(archive) as source:
            source.extractall(env / "weasy")
    try:
        import jinja2
        import importlib.metadata
        if importlib.metadata.version("weasyprint") == "70.0":
            return
    except ImportError:
        pass
    subprocess.run([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"], check=True)


if __name__ == "__main__":
    setup()

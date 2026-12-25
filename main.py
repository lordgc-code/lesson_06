"""Интерактивный генератор чеков."""
import csv
import os
import re
import subprocess
import sys
from decimal import DecimalException
from pathlib import Path

from jinja2 import StrictUndefined, TemplateError
from jinja2.sandbox import SandboxedEnvironment

from invoices import invoices

ROOT = Path(__file__).resolve().parent
DLLS = ROOT / ".venv/weasy/onedir/weasyprint/_internal"
if sys.platform == "win32" and DLLS.is_dir():
    os.environ["WEASYPRINT_DLL_DIRECTORIES"] = str(DLLS)


def money(value):
    return f"{value:,.2f}".replace(",", " ").replace(".", ",")


def files(folder, extensions):
    return sorted((p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in extensions),
                  key=lambda p: p.name.casefold())


def menu(title, labels):
    print(f"\n{title}")
    for i, label in enumerate(labels, 1):
        print(f"  {i:>2}.  {label}")
    if not labels:
        print("  Файлов нет.")


def choose(prompt, options):
    while True:
        answer = input(prompt).strip()
        if answer.isascii() and answer.isdecimal() and len(answer) <= 9:
            n = int(answer)
            if 1 <= n <= len(options):
                return options[n - 1]
        print(f"Введите номер от 1 до {len(options)}.")


def generate(template, invoice, output):
    from weasyprint import CSS, HTML
    from weasyprint.text.fonts import FontConfiguration

    env = SandboxedEnvironment(autoescape=True, undefined=StrictUndefined)
    env.filters["money"] = money
    context = {**invoice, "invoice": invoice}
    html = env.from_string(template.read_text(encoding="utf-8-sig")).render(context)
    fonts = FontConfiguration()
    css = CSS(filename=str(ROOT / "fonts/style.css"), font_config=fonts)
    pdf = HTML(string=html, base_url=template.as_uri()).write_pdf(
        stylesheets=[css], font_config=fonts)
    output.mkdir(parents=True, exist_ok=True)
    name = re.sub(r"[^\w.-]", "_", invoice["invoice_id"])[:64]
    suffix = 0
    while True:
        extra = f"_{suffix}" if suffix else ""
        target = output / f"invoice_{name}_{template.stem}{extra}.pdf"
        try:
            with target.open("xb") as file:
                file.write(pdf)
            return target
        except FileExistsError:
            suffix += 1


def open_pdf(path):
    if sys.platform == "win32":
        os.startfile(str(path))
    else:
        subprocess.run(["open" if sys.platform == "darwin" else "xdg-open", str(path)], check=True)


def run():
    print("\n  ЧЕКИ   /   PDF\n  " + "─" * 36)
    data = files(ROOT / "data", {".csv", ".json"})
    templates = files(ROOT / "templates", {".html", ".htm"})
    menu("01   Файлы данных", [p.name for p in data])
    menu("02   Шаблоны", [p.name for p in templates])
    if not data or not templates:
        raise ValueError("Добавьте файлы в data и templates.")
    source = choose("\nНомер файла данных > ", data)
    template = choose("Номер шаблона > ", templates)
    records = invoices(source)
    keys = list(records)
    menu("03   Номер чека (invoice_id)  /  Покупатель  /  Сумма", [
        f"{key}  ·  {row['customer'] or '—'}  ·  {money(row['total'])} ₽"
        for key, row in records.items()])
    while True:
        value = input("Введите invoice_id или #номер строки > ").strip()
        if value in records:
            break
        if re.fullmatch(r"#[0-9]{1,9}", value) and 1 <= int(value[1:]) <= len(keys):
            value = keys[int(value[1:]) - 1]
            break
        print("Нет такого чека. Пример выбора первой строки: #1")
    path = generate(template, records[value], ROOT / "output")
    print(f"\nPDF сохранён: {path}")
    try:
        open_pdf(path)
    except (OSError, subprocess.SubprocessError) as exc:
        print(f"Откройте PDF вручную. Ошибка просмотра: {exc}")


if __name__ == "__main__":
    try:
        run()
    except (OSError, ImportError, ValueError, TemplateError, csv.Error, DecimalException) as exc:
        sys.exit(f"Ошибка при создании чека: {exc}")
    except (KeyboardInterrupt, EOFError):
        sys.exit("\nОтменено.")

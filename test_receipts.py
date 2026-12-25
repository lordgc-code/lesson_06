import json
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

import main
from invoices import invoices


class Receipts(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)

    def test_csv(self):
        src = self.folder / "test.CSV"
        src.write_text("Invoice ID;name;quantity;price\n001;Чай;2;1,20\n001;Кофе;1;3,50",
                       encoding="utf-8-sig")
        check = invoices(src)["001"]
        self.assertEqual(len(check["items"]), 2)
        self.assertEqual(check["total"], Decimal("5.90"))

    def test_json(self):
        src = self.folder / "test.json"
        src.write_text(json.dumps({"invoices": [{"invoice_id": 0, "items": [
            {"name": "Книга", "price": 0.1, "qty": 3}]}]}), encoding="utf-8")
        self.assertEqual(invoices(src)["0"]["total"], Decimal("0.30"))

    def test_invalid(self):
        src = self.folder / "broken.csv"
        src.write_text("invoice_id,amount\n,5\n", encoding="utf-8")
        with self.assertRaises(ValueError):
            invoices(src)

    def test_menu(self):
        with patch("builtins.input", side_effect=["x", "0", "2"]):
            self.assertEqual(main.choose("", ["a", "b"]), "b")

    def test_pdf(self):
        src = self.folder / "sample.json"
        src.write_text(json.dumps({"invoice_id": "../001", "amount": 100}), encoding="utf-8")
        row = invoices(src)["../001"]
        template = main.ROOT / "templates/classic.html"
        first = main.generate(template, row, self.folder)
        second = main.generate(template, row, self.folder)
        self.assertNotEqual(first, second)
        self.assertEqual(first.parent, self.folder)
        self.assertTrue(first.read_bytes().startswith(b"%PDF"))

    def test_open(self):
        with patch("main.sys.platform", "darwin"), patch("main.subprocess.run") as viewer:
            main.open_pdf(Path("a.pdf"))
            viewer.assert_called_once_with(["open", "a.pdf"], check=True)
        with patch("main.sys.platform", "win32"), patch("main.os.startfile", create=True) as viewer:
            main.open_pdf(Path("a.pdf"))
            viewer.assert_called_once_with("a.pdf")

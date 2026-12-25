"""Загрузка чеков и расчёт сумм в рублях."""
import csv
import json
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP


def number(value):
    try:
        result = Decimal(str(value).replace(",", "."))
    except InvalidOperation:
        raise ValueError(f"Некорректное число {value!r}") from None
    if not result.is_finite() or result < 0:
        raise ValueError("Ожидается неотрицательное число")
    return result


def read_rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        if path.suffix.lower() == ".csv":
            header = stream.readline()
            stream.seek(0)
            delimiter = max(",;\t", key=header.count)
            return list(csv.DictReader(stream, delimiter=delimiter, strict=True))
        data = json.load(stream, parse_float=Decimal)
        if isinstance(data, dict):
            data = data.get("invoices", [data])
        if not isinstance(data, list):
            raise ValueError("Ожидается массив чеков или объект")
        return data


def invoices(path):
    result = {}
    for index, row in enumerate(read_rows(path), 1):
        if not isinstance(row, dict) or None in row:
            raise ValueError(f"Запись {index}: неверная структура")
        fields = {k.strip().lower().replace(" ", "_"): v for k, v in row.items()}
        if fields.get("customer_name"):
            fields["customer"] = fields["customer_name"]
        key = fields.get("invoice_id", fields.get("invoiceid"))
        if key is None or not str(key).strip():
            raise ValueError(f"Запись {index}: нет invoice_id")
        key = str(key).strip()
        invoice = result.setdefault(key, {**row, **fields, "invoice_id": key,
                                          "items": [], "total": Decimal(0)})
        for name in ("customer", "date", "seller"):
            if fields.get(name) and invoice.get(name) and fields[name] != invoice[name]:
                raise ValueError(f"Чек {key}: разные значения {name}")
            if not invoice.get(name):
                invoice[name] = fields.get(name) or ""
        invoice["customer_name"] = invoice["customer"] or "Не указан"
        lines = fields.get("items", [fields])
        if not isinstance(lines, list) or not lines:
            raise ValueError(f"Чек {key}: нет позиций")
        for line in lines:
            if not isinstance(line, dict):
                raise ValueError(f"Чек {key}: неверная позиция")
            qty = number(line.get("quantity", line.get("qty", 1)))
            price = line.get("price", line.get("unit_price"))
            amount = line.get("amount", line.get("total"))
            if price is None and amount is None:
                raise ValueError(f"Чек {key}: укажите price или amount")
            if not qty:
                raise ValueError(f"Чек {key}: нулевое количество")
            price = number(price) if price is not None else number(amount) / qty
            subtotal = (qty * price).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            title = line.get("name") or line.get("product") or line.get("description") or "Оплата"
            invoice["items"].append({**line, "name": title, "quantity": qty,
                                     "price": price, "subtotal": subtotal})
            invoice["total"] += subtotal
    if not result:
        raise ValueError("Нет чеков")
    return result

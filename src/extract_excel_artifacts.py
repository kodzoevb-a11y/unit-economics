from __future__ import annotations

import json
import math
import re
import zipfile
from pathlib import Path
from typing import Any, Dict, Iterable, List, Tuple
import xml.etree.ElementTree as ET

NS = {"a": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}


def split_addr(addr: str) -> Tuple[str, int]:
    m = re.match(r"([A-Z]+)(\d+)", addr)
    if not m:
        raise ValueError(f"Bad cell address: {addr}")
    return m.group(1), int(m.group(2))


def col_to_num(col: str) -> int:
    out = 0
    for ch in col:
        out = out * 26 + (ord(ch) - 64)
    return out


def num_to_col(num: int) -> str:
    out = ""
    while num > 0:
        num, rem = divmod(num - 1, 26)
        out = chr(rem + 65) + out
    return out


def normalize_numeric(v: Any) -> Any:
    if isinstance(v, float):
        if math.isfinite(v) and v.is_integer():
            return int(v)
        return float(v)
    return v


class WorkbookReader:
    def __init__(self, path: Path):
        self.path = path
        self.zf = zipfile.ZipFile(path)
        self.shared_strings = self._load_shared_strings()
        self.sheet_name_to_file = self._load_sheet_paths()

    def close(self) -> None:
        self.zf.close()

    def _load_shared_strings(self) -> List[str]:
        root = ET.fromstring(self.zf.read("xl/sharedStrings.xml"))
        out: List[str] = []
        for si in root.findall("a:si", NS):
            text = "".join((t.text or "") for t in si.findall(".//a:t", NS))
            out.append(text)
        return out

    def _load_sheet_paths(self) -> Dict[str, str]:
        wb = ET.fromstring(self.zf.read("xl/workbook.xml"))
        rels = ET.fromstring(self.zf.read("xl/_rels/workbook.xml.rels"))
        rel_map: Dict[str, str] = {}
        for rel in rels:
            rid = rel.attrib["Id"]
            rel_map[rid] = rel.attrib["Target"]
        out: Dict[str, str] = {}
        for sheet in wb.findall(".//a:sheets/a:sheet", NS):
            name = sheet.attrib["name"]
            rid = sheet.attrib["{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"]
            target = rel_map[rid]
            if not target.startswith("xl/"):
                target = f"xl/{target}" if not target.startswith("/") else target[1:]
            out[name] = target
        return out

    def read_sheet_cells(self, sheet_name: str) -> Dict[Tuple[int, str], Dict[str, Any]]:
        path = self.sheet_name_to_file[sheet_name]
        root = ET.fromstring(self.zf.read(path))
        out: Dict[Tuple[int, str], Dict[str, Any]] = {}
        for c in root.findall(".//a:sheetData/a:row/a:c", NS):
            col, row = split_addr(c.attrib["r"])
            t = c.attrib.get("t")
            style = c.attrib.get("s")
            formula_el = c.find("a:f", NS)
            value_el = c.find("a:v", NS)
            inline_el = c.find("a:is", NS)

            formula = formula_el.text if formula_el is not None and formula_el.text is not None else None
            value: Any = None
            has_value = False

            if value_el is not None:
                raw = value_el.text or ""
                has_value = True
                if t == "s":
                    value = self.shared_strings[int(raw)]
                elif t == "b":
                    value = raw == "1"
                elif t == "str":
                    value = raw
                else:
                    try:
                        value = float(raw)
                    except ValueError:
                        value = raw
            elif t == "inlineStr" and inline_el is not None:
                has_value = True
                value = "".join((x.text or "") for x in inline_el.findall(".//a:t", NS))

            if has_value and isinstance(value, float) and value.is_integer():
                value = int(value)

            out[(row, col)] = {
                "value": value,
                "formula": formula,
                "type": t,
                "style": int(style) if style is not None else None,
            }
        return out


def get(cells: Dict[Tuple[int, str], Dict[str, Any]], row: int, col: str, default: Any = None) -> Any:
    meta = cells.get((row, col))
    if not meta:
        return default
    v = meta.get("value")
    return v if v is not None else default


def extract_dictionaries(reader: WorkbookReader) -> Dict[str, Any]:
    logistics = reader.read_sheet_cells("Логистика с 6 апреля 2026г.")
    commissions = reader.read_sheet_cells("Комиссии с 6 апреля 2026г.")
    reference = reader.read_sheet_cells("Справочник")

    volume_ranges: List[Dict[str, Any]] = []
    for r in range(2, 200):
        min_value = get(reference, r, "I")
        range_id = get(reference, r, "J")
        if min_value is None and range_id is None:
            continue
        if min_value is None or range_id is None:
            continue
        volume_ranges.append({"minVolumeLiters": float(min_value), "rangeId": str(int(range_id))})

    tax_mapping: Dict[str, int] = {}
    for r in range(2, 200):
        name = get(reference, r, "C")
        tax_id = get(reference, r, "D")
        if isinstance(name, str) and name.strip() and tax_id is not None:
            tax_mapping[name.strip()] = int(tax_id)

    fbo: Dict[str, Dict[str, Any]] = {}
    fbs: Dict[str, Dict[str, Any]] = {}
    markups: Dict[str, float] = {}

    for r in range(5, 50000):
        key_fbo = get(logistics, r, "D")
        if isinstance(key_fbo, str) and key_fbo:
            fbo[key_fbo] = {
                "volumeRangeLabel": get(logistics, r, "E"),
                "supplyCluster": get(logistics, r, "F"),
                "deliveryCluster": get(logistics, r, "G"),
                "tariffTo300": float(get(logistics, r, "H", 0)),
                "tariffOver300": float(get(logistics, r, "I", 0)),
            }

        key_fbs = get(logistics, r, "P")
        if isinstance(key_fbs, str) and key_fbs:
            fbs[key_fbs] = {
                "volumeRangeLabel": get(logistics, r, "Q"),
                "supplyCluster": get(logistics, r, "R"),
                "deliveryCluster": get(logistics, r, "S"),
                "tariffTo300": float(get(logistics, r, "T", 0)),
                "tariffOver300": float(get(logistics, r, "U", 0)),
            }

        cluster = get(logistics, r, "K")
        markup = get(logistics, r, "L")
        if isinstance(cluster, str) and cluster.strip() and markup is not None:
            markups[cluster.strip()] = float(markup)

    commission_columns: List[Dict[str, Any]] = []
    commission_col_letters = [num_to_col(n) for n in range(col_to_num("C"), col_to_num("X") + 1)]
    for col in commission_col_letters:
        header = get(commissions, 1, col)
        commission_columns.append({
            "column": col,
            "name": header,
        })

    by_category_type: Dict[str, Dict[str, Any]] = {}
    for r in range(2, 20000):
        category = get(commissions, r, "A")
        product_type = get(commissions, r, "B")
        if not isinstance(category, str) or not category.strip():
            continue
        if not isinstance(product_type, str) or not product_type.strip():
            continue

        rates: Dict[str, float] = {}
        for col in commission_col_letters:
            val = get(commissions, r, col)
            header = get(commissions, 1, col)
            if val is None or header is None:
                continue
            rates[str(header)] = float(val)

        key = f"{category.strip()}|||{product_type.strip()}"
        by_category_type[key] = {
            "category": category.strip(),
            "productType": product_type.strip(),
            "rates": rates,
        }

    return {
        "sourceWorkbook": str(reader.path),
        "sourceSheets": {
            "unitEconomics": "Расчёт юнит-экономики",
            "logistics": "Логистика с 6 апреля 2026г.",
            "commissions": "Комиссии с 6 апреля 2026г.",
            "reference": "Справочник",
        },
        "volumeRanges": volume_ranges,
        "logisticsTariffTables": {
            "fbo": fbo,
            "fbs": fbs,
        },
        "markupsByCluster": markups,
        "taxSystemMapping": tax_mapping,
        "commissionsMapping": {
            "columns": commission_columns,
            "byCategoryAndType": by_category_type,
        },
    }


def extract_model(reader: WorkbookReader) -> Dict[str, Any]:
    unit = reader.read_sheet_cells("Расчёт юнит-экономики")

    headers: Dict[str, str] = {}
    for col_idx in range(col_to_num("A"), col_to_num("AW") + 1):
        col = num_to_col(col_idx)
        h = get(unit, 9, col)
        headers[col] = str(h) if h is not None else col

    formulas: Dict[str, str] = {}
    manual_fields: List[str] = []
    lookup_fields: List[str] = []

    for col_idx in range(col_to_num("A"), col_to_num("AW") + 1):
        col = num_to_col(col_idx)
        meta = unit.get((10, col), {})
        f = meta.get("formula")
        if f:
            formulas[col] = f
            if any(s in f for s in ["Справочник!", "Логистика с 6 апреля 2026г.", "Комиссии с 6 апреля 2026г."]):
                lookup_fields.append(col)
        else:
            manual_fields.append(col)

    def deps_from_formula(formula: str) -> List[str]:
        refs = re.findall(r"\$?([A-Z]{1,3})\$?10", formula)
        ordered: List[str] = []
        seen: set[str] = set()
        for ref in refs:
            if ref not in seen:
                seen.add(ref)
                ordered.append(ref)
        return ordered

    dependency_map: Dict[str, List[str]] = {}
    for col, f in formulas.items():
        dependency_map[col] = deps_from_formula(f)

    return {
        "headers": headers,
        "formulaFields": formulas,
        "manualFields": manual_fields,
        "lookupFields": sorted(set(lookup_fields)),
        "dependencies": dependency_map,
        "fixedValues": {
            "Y": get(unit, 10, "Y"),
        },
    }


def main() -> None:
    project_root = Path(__file__).resolve().parents[1]
    workbook = Path("/Users/bogdankodzoev/Downloads/Юнитка OZON.xlsx")

    if not workbook.exists():
        raise SystemExit(f"Workbook not found: {workbook}")

    reader = WorkbookReader(workbook)
    try:
        dictionaries = extract_dictionaries(reader)
        model = extract_model(reader)
    finally:
        reader.close()

    data_dir = project_root / "data"
    docs_dir = project_root / "docs"
    data_dir.mkdir(parents=True, exist_ok=True)
    docs_dir.mkdir(parents=True, exist_ok=True)

    (data_dir / "dictionaries.json").write_text(
        json.dumps(dictionaries, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (data_dir / "volume_ranges.json").write_text(
        json.dumps(dictionaries["volumeRanges"], ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (data_dir / "logistics_tariff_tables.json").write_text(
        json.dumps(dictionaries["logisticsTariffTables"], ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (data_dir / "markups_by_cluster.json").write_text(
        json.dumps(dictionaries["markupsByCluster"], ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (data_dir / "tax_system_mapping.json").write_text(
        json.dumps(dictionaries["taxSystemMapping"], ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (data_dir / "commissions_mapping.json").write_text(
        json.dumps(dictionaries["commissionsMapping"], ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (docs_dir / "excel_model.json").write_text(
        json.dumps(model, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print("Generated:")
    print(f"- {data_dir / 'dictionaries.json'}")
    print(f"- {data_dir / 'volume_ranges.json'}")
    print(f"- {data_dir / 'logistics_tariff_tables.json'}")
    print(f"- {data_dir / 'markups_by_cluster.json'}")
    print(f"- {data_dir / 'tax_system_mapping.json'}")
    print(f"- {data_dir / 'commissions_mapping.json'}")
    print(f"- {docs_dir / 'excel_model.json'}")


if __name__ == "__main__":
    main()

from __future__ import annotations

import json
import math
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, Optional, TypedDict


class UnitEconomicsInput(TypedDict, total=False):
    productName: str
    purchasePrice: float
    batchQuantity: float
    lengthCm: float
    widthCm: float
    heightCm: float
    commissionExpensesPercent: float
    perUnitAdditionalExpense: float
    batchAdditionalExpense: float
    supplierPriceBeforeDiscount: float
    ozonCommissionPercent: float
    workScheme: str
    supplyCluster: str
    deliveryCluster: str
    fbsShipmentProcessingRub: float
    itemIssuanceRub: float
    buyoutPercent: float
    otherServicesPercent: float
    coInvestmentPercent: float
    taxSystem: str
    taxRate: float
    vatPercent: float

    # Optional helpers for commission lookup
    commissionCategory: str
    commissionProductType: str


class UnitEconomicsOutput(TypedDict):
    columns: Dict[str, Any]
    lookups: Dict[str, Any]


def _is_blank(value: Any) -> bool:
    return value is None or value == ""


def _to_float(value: Any, default: float = 0.0) -> float:
    if _is_blank(value):
        return default
    if isinstance(value, bool):
        return float(int(value))
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        cleaned = value.strip().replace(" ", "").replace(",", ".")
        if cleaned == "":
            return default
        return float(cleaned)
    raise TypeError(f"Cannot convert to float: {value!r}")


def _as_number(value: Any) -> float:
    if isinstance(value, bool):
        return float(int(value))
    if isinstance(value, (int, float)):
        return float(value)
    raise TypeError(f"Expected numeric value, got {value!r}")


def _iferror(fn, fallback: Any) -> Any:
    try:
        return fn()
    except Exception:
        return fallback


def _roundup(number: float, num_digits: int = 0) -> float:
    factor = 10 ** num_digits
    return math.ceil(number * factor) / factor


@lru_cache(maxsize=1)
def load_dictionaries() -> Dict[str, Any]:
    path = Path(__file__).resolve().parents[1] / "data" / "dictionaries.json"
    return json.loads(path.read_text(encoding="utf-8"))


def _lookup_volume_range_id(volume_liters: float, dictionaries: Dict[str, Any]) -> str:
    selected = ""
    for row in dictionaries["volumeRanges"]:
        if volume_liters >= float(row["minVolumeLiters"]):
            selected = str(row["rangeId"])
        else:
            break
    return selected


def _lookup_tax_system_id(tax_system: str, dictionaries: Dict[str, Any]) -> int:
    mapping = dictionaries["taxSystemMapping"]
    if tax_system not in mapping:
        raise KeyError(tax_system)
    return int(mapping[tax_system])


def _commission_column_name(scheme: str, supplier_price: float, dictionaries: Dict[str, Any]) -> Optional[str]:
    columns = [c["name"] for c in dictionaries["commissionsMapping"]["columns"]]

    if scheme == "FBO":
        if supplier_price <= 100:
            return columns[0]
        if supplier_price <= 300:
            return columns[1]
        if supplier_price <= 1500:
            return columns[2]
        if supplier_price <= 5000:
            return columns[3]
        if supplier_price <= 10000:
            return columns[4]
        return columns[5]

    if scheme == "FBO Fresh":
        if supplier_price <= 100:
            return columns[6]
        if supplier_price <= 300:
            return columns[7]
        if supplier_price <= 1500:
            return columns[8]
        if supplier_price <= 5000:
            return columns[9]
        if supplier_price <= 10000:
            return columns[10]
        return columns[11]

    if scheme == "FBS":
        if supplier_price <= 100:
            return columns[12]
        if supplier_price <= 300:
            return columns[13]
        if supplier_price <= 1500:
            return columns[14]
        if supplier_price <= 5000:
            return columns[15]
        if supplier_price <= 10000:
            return columns[16]
        return columns[17]

    if scheme == "RFBS":
        if supplier_price <= 1500:
            return columns[18]
        if supplier_price <= 5000:
            return columns[19]
        if supplier_price <= 10000:
            return columns[20]
        return columns[21]

    return None


def lookup_commission_percent(
    category: str,
    product_type: str,
    scheme: str,
    supplier_price: float,
    dictionaries: Optional[Dict[str, Any]] = None,
) -> Optional[float]:
    dicts = dictionaries or load_dictionaries()
    key = f"{category}|||{product_type}"
    row = dicts["commissionsMapping"]["byCategoryAndType"].get(key)
    if not row:
        return None

    column_name = _commission_column_name(scheme, supplier_price, dicts)
    if column_name is None:
        return None

    rates = row.get("rates", {})
    value = rates.get(column_name)
    if value is None:
        return None
    return float(value)


def calculate_unit_economics(
    input_data: UnitEconomicsInput,
    dictionaries: Optional[Dict[str, Any]] = None,
) -> UnitEconomicsOutput:
    dicts = dictionaries or load_dictionaries()

    # Inputs (manual cells in row template)
    col: Dict[str, Any] = {
        "A": input_data.get("productName", ""),
        "B": _to_float(input_data.get("purchasePrice")),
        "C": _to_float(input_data.get("batchQuantity")),
        "D": _to_float(input_data.get("lengthCm")),
        "E": _to_float(input_data.get("widthCm")),
        "F": _to_float(input_data.get("heightCm")),
        "G": _to_float(input_data.get("commissionExpensesPercent")),
        "J": _to_float(input_data.get("perUnitAdditionalExpense")),
        "K": _to_float(input_data.get("batchAdditionalExpense")),
        "N": _to_float(input_data.get("supplierPriceBeforeDiscount")),
        "S": input_data.get("workScheme", ""),
        "T": input_data.get("supplyCluster", ""),
        "U": input_data.get("deliveryCluster", ""),
        "X": _to_float(input_data.get("fbsShipmentProcessingRub")),
        "Y": _to_float(input_data.get("itemIssuanceRub", 25.0), default=25.0),
        "AB": _to_float(input_data.get("buyoutPercent")),
        "AE": _to_float(input_data.get("otherServicesPercent")),
        "AJ": _to_float(input_data.get("coInvestmentPercent")),
        "AK": input_data.get("taxSystem", ""),
        "AL": _to_float(input_data.get("taxRate")),
        "AN": input_data.get("vatPercent", ""),
    }

    if "ozonCommissionPercent" in input_data and not _is_blank(input_data.get("ozonCommissionPercent")):
        col["O"] = _to_float(input_data.get("ozonCommissionPercent"))
    else:
        commission_value = lookup_commission_percent(
            category=input_data.get("commissionCategory", ""),
            product_type=input_data.get("commissionProductType", ""),
            scheme=str(col["S"]),
            supplier_price=float(col["N"]),
            dictionaries=dicts,
        )
        col["O"] = float(commission_value) if commission_value is not None else 0.0

    # H = G*B*C
    col["H"] = col["G"] * col["B"] * col["C"]

    # I = B*C+H
    col["I"] = col["B"] * col["C"] + col["H"]

    # L = I + J*C + K
    col["L"] = col["I"] + col["J"] * col["C"] + col["K"]

    # M = IFERROR(L/C,0)
    col["M"] = _iferror(lambda: _as_number(col["L"]) / _as_number(col["C"]), 0.0)

    # P = O*N
    col["P"] = col["O"] * col["N"]

    # Q = N*2%
    col["Q"] = col["N"] * 0.02

    # R = ROUNDUP(IF(volume<=1, volume, ROUNDUP(volume,1)),1)
    volume = (col["D"] / 100.0) * (col["E"] / 100.0) * (col["F"] / 100.0) * 1000.0
    if volume <= 1:
        col["R"] = _roundup(volume, 1)
    else:
        col["R"] = _roundup(_roundup(volume, 1), 1)

    volume_range_id = _lookup_volume_range_id(float(col["R"]), dicts)
    logistics_key = f"{volume_range_id}{col['T']}{col['U']}"

    # V = IF(S="FBO", vlookup_fbo(...), IF(S="FBS", vlookup_fbs(...), "Нет схемы"))
    if col["S"] == "FBO":
        row = dicts["logisticsTariffTables"]["fbo"].get(logistics_key)
        if row is None:
            raise KeyError(f"FBO logistics key not found: {logistics_key}")
        col["V"] = float(row["tariffTo300"] if col["N"] <= 300 else row["tariffOver300"])
    elif col["S"] == "FBS":
        row = dicts["logisticsTariffTables"]["fbs"].get(logistics_key)
        if row is None:
            raise KeyError(f"FBS logistics key not found: {logistics_key}")
        col["V"] = float(row["tariffTo300"] if col["N"] <= 300 else row["tariffOver300"])
    else:
        col["V"] = "Нет схемы"

    # W = IFERROR(IF(OR(T=U,S="FBS"),0,VLOOKUP(U, K:L,2,0))*N,"")
    def _calc_w() -> float:
        if col["T"] == col["U"] or col["S"] == "FBS":
            base = 0.0
        else:
            if col["U"] not in dicts["markupsByCluster"]:
                raise KeyError(col["U"])
            base = float(dicts["markupsByCluster"][col["U"]])
        return base * _as_number(col["N"])

    col["W"] = _iferror(_calc_w, "")

    # Z = IFERROR(V+W+X+Y,"")
    col["Z"] = _iferror(
        lambda: _as_number(col["V"]) + _as_number(col["W"]) + _as_number(col["X"]) + _as_number(col["Y"]),
        "",
    )

    # AA = V
    col["AA"] = col["V"]

    # AC = IFERROR((100/AB)*Z + (100/AB-1)*AA,0)
    col["AC"] = _iferror(
        lambda: (100.0 / _as_number(col["AB"])) * _as_number(col["Z"]) + (100.0 / _as_number(col["AB"]) - 1.0) * _as_number(col["AA"]),
        0.0,
    )

    # AD = IFERROR(AC/N,"")
    col["AD"] = _iferror(lambda: _as_number(col["AC"]) / _as_number(col["N"]), "")

    # AF = AE*N
    col["AF"] = col["AE"] * col["N"]

    # AG = P+Q+AC+AF
    col["AG"] = col["P"] + col["Q"] + _as_number(col["AC"]) + col["AF"]

    # AH = IFERROR(AG/N,"")
    col["AH"] = _iferror(lambda: _as_number(col["AG"]) / _as_number(col["N"]), "")

    # AI = N-AG
    col["AI"] = col["N"] - col["AG"]

    # AM = IF(AK="","",N*(1-AJ))
    col["AM"] = "" if _is_blank(col["AK"]) else col["N"] * (1.0 - col["AJ"])

    # AO = IFERROR(IF(AN="",0,AM*AN/(1+AN)),"")
    col["AO"] = _iferror(
        lambda: 0.0
        if _is_blank(col["AN"])
        else _as_number(col["AM"]) * _to_float(col["AN"]) / (1.0 + _to_float(col["AN"])),
        "",
    )

    # AP = IFERROR(IF(vlookup_tax=1,AM-AO, IF(vlookup_tax=2,AI-M-AO, IF(vlookup_tax=3,0,0))),"")
    def _calc_ap() -> float:
        tax_id = _lookup_tax_system_id(str(col["AK"]), dicts)
        if tax_id == 1:
            return _as_number(col["AM"]) - _as_number(col["AO"])
        if tax_id == 2:
            return _as_number(col["AI"]) - _as_number(col["M"]) - _as_number(col["AO"])
        if tax_id == 3:
            return 0.0
        return 0.0

    col["AP"] = _iferror(_calc_ap, "")

    # AQ = IFERROR(IF(AP*AL<0,0,AP*AL),"")
    col["AQ"] = _iferror(
        lambda: 0.0 if _as_number(col["AP"]) * _as_number(col["AL"]) < 0 else _as_number(col["AP"]) * _as_number(col["AL"]),
        "",
    )

    # AR = IFERROR(AQ+AO,"")
    col["AR"] = _iferror(lambda: _as_number(col["AQ"]) + _as_number(col["AO"]), "")

    # AS = IFERROR(AR/N,"")
    col["AS"] = _iferror(lambda: _as_number(col["AR"]) / _as_number(col["N"]), "")

    # AT = IFERROR(AI-AR-M,"")
    col["AT"] = _iferror(lambda: _as_number(col["AI"]) - _as_number(col["AR"]) - _as_number(col["M"]), "")

    # AU = IFERROR(AT*C,"")
    col["AU"] = _iferror(lambda: _as_number(col["AT"]) * _as_number(col["C"]), "")

    # AV = IFERROR(AT/N,"")
    col["AV"] = _iferror(lambda: _as_number(col["AT"]) / _as_number(col["N"]), "")

    # AW = IFERROR(AT/M,"")
    col["AW"] = _iferror(lambda: _as_number(col["AT"]) / _as_number(col["M"]), "")

    # Keep normalized numeric types
    normalized_columns = {k: (int(v) if isinstance(v, float) and v.is_integer() else v) for k, v in col.items()}

    return {
        "columns": normalized_columns,
        "lookups": {
            "volumeRangeId": volume_range_id,
            "logisticsKey": logistics_key,
            "commissionColumnName": _commission_column_name(str(col["S"]), float(col["N"]), dicts),
        },
    }


__all__ = [
    "UnitEconomicsInput",
    "UnitEconomicsOutput",
    "calculate_unit_economics",
    "lookup_commission_percent",
    "load_dictionaries",
]

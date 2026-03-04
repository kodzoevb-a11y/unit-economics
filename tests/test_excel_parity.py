from __future__ import annotations

import math
import sys
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from calculate_unit_economics import calculate_unit_economics, load_dictionaries  # noqa: E402


def roundup(number: float, num_digits: int = 0) -> float:
    factor = 10 ** num_digits
    return math.ceil(number * factor) / factor


def as_num(value):
    if isinstance(value, (int, float)):
        return float(value)
    raise TypeError(f"Non-numeric: {value!r}")


def iferror(fn, fallback):
    try:
        return fn()
    except Exception:
        return fallback


def reference_excel_calculation(payload, dictionaries):
    c = {}
    c["A"] = payload.get("productName", "")
    c["B"] = float(payload.get("purchasePrice", 0))
    c["C"] = float(payload.get("batchQuantity", 0))
    c["D"] = float(payload.get("lengthCm", 0))
    c["E"] = float(payload.get("widthCm", 0))
    c["F"] = float(payload.get("heightCm", 0))
    c["G"] = float(payload.get("commissionExpensesPercent", 0))
    c["J"] = float(payload.get("perUnitAdditionalExpense", 0))
    c["K"] = float(payload.get("batchAdditionalExpense", 0))
    c["N"] = float(payload.get("supplierPriceBeforeDiscount", 0))
    c["O"] = float(payload.get("ozonCommissionPercent", 0))
    c["S"] = payload.get("workScheme", "")
    c["T"] = payload.get("supplyCluster", "")
    c["U"] = payload.get("deliveryCluster", "")
    c["X"] = float(payload.get("fbsShipmentProcessingRub", 0))
    c["Y"] = float(payload.get("itemIssuanceRub", 25))
    c["AB"] = float(payload.get("buyoutPercent", 0))
    c["AE"] = float(payload.get("otherServicesPercent", 0))
    c["AJ"] = float(payload.get("coInvestmentPercent", 0))
    c["AK"] = payload.get("taxSystem", "")
    c["AL"] = float(payload.get("taxRate", 0))
    c["AN"] = payload.get("vatPercent", "")

    c["H"] = c["G"] * c["B"] * c["C"]
    c["I"] = c["B"] * c["C"] + c["H"]
    c["L"] = c["I"] + c["J"] * c["C"] + c["K"]
    c["M"] = iferror(lambda: as_num(c["L"]) / as_num(c["C"]), 0)
    c["P"] = c["O"] * c["N"]
    c["Q"] = c["N"] * 0.02

    volume = (c["D"] / 100) * (c["E"] / 100) * (c["F"] / 100) * 1000
    c["R"] = roundup(volume if volume <= 1 else roundup(volume, 1), 1)

    range_id = ""
    for vr in dictionaries["volumeRanges"]:
        if c["R"] >= float(vr["minVolumeLiters"]):
            range_id = str(vr["rangeId"])
        else:
            break

    key = f"{range_id}{c['T']}{c['U']}"
    if c["S"] == "FBO":
        row = dictionaries["logisticsTariffTables"]["fbo"][key]
        c["V"] = float(row["tariffTo300"] if c["N"] <= 300 else row["tariffOver300"])
    elif c["S"] == "FBS":
        row = dictionaries["logisticsTariffTables"]["fbs"][key]
        c["V"] = float(row["tariffTo300"] if c["N"] <= 300 else row["tariffOver300"])
    else:
        c["V"] = "Нет схемы"

    c["W"] = iferror(
        lambda: (0 if (c["T"] == c["U"] or c["S"] == "FBS") else float(dictionaries["markupsByCluster"][c["U"]])) * c["N"],
        "",
    )

    c["Z"] = iferror(lambda: as_num(c["V"]) + as_num(c["W"]) + as_num(c["X"]) + as_num(c["Y"]), "")
    c["AA"] = c["V"]
    c["AC"] = iferror(lambda: (100 / as_num(c["AB"])) * as_num(c["Z"]) + (100 / as_num(c["AB"]) - 1) * as_num(c["AA"]), 0)
    c["AD"] = iferror(lambda: as_num(c["AC"]) / as_num(c["N"]), "")
    c["AF"] = c["AE"] * c["N"]
    c["AG"] = c["P"] + c["Q"] + as_num(c["AC"]) + c["AF"]
    c["AH"] = iferror(lambda: as_num(c["AG"]) / as_num(c["N"]), "")
    c["AI"] = c["N"] - c["AG"]
    c["AM"] = "" if c["AK"] == "" else c["N"] * (1 - c["AJ"])

    c["AO"] = iferror(
        lambda: 0 if c["AN"] == "" else as_num(c["AM"]) * float(c["AN"]) / (1 + float(c["AN"])),
        "",
    )

    def calc_ap():
        tax_id = int(dictionaries["taxSystemMapping"][c["AK"]])
        if tax_id == 1:
            return as_num(c["AM"]) - as_num(c["AO"])
        if tax_id == 2:
            return as_num(c["AI"]) - as_num(c["M"]) - as_num(c["AO"])
        if tax_id == 3:
            return 0.0
        return 0.0

    c["AP"] = iferror(calc_ap, "")
    c["AQ"] = iferror(lambda: 0 if as_num(c["AP"]) * as_num(c["AL"]) < 0 else as_num(c["AP"]) * as_num(c["AL"]), "")
    c["AR"] = iferror(lambda: as_num(c["AQ"]) + as_num(c["AO"]), "")
    c["AS"] = iferror(lambda: as_num(c["AR"]) / as_num(c["N"]), "")
    c["AT"] = iferror(lambda: as_num(c["AI"]) - as_num(c["AR"]) - as_num(c["M"]), "")
    c["AU"] = iferror(lambda: as_num(c["AT"]) * as_num(c["C"]), "")
    c["AV"] = iferror(lambda: as_num(c["AT"]) / as_num(c["N"]), "")
    c["AW"] = iferror(lambda: as_num(c["AT"]) / as_num(c["M"]), "")

    return c


CASES = [
    {
        "productName": "case_fbo_local",
        "purchasePrice": 200,
        "batchQuantity": 50,
        "lengthCm": 20,
        "widthCm": 20,
        "heightCm": 10,
        "commissionExpensesPercent": 0.01,
        "perUnitAdditionalExpense": 4,
        "batchAdditionalExpense": 100,
        "supplierPriceBeforeDiscount": 280,
        "ozonCommissionPercent": 0.22,
        "workScheme": "FBO",
        "supplyCluster": "Воронеж",
        "deliveryCluster": "Воронеж",
        "fbsShipmentProcessingRub": 0,
        "itemIssuanceRub": 25,
        "buyoutPercent": 95,
        "otherServicesPercent": 0.01,
        "coInvestmentPercent": 0.0,
        "taxSystem": "УСН-доходы",
        "taxRate": 0.06,
        "vatPercent": "",
    },
    {
        "productName": "case_fbo_nonlocal",
        "purchasePrice": 180,
        "batchQuantity": 40,
        "lengthCm": 30,
        "widthCm": 20,
        "heightCm": 15,
        "commissionExpensesPercent": 0.015,
        "perUnitAdditionalExpense": 5,
        "batchAdditionalExpense": 120,
        "supplierPriceBeforeDiscount": 850,
        "ozonCommissionPercent": 0.24,
        "workScheme": "FBO",
        "supplyCluster": "Воронеж",
        "deliveryCluster": "Москва, МО и Дальние регионы",
        "fbsShipmentProcessingRub": 0,
        "itemIssuanceRub": 25,
        "buyoutPercent": 90,
        "otherServicesPercent": 0.02,
        "coInvestmentPercent": 0.03,
        "taxSystem": "УСН Д-Р",
        "taxRate": 0.15,
        "vatPercent": "",
    },
    {
        "productName": "case_fbs",
        "purchasePrice": 100,
        "batchQuantity": 100,
        "lengthCm": 12,
        "widthCm": 10,
        "heightCm": 8,
        "commissionExpensesPercent": 0.0,
        "perUnitAdditionalExpense": 2,
        "batchAdditionalExpense": 50,
        "supplierPriceBeforeDiscount": 450,
        "ozonCommissionPercent": 0.21,
        "workScheme": "FBS",
        "supplyCluster": "Воронеж",
        "deliveryCluster": "Самара",
        "fbsShipmentProcessingRub": 30,
        "itemIssuanceRub": 25,
        "buyoutPercent": 88,
        "otherServicesPercent": 0.015,
        "coInvestmentPercent": 0.01,
        "taxSystem": "АУСН-доходы",
        "taxRate": 0.08,
        "vatPercent": 0.2,
    },
    {
        "productName": "case_no_tax",
        "purchasePrice": 60,
        "batchQuantity": 200,
        "lengthCm": 10,
        "widthCm": 8,
        "heightCm": 4,
        "commissionExpensesPercent": 0.0,
        "perUnitAdditionalExpense": 1,
        "batchAdditionalExpense": 0,
        "supplierPriceBeforeDiscount": 180,
        "ozonCommissionPercent": 0.19,
        "workScheme": "FBO",
        "supplyCluster": "Воронеж",
        "deliveryCluster": "Краснодар",
        "fbsShipmentProcessingRub": 0,
        "itemIssuanceRub": 25,
        "buyoutPercent": 92,
        "otherServicesPercent": 0.0,
        "coInvestmentPercent": 0.0,
        "taxSystem": "Не считать налог",
        "taxRate": 0.06,
        "vatPercent": "",
    },
    {
        "productName": "case_vat_and_usn_dr",
        "purchasePrice": 500,
        "batchQuantity": 10,
        "lengthCm": 40,
        "widthCm": 25,
        "heightCm": 20,
        "commissionExpensesPercent": 0.02,
        "perUnitAdditionalExpense": 20,
        "batchAdditionalExpense": 300,
        "supplierPriceBeforeDiscount": 2200,
        "ozonCommissionPercent": 0.2,
        "workScheme": "FBO",
        "supplyCluster": "Воронеж",
        "deliveryCluster": "Санкт-Петербург и СЗО",
        "fbsShipmentProcessingRub": 0,
        "itemIssuanceRub": 25,
        "buyoutPercent": 85,
        "otherServicesPercent": 0.025,
        "coInvestmentPercent": 0.07,
        "taxSystem": "УСН Д-Р",
        "taxRate": 0.15,
        "vatPercent": 0.2,
    },
]


FORMULA_COLUMNS = [
    "H",
    "I",
    "L",
    "M",
    "P",
    "Q",
    "R",
    "V",
    "W",
    "Z",
    "AA",
    "AC",
    "AD",
    "AF",
    "AG",
    "AH",
    "AI",
    "AM",
    "AO",
    "AP",
    "AQ",
    "AR",
    "AS",
    "AT",
    "AU",
    "AV",
    "AW",
]


class ExcelParityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dictionaries = load_dictionaries()

    def _assert_value_equal(self, a, b, column):
        if isinstance(a, (int, float)) and isinstance(b, (int, float)):
            self.assertAlmostEqual(float(a), float(b), places=9, msg=f"Column {column}")
            return
        self.assertEqual(a, b, msg=f"Column {column}")

    def test_parity_with_reference_excel_logic(self):
        for idx, payload in enumerate(CASES):
            with self.subTest(case=idx + 1, name=payload["productName"]):
                actual = calculate_unit_economics(payload, dictionaries=self.dictionaries)["columns"]
                expected = reference_excel_calculation(payload, dictionaries=self.dictionaries)

                for column in FORMULA_COLUMNS:
                    self._assert_value_equal(actual[column], expected[column], column)


if __name__ == "__main__":
    unittest.main()

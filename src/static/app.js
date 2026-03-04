const FIELDS = [
  { key: "productName", label: "Название товара", type: "text", value: "Тестовый товар" },
  { key: "purchasePrice", label: "Цена закупки (B)", type: "number", value: 250 },
  { key: "batchQuantity", label: "Количество в партии (C)", type: "number", value: 20 },
  { key: "lengthCm", label: "Длина, см (D)", type: "number", value: 20 },
  { key: "widthCm", label: "Ширина, см (E)", type: "number", value: 15 },
  { key: "heightCm", label: "Высота, см (F)", type: "number", value: 10 },
  { key: "commissionExpensesPercent", label: "Комиссионные расходы, % (G)", type: "number", step: "0.001", value: 0.03 },
  { key: "perUnitAdditionalExpense", label: "Расходы на ед., руб (J)", type: "number", value: 12 },
  { key: "batchAdditionalExpense", label: "Расходы на партию, руб (K)", type: "number", value: 150 },
  { key: "supplierPriceBeforeDiscount", label: "Цена поставщика до скидок (N)", type: "number", value: 790 },
  { key: "ozonCommissionPercent", label: "Комиссия OZON, % (O)", type: "number", step: "0.001", value: 0.25 },
  { key: "workScheme", label: "Схема работы (S)", type: "select", options: ["FBO", "FBS"], value: "FBO" },
  { key: "supplyCluster", label: "Кластер поставки (T)", type: "text", value: "Воронеж" },
  { key: "deliveryCluster", label: "Кластер доставки (U)", type: "text", value: "Москва, МО и Дальние регионы" },
  { key: "fbsShipmentProcessingRub", label: "Обработка отправления FBS (X)", type: "number", value: 0 },
  { key: "itemIssuanceRub", label: "Выдача товара (Y)", type: "number", value: 25 },
  { key: "buyoutPercent", label: "% выкупа (AB)", type: "number", value: 95 },
  { key: "otherServicesPercent", label: "% на другие услуги (AE)", type: "number", step: "0.001", value: 0.02 },
  { key: "coInvestmentPercent", label: "% соинвеста (AJ)", type: "number", step: "0.001", value: 0.05 },
  {
    key: "taxSystem",
    label: "Система налогообложения (AK)",
    type: "select",
    options: ["УСН-доходы", "УСН Д-Р", "АУСН-доходы", "АУСН Д-Р", "Не считать налог"],
    value: "УСН-доходы",
  },
  { key: "taxRate", label: "Ставка налога (AL)", type: "number", step: "0.001", value: 0.06 },
  { key: "vatPercent", label: "НДС % (AN)", type: "number", step: "0.001", value: 0 },
];

const COLUMN_LABELS = {
  A: "Название товара",
  B: "Цена закупки",
  C: "Количество шт. в партии",
  D: "Длина (см)",
  E: "Ширина (см)",
  F: "Высота (см)",
  G: "Комиссинные расходы (%)",
  H: "Комиссионные расходы (руб)",
  I: "Стоимость партии",
  J: "Расходы на ед.товара",
  K: "Расходы на партию товара",
  L: "Стоимость партии после отгрузки",
  M: "Себестоимость единицы",
  N: "Цена поставщика до скидок OZON",
  O: "Комиссия OZON %",
  P: "Комиссия OZON",
  Q: "Эквайринг",
  R: "Объём товара (л)",
  S: "Схема работы",
  T: "Кластер поставки",
  U: "Кластер доставки",
  V: "Базовый тариф",
  W: "Наценка",
  X: "Обработка отправления FBS",
  Y: "Выдача товара",
  Z: "Итого логистика доставки",
  AA: "Обратная логистика",
  AB: "% выкупа",
  AC: "Итого логистика",
  AD: "% логистики от выручки",
  AE: "% на другие услуги",
  AF: "Другие услуги, руб.",
  AG: "Всего удержаний OZON",
  AH: "Всего удержаний OZON (%)",
  AI: "К оплате поставщику",
  AJ: "% соинвеста",
  AK: "Система налогообложения",
  AL: "Ставка налога",
  AM: "Сумма реализации",
  AN: "НДС %",
  AO: "НДС руб.",
  AP: "Налоговая база",
  AQ: "Налог (А)УСН",
  AR: "Итого налогов",
  AS: "Налоги в % от выручки",
  AT: "Прибыль на единицу",
  AU: "Прибыль на партию",
  AV: "Маржинальность",
  AW: "ROI",
};

function createField(field) {
  const wrapper = document.createElement("div");
  wrapper.className = "field";

  const label = document.createElement("label");
  label.htmlFor = field.key;
  label.textContent = field.label;

  let input;
  if (field.type === "select") {
    input = document.createElement("select");
    field.options.forEach((optionValue) => {
      const option = document.createElement("option");
      option.value = optionValue;
      option.textContent = optionValue;
      if (optionValue === field.value) option.selected = true;
      input.appendChild(option);
    });
  } else {
    input = document.createElement("input");
    input.type = field.type;
    if (field.step) input.step = field.step;
    input.value = field.value;
  }

  input.id = field.key;
  input.name = field.key;

  wrapper.append(label, input);
  return wrapper;
}

function collectPayload() {
  const payload = {};

  FIELDS.forEach((field) => {
    const el = document.getElementById(field.key);
    const raw = el.value;

    if (field.type === "number") {
      payload[field.key] = raw === "" ? 0 : Number(raw);
      return;
    }

    payload[field.key] = raw;
  });

  return payload;
}

function renderResult(result) {
  const tbody = document.querySelector("#result-table tbody");
  tbody.innerHTML = "";

  const columns = result.columns || {};
  const keys = Object.keys(columns).sort((a, b) => {
    if (a.length !== b.length) return a.length - b.length;
    return a.localeCompare(b);
  });

  keys.forEach((column) => {
    const tr = document.createElement("tr");

    const tdCol = document.createElement("td");
    tdCol.textContent = column;

    const tdName = document.createElement("td");
    tdName.textContent = COLUMN_LABELS[column] || "";

    const tdVal = document.createElement("td");
    const val = columns[column];
    tdVal.textContent = typeof val === "number" ? String(Math.round(val * 1000000) / 1000000) : String(val);

    tr.append(tdCol, tdName, tdVal);
    tbody.appendChild(tr);
  });

  const summary = document.getElementById("summary");
  summary.textContent = `Прибыль на единицу (AT): ${columns.AT ?? ""} | Маржинальность (AV): ${columns.AV ?? ""} | ROI (AW): ${columns.AW ?? ""}`;
}

async function calculate() {
  const payload = collectPayload();

  const response = await fetch("/calculate", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });

  const json = await response.json();
  if (!response.ok) {
    throw new Error(json.error || "Calculation error");
  }

  renderResult(json);
}

function boot() {
  const form = document.getElementById("calc-form");
  FIELDS.forEach((field) => form.appendChild(createField(field)));

  const button = document.getElementById("calculate");
  button.addEventListener("click", async () => {
    try {
      await calculate();
    } catch (error) {
      alert(error.message);
    }
  });
}

boot();

# OZON Unit Economics Calculator

## Быстрый деплой из GitHub

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://dashboard.render.com/blueprint/new?repo=https%3A%2F%2Fgithub.com%2Fkodzoevb-a11y%2Funit-economics)

## Что сделано
- Разобран Excel-файл `/Users/bogdankodzoev/Downloads/Юнитка OZON.xlsx`.
- Выгружены справочники в `data/dictionaries.json`.
- Реализована чистая функция расчёта: `src/calculate_unit_economics.py`.
- Поднят минимальный backend + frontend калькулятор:
  - `POST /calculate`
  - UI: `src/static/index.html`
- Добавлены тесты паритета формул с reference-реализацией Excel-логики.

## Запуск

```bash
cd /Users/bogdankodzoev/Documents/космос/сайт/ozon-unit-economics/src
python3 server.py
```

Открыть: `http://127.0.0.1:8000`

## API

### POST /calculate

Request: соответствует `docs/input.schema.json`.

Response: соответствует `docs/output.schema.json`.

## Файлы

- `docs/excel_mapping.md` — классификация полей + формулы и зависимости.
- `docs/input.schema.json` — input DTO schema.
- `docs/output.schema.json` — output DTO schema.
- `data/volume_ranges.json` — volume ranges.
- `data/logistics_tariff_tables.json` — таблицы тарифов логистики.
- `data/markups_by_cluster.json` — наценки по кластерам.
- `data/tax_system_mapping.json` — маппинг системы налогообложения.
- `data/commissions_mapping.json` — маппинг комиссий.
- `data/dictionaries.json` — агрегат всех словарей.
- `src/calculate_unit_economics.py` — чистый расчётный модуль.
- `src/calculateUnitEconomics.py` — алиас с requested naming.
- `src/server.py` — минимальный backend.
- `src/static/*` — минимальный frontend.
- `tests/test_excel_parity.py` — parity-тесты.

## Перегенерация словарей и модели

```bash
cd /Users/bogdankodzoev/Documents/космос/сайт/ozon-unit-economics/src
python3 extract_excel_artifacts.py
```

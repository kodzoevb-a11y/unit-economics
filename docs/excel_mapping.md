# Разбор листа "Расчёт юнит-экономики"

Источник: `/Users/bogdankodzoev/Downloads/Юнитка OZON.xlsx`, лист `Расчёт юнит-экономики`, строка шаблона `10`.

## 1) Классификация полей

### Input (ввод руками)
- `A` Название товара
- `B` Цена закупки
- `C` Количество шт. в партии
- `D` Длина (см)
- `E` Ширина (см)
- `F` Высота (см)
- `G` Комиссионные расходы (%)
- `J` Расходы на ед. товара
- `K` Расходы на партию товара
- `N` Цена поставщика до скидок OZON
- `O` Комиссия OZON %
- `S` Схема работы
- `T` Кластер поставки
- `U` Кластер доставки
- `X` Обработка отправления FBS
- `AB` % выкупа
- `AE` % на другие услуги
- `AJ` % соинвеста
- `AK` Система налогообложения
- `AL` Ставка налога
- `AN` НДС %

### Фиксированное значение шаблона
- `Y = 25` (Выдача товара)

### Рассчитываемые формулами
- `H, I, L, M, P, Q, R, V, W, Z, AA, AC, AD, AF, AG, AH, AI, AM, AO, AP, AQ, AR, AS, AT, AU, AV, AW`

### Тянутся из справочников/листов (lookup)
- `V` Базовый тариф: lookup в `Справочник!I:J` и `Логистика с 6 апреля 2026г.!D:I / P:U`
- `W` Наценка: lookup в `Логистика с 6 апреля 2026г.!K:L`
- `AP` Налоговая база: lookup `taxSystem -> id` в `Справочник!C:D`
- `O` Комиссия OZON %: в Excel это manual input, но есть отдельный лист `Комиссии...` для маппинга

## 2) Формулы и зависимости (output = f(inputs, lookups))

- `H = f(G, B, C) = G*B*C`
  - deps: `G, B, C`
- `I = f(B, C, H) = B*C + H`
  - deps: `B, C, H`
- `L = f(I, J, C, K) = I + J*C + K`
  - deps: `I, J, C, K`
- `M = f(L, C) = IFERROR(L/C, 0)`
  - deps: `L, C`
- `P = f(O, N) = O*N`
  - deps: `O, N`
- `Q = f(N) = N*2%`
  - deps: `N`
- `R = f(D, E, F) = ROUNDUP(IF(vol<=1, vol, ROUNDUP(vol,1)),1)`, где `vol=(D/100)*(E/100)*(F/100)*1000`
  - deps: `D, E, F`
- `V = f(S, R, T, U, N, volumeRanges, logisticsTariffTables)`
  - Excel: `IF(S="FBO", VLOOKUP(VLOOKUP(R,Справочник!I:J,2,1)&T&U,Логистика!D:I,IF(N<=300,5,6),0), IF(S="FBS", VLOOKUP(...,Логистика!P:U,...),"Нет схемы"))`
  - deps: `S, R, T, U, N` + lookups `Справочник I:J`, `Логистика D:I/P:U`
- `W = f(T, U, S, N, markupsByCluster) = IFERROR(IF(OR(T=U,S="FBS"),0,VLOOKUP(U,Логистика!K:L,2,0))*N,"")`
  - deps: `T, U, S, N` + lookup `Логистика K:L`
- `Z = f(V, W, X, Y) = IFERROR(V+W+X+Y,"")`
  - deps: `V, W, X, Y`
- `AA = f(V) = V`
  - deps: `V`
- `AC = f(AB, Z, AA) = IFERROR((100/AB)*Z + (100/AB-1)*AA,0)`
  - deps: `AB, Z, AA`
- `AD = f(AC, N) = IFERROR(AC/N,"")`
  - deps: `AC, N`
- `AF = f(AE, N) = AE*N`
  - deps: `AE, N`
- `AG = f(P, Q, AC, AF) = P+Q+AC+AF`
  - deps: `P, Q, AC, AF`
- `AH = f(AG, N) = IFERROR(AG/N,"")`
  - deps: `AG, N`
- `AI = f(N, AG) = N-AG`
  - deps: `N, AG`
- `AM = f(AK, N, AJ) = IF(AK="","",N*(1-AJ))`
  - deps: `AK, N, AJ`
- `AO = f(AN, AM) = IFERROR(IF(AN="",0,AM*AN/(1+AN)),"")`
  - deps: `AN, AM`
- `AP = f(AK, AM, AO, AI, M, taxSystemMapping)`
  - Excel: `IFERROR(IF(VLOOKUP(AK,Справочник!C:D,2,0)=1,AM-AO,IF(...=2,AI-M-AO,IF(...=3,0,0))),"")`
  - deps: `AK, AM, AO, AI, M` + lookup `Справочник C:D`
- `AQ = f(AP, AL) = IFERROR(IF(AP*AL<0,0,AP*AL),"")`
  - deps: `AP, AL`
- `AR = f(AQ, AO) = IFERROR(AQ+AO,"")`
  - deps: `AQ, AO`
- `AS = f(AR, N) = IFERROR(AR/N,"")`
  - deps: `AR, N`
- `AT = f(AI, AR, M) = IFERROR(AI-AR-M,"")`
  - deps: `AI, AR, M`
- `AU = f(AT, C) = IFERROR(AT*C,"")`
  - deps: `AT, C`
- `AV = f(AT, N) = IFERROR(AT/N,"")`
  - deps: `AT, N`
- `AW = f(AT, M) = IFERROR(AT/M,"")`
  - deps: `AT, M`

## 3) DTO / JSON-схемы

- `docs/input.schema.json`
- `docs/output.schema.json`

## 4) Dictionaries

Сформированы отдельными структурами:
- `data/volume_ranges.json`
- `data/logistics_tariff_tables.json`
- `data/markups_by_cluster.json`
- `data/tax_system_mapping.json`
- `data/commissions_mapping.json`

И дополнительно агрегированы в:
- `data/dictionaries.json`

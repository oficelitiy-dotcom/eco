'use client'

import { useState } from 'react'

// Поставщики (от кого покупаем сырьё), сгруппированы по менеджерам.
// Остаток долга: плюс = долг, минус = аванс.
type Supplier = { name: string; debt: number; note?: string }
type Manager = { title: string; suppliers: Supplier[] }

const MANAGERS: Manager[] = [
  {
    title: 'Транзит Кристина',
    suppliers: [
      // синхронизировано с отчётом «Долги менеджера Транзит» на утро 07.07.2026
      { name: 'Агроторг', debt: 3773115 },
      { name: 'Альбина', debt: 37000, note: 'внимание — май' },
      { name: 'Альбина (июнь)', debt: 73000, note: 'внимание — июнь' },
      { name: 'Анатолий Орёл', debt: -8752, note: 'аванс' },
      { name: 'Брянконфи', debt: 203240 },
      { name: 'Владимир Людиново', debt: 61 },
      { name: 'Вторпроект Белгород', debt: 10340 },
      { name: 'Глобалтрейд', debt: 1535818, note: 'сверено с внутр. учётом' },
      { name: 'Дина Орёл', debt: 152250 },
      { name: 'ИП Алексеев', debt: 274 },
      { name: 'ИП Голофаева', debt: 211706, note: 'сверено с внутр. учётом' },
      { name: 'Комоза', debt: 213610 },
      { name: 'Максим гофратара', debt: 339060, note: '−500 000 налом 13.07' },
      { name: 'МПК Коломинский', debt: -168386, note: 'аванс (закупки 02.07+10.07 вычтены)' },
      { name: 'Никита ангары', debt: -12, note: 'аванс' },
      { name: 'Орион', debt: 319377 },
      { name: 'Предо', debt: 582011 },
      { name: 'Сергей Тула', debt: 106 },
      { name: 'Артем Беларус', debt: 6600, note: 'внимание' },
      { name: 'Рустара', debt: 73500, note: 'внимание' },
      { name: 'Сергей Курск (ИП Исиев, ИП Иванов)', debt: 0, note: 'оплата 09.07' },
      { name: 'Сергиево-Посадский МПК', debt: -537949, note: 'аванс (закупки по приёмке)' },
      { name: 'Тандер', debt: 0 },
      { name: 'Тарас', debt: 28, note: 'оплата 10.07 222 500' },
      { name: 'Техинвест', debt: 41900, note: 'внимание' },
      { name: 'Технопарк СМ', debt: 712305, note: 'сверено с внутр. учётом' },
      { name: 'Зелёный город', debt: 0, note: 'оплата 10.07 222 500 — расчёт закрыт' },
      { name: 'Метро Кэш энд Керри', debt: -10000, note: 'аванс (оплаты 50к+10к)' },
      { name: 'Можайский МПК', debt: -162000, note: 'аванс (оплата 14.07 162 000)' },
      { name: 'БПК', debt: 0, note: 'оплата 13.07 30 000 — расчёт закрыт' },
      { name: 'Цессор', debt: -73, note: 'оплата 14.07 налом 153 900' },
      { name: 'Чистая планета б/н', debt: 834658 },
      { name: 'Чистая планета нал', debt: 193370, note: 'ИП Натаров (наличка)' },
    ],
  },
  {
    title: 'Менеджер Брянск',
    suppliers: [
      // поставщиков добавим — скинь список с остатками
    ],
  },
]

// Лист отгрузок (тест на актах 25.06). Покупка = цена/поставщик ОТ РУКИ; продажа = печатный учёт ЭКОГРАД.
type Shipment = { date: string; act: string; vehicle: string; supplier: string; dest: string; material: string; weight: number; buy: number; sell: number; logistics?: number; buyWeight?: number }
const SHIPMENTS: Shipment[] = [
  { date: '2026-06-25', act: '2772', vehicle: 'Р253КУ32', supplier: 'Менеджер Брянск', dest: 'ББФ', material: 'картон',          weight: 800,   buy: 9.64, sell: 9.71 },
  { date: '2026-06-25', act: '2771', vehicle: 'К985АО32', supplier: 'Менеджер Брянск', dest: 'ББФ', material: 'картон (мягкая)',         weight: 3280,  buy: 6.59, sell: 9.71 },
  { date: '2026-06-25', act: '2770', vehicle: 'О518ММ32', supplier: 'Максим гофратара', dest: 'ББФ', material: 'тюк картон (тех.обрезь)', weight: 12840, buy: 9.90, sell: 10.67 },
  { date: '2026-06-25', act: '2769', vehicle: 'Р225УС32', supplier: 'Менеджер Брянск', dest: 'ББФ', material: 'картон',                  weight: 740,   buy: 9.64, sell: 9.71 },
  { date: '2026-06-25', act: '2768', vehicle: 'Р253КУ32', supplier: 'Менеджер Брянск', dest: 'ББФ', material: 'картон',                  weight: 2010,  buy: 9.64, sell: 9.71 },
  { date: '2026-06-25', act: '2765', vehicle: 'Р288КО32', supplier: 'Менеджер Брянск', dest: 'ББФ', material: 'картон',                  weight: 590,   buy: 9.64, sell: 9.71 },
  { date: '2026-06-25', act: '2764', vehicle: 'О668РХ32', supplier: 'Кравцова',        dest: 'ББФ', material: 'картон',          weight: 898,   buy: 9.64, sell: 9.71 },
  { date: '2026-06-25', act: '2764', vehicle: 'О668РХ32', supplier: 'Менеджер Брянск', dest: 'ББФ', material: 'картон',          weight: 602,   buy: 9.64, sell: 9.71 },
  { date: '2026-06-25', act: '2762', vehicle: 'Р253КУ32', supplier: 'Менеджер Брянск', dest: 'ББФ', material: 'картон',                  weight: 970,   buy: 9.64, sell: 9.71 },
  // 26.06 (ББФ). Покупка/поставщик от руки; продажа = транзит факт (прайс 25.06: картон 10.31 / тех.обрезь→тюк 11.28)
  { date: '2026-06-26', act: '2790', vehicle: 'О357РТ32', supplier: 'Менеджер Брянск', dest: 'ББФ', material: 'картон (мал.кипы)',        weight: 640,   buy: 9.64,  sell: 10.25 },
  { date: '2026-06-26', act: '2779', vehicle: 'Р253КУ32', supplier: 'Менеджер Брянск', dest: 'ББФ', material: 'картон (мал.кипы)',        weight: 980,   buy: 9.64,  sell: 10.25 },
  { date: '2026-06-26', act: '2780', vehicle: 'О357РТ32', supplier: 'Менеджер Брянск', dest: 'ББФ', material: 'картон (мал.кипы)',        weight: 510,   buy: 9.64,  sell: 10.25 },
  { date: '2026-06-26', act: '2786', vehicle: 'Н872УВ32', supplier: 'Менеджер Брянск', dest: 'ББФ', material: 'картон (мал.кипы)',        weight: 520,   buy: 9.64,  sell: 10.25 },
  { date: '2026-06-26', act: '2787', vehicle: 'Н872УВ32', supplier: 'Кравцова',        dest: 'ББФ', material: 'картон (мал.кипы)',        weight: 629,   buy: 9.64,  sell: 10.25 },
  { date: '2026-06-26', act: '2787', vehicle: 'Н872УВ32', supplier: 'Менеджер Брянск', dest: 'ББФ', material: 'картон (мал.кипы)',        weight: 771,   buy: 9.64,  sell: 10.25 },
  { date: '2026-06-26', act: '2784', vehicle: 'Р253КУ32', supplier: 'Менеджер Брянск', dest: 'ББФ', material: 'картон (навалом)',         weight: 2190,  buy: 10.40, sell: 10.25 },
  { date: '2026-06-26', act: '2789', vehicle: 'О328УУ32', supplier: 'Брянконфи',       dest: 'ББФ', material: 'картон (навалом)',         weight: 12840, buy: 9.50,  sell: 10.25, logistics: 12000 },
  { date: '2026-06-26', act: '2788', vehicle: 'О518ММ32', supplier: 'Максим гофратара',dest: 'ББФ', material: 'тюк картон (тех.обрезь)',  weight: 13580, buy: 9.90,  sell: 11.22 },
  { date: '2026-06-26', act: '2783', vehicle: 'О518ММ32', supplier: 'Тарас',           dest: 'ББФ', material: 'картон (навалом)',         weight: 18660, buy: 9.20,  sell: 10.25, logistics: 11000 },
  { date: '2026-06-26', act: '2778', vehicle: 'О081УК32', supplier: 'Глобалтрейд',     dest: 'ББФ', material: 'картон (навалом)',         weight: 2960,  buy: 9.50,  sell: 10.25 },
  { date: '2026-06-26', act: '2776', vehicle: 'К750СС750', supplier: 'Глобалтрейд',    dest: 'ББФ', material: 'картон (мал.кипы)',        weight: 3160,  buy: 9.50,  sell: 10.25 },
  { date: '2026-06-26', act: '2774', vehicle: 'Н348ВЕ32', supplier: 'Менеджер Брянск', dest: 'ББФ', material: 'картон (навалом)',         weight: 9760,  buy: 10.95, sell: 10.25 },
  // 27.06 (ББФ)
  { date: '2026-06-27', act: '2794', vehicle: 'А709МВ57', supplier: 'Дина Орёл',       dest: 'ББФ', material: 'картон (навалом)',         weight: 8580,  buy: 10.20, sell: 10.25 },
  { date: '2026-06-27', act: '2792', vehicle: 'А709МВ57', supplier: 'Дина Орёл',       dest: 'ББФ', material: 'картон (навалом)',         weight: 8300,  buy: 10.20, sell: 10.25 },
  { date: '2026-06-27', act: '2795', vehicle: 'Р994ОА32', supplier: 'Глобалтрейд',     dest: 'ББФ', material: 'картон (мал.кипы)',        weight: 4580,  buy: 8.50,  sell: 10.25 },
  { date: '2026-06-27', act: '2793', vehicle: 'О357РТ32', supplier: 'Менеджер Брянск', dest: 'ББФ', material: 'картон (мал.кипы)',        weight: 680,   buy: 9.64,  sell: 10.25 },
  // 28.06 (ББФ)
  { date: '2026-06-28', act: '2797', vehicle: 'А709МВ57', supplier: 'Дина Орёл',       dest: 'ББФ', material: 'картон (навалом)',         weight: 8620,  buy: 10.20, sell: 10.25 },
  { date: '2026-06-28', act: '2798', vehicle: 'К750СС750', supplier: 'Глобалтрейд',    dest: 'ББФ', material: 'картон (навалом)',         weight: 2560,  buy: 9.50,  sell: 10.25 },
  // Промсталь (полигон). Продажа = транзит факт 10.70; покупка от руки
  { date: '2026-06-26', act: '2782', vehicle: 'О706ТА32', supplier: 'МПК Коломенский', dest: 'Промсталь', material: 'тюк картон',          weight: 18023, buy: 3.00,  sell: 10.51, logistics: 42000 },
  { date: '2026-06-28', act: '2796', vehicle: 'Р321ВЕ32', supplier: 'Орион',           dest: 'Промсталь', material: 'тюк картон',          weight: 18796, buy: 7.50,  sell: 10.51 },
  // Фиалкаускас (плёнка) 26.06 — закупка с Кравцова; продажа = транзит из прайса Фиалкаускас
  { date: '2026-06-26', act: 'Фиалкаускас', vehicle: '—', supplier: 'Кравцова', dest: 'Фиалкаускас', material: 'пвд цвет',    weight: 5686,  buy: 17.94, sell: 21.07 },
  { date: '2026-06-26', act: 'Фиалкаускас', vehicle: '—', supplier: 'Кравцова', dest: 'Фиалкаускас', material: 'стрейч цвет', weight: 1378,  buy: 17.94, sell: 21.07 },
  { date: '2026-06-26', act: 'Фиалкаускас', vehicle: '—', supplier: 'Кравцова', dest: 'Фиалкаускас', material: 'стрейч',      weight: 10368, buy: 23.50, sell: 27.43, logistics: 22000 },
  // Покупка у базы Кравцова, продажа Рустара (биг беги, без акта) и Баладин (ПЭТ, наличка, акт 29.06)
  { date: '2026-06-25', act: 'без акта', vehicle: '—', supplier: 'Кравцова', dest: 'Рустара',    material: 'биг бег 2',   weight: 4430,  buy: 28.31, sell: 33.79 },
  { date: '2026-06-25', act: 'без акта', vehicle: '—', supplier: 'Кравцова', dest: 'Рустара',    material: 'биг бег 4',   weight: 11130, buy: 20.36, sell: 25.84, logistics: 38000 },
  { date: '2026-06-29', act: 'наличка',  vehicle: '—', supplier: 'Кравцова', dest: 'ИП Баладин', material: 'ПЭТ бутылка', weight: 10215, buy: 12.37, sell: 19 },
  // Рустара акт 1 (30.06, весовой О023МХ46) — купля у Сергей Курск (ИП Исаев); логистика 39 000 без НДС
  { date: '2026-06-30', act: 'весовой', vehicle: 'О023МХ46', supplier: 'Сергей Курск (ИП Исаев)', dest: 'Рустара', material: 'биг бег 2-стропные', weight: 7720, buy: 26, sell: 33.79, logistics: 39000 },
  { date: '2026-06-30', act: 'весовой', vehicle: 'О023МХ46', supplier: 'Сергей Курск (ИП Исаев)', dest: 'Рустара', material: 'биг бег 4-стропные', weight: 2475, buy: 16, sell: 25.84 },
  // Рустара акт 2 (29.06, весовой О706ТА32) — купля у Менеджер Брянск; логистика 38 000 без НДС
  { date: '2026-06-29', act: 'весовой', vehicle: 'О706ТА32', supplier: 'Менеджер Брянск', dest: 'Рустара', material: 'биг бег 2-стропные', weight: 10700, buy: 29.5, sell: 33.79, logistics: 38000 },
  { date: '2026-06-29', act: 'весовой', vehicle: 'О706ТА32', supplier: 'Менеджер Брянск', dest: 'Рустара', material: 'биг бег 4-стропные', weight: 6800, buy: 21, sell: 25.84 },
  // Технопласт-МСК 26.06 — купля у базы Кравцова 4,71, продажа транзит 9,14 (пп ящик пресс)
  { date: '2026-06-26', act: 'б/н', vehicle: 'р184СЕ40', supplier: 'Кравцова', dest: 'Технопласт', material: 'пп ящик (пресс)', weight: 10320, buy: 4.71, sell: 9.14 },
  // Рустара весовой 30.06 (Р164ВС32) — купля у Менеджер Брянск; логистика 41 000 без НДС
  { date: '2026-06-30', act: 'весовой', vehicle: 'Р164ВС32', supplier: 'Менеджер Брянск', dest: 'Рустара', material: 'биг бег 2-стропные', weight: 6030, buy: 27, sell: 33.79, logistics: 41000 },
  { date: '2026-06-30', act: 'весовой', vehicle: 'Р164ВС32', supplier: 'Менеджер Брянск', dest: 'Рустара', material: 'биг бег 4-стропные', weight: 8710, buy: 19, sell: 25.84 },
  // Промсталь 30.06 акт 2826 — ПОСТАВЩИК СМЕНИЛСЯ: Цессор (было Коломна 3); купля 7, продажа транзит 10,51; логистика 45 000 без НДС
  { date: '2026-06-30', act: '2826', vehicle: 'О706ТА32', supplier: 'Цессор', dest: 'Промсталь', material: 'тюк картон (МС-5Б)', weight: 21980, buy: 7.00, sell: 10.51, logistics: 45000 },
  // Промсталь 30.06 акт 2851 — Коломна (МПК Коломенский) 3, продажа транзит 10,51; логистика 45 000 без НДС
  { date: '2026-06-30', act: '2851', vehicle: 'Н673ММ39', supplier: 'МПК Коломенский', dest: 'Промсталь', material: 'тюк картон (МС-5Б)', weight: 19158, buy: 3.00, sell: 10.51, logistics: 45000 },
  // ББФ 30.06 — 11 актов макулатура МС-5Б (мал.кипы); закупка Менеджер Брянск (в долг не идёт, только маржа); продажа транзит 10,25
  { date: '2026-06-30', act: '2833', vehicle: 'Р253КУ32', supplier: 'Менеджер Брянск', dest: 'ББФ', material: 'картон (мал.кипы)', weight: 1500, buy: 9.64, sell: 10.25 },
  { date: '2026-06-30', act: '2838', vehicle: 'Н872УВ32', supplier: 'Менеджер Брянск', dest: 'ББФ', material: 'картон (мал.кипы)', weight: 870,  buy: 9.64, sell: 10.25 },
  { date: '2026-06-30', act: '2840', vehicle: 'К985АО32', supplier: 'Менеджер Брянск', dest: 'ББФ', material: 'картон (мал.кипы)', weight: 3940, buy: 10.00, sell: 10.25 },
  { date: '2026-06-30', act: '2841', vehicle: 'Р225УС32', supplier: 'Менеджер Брянск', dest: 'ББФ', material: 'картон (мал.кипы)', weight: 380,  buy: 9.64, sell: 10.25 },
  { date: '2026-06-30', act: '2843', vehicle: 'О957ВО32', supplier: 'Менеджер Брянск', dest: 'ББФ', material: 'картон (мал.кипы)', weight: 1510, buy: 9.64, sell: 10.25 },
  { date: '2026-06-30', act: '2846', vehicle: 'Р253КУ32', supplier: 'Менеджер Брянск', dest: 'ББФ', material: 'картон (мал.кипы)', weight: 840,  buy: 9.64, sell: 10.25 },
  { date: '2026-06-30', act: '2847', vehicle: 'О081УК32', supplier: 'Менеджер Брянск', dest: 'ББФ', material: 'картон (мал.кипы)', weight: 2820, buy: 9.50, sell: 10.25 },
  { date: '2026-06-30', act: '2848', vehicle: 'Р288КО32', supplier: 'Менеджер Брянск', dest: 'ББФ', material: 'картон (мал.кипы)', weight: 1230, buy: 10.40, sell: 10.25 },
  { date: '2026-06-30', act: '2849', vehicle: 'Н872УВ32', supplier: 'Менеджер Брянск', dest: 'ББФ', material: 'картон (мал.кипы)', weight: 1020, buy: 9.64, sell: 10.25 },
  { date: '2026-06-30', act: '2850', vehicle: 'О957ВО32', supplier: 'Менеджер Брянск', dest: 'ББФ', material: 'картон (мал.кипы)', weight: 1210, buy: 9.64, sell: 10.25 },
  { date: '2026-06-30', act: '2853', vehicle: 'Р994ОА32', supplier: 'Менеджер Брянск', dest: 'ББФ', material: 'картон (мал.кипы)', weight: 2580, buy: 9.50, sell: 10.25 },
  // 01.07 из таблицы — закупка на вес отгрузки, продажа на вес приёмки (транзит с 01.07: картон 11,22 / тюк 12,19 / Промсталь полигон 11,48)
  { date: '2026-07-01', act: 'таблица', vehicle: 'О957ВО32', supplier: 'Менеджер Брянск', dest: 'ББФ', material: 'картон', weight: 210,   buy: 10.64, sell: 11.22 },
  { date: '2026-07-01', act: 'таблица', vehicle: 'Н872УВ32', supplier: 'Менеджер Брянск', dest: 'ББФ', material: 'картон', weight: 850,   buy: 10.64, sell: 11.22 },
  { date: '2026-07-01', act: 'таблица', vehicle: 'К750СС750', supplier: 'ГлобалТрейд',    dest: 'ББФ', material: 'тюк картон', weight: 3020,  buy: 9.50, sell: 12.19 },
  { date: '2026-07-01', act: 'таблица', vehicle: 'Р253КУ32', supplier: 'Менеджер Брянск', dest: 'ББФ', material: 'тюк картон', weight: 1460,  buy: 11.14, sell: 12.19 },
  { date: '2026-07-01', act: 'таблица', vehicle: 'Р147КЕ32', supplier: 'Менеджер Брянск', dest: 'ББФ', material: 'тюк картон', weight: 3720,  buy: 10.64, sell: 12.19 },
  { date: '2026-07-01', act: 'таблица', vehicle: 'О957ВО32', supplier: 'Менеджер Брянск', dest: 'ББФ', material: 'тюк картон', weight: 900,   buy: 10.64, sell: 12.19 },
  { date: '2026-07-01', act: 'таблица', vehicle: 'Р288КО32', supplier: 'Менеджер Брянск', dest: 'ББФ', material: 'картон', weight: 380,   buy: 10.64, sell: 11.22 },
  { date: '2026-07-01', act: 'таблица', vehicle: 'МАН О518ММ', supplier: 'Максим гофратара', dest: 'ББФ', material: 'тюк картон', weight: 13180, buy: 10.90, sell: 12.19 },
  { date: '2026-07-01', act: 'таблица', vehicle: 'Н079ММ32', supplier: 'Комоза', dest: 'ББФ', material: 'тюк картон', weight: 10740, buy: 11.75, sell: 12.19 },
  { date: '2026-07-01', act: 'таблица', vehicle: 'М185ОА797', supplier: 'Сергиево-Посадский', dest: 'Промсталь', material: 'тюк картон', weight: 18520, buyWeight: 20180, buy: 3.55, sell: 11.48, logistics: 45000 },
  // 02.07 из таблицы (продажа = транзит-факт; логистика где ≠0). Пп ящик ГлобалТрейд 994 не продан → не в марже, только закупка в долг.
  { date: '2026-07-02', act: 'таблица', vehicle: 'A455ЕН67',  supplier: 'Дина Орёл',        dest: 'Рустара',   material: 'биг бег 2',  weight: 8200,  buy: 25.00, sell: 33.79, logistics: 17500 },
  { date: '2026-07-02', act: 'таблица', vehicle: 'A455ЕН67',  supplier: 'Дина Орёл',        dest: 'Рустара',   material: 'биг бег 4',  weight: 1100,  buyWeight: 1180, buy: 16.00, sell: 25.84, logistics: 17500 },
  { date: '2026-07-02', act: 'таблица', vehicle: 'H150ВЕ32',  supplier: 'Менеджер Брянск',  dest: 'ББФ',       material: 'картон',     weight: 1460,  buy: 10.64, sell: 11.22 },
  { date: '2026-07-02', act: 'таблица', vehicle: 'О518ММ',    supplier: 'Максим гофратара', dest: 'ББФ',       material: 'тюк картон', weight: 11900, buy: 10.90, sell: 12.19 },
  { date: '2026-07-02', act: 'таблица', vehicle: 'О518ММ',    supplier: 'ИП Алексеев',      dest: 'ББФ',       material: 'тюк картон', weight: 19980, buy: 11.30, sell: 12.19 },
  { date: '2026-07-02', act: 'таблица', vehicle: 'К985АО32',  supplier: 'Менеджер Брянск',  dest: 'ББФ',       material: 'картон',     weight: 3300,  buy: 7.61,  sell: 11.22, logistics: 10000 },
  { date: '2026-07-02', act: 'таблица', vehicle: 'H150ВЕ32',  supplier: 'Менеджер Брянск',  dest: 'ББФ',       material: 'картон',     weight: 1470,  buy: 10.64, sell: 11.22 },
  { date: '2026-06-26', act: 'таблица', vehicle: 'FOTON',     supplier: 'Брянск Кравцова',  dest: 'ТД Бумкард', material: 'архив',      weight: 17487, buy: 14.40, sell: 18.03, logistics: 38000 },
  { date: '2026-07-02', act: 'таблица', vehicle: 'FOTON',     supplier: 'МПК Коломинский',  dest: 'Промсталь', material: 'тюк картон', weight: 18538, buyWeight: 20100, buy: 3.00,  sell: 11.48, logistics: 42000 },
  { date: '2026-07-02', act: 'таблица', vehicle: 'H872УВ32',  supplier: 'Менеджер Брянск',  dest: 'ББФ',       material: 'картон',     weight: 900,   buy: 10.64, sell: 11.22 },
  { date: '2026-07-02', act: 'таблица', vehicle: 'H872УВ32',  supplier: 'Менеджер Брянск',  dest: 'ББФ',       material: 'тюк картон', weight: 360,   buy: 10.64, sell: 12.19 },
  { date: '2026-07-02', act: 'таблица', vehicle: 'Р253КУ32',  supplier: 'Менеджер Брянск',  dest: 'ББФ',       material: 'тюк картон', weight: 1320,  buy: 10.64, sell: 12.19 },
  { date: '2026-07-02', act: 'таблица', vehicle: 'Р253КУ32',  supplier: 'Менеджер Брянск',  dest: 'ББФ',       material: 'тюк картон', weight: 2090,  buy: 11.40, sell: 12.19 },
  // 03.07 из таблицы (макулатура). Плёнка Сергей Курск→Техинвест (НДС 22%) — не на доске Кристины.
  { date: '2026-07-03', act: 'таблица', vehicle: 'K720ОН32',  supplier: 'Орион',            dest: 'Промсталь', material: 'тюк картон', weight: 17995, buy: 7.90,  sell: 11.48 },
  { date: '2026-07-03', act: 'таблица', vehicle: 'H921КХ32',  supplier: 'Орион',            dest: 'Промсталь', material: 'тюк картон', weight: 18556, buy: 7.90,  sell: 11.48 },
  { date: '2026-07-03', act: 'таблица', vehicle: 'О518ММ',    supplier: 'Максим гофратара', dest: 'ББФ',       material: 'тюк картон', weight: 12000, buy: 10.90, sell: 12.19 },
  { date: '2026-07-03', act: 'таблица', vehicle: 'Р228РК550', supplier: 'ГлобалТрейд',      dest: 'ББФ',       material: 'картон',     weight: 2500,  buy: 9.50,  sell: 11.22 },
  { date: '2026-07-03', act: 'таблица', vehicle: 'Р288КО32',  supplier: 'Менеджер Брянск',  dest: 'ББФ',       material: 'картон',     weight: 1570,  buy: 10.64, sell: 11.22 },
  { date: '2026-07-03', act: 'таблица', vehicle: 'H150ВЕ32',  supplier: 'Менеджер Брянск',  dest: 'ББФ',       material: 'картон',     weight: 520,   buy: 10.64, sell: 11.22 },
  { date: '2026-07-03', act: 'таблица', vehicle: 'Р253КУ32',  supplier: 'Менеджер Брянск',  dest: 'ББФ',       material: 'картон',     weight: 970,   buy: 10.64, sell: 11.22 },
  { date: '2026-07-03', act: 'таблица', vehicle: 'Р253КУ32',  supplier: 'Менеджер Брянск',  dest: 'ББФ',       material: 'картон',     weight: 980,   buy: 10.64, sell: 11.22 },
  { date: '2026-07-03', act: 'таблица', vehicle: 'О957ВО32',  supplier: 'Менеджер Брянск',  dest: 'ББФ',       material: 'картон',     weight: 2420,  buy: 10.64, sell: 11.22 },
  { date: '2026-07-03', act: 'таблица', vehicle: 'О957ВО32',  supplier: 'Менеджер Брянск',  dest: 'ББФ',       material: 'картон',     weight: 990,   buy: 10.64, sell: 11.22 },
  { date: '2026-07-03', act: 'таблица', vehicle: 'A455ЕН67',  supplier: 'Дина Орёл',        dest: 'ББФ',       material: 'тюк картон', weight: 8420,  buy: 10.20, sell: 12.19 },
  { date: '2026-07-03', act: 'таблица', vehicle: 'О081КУ32',  supplier: 'ГлобалТрейд',      dest: 'ББФ',       material: 'картон',     weight: 2420,  buy: 9.50,  sell: 11.22 },
  { date: '2026-07-03', act: 'таблица', vehicle: 'K750СС750', supplier: 'ГлобалТрейд',      dest: 'ББФ',       material: 'тюк картон', weight: 3020,  buy: 9.50,  sell: 12.19 },
  { date: '2026-07-03', act: 'таблица', vehicle: 'Т667НВ67',  supplier: 'Тарас',    dest: 'ББФ',       material: 'тюк картон', weight: 13180, buy: 11.30, sell: 12.19 },
  { date: '2026-07-03', act: 'таблица', vehicle: 'К985АО32',  supplier: 'Менеджер Брянск',  dest: 'ББФ',       material: 'картон',     weight: 3520,  buy: 7.81,  sell: 11.22, logistics: 10000 },
  { date: '2026-07-03', act: 'таблица', vehicle: 'Р288КО32',  supplier: 'Менеджер Брянск',  dest: 'ББФ',       material: 'картон',     weight: 565,   buy: 10.64, sell: 11.22 },
  { date: '2026-07-03', act: 'таблица', vehicle: 'H993ВС32',  supplier: 'Менеджер Брянск',  dest: 'ББФ',       material: 'картон',     weight: 16280, buy: 9.69,  sell: 11.22, logistics: 19672 },
  { date: '2026-07-03', act: 'таблица', vehicle: 'Р288КО32',  supplier: 'Брянск Кравцова',  dest: 'ББФ',       material: 'картон',     weight: 185,   buy: 10.64, sell: 11.22 },
  { date: '2026-07-03', act: 'таблица', vehicle: 'О518ММ',    supplier: 'Тарас',    dest: 'ББФ',       material: 'тюк картон', weight: 21300, buy: 10.80, sell: 12.19, logistics: 11000 },
  { date: '2026-07-03', act: 'таблица', vehicle: 'FOTON',     supplier: 'Тарас',    dest: 'ББФ',       material: 'тюк картон', weight: 20480, buy: 10.80, sell: 12.19, logistics: 11000 },
  // Плёнка 02.07 (НДС 22%): продажа = транзит-факт из прайса. Логистика 5 000 за рейс (одна машина K480МХ123) — на одной строке.
  { date: '2026-07-02', act: 'таблица', vehicle: 'K480МХ123', supplier: 'Сергей Курск', dest: 'Техинвест', material: 'стрейч',   weight: 4146,  buy: 24.00, sell: 35, logistics: 5000 },
  { date: '2026-07-02', act: 'таблица', vehicle: 'K480МХ123', supplier: 'Сергей Курск', dest: 'Техинвест', material: 'пвд',      weight: 11151, buy: 31.00, sell: 45 },
  { date: '2026-07-02', act: 'таблица', vehicle: 'K480МХ123', supplier: 'Сергей Курск', dest: 'Техинвест', material: 'пвд цвет', weight: 447,   buy: 14.00, sell: 14 },
  { date: '2026-07-02', act: 'таблица', vehicle: 'K480МХ123', supplier: 'Сергей Курск', dest: 'Техинвест', material: 'пвд цвет', weight: 356,   buy: 14.00, sell: 30 },
  // 06.07 из таблицы (макулатура → ББФ)
  { date: '2026-07-06', act: 'таблица', vehicle: 'O081УК32',  supplier: 'ГлобалТрейд',      dest: 'ББФ', material: 'картон',     weight: 4560,  buy: 9.50,  sell: 11.22 },
  { date: '2026-07-06', act: 'таблица', vehicle: 'Р288КО32',  supplier: 'Брянск Кравцова',  dest: 'ББФ', material: 'картон',     weight: 643,   buy: 10.64, sell: 11.22 },
  { date: '2026-07-06', act: 'таблица', vehicle: 'O208ХВ32',  supplier: 'Менеджер Брянск',  dest: 'ББФ', material: 'картон',     weight: 900,   buy: 10.64, sell: 11.22 },
  { date: '2026-07-06', act: 'таблица', vehicle: 'Р288КО32',  supplier: 'Менеджер Брянск',  dest: 'ББФ', material: 'картон',     weight: 547,   buy: 10.64, sell: 11.22 },
  { date: '2026-07-06', act: 'таблица', vehicle: 'C142СУ32',  supplier: 'Дина Орёл',        dest: 'ББФ', material: 'тюк картон', weight: 6540,  buy: 10.70, sell: 12.19 },
  { date: '2026-07-06', act: 'таблица', vehicle: 'E545УЕ32',  supplier: 'ГлобалТрейд',      dest: 'ББФ', material: 'картон',     weight: 4300,  buy: 9.50,  sell: 11.22 },
  { date: '2026-07-06', act: 'таблица', vehicle: 'K750СС750', supplier: 'ГлобалТрейд',      dest: 'ББФ', material: 'картон',     weight: 4880,  buy: 9.50,  sell: 11.22 },
  { date: '2026-07-06', act: 'таблица', vehicle: 'K711ММ32',  supplier: 'Предо',            dest: 'ББФ', material: 'тюк картон', weight: 19940, buy: 10.00, sell: 12.19, logistics: 21311 },
  { date: '2026-07-06', act: 'таблица', vehicle: 'Р253КУ32',  supplier: 'Менеджер Брянск',  dest: 'ББФ', material: 'картон',     weight: 830,   buy: 10.64, sell: 11.22 },
  { date: '2026-07-06', act: 'таблица', vehicle: 'H346ХВ32',  supplier: 'Сергей Тула',      dest: 'ББФ', material: 'тюк картон', weight: 22020, buy: 9.50,  sell: 12.19, logistics: 28571 },
  { date: '2026-07-06', act: 'таблица', vehicle: 'K985АО32',  supplier: 'Менеджер Брянск',  dest: 'ББФ', material: 'картон',     weight: 3340,  buy: 7.65,  sell: 11.22, logistics: 10000 },
  { date: '2026-07-06', act: 'таблица', vehicle: 'K750СС750', supplier: 'ГлобалТрейд',      dest: 'ББФ', material: 'картон',     weight: 1440,  buy: 9.50,  sell: 11.22 },
  { date: '2026-07-06', act: 'таблица', vehicle: 'K985АО32',  supplier: 'Сергей Тула',      dest: 'ББФ', material: 'картон',     weight: 2980,  buy: 7.28,  sell: 11.22, logistics: 10000 },
  { date: '2026-07-06', act: 'таблица', vehicle: 'Р300АК32',  supplier: 'Сергей Тула',      dest: 'ББФ', material: 'картон',     weight: 19680, buy: 9.50,  sell: 11.22, logistics: 30000 },
  { date: '2026-07-06', act: 'таблица', vehicle: 'O957ВО32',  supplier: 'Менеджер Брянск',  dest: 'ББФ', material: 'картон',     weight: 2280,  buy: 10.64, sell: 11.22 },
  // 07.07 из таблицы (макулатура → ББФ; плёнка → ОМП, продажа пвд 46 / стрейч 37)
  { date: '2026-07-07', act: 'таблица', vehicle: 'О518ММ',    supplier: 'Тарас',            dest: 'ББФ', material: 'тюк картон', weight: 21560, buy: 10.80, sell: 12.19, logistics: 11000 },
  { date: '2026-07-07', act: 'таблица', vehicle: 'О518ММ',    supplier: 'Чистая планета',   dest: 'ББФ', material: 'тюк картон', weight: 20440, buy: 6.90,  sell: 12.19, logistics: 11000 },
  { date: '2026-07-07', act: 'таблица', vehicle: 'AB0795-6',  supplier: 'Менеджер Брянск',  dest: 'ББФ', material: 'картон',     weight: 1420,  buy: 10.64, sell: 11.22 },
  { date: '2026-07-07', act: 'таблица', vehicle: 'Р288КО32',  supplier: 'Менеджер Брянск',  dest: 'ББФ', material: 'картон',     weight: 1110,  buy: 10.64, sell: 11.22 },
  { date: '2026-07-07', act: 'таблица', vehicle: 'Р253КУ32',  supplier: 'Менеджер Брянск',  dest: 'ББФ', material: 'картон',     weight: 990,   buy: 10.64, sell: 11.22 },
  { date: '2026-07-07', act: 'таблица', vehicle: 'O081УК32',  supplier: 'ГлобалТрейд',      dest: 'ББФ', material: 'картон',     weight: 3080,  buy: 9.50,  sell: 11.22 },
  { date: '2026-07-07', act: 'таблица', vehicle: 'FOTON',     supplier: 'Менеджер Брянск',  dest: 'ОМП', material: 'пвд',        weight: 7821,  buy: 31.50, sell: 46, logistics: 11000 },
  { date: '2026-07-07', act: 'таблица', vehicle: 'H872УВ32',  supplier: 'Менеджер Брянск',  dest: 'ББФ', material: 'картон',     weight: 690,   buy: 10.64, sell: 11.22 },
  { date: '2026-07-07', act: 'таблица', vehicle: 'O702КР32',  supplier: 'Технопарк СМ',     dest: 'ББФ', material: 'тюк картон', weight: 18487, buy: 10.80, sell: 12.19, logistics: 28000 },
  { date: '2026-07-07', act: 'таблица', vehicle: 'Р253КУ32',  supplier: 'Менеджер Брянск',  dest: 'ББФ', material: 'картон',     weight: 920,   buy: 10.64, sell: 11.22 },
  { date: '2026-07-07', act: 'таблица', vehicle: 'FOTON',     supplier: 'Менеджер Брянск',  dest: 'ОМП', material: 'стрейч',     weight: 10125, buy: 24.50, sell: 37, logistics: 11000 },
  { date: '2026-07-07', act: 'таблица', vehicle: 'O957ВО32',  supplier: 'Менеджер Брянск',  dest: 'ББФ', material: 'картон',     weight: 917,   buy: 10.64, sell: 11.22 },
  { date: '2026-07-07', act: 'таблица', vehicle: 'K750СС750', supplier: 'ГлобалТрейд',      dest: 'ББФ', material: 'картон',     weight: 4920,  buy: 9.50,  sell: 11.22 },
  { date: '2026-07-07', act: 'таблица', vehicle: 'O957ВО32',  supplier: 'Брянск Кравцова',  dest: 'ББФ', material: 'картон',     weight: 643,   buy: 10.64, sell: 11.22 },
  // 08.07 из таблицы (макулатура → ББФ)
  { date: '2026-07-08', act: 'таблица', vehicle: 'О357ГР32',  supplier: 'Менеджер Брянск',  dest: 'ББФ', material: 'картон',     weight: 870,   buy: 10.64, sell: 11.22 },
  { date: '2026-07-08', act: 'таблица', vehicle: 'Р253КУ32',  supplier: 'Менеджер Брянск',  dest: 'ББФ', material: 'тюк картон', weight: 2030,  buy: 11.40, sell: 12.19 },
  { date: '2026-07-08', act: 'таблица', vehicle: 'О957ВО32',  supplier: 'Менеджер Брянск',  dest: 'ББФ', material: 'картон',     weight: 1420,  buy: 10.64, sell: 11.22 },
  { date: '2026-07-08', act: 'таблица', vehicle: 'О688РХ32',  supplier: 'Менеджер Брянск',  dest: 'ББФ', material: 'картон',     weight: 550,   buy: 10.64, sell: 11.22 },
  { date: '2026-07-08', act: 'таблица', vehicle: 'О957ВО32',  supplier: 'Брянск Кравцова',  dest: 'ББФ', material: 'картон',     weight: 630,   buy: 10.64, sell: 11.22 },
  { date: '2026-07-08', act: 'таблица', vehicle: 'Р288КО32',  supplier: 'Менеджер Брянск',  dest: 'ББФ', material: 'картон',     weight: 540,   buy: 10.64, sell: 11.22 },
  { date: '2026-07-08', act: 'таблица', vehicle: 'О357ГР32',  supplier: 'Менеджер Брянск',  dest: 'ББФ', material: 'картон',     weight: 820,   buy: 10.64, sell: 11.22 },
  { date: '2026-07-08', act: 'таблица', vehicle: 'О957ВО32',  supplier: 'Менеджер Брянск',  dest: 'ББФ', material: 'картон',     weight: 2770,  buy: 10.64, sell: 11.22 },
  { date: '2026-07-08', act: 'таблица', vehicle: 'Р253КУ32',  supplier: 'Менеджер Брянск',  dest: 'ББФ', material: 'картон',     weight: 2560,  buy: 10.64, sell: 11.22 },
  { date: '2026-07-08', act: 'таблица', vehicle: 'Н450УТ32',  supplier: 'ГлобалТрейд',      dest: 'ББФ', material: 'картон',     weight: 4600,  buy: 9.50,  sell: 11.22 },
  { date: '2026-07-08', act: 'таблица', vehicle: 'Н150ВЕ32',  supplier: 'Менеджер Брянск',  dest: 'ББФ', material: 'картон',     weight: 570,   buy: 10.64, sell: 11.22 },
  { date: '2026-07-08', act: 'таблица', vehicle: 'О518ММ32',  supplier: 'Максим гофратара', dest: 'ББФ', material: 'картон',     weight: 12180, buy: 10.90, sell: 11.22 },
  { date: '2026-07-08', act: 'таблица', vehicle: 'К750СС750', supplier: 'ГлобалТрейд',      dest: 'ББФ', material: 'картон',     weight: 4280,  buy: 9.50,  sell: 11.22 },
  // 08.07 доп: биг бег Орел Бурова → Рустара; Р539МА32 → ББФ
  { date: '2026-07-08', act: 'таблица', vehicle: 'FOTON',     supplier: 'Орел Бурова',      dest: 'Рустара', material: 'биг бег 4', weight: 6690,  buy: 19.00, sell: 25.84, logistics: 20000 },
  { date: '2026-07-08', act: 'таблица', vehicle: 'FOTON',     supplier: 'Орел Бурова',      dest: 'Рустара', material: 'биг бег 2', weight: 9350,  buy: 27.00, sell: 33.79, logistics: 20000 },
  { date: '2026-07-08', act: 'таблица', vehicle: 'Р539МА32',  supplier: 'Менеджер Брянск',  dest: 'ББФ', material: 'картон',     weight: 6100,  buy: 9.50,  sell: 11.22 },
  // 09.07 из таблицы
  { date: '2026-07-09', act: 'таблица', vehicle: 'О518ММ',    supplier: 'Тарас',            dest: 'ББФ', material: 'тюк картон', weight: 20600, buy: 10.80, sell: 12.19, logistics: 11000 },
  { date: '2026-07-09', act: 'таблица', vehicle: 'О357РТ32',  supplier: 'Брянск Кравцова',  dest: 'ББФ', material: 'картон',     weight: 980,   buy: 10.64, sell: 11.22 },
  { date: '2026-07-09', act: 'таблица', vehicle: 'О957ВО32',  supplier: 'Брянск Кравцова',  dest: 'ББФ', material: 'картон',     weight: 200,   buy: 10.64, sell: 11.22 },
  { date: '2026-07-09', act: 'таблица', vehicle: 'О081УК32',  supplier: 'ГлобалТрейд',      dest: 'ББФ', material: 'картон',     weight: 2860,  buy: 9.50,  sell: 11.22 },
  { date: '2026-07-09', act: 'таблица', vehicle: 'О668РХ32',  supplier: 'Менеджер Брянск',  dest: 'ББФ', material: 'картон',     weight: 980,   buy: 10.64, sell: 11.22 },
  { date: '2026-07-09', act: 'таблица', vehicle: 'О957ВО32',  supplier: 'Менеджер Брянск',  dest: 'ББФ', material: 'картон',     weight: 1140,  buy: 10.64, sell: 11.22 },
  { date: '2026-07-09', act: 'таблица', vehicle: 'Р288КО32',  supplier: 'Менеджер Брянск',  dest: 'ББФ', material: 'картон',     weight: 1200,  buy: 10.64, sell: 11.22 },
  { date: '2026-07-09', act: 'таблица', vehicle: 'Р253КУ32',  supplier: 'Менеджер Брянск',  dest: 'ББФ', material: 'картон',     weight: 660,   buy: 10.64, sell: 11.22 },
  { date: '2026-07-09', act: 'таблица', vehicle: 'О357РТ32',  supplier: 'Менеджер Брянск',  dest: 'ББФ', material: 'картон',     weight: 680,   buy: 10.64, sell: 11.22 },
  { date: '2026-07-09', act: 'таблица', vehicle: 'Н150ВЕ32',  supplier: 'Менеджер Брянск',  dest: 'ББФ', material: 'тюк картон', weight: 2480,  buy: 10.64, sell: 12.19 },
  { date: '2026-07-09', act: 'таблица', vehicle: 'Н150ВЕ32',  supplier: 'Менеджер Брянск',  dest: 'ББФ', material: 'картон',     weight: 1550,  buy: 10.64, sell: 11.22 },
  { date: '2026-07-09', act: 'таблица', vehicle: 'Н150ВЕ32',  supplier: 'Менеджер Брянск',  dest: 'ББФ', material: 'картон',     weight: 1400,  buy: 10.64, sell: 11.22 },
  { date: '2026-07-09', act: 'таблица', vehicle: 'Р288КО32',  supplier: 'Менеджер Брянск',  dest: 'ББФ', material: 'картон',     weight: 2120,  buy: 10.64, sell: 11.22 },
  { date: '2026-07-09', act: 'таблица', vehicle: 'О668РХ32',  supplier: 'Менеджер Брянск',  dest: 'ББФ', material: 'картон',     weight: 380,   buy: 10.64, sell: 11.22 },
  { date: '2026-07-09', act: 'таблица', vehicle: 'К985АО32',  supplier: 'Менеджер Брянск',  dest: 'ББФ', material: 'картон',     weight: 3400,  buy: 7.74,  sell: 11.22, logistics: 10000 },
  { date: '2026-07-09', act: 'таблица', vehicle: 'О357РТ32',  supplier: 'Менеджер Брянск',  dest: 'ББФ', material: 'картон',     weight: 1360,  buy: 10.64, sell: 11.22 },
  { date: '2026-07-09', act: 'таблица', vehicle: 'Р253КУ32',  supplier: 'Менеджер Брянск',  dest: 'ББФ', material: 'тюк картон', weight: 2440,  buy: 11.40, sell: 12.19 },
  { date: '2026-07-09', act: 'таблица', vehicle: 'FOTON',     supplier: 'Сергиево-Посадский', dest: 'Промсталь', material: 'тюк картон', weight: 18189, buyWeight: 19540, buy: 3.55, sell: 11.48, logistics: 45000 },
  { date: '2026-07-09', act: 'таблица', vehicle: 'K703НН32',  supplier: 'Сергиево-Посадский', dest: 'Промсталь', material: 'тюк картон', weight: 18545, buyWeight: 20480, buy: 3.55, sell: 11.48, logistics: 47000 },
  { date: '2026-07-09', act: 'таблица', vehicle: 'О518ММ',    supplier: 'Брянск Кравцова',  dest: 'Россош', material: 'пвд',        weight: 11214, buyWeight: 11119, buy: 29.44, sell: 43 },
  { date: '2026-07-09', act: 'таблица', vehicle: 'О518ММ',    supplier: 'Брянск Кравцова',  dest: 'Россош', material: 'стрейч',     weight: 9296,  buyWeight: 9241,  buy: 22.33, sell: 32.8 },
  // 10.07 из таблицы (макулатура; Экобрянск→ББФ, Промсталь полигон с засором)
  { date: '2026-07-10', act: 'таблица', vehicle: 'К985АО32',  supplier: 'Менеджер Брянск',   dest: 'ББФ', material: 'картон',     weight: 3240,  buy: 7.55,  sell: 11.22, logistics: 10000 },
  { date: '2026-07-10', act: 'таблица', vehicle: 'М815РК32',  supplier: 'Технопарк СМ',      dest: 'ББФ', material: 'тюк картон', weight: 18115, buy: 10.20, sell: 12.19, logistics: 28000 },
  { date: '2026-07-10', act: 'таблица', vehicle: 'Н788ЕС32',  supplier: 'МПК Коломинский',   dest: 'Промсталь', material: 'тюк картон', weight: 18109, buyWeight: 19620, buy: 3.50, sell: 11.48, logistics: 45000 },
  { date: '2026-07-10', act: 'таблица', vehicle: 'Н150ВЕ32',  supplier: 'Менеджер Брянск',   dest: 'ББФ', material: 'картон',     weight: 690,   buy: 10.64, sell: 11.22 },
  { date: '2026-07-10', act: 'таблица', vehicle: 'Р253КУ32',  supplier: 'Менеджер Брянск',   dest: 'ББФ', material: 'картон',     weight: 1260,  buy: 10.64, sell: 11.22 },
  { date: '2026-07-10', act: 'таблица', vehicle: 'Р253КУ32',  supplier: 'Менеджер Брянск',   dest: 'ББФ', material: 'тюк картон', weight: 1000,  buy: 10.64, sell: 12.19, logistics: 1000 },
  { date: '2026-07-10', act: 'таблица', vehicle: 'х225ам32',  supplier: 'Сергиево-Посадский', dest: 'Промсталь', material: 'тюк картон', weight: 18673, buyWeight: 20580, buy: 3.55, sell: 11.48, logistics: 45000 },
  { date: '2026-07-10', act: 'таблица', vehicle: 'О957ВО32',  supplier: 'Менеджер Брянск',   dest: 'ББФ', material: 'тюк картон', weight: 4080,  buy: 11.40, sell: 12.19 },
  { date: '2026-07-10', act: 'таблица', vehicle: 'О357ВО32',  supplier: 'Менеджер Брянск',   dest: 'ББФ', material: 'тюк картон', weight: 4620,  buy: 11.40, sell: 12.19 },
  { date: '2026-07-10', act: 'таблица', vehicle: 'М605АУ32',  supplier: 'МПК Коломинский',   dest: 'Промсталь', material: 'тюк картон', weight: 17891, buyWeight: 19860, buy: 3.50, sell: 11.48, logistics: 45000 },
  // 13.07 — банка жесть (металл) → Промсталь
  { date: '2026-07-13', act: 'таблица', vehicle: 'МАН О518ММ', supplier: 'Менеджер Брянск',  dest: 'Промсталь', material: 'банка жесть', weight: 5177, buy: 95.50, sell: 105, logistics: 17200 },
  // 13.07 из таблицы (макулатура; Экобрянск→ББФ; Орион картон→Промсталь полигон)
  { date: '2026-07-13', act: 'таблица', vehicle: 'О652ХС40',   supplier: 'Комоза',           dest: 'ББФ', material: 'тюк картон', weight: 18180, buy: 11.75, sell: 12.19 },
  { date: '2026-07-13', act: 'таблица', vehicle: 'О957ВО32',   supplier: 'Менеджер Брянск',  dest: 'ББФ', material: 'картон',     weight: 1020,  buy: 10.64, sell: 11.22 },
  { date: '2026-07-13', act: 'таблица', vehicle: 'М605АУ32',   supplier: 'Орион',            dest: 'Промсталь', material: 'картон', weight: 18029, buy: 7.90, sell: 11.48 },
  { date: '2026-07-13', act: 'таблица', vehicle: 'К985АО32',   supplier: 'Менеджер Брянск',  dest: 'ББФ', material: 'картон',     weight: 3460,  buy: 7.74,  sell: 11.22, logistics: 10000 },
  { date: '2026-07-13', act: 'таблица', vehicle: 'МАН О518ММ', supplier: 'Технопарк СМ',     dest: 'ББФ', material: 'тюк картон', weight: 20340, buy: 10.90, sell: 12.19, logistics: 11000 },
  { date: '2026-07-13', act: 'таблица', vehicle: 'Р253КУ32',   supplier: 'Менеджер Брянск',  dest: 'ББФ', material: 'тюк картон', weight: 840,   buy: 11.40, sell: 12.19 },
  { date: '2026-07-13', act: 'таблица', vehicle: 'М605АУ32',   supplier: 'Орион',            dest: 'Промсталь', material: 'картон', weight: 18636, buy: 7.90, sell: 11.48 },
  { date: '2026-07-13', act: 'таблица', vehicle: 'E545УЕ32',   supplier: 'ГлобалТрейд',      dest: 'ББФ', material: 'картон',     weight: 3600,  buy: 9.50,  sell: 11.22 },
  { date: '2026-07-13', act: 'таблица', vehicle: 'х750сс750',  supplier: 'ГлобалТрейд',      dest: 'ББФ', material: 'картон',     weight: 3440,  buy: 9.50,  sell: 11.22 },
  { date: '2026-07-13', act: 'таблица', vehicle: 'О957ВО32',   supplier: 'Менеджер Брянск',  dest: 'ББФ', material: 'картон',     weight: 3630,  buy: 10.64, sell: 11.22 },
  { date: '2026-07-13', act: 'таблица', vehicle: 'Р225УС32',   supplier: 'Менеджер Брянск',  dest: 'ББФ', material: 'картон',     weight: 360,   buy: 10.64, sell: 11.22 },
  { date: '2026-07-13', act: 'таблица', vehicle: 'о747мр32',   supplier: 'Менеджер Брянск',  dest: 'ББФ', material: 'тюк картон', weight: 10480, buy: 10.50, sell: 12.19 },
  { date: '2026-07-13', act: 'таблица', vehicle: 'Р994ОА32',   supplier: 'ГлобалТрейд',      dest: 'ББФ', material: 'картон',     weight: 4240,  buy: 10.50, sell: 11.22 },
  { date: '2026-07-13', act: 'таблица', vehicle: 'О357РТ32',   supplier: 'Менеджер Брянск',  dest: 'ББФ', material: 'тюк картон', weight: 520,   buy: 11.40, sell: 12.19 },
  { date: '2026-07-13', act: 'таблица', vehicle: 'Р288КО32',   supplier: 'Менеджер Брянск',  dest: 'ББФ', material: 'тюк картон', weight: 1710,  buy: 11.40, sell: 12.19 },
  { date: '2026-07-13', act: 'таблица', vehicle: 'Р253КУ32',   supplier: 'Менеджер Брянск',  dest: 'ББФ', material: 'картон',     weight: 890,   buy: 10.64, sell: 11.22 },
  { date: '2026-07-13', act: 'таблица', vehicle: 'О081УК32',   supplier: 'ГлобалТрейд',      dest: 'ББФ', material: 'картон',     weight: 2300,  buy: 9.50,  sell: 11.22 },
  { date: '2026-07-13', act: 'таблица', vehicle: 'МАН О518ММ', supplier: 'Максим гофратара', dest: 'ББФ', material: 'тюк картон', weight: 12500, buy: 10.90, sell: 12.19 },
  // 14.07 из таблицы (Экобрянск→ББФ; Сергиево/Коломинский полигон засор→Промсталь; Предо тюк→ББФ)
  { date: '2026-07-14', act: 'таблица', vehicle: 'О957ВО32',   supplier: 'Менеджер Брянск',   dest: 'ББФ', material: 'картон',     weight: 850,   buy: 10.64, sell: 11.22 },
  { date: '2026-07-14', act: 'таблица', vehicle: 'Р253КУ32',   supplier: 'Менеджер Брянск',   dest: 'ББФ', material: 'картон',     weight: 1240,  buy: 10.64, sell: 11.22 },
  { date: '2026-07-14', act: 'таблица', vehicle: 'FOTON AUMAN', supplier: 'Сергиево-Посадский', dest: 'Промсталь', material: 'тюк картон', weight: 18200, buyWeight: 20120, buy: 3.55, sell: 11.48, logistics: 45000 },
  { date: '2026-07-14', act: 'таблица', vehicle: 'О957ВО32',   supplier: 'Менеджер Брянск',   dest: 'ББФ', material: 'картон',     weight: 940,   buy: 10.64, sell: 11.22 },
  { date: '2026-07-14', act: 'таблица', vehicle: 'Р288КО32',   supplier: 'Менеджер Брянск',   dest: 'ББФ', material: 'картон',     weight: 460,   buy: 10.64, sell: 11.22 },
  { date: '2026-07-14', act: 'таблица', vehicle: 'О357РТ32',   supplier: 'Менеджер Брянск',   dest: 'ББФ', material: 'картон',     weight: 690,   buy: 10.64, sell: 11.22 },
  { date: '2026-07-14', act: 'таблица', vehicle: 'К985АО32',   supplier: 'Менеджер Брянск',   dest: 'ББФ', material: 'картон',     weight: 2620,  buy: 6.82,  sell: 11.22, logistics: 10000 },
  { date: '2026-07-14', act: 'таблица', vehicle: 'Р253КУ32',   supplier: 'Менеджер Брянск',   dest: 'ББФ', material: 'картон',     weight: 1160,  buy: 10.64, sell: 11.22 },
  { date: '2026-07-14', act: 'таблица', vehicle: 'МАН О518ММ', supplier: 'Менеджер Брянск',   dest: 'ББФ', material: 'тюк картон', weight: 10140, buy: 9.62,  sell: 12.19, logistics: 18000 },
  { date: '2026-07-14', act: 'таблица', vehicle: 'Н150ВЕ32',   supplier: 'Менеджер Брянск',   dest: 'ББФ', material: 'картон',     weight: 1510,  buy: 10.64, sell: 11.22 },
  { date: '2026-07-14', act: 'таблица', vehicle: 'ДАФ О181Г',  supplier: 'Предо',             dest: 'ББФ', material: 'тюк картон', weight: 20165, buy: 10.00, sell: 12.19, logistics: 22131 },
  // 15.07 из таблицы (плёнка/ящик ГлобалТрейд → База Кравцова; Коломинский полигон засор)
  { date: '2026-07-15', act: 'таблица', vehicle: 'о747мр32',   supplier: 'ГлобалТрейд',       dest: 'База Кравцова', material: 'плёнка',   weight: 754,   buy: 20.00, sell: 20.00 },
  { date: '2026-07-15', act: 'таблица', vehicle: 'о747мр32',   supplier: 'ГлобалТрейд',       dest: 'База Кравцова', material: 'пп ящик',  weight: 530,   buy: 3.00,  sell: 3.00 },
  { date: '2026-07-15', act: 'таблица', vehicle: 'Вольво У629', supplier: 'МПК Коломинский',  dest: 'Промсталь', material: 'тюк картон', weight: 18685, buyWeight: 20300, buy: 3.50, sell: 11.48, logistics: 45000 },
  { date: '2026-07-15', act: 'таблица', vehicle: 'О208ХВ32',   supplier: 'Менеджер Брянск',   dest: 'ББФ', material: 'картон',     weight: 850,   buy: 10.64, sell: 11.22 },
  { date: '2026-07-15', act: 'таблица', vehicle: 'СКАНИЯ Н97', supplier: 'МПК Коломинский',   dest: 'Промсталь', material: 'тюк картон', weight: 17673, buyWeight: 19340, buy: 3.50, sell: 11.48, logistics: 45000 },
  // 15.07 из таблицы, вторая партия. Экобрянск сведён в ББФ. Продажа = транзит с прайса 13.07
  // (тюк картон 12,19 / картон 11,22); База Кравцова — перемещение, продажа = закупка.
  // Логистика Мерседеса (10 519 за рейс) — на одной строке из трёх.
  { date: '2026-07-15', act: 'таблица', vehicle: 'А709МВ57',   supplier: 'Дина Орёл',         dest: 'ББФ', material: 'тюк картон', weight: 8300,  buy: 10.70, sell: 12.19 },
  { date: '2026-07-15', act: 'таблица', vehicle: 'Автомобиль', supplier: 'Менеджер Брянск',   dest: 'ББФ', material: 'тюк картон', weight: 18560, buy: 10.52, sell: 12.19, logistics: 24590 },
  { date: '2026-07-15', act: 'таблица', vehicle: 'о747мр32',   supplier: 'ГлобалТрейд',       dest: 'База Кравцова', material: 'пп ящик',    weight: 390,   buy: 3.00,  sell: 3.00,  logistics: 1 },
  { date: '2026-07-15', act: 'таблица', vehicle: 'Р288КО32',   supplier: 'Менеджер Брянск',   dest: 'ББФ', material: 'картон',     weight: 910,   buy: 10.64, sell: 11.22, logistics: 1 },
  { date: '2026-07-15', act: 'таблица', vehicle: 'Мерседес М', supplier: 'Метро Курск',       dest: 'База Кравцова', material: 'тюк картон', weight: 7184,  buy: 6.00,  sell: 6.00,  logistics: 10519 },
  { date: '2026-07-15', act: 'таблица', vehicle: 'Мерседес М', supplier: 'Метро Курск',       dest: 'База Кравцова', material: 'стрейч',     weight: 1280,  buyWeight: 1047, buy: 20.00, sell: 20.00 },
  { date: '2026-07-15', act: 'таблица', vehicle: 'Мерседес М', supplier: 'Метро Курск',       dest: 'База Кравцова', material: 'тюк картон', weight: 137,   buy: 3.00,  sell: 3.00 },
  { date: '2026-07-15', act: 'таблица', vehicle: 'о747мр32',   supplier: 'ГлобалТрейд',       dest: 'База Кравцова', material: 'плёнка',     weight: 887,   buy: 20.00, sell: 20.00 },
  { date: '2026-07-15', act: 'таблица', vehicle: 'МАН О518ММ', supplier: 'Тарас',             dest: 'ББФ', material: 'тюк картон', weight: 19740, buy: 10.80, sell: 12.19, logistics: 11000 },
  { date: '2026-07-15', act: 'таблица', vehicle: 'О957ВО32',   supplier: 'Менеджер Брянск',   dest: 'ББФ', material: 'тюк картон', weight: 1800,  buy: 10.64, sell: 12.19 },
  { date: '2026-07-15', act: 'таблица', vehicle: 'МАН О518ММ', supplier: 'Максим гофратара',  dest: 'ББФ', material: 'тюк картон', weight: 15680, buy: 10.90, sell: 12.19 },
  { date: '2026-07-15', act: 'таблица', vehicle: 'О957ВО32',   supplier: 'Менеджер Брянск',   dest: 'ББФ', material: 'тюк картон', weight: 1150,  buy: 10.64, sell: 12.19 },
  { date: '2026-07-15', act: 'таблица', vehicle: 'Р253КУ32',   supplier: 'Менеджер Брянск',   dest: 'ББФ', material: 'тюк картон', weight: 2430,  buy: 11.40, sell: 12.19 },
  { date: '2026-07-15', act: 'таблица', vehicle: 'Р994ОА32',   supplier: 'Менеджер Брянск',   dest: 'ББФ', material: 'тюк картон', weight: 1600,  buy: 9.50,  sell: 12.19 },
  { date: '2026-07-15', act: 'таблица', vehicle: 'О957ВО32',   supplier: 'ГлобалТрейд',       dest: 'ББФ', material: 'тюк картон', weight: 4280,  buy: 11.40, sell: 12.19 },
  { date: '2026-07-15', act: 'таблица', vehicle: 'О081УК32',   supplier: 'ГлобалТрейд',       dest: 'ББФ', material: 'тюк картон', weight: 1980,  buy: 10.64, sell: 12.19 },
  { date: '2026-07-15', act: 'таблица', vehicle: 'О897КМ32',   supplier: 'ГлобалТрейд',       dest: 'ББФ', material: 'тюк картон', weight: 2840,  buy: 11.40, sell: 12.19 },
  { date: '2026-07-15', act: 'таблица', vehicle: 'Р253КУ32',   supplier: 'Менеджер Брянск',   dest: 'ББФ', material: 'тюк картон', weight: 2310,  buy: 11.40, sell: 12.19 },
]

const rub = (n: number) => n.toLocaleString('ru-RU', { maximumFractionDigits: 0 }) + ' ₽'
const kg = (n: number) => n.toLocaleString('ru-RU', { maximumFractionDigits: 0 }) + ' кг'
const TH = 'text-left text-xs text-gray-400 uppercase tracking-wide font-medium px-3 py-2'
const THr = TH + ' text-right'

function ManagerBlock({ m }: { m: Manager }) {
  const totalDebt = m.suppliers.reduce((s, x) => s + (x.debt > 0 ? x.debt : 0), 0)
  const totalAdv = m.suppliers.reduce((s, x) => s + (x.debt < 0 ? -x.debt : 0), 0)
  return (
    <div className="mb-6">
      <h2 className="text-base font-semibold text-gray-900 mb-2">{m.title}</h2>
      <div className="bg-white rounded-xl border border-gray-200 overflow-hidden">
        {m.suppliers.length === 0 ? (
          <p className="text-sm text-gray-400 italic px-4 py-5">Поставщиков пока нет — добавим по списку.</p>
        ) : (
          <table className="w-full text-sm">
            <thead>
              <tr className="bg-gray-50 border-b border-gray-100">
                <th className={TH + ' w-10'}>№</th>
                <th className={TH}>Поставщик</th>
                <th className={THr}>Остаток долга</th>
              </tr>
            </thead>
            <tbody>
              {m.suppliers.map((s, i) => (
                <tr key={s.name} className="border-b border-gray-50 hover:bg-gray-50">
                  <td className="px-3 py-2 text-gray-400">{i + 1}</td>
                  <td className="px-3 py-2 font-medium text-gray-900">
                    {s.name}
                    {s.note && <span className="ml-2 text-xs text-gray-400">· {s.note}</span>}
                  </td>
                  <td className={'px-3 py-2 text-right font-semibold ' + (s.debt < 0 ? 'text-blue-600' : s.debt === 0 ? 'text-gray-300' : 'text-gray-900')}>
                    {s.debt === 0 ? '—' : rub(s.debt)}
                  </td>
                </tr>
              ))}
            </tbody>
            <tfoot>
              <tr className="bg-gray-50 border-t border-gray-200 font-semibold text-gray-900">
                <td className="px-3 py-2" colSpan={2}>ИТОГО долг{totalAdv ? ` (минус авансы ${rub(totalAdv)})` : ''}</td>
                <td className="px-3 py-2 text-right">{rub(totalDebt - totalAdv)}</td>
              </tr>
            </tfoot>
          </table>
        )}
      </div>
    </div>
  )
}

function ShipmentsSheet() {
  const totalW = SHIPMENTS.reduce((s, x) => s + x.weight, 0)
  const totalBuy = SHIPMENTS.reduce((s, x) => s + Math.round((x.buyWeight ?? x.weight) * x.buy), 0)
  const totalSell = SHIPMENTS.reduce((s, x) => s + Math.round(x.weight * x.sell), 0)
  const totalLog = SHIPMENTS.reduce((s, x) => s + (x.logistics || 0), 0)
  return (
    <div>
      <h2 className="text-base font-semibold text-gray-900 mb-2">Отгрузки 25–28.06 · покупка (от руки) vs продажа (цена транзит)</h2>
      <div className="bg-white rounded-xl border border-gray-200 overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="bg-gray-50 border-b border-gray-100">
              <th className={TH}>Дата</th>
              <th className={TH}>Акт</th>
              <th className={TH}>Авто</th>
              <th className={TH}>Поставщик</th>
              <th className={TH}>Куда</th>
              <th className={TH}>Сырьё</th>
              <th className={THr}>Вес</th>
              <th className={THr}>Покупка ₽/кг</th>
              <th className={THr}>Σ покупки</th>
              <th className={THr}>Продажа ₽/кг</th>
              <th className={THr}>Σ продажи</th>
              <th className={THr}>Логистика</th>
              <th className={THr}>Маржа</th>
            </tr>
          </thead>
          <tbody>
            {SHIPMENTS.map((s, i) => {
              const sumBuy = Math.round((s.buyWeight ?? s.weight) * s.buy)
              const sumSell = Math.round(s.weight * s.sell)
              const log = s.logistics || 0
              const margin = sumSell - sumBuy - log
              return (
                <tr key={i} className="border-b border-gray-50 hover:bg-gray-50">
                  <td className="px-3 py-2 text-gray-600">{s.date.split('-').reverse().join('.')}</td>
                  <td className="px-3 py-2 text-gray-400">{s.act}</td>
                  <td className="px-3 py-2 text-gray-600">{s.vehicle}</td>
                  <td className="px-3 py-2 font-medium text-gray-900">
                    {s.supplier || <span className="text-amber-600 italic">указать</span>}
                  </td>
                  <td className="px-3 py-2 text-gray-600">{s.dest}</td>
                  <td className="px-3 py-2 text-gray-600">{s.material}</td>
                  <td className="px-3 py-2 text-right text-gray-700">{kg(s.weight)}</td>
                  <td className="px-3 py-2 text-right text-amber-700">{s.buy}</td>
                  <td className="px-3 py-2 text-right text-amber-700">{rub(sumBuy)}</td>
                  <td className="px-3 py-2 text-right text-gray-900">{s.sell}</td>
                  <td className="px-3 py-2 text-right text-gray-900">{rub(sumSell)}</td>
                  <td className="px-3 py-2 text-right text-rose-600">{log ? rub(log) : '—'}</td>
                  <td className={'px-3 py-2 text-right font-semibold ' + (margin < 0 ? 'text-rose-600' : 'text-emerald-600')}>{rub(margin)}</td>
                </tr>
              )
            })}
          </tbody>
          <tfoot>
            <tr className="bg-gray-50 border-t border-gray-200 font-semibold text-gray-900">
              <td className="px-3 py-2" colSpan={6}>ИТОГО</td>
              <td className="px-3 py-2 text-right">{kg(totalW)}</td>
              <td className="px-3 py-2"></td>
              <td className="px-3 py-2 text-right text-amber-700">{rub(totalBuy)}</td>
              <td className="px-3 py-2"></td>
              <td className="px-3 py-2 text-right">{rub(totalSell)}</td>
              <td className="px-3 py-2 text-right text-rose-600">{rub(totalLog)}</td>
              <td className={'px-3 py-2 text-right ' + (totalSell - totalBuy - totalLog < 0 ? 'text-rose-600' : 'text-emerald-600')}>{rub(totalSell - totalBuy - totalLog)}</td>
            </tr>
          </tfoot>
        </table>
      </div>
      <p className="text-xs text-gray-400 mt-3">
        Покупка — цена и поставщик от руки на акте; продажа — «цена транзит» из учёта (transitPrice). Логистика — «лот без НДС» с акта. Маржа = продажа − покупка − логистика.
      </p>
    </div>
  )
}

export default function TransitKristinaPage() {
  const [tab, setTab] = useState<'debt' | 'ship'>('debt')
  const tabBtn = (active: boolean) =>
    'px-4 py-2 rounded-lg text-sm font-medium transition-colors ' +
    (active ? 'bg-white text-gray-900 shadow-sm' : 'text-gray-500 hover:text-gray-700')

  return (
    <div className="min-h-screen bg-gray-50">
      <div className="max-w-[1400px] mx-auto px-4 py-8">
        <div className="flex items-center justify-between mb-6">
          <h1 className="text-2xl font-semibold text-gray-900">Поставщики сырья</h1>
          <span className="text-sm text-gray-400">от кого покупаем · по менеджерам</span>
        </div>

        <div className="flex gap-1 bg-gray-200 rounded-xl p-1 w-fit mb-6">
          <button className={tabBtn(tab === 'debt')} onClick={() => setTab('debt')}>Долги</button>
          <button className={tabBtn(tab === 'ship')} onClick={() => setTab('ship')}>Отгрузки</button>
        </div>

        {tab === 'debt' ? MANAGERS.map((m) => <ManagerBlock key={m.title} m={m} />) : <ShipmentsSheet />}
      </div>
    </div>
  )
}

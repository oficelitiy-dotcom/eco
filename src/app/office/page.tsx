'use client'

import { Fragment, useEffect, useRef, useState } from 'react'
import Link from 'next/link'
import { FRACTIONS, PricingRow, Shipment } from '@/lib/office-config'
import { BUYERS, findBuyer, formatPaymentTerm } from '@/lib/buyers-config'
import { SUPPLIERS, formatPayment, formatPhone } from '@/lib/suppliers-config'

function load<T>(key: string, def: T): T {
  try { return JSON.parse(localStorage.getItem(key) || 'null') ?? def } catch { return def }
}
function save(key: string, val: unknown) { localStorage.setItem(key, JSON.stringify(val)) }

function parseNum(s: string): number {
  if (!s) return 0
  return parseFloat(s.replace(/\s/g, '').replace(',', '.').replace('%', '')) || 0
}

function parseCSV(text: string): string[][] {
  const lines = text.split(/\r?\n/).filter(l => l.trim())
  if (!lines.length) return []
  const delim = lines[0].includes('\t') ? '\t' : lines[0].includes(';') ? ';' : ','
  return lines.map(line => {
    if (delim === '\t') return line.split('\t').map(s => s.trim())
    const cols: string[] = []
    let cur = '', inQ = false
    for (let i = 0; i < line.length; i++) {
      const c = line[i]
      if (c === '"') { inQ = !inQ }
      else if (c === delim && !inQ) { cols.push(cur.trim()); cur = '' }
      else cur += c
    }
    cols.push(cur.trim())
    return cols
  })
}

// Normalize product names: case-insensitive match + known aliases
const PRODUCT_ALIASES: Record<string, string> = {
  'пп ящик': 'ПП ящик',
  'канистра хим': 'Канистра химия',
  'канистра химия': 'Канистра химия',
  'канистра': 'Канистра',
  'пэт': 'ПЭТ',
  'пнд труба': 'ПНД труба',
}

function normalizeProduct(raw: string): string {
  const lower = raw.toLowerCase().trim()
  if (PRODUCT_ALIASES[lower]) return PRODUCT_ALIASES[lower]
  const exact = FRACTIONS.find(f => f.toLowerCase() === lower)
  return exact || raw
}

function importPricingCSV(text: string): PricingRow[] {
  const rows = parseCSV(text)
  const headerWords = ['покупатель', 'наименование', 'цена', 'ставка', 'прибыль', 'расход', 'комментарий', 'внимание']
  const dataRows = rows.filter(r => {
    const first = r[0]?.toLowerCase().trim()
    return first && !headerWords.some(h => first.includes(h))
  })

  return dataRows.map(r => ({
    id: crypto.randomUUID(),
    buyer:        r[0] || '',
    product:      normalizeProduct(r[1] || ''),
    factoryPrice: parseNum(r[2]),
    transitPrice: parseNum(r[3]),
    vatRate:      parseNum(r[4]),
    attention:    r[5] || '',
    profit:       parseNum(r[6]),
    expenses:     parseNum(r[7]),
    comment:      r[8] || '',
  })).filter(r => r.buyer)
}

const LS_PRICING   = 'office-pricing'
const LS_SHIPMENTS = 'office-shipments'
const LS_OFFSETS   = 'office-offsets'

// Взаимозачёт — закрытие долга покупателя без денег через банк (отдельный вид)
interface Offset { id: string; buyer: string; date: string; amount: number; note: string }
// Снимок долгов из ежедневного Excel-отчёта (public/daily-report.json)
interface DailyReport {
  date: string; dateRu: string; svodkaLabel: string
  active: { buyer: string; debt: number }[]
  doubtful: { buyer: string; debt: number }[]
  logistics: { name: string; debt: number }[]
  advances: { unit: string; amount: number }[]
  shipToday: { buyer: string; amount: number }[]
  payToday: { buyer: string; amount: number }[]
  totals: { active: number; doubtful: number; logistics: number; advances: number; receivables: number; grand: number }
}
// Бампается при изменении цен в DEFAULT_PRICING_TSV — чтобы они
// подмёрджились в localStorage (цены обновляются, ручные поля сохраняются).
const PRICING_VERSION = '13'
// Дата актуального прайса (показывается на вкладке «Цены»)
const PRICE_DATE = '13.07.2026'
// Бампается при добавлении новых отгрузок в DEFAULT_SHIPMENTS — чтобы они
// один раз подмёрджились в localStorage (по дате+покупатель+сырьё+машина), не затирая ручные правки.
const SHIPMENTS_VERSION = '41'

const DEFAULT_PRICING_TSV = `ББФ	тюк картон	13,10	12,19		0,12	3,00%	0,40
ББФ	картон	12,10	11,22		0,12	3,00%	0,40
Промсталь	тюк картон	12,50	11,72		0,00	3,00%	0,40
Промсталь	тюк картон полигон	12,25	11,48		0,00	3,00%	0,40
Промсталь	картон	0,00	-0,50		0,10	3,00%	0,40
ОБК	тюк картон	12,50	11,73		0,00	3,00%	0,40
ОБК	картон	0,00	-0,40		0,00	3,00%	0,40
ТД Бумкард	архив	19,00	18,03		0,00	3,00%	0,40
РРКЦ	архив	19,00	18,03		0,00	3,00%	0,40
РРКЦ	книга	17,30	16,38		0,00	3,00%	0,40
Кастор-К	архив	18,50	17,55		0,00	3,00%	0,40
Кастор-К	книга	13,00	12,21		0,00	3,00%	0,40
Экотрейдресурс	книга	11,00	10,27		0,00	3,00%	0,40
Софтекс	книга	13,00	12,21		0,00	3,00%	0,40
Техинвест	Стрейч	31,00	24,25	22,00%	0,00	3,00%	0,40
Техинвест	Пвд	44,00	34,58	22,00%	0,00	3,00%	0,40
Техинвест	Пвд цвет	24,00	18,68	22,00%	0,00	3,00%	0,40
Техинвест	Стрейч цвет	24,00	18,68	22,00%	0,00	3,00%	0,40
ИП Фиалкаускас	Стрейч	35,00	27,43	22,00%	0,00	3,00%	0,40
ИП Фиалкаускас	Пвд	35,00	27,43	22,00%	0,00	3,00%	0,40
ИП Фиалкаускас	Пвд цвет	27,00	21,07	22,00%	0,00	3,00%	0,40
ИП Фиалкаускас	Стрейч цвет	27,00	21,07	22,00%	0,00	3,00%	0,40
Россош Экопласт	Стрейч	34,00	26,63	22,00%	0,00	3,00%	0,40
Россош Экопласт	Пвд	43,00	33,79	22,00%	0,00	3,00%	0,40
Россош Экопласт	биг бег 2	33,00	25,84	22,00%	0,00	3,00%	0,40
Минеральные воды	Стрейч	33,00	25,84	22,00%	0,00	3,00%	0,40
Минеральные воды	Пвд	37,00	29,02	22,00%	0,00	3,00%	0,40
Минеральные воды	Пвд цвет	20,00	15,50	22,00%	0,00	3,00%	0,40
Минеральные воды	Стрейч цвет	20,00	15,50	22,00%	0,00	3,00%	0,40
Рустара	биг бег 2	43,00	33,79	22,00%	0,00	3,00%	0,40
Рустара	биг бег 4	33,00	25,84	22,00%	0,00	3,00%	0,40
ИП Зарубин	биг бег 2	30,00	28,70	0,00%	0,00	3,00%	0,40
Федор Мценск	биг бег 4	12,00	11,24	0,00%	0,00	3,00%	0,40
Технопласт	пп ящик	14,00	10,73	22,00%	0,00	3,00%	0,40
Идеалпласт	пп ящик	13,00	9,94	22,00%	0,00	3,00%	0,40
ДПЛ-Полимер	канистра	37,00	29,02	22,00%	0,00	3,00%	0,40
ДПЛ-Полимер	канистра хим	34,00	26,63	22,00%	0,00	3,00%	0,40
ЭкоЛайнВторпласт	канистра	38,00	29,81	22,00%	0,00	3,00%	0,40
Полимерлист	ПНД труба	58,00	45,71	22,00%	0,00	3,00%	0,40
Создатель	пп ящик	25,00	19,48	22,00%		3,00%	0,40
Л-Пак	тюк картон	12,00	11,24		0,00	3,00%	0,40
Л-Пак	картон	12,00	11,24		0,00	3,00%	0,40
Полотняный завод	картон	12,00	11,24		0,00	3,00%	0,40
ЭкоЛайнВторпласт	канистра хим	35,00	27,43	22,00%	0,00	3,00%	0,40
Экопласт	ПЭТ	20,00	19,00	0,00%	0,00	3,00%	0,40
Метапласт	ПЭТ	27,00	21,07	22,00%	0,00	3,00%	0,40
Пролетарий	газета	19	18,03		0,00	3,00%	0,40
Пролетарий	картон	11,50	10,75		0,00	3,00%	0,40
Экотрейдресурс	архив	14,00	13,18		0,00	3,00%	0,40
ЭкоЛайнВторпласт	флаконы	36,00	28,22	22,00%	0,00	3,00%	0,40
Экопласт	канистра хим	24,00	18,68	22,00%	0,00	3,00%	0,40
Ре-Пласт	канистра пищ	38,00	29,81	22,00%	0,00	3,00%	0,40
Ре-Пласт	пнд пленка прозрачная	28,00	21,86	22,00%	0,00	3,00%	0,40
Ре-Пласт	пвд	43,00	33,79	22,00%	0,00	3,00%	0,40
Ре-Пласт	стрейч	38,00	29,81	22,00%	0,00	3,00%	0,40
Ре-Пласт	флаконы	33,00	25,84	22,00%	0,00	3,00%	0,40
Ре-Пласт	пвд пупырка	28,00	21,86	22,00%	0,00	3,00%	0,40
Ресайкл Полимер Групп	стрейч	34,00	26,63	22,00%	0,00	3,00%	0,40
ОМП Групп	Пвд	46,00	36,17	22,00%	0,00	3,00%	0,40
ОМП Групп	Стрейч	37,00	29,02	22,00%	0,00	3,00%	0,40
`

const DEFAULT_SHIPMENTS: Omit<Shipment, 'id'>[] = [
  // Акт № 279 — Промсталь, МС-5Б (тюк картон), авто Р142НЕ32, вес 18727. Дата 26.06→18.06 (сверено с 1С: реализация 00БП-001683 от 18.06.2026)
  { date: '2026-06-18', supplier: 'Транзит', counterparty: 'Промсталь', fraction: 'тюк картон', vehicle: 'Р142НЕ32', transitPrice: 10.17, weight: 19009, price: 10.75, amount: Math.round(19009 * 10.75) },
  // Акты 2607–2617 16.06.2026 — ЭКОБРЯНСК/ЭКОГРАД → ББФ (мал.кипы=картон; МС-5Б без подтипа/тех.обрезь=тюк картон)
  { date: '2026-06-16', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'Н872УВ32', transitPrice: 9.71,  weight: 460,   price: 10.60, amount: Math.round(460   * 10.60) }, // Акт 2607
  { date: '2026-06-16', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'О897КМ32', transitPrice: 10.67, weight: 3500,  price: 11.60, amount: Math.round(3500  * 11.60) }, // Акт 2608 (МС-5Б без подтипа)
  { date: '2026-06-16', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'Р253КУ32', transitPrice: 9.71,  weight: 1060,  price: 10.60, amount: Math.round(1060  * 10.60) }, // Акт 2610
  { date: '2026-06-16', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'О357РТ32', transitPrice: 9.71,  weight: 510,   price: 10.60, amount: Math.round(510   * 10.60) }, // Акт 2611
  { date: '2026-06-16', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'О518ММ32', transitPrice: 10.67, weight: 13600, price: 11.60, amount: Math.round(13600 * 11.60) }, // Акт 2612 тех.обрезь
  { date: '2026-06-16', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'К985АО32', transitPrice: 9.71,  weight: 3020,  price: 10.60, amount: Math.round(3020  * 10.60) }, // Акт 2613
  { date: '2026-06-16', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'О357РТ32', transitPrice: 9.71,  weight: 1960,  price: 10.60, amount: Math.round(1960  * 10.60) }, // Акт 2614
  { date: '2026-06-16', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'Н872УВ32', transitPrice: 9.71,  weight: 480,   price: 10.60, amount: Math.round(480   * 10.60) }, // Акт 2615
  { date: '2026-06-16', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'Р253КУ32', transitPrice: 9.71,  weight: 670,   price: 10.60, amount: Math.round(670   * 10.60) }, // Акт 2616
  { date: '2026-06-16', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'О081УК32', transitPrice: 9.71,  weight: 2780,  price: 10.60, amount: Math.round(2780  * 10.60) }, // Акт 2617
  // Старые неоплаченные счета (без срока оплаты — давние долги, покупатели не платят)
  { date: '2025-03-04', supplier: 'Старый счёт', counterparty: 'Полиар',     fraction: 'ПП ящик',       vehicle: '', transitPrice: 0, weight: 0, price: 0, amount: 207519 },
  { date: '2025-06-11', supplier: 'Старый счёт', counterparty: 'Техком',     fraction: 'Стрейч',        vehicle: '', transitPrice: 0, weight: 0, price: 0, amount: 263676 },
  { date: '2025-11-13', supplier: 'Старый счёт', counterparty: 'Кубаньэко',  fraction: 'пп мешки',      vehicle: '', transitPrice: 0, weight: 0, price: 0, amount: 83679 },
  { date: '2025-11-24', supplier: 'Старый счёт', counterparty: 'ИП Яицкая',  fraction: 'пвх мебельная', vehicle: '', transitPrice: 0, weight: 0, price: 0, amount: 224508 },
  { date: '2026-02-18', supplier: 'Старый счёт', counterparty: 'ИП Зарубин', fraction: 'биг бег 2',     vehicle: '', transitPrice: 0, weight: 0, price: 0, amount: 10150 },
  { date: '2026-03-23', supplier: 'Старый счёт', counterparty: 'УТБО',       fraction: 'летники',       vehicle: '', transitPrice: 0, weight: 0, price: 0, amount: 110784 },
  // тех. обрезь и МС-5Б без подтипа = тюк картон, цена ББФ тюк картон 11,60
  { date: '2026-05-25', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'О518ММ32', transitPrice: 10.67, weight: 11600, price: 11.60, amount: 134560 },
  { date: '2026-05-25', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'О518ММ32', transitPrice: 10.67, weight: 10640, price: 11.60, amount: 123424 },
  { date: '2026-05-25', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'О957ВО32', transitPrice: 10.67, weight: 1870,  price: 11.60, amount: 21692 },
  { date: '2026-05-25', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'Р288КО32', transitPrice: 10.67, weight: 1960,  price: 11.60, amount: 22736 },
  { date: '2026-05-25', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'О081УК32', transitPrice: 10.67, weight: 1260,  price: 11.60, amount: 14616 },
  { date: '2026-05-25', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О668РХ32', transitPrice: 9.71, weight: 710,  price: 10.60, amount: 7526 },
  { date: '2026-05-25', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О957ВО32', transitPrice: 9.71, weight: 1020, price: 10.60, amount: 10812 },
  { date: '2026-05-25', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Р288КО32', transitPrice: 9.71, weight: 1390, price: 10.60, amount: 14734 },
  { date: '2026-05-25', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О957ВО32', transitPrice: 9.71, weight: 2060, price: 10.60, amount: 21836 },
  { date: '2026-05-25', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Р147КЕ32', transitPrice: 9.71, weight: 4580, price: 10.60, amount: 48548 },
  { date: '2026-05-25', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'К935АО32', transitPrice: 9.71, weight: 2900, price: 10.60, amount: 30740 },
  { date: '2026-05-25', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'К985АО32', transitPrice: 9.71, weight: 2920, price: 10.60, amount: 30952 },
  // Акт №2297 — Промсталь → ББФ, тюк картон
  { date: '2026-05-25', supplier: 'Транзит', counterparty: 'Промсталь', fraction: 'тюк картон', vehicle: 'М299РТ32', transitPrice: 10.17, weight: 19780, price: 10.90, amount: 215602 },
  // Акт №2277 — Промсталь → ББФ, тюк картон
  { date: '2026-05-25', supplier: 'Транзит', counterparty: 'Промсталь', fraction: 'тюк картон', vehicle: 'Н348ВЕ32', transitPrice: 10.17, weight: 9160,  price: 10.90, amount: 99844 },
  // Акт №2299 — Промсталь → ББФ, тюк картон
  { date: '2026-05-26', supplier: 'Транзит', counterparty: 'Промсталь', fraction: 'тюк картон', vehicle: 'Н348ВЕ32', transitPrice: 10.17, weight: 9460, price: 10.90, amount: 103114 },
  // Анализ №8841 — ОБК, тюк картон
  { date: '2026-05-25', supplier: 'Транзит', counterparty: 'ОБК', fraction: 'тюк картон', vehicle: 'Р528ЕИ57', transitPrice: 12.63, weight: 18720, price: 13.50, amount: 252720 },
  // Акты 26.05.2026 — ББФ, мал. кипы = картон, цены из прайса
  { date: '2026-05-26', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О957ВО32', transitPrice: 9.71, weight: 960,  price: 10.60, amount: 10176 },
  { date: '2026-05-26', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О668РХ32', transitPrice: 9.71, weight: 590,  price: 10.60, amount: 6254 },
  { date: '2026-05-26', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'К750СС750', transitPrice: 9.71, weight: 2940, price: 10.60, amount: 31164 },
  { date: '2026-05-26', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О357РТ32', transitPrice: 9.71, weight: 870,  price: 10.60, amount: 9222 },
  { date: '2026-05-26', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О957ВО32', transitPrice: 9.71, weight: 1210, price: 10.60, amount: 12826 },
  { date: '2026-05-26', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О357РТ32', transitPrice: 9.71, weight: 1020, price: 10.60, amount: 10812 },
  { date: '2026-05-26', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Р288КО32', transitPrice: 9.71, weight: 1500, price: 10.60, amount: 15900 },
  { date: '2026-05-26', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О668РХ32', transitPrice: 9.71, weight: 620,  price: 10.60, amount: 6572 },
  { date: '2026-05-26', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О357РТ32', transitPrice: 9.71, weight: 500,  price: 10.60, amount: 5300 },
  { date: '2026-05-26', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О957ВО32', transitPrice: 9.71, weight: 1040, price: 10.60, amount: 11024 },
  // Техинвест — Стрейч 2 сорт
  { date: '2026-05-26', supplier: 'Транзит', counterparty: 'Техинвест', fraction: 'Стрейч', vehicle: '', transitPrice: 23.33, weight: 15520, price: 35, amount: 543200 },
  // Анализ №3350 — ОБК, тюк картон
  { date: '2026-05-26', supplier: 'Транзит', counterparty: 'ОБК', fraction: 'тюк картон', vehicle: 'Р528ЕИ57', transitPrice: 12.63, weight: 19180, price: 13.50, amount: 258930 },
  // Анализ №3348 — ОБК, тюк картон
  { date: '2026-05-26', supplier: 'Транзит', counterparty: 'ОБК', fraction: 'тюк картон', vehicle: 'О175ВТ32', transitPrice: 12.63, weight: 19967, price: 13.50, amount: 269554.50 },
  // Создатель — ПП ящик (шпагат пп)
  { date: '2026-05-26', supplier: 'Транзит', counterparty: 'Создатель', fraction: 'ПП ящик', vehicle: '', transitPrice: 19.37, weight: 14936, price: 25, amount: 373400 },
  // ДПЛ Полимер — канистры прессованные (3977 кг после засора 3%)
  { date: '2026-05-25', supplier: 'Транзит', counterparty: 'ДПЛ Полимер', fraction: 'Канистра химия', vehicle: '', transitPrice: 24.91, weight: 3977, price: 32, amount: 127264 },
  // Акты 27.05.2026 — ББФ (МС-5Б без квалификатора = тюк картон 11,60; мал. кипы = картон 10,60; тех. обрезь = тюк картон 11,60)
  { date: '2026-05-27', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'О357РТ32', transitPrice: 10.67, weight: 2180, price: 11.60, amount: 25288 },
  { date: '2026-05-27', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Н872УВ32', transitPrice: 9.71, weight: 120, price: 10.60, amount: 1272 },
  { date: '2026-05-27', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О668РХ32', transitPrice: 9.71, weight: 1340, price: 10.60, amount: 14204 },
  { date: '2026-05-27', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Р288КО32', transitPrice: 9.71, weight: 840, price: 10.60, amount: 8904 },
  { date: '2026-05-27', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Н872УВ32', transitPrice: 9.71, weight: 530, price: 10.60, amount: 5618 },
  { date: '2026-05-27', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Н150ВЕ32', transitPrice: 9.71, weight: 670, price: 10.60, amount: 7102 },
  { date: '2026-05-27', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Н150ВЕ32', transitPrice: 9.71, weight: 490, price: 10.60, amount: 5194 },
  { date: '2026-05-27', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'К985АО32', transitPrice: 9.71, weight: 3100, price: 10.60, amount: 32860 },
  { date: '2026-05-27', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О081УК32', transitPrice: 9.71, weight: 4160, price: 10.60, amount: 44096 },
  { date: '2026-05-27', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'О518ММ32', transitPrice: 10.67, weight: 14420, price: 11.60, amount: 167272 },
  { date: '2026-05-27', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Н150ВЕ32', transitPrice: 9.71, weight: 790, price: 10.60, amount: 8374 },
  { date: '2026-05-27', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'О081УК32', transitPrice: 10.67, weight: 2860, price: 11.60, amount: 33176 },
  // Акт №2340 — Промсталь → ББФ, тюк картон
  { date: '2026-05-27', supplier: 'Транзит', counterparty: 'Промсталь', fraction: 'тюк картон', vehicle: 'О518ММ32', transitPrice: 10.17, weight: 20900, price: 10.90, amount: 227810 },
  // Акты 28.05.2026 — ББФ (МС-5Б без квалификатора = тюк картон 11,60; мал. кипы = картон 10,60)
  { date: '2026-05-28', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'К750СС750', transitPrice: 10.67, weight: 3620,  price: 11.60, amount: Math.round(3620  * 11.60) },
  { date: '2026-05-28', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'О357РТ32',  transitPrice: 9.71,  weight: 1120,  price: 10.60, amount: Math.round(1120  * 10.60) },
  { date: '2026-05-28', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'Н872УВ32',  transitPrice: 9.71,  weight: 340,   price: 10.60, amount: Math.round(340   * 10.60) },
  { date: '2026-05-28', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'О957ВО32',  transitPrice: 10.67, weight: 2320,  price: 11.60, amount: Math.round(2320  * 11.60) },
  { date: '2026-05-28', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'Р288КО32',  transitPrice: 9.71,  weight: 1430,  price: 10.60, amount: Math.round(1430  * 10.60) },
  { date: '2026-05-28', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'О081УК32',  transitPrice: 10.67, weight: 3620,  price: 11.60, amount: Math.round(3620  * 11.60) },
  { date: '2026-05-28', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'Н872УВ32',  transitPrice: 9.71,  weight: 510,   price: 10.60, amount: Math.round(510   * 10.60) },
  { date: '2026-05-28', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'Р225УС32',  transitPrice: 9.71,  weight: 290,   price: 10.60, amount: Math.round(290   * 10.60) },
  { date: '2026-05-28', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'О357РТ32',  transitPrice: 9.71,  weight: 470,   price: 10.60, amount: Math.round(470   * 10.60) },
  { date: '2026-05-28', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'Р288КО32',  transitPrice: 9.71,  weight: 900,   price: 10.60, amount: Math.round(900   * 10.60) },
  // Акт №2357 — Промсталь → ББФ, МС-5Б (тюк картон), авто М922ОЕ32, вес «фактически» 18413
  { date: '2026-05-28', supplier: 'Транзит', counterparty: 'Промсталь', fraction: 'тюк картон', vehicle: 'М922ОЕ32', transitPrice: 10.17, weight: 18413, price: 10.75, amount: Math.round(18413 * 10.75) },
  // Акт №2-091370002 — ЭКОГРАД → Л-Пак, макулатура гр.Б (тюк картон), авто МАН 718, источник Сергей Тула; цена с прайса: транзит 11,18 / продажа 12
  { date: '2026-05-28', supplier: 'Транзит', counterparty: 'Л-Пак', fraction: 'тюк картон', vehicle: 'МАН 718', transitPrice: 11.18, weight: 21360, price: 12, amount: Math.round(21360 * 12) },
  // Акты 29.05.2026 — ЭКОГРАД → ББФ: мал. кипы = картон (10,60/9,71), тех. обрезь = тюк картон (11,60/10,67)
  { date: '2026-05-29', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'Н872УВ32', transitPrice: 9.71,  weight: 1010,  price: 10.60, amount: Math.round(1010  * 10.60) }, // Акт 2376
  { date: '2026-05-29', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'О668РХ32', transitPrice: 9.71,  weight: 640,   price: 10.60, amount: Math.round(640   * 10.60) }, // Акт 2374
  { date: '2026-05-29', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'Н872УВ32', transitPrice: 9.71,  weight: 550,   price: 10.60, amount: Math.round(550   * 10.60) }, // Акт 2372
  { date: '2026-05-29', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'Р288КО32', transitPrice: 9.71,  weight: 590,   price: 10.60, amount: Math.round(590   * 10.60) }, // Акт 2371
  { date: '2026-05-29', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'О957ВО32', transitPrice: 9.71,  weight: 1990,  price: 10.60, amount: Math.round(1990  * 10.60) }, // Акт 2370
  { date: '2026-05-29', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'О518ММ32', transitPrice: 10.67, weight: 12900, price: 11.60, amount: Math.round(12900 * 11.60) }, // Акт 2369 тех.обрезь
  { date: '2026-05-29', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'О357РТ32', transitPrice: 9.71,  weight: 1170,  price: 10.60, amount: Math.round(1170  * 10.60) }, // Акт 2368
  { date: '2026-05-29', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'О957ВО32', transitPrice: 9.71,  weight: 850,   price: 10.60, amount: Math.round(850   * 10.60) }, // Акт 2367
  { date: '2026-05-29', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'О994ОА32', transitPrice: 9.71,  weight: 2720,  price: 10.60, amount: Math.round(2720  * 10.60) }, // Акт 2361 (ЭКОБРЯНСК→ББФ, источник Глобал)
  // Акты 30.05.2026 — ЭКОГРАД → Л-Пак, макулатура гр.Б (тюк картон), источник Агроторг Курск; цена с прайса: транзит 11,18 / продажа 12
  { date: '2026-05-30', supplier: 'Транзит', counterparty: 'Л-Пак', fraction: 'тюк картон', vehicle: 'МАН 142', transitPrice: 11.18, weight: 19920, price: 12, amount: Math.round(19920 * 12) }, // Акт 2-091370004
  { date: '2026-05-30', supplier: 'Транзит', counterparty: 'Л-Пак', fraction: 'тюк картон', vehicle: 'ДАФ 960', transitPrice: 11.18, weight: 19780, price: 12, amount: Math.round(19780 * 12) }, // Акт 2-091370003
  // Промсталь — тюк картон, авто Н344РС32
  { date: '2026-05-29', supplier: 'Транзит', counterparty: 'Промсталь', fraction: 'тюк картон', vehicle: 'Н344РС32', transitPrice: 10.17, weight: 20080, price: 11.90, amount: Math.round(20080 * 11.90) },
  // Акты 29.05.2026 — Промсталь → ББФ, тюк картон (МС-5Б / тех. обрезь)
  { date: '2026-05-29', supplier: 'Транзит', counterparty: 'Промсталь', fraction: 'тюк картон', vehicle: 'Н653ОК32', transitPrice: 10.17, weight: 7780, price: 10.90, amount: Math.round(7780 * 10.90) }, // Акт 2375
  { date: '2026-05-29', supplier: 'Транзит', counterparty: 'Промсталь', fraction: 'тюк картон', vehicle: 'М629ТС32', transitPrice: 10.17, weight: 8680, price: 10.90, amount: Math.round(8680 * 10.90) }, // Акт 2373 тех.обрезь
  // Анализ №3361 (ОБК) — ЭКОГРАД → ОБК, МС-5Б (тюк картон), 29.05.2026
  { date: '2026-05-29', supplier: 'Транзит', counterparty: 'ОБК', fraction: 'тюк картон', vehicle: '', transitPrice: 12.63, weight: 18780, price: 13.50, amount: Math.round(18780 * 13.50) },
  // Акты 01.06.2026 — ЭКОГРАД → ББФ (мал. кипы = картон; тех. обрезь = тюк картон)
  { date: '2026-06-01', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'К750СС750', transitPrice: 9.71,  weight: 3020,  price: 10.60, amount: Math.round(3020  * 10.60) }, // Акт 2399
  { date: '2026-06-01', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'О357РТ32',  transitPrice: 9.71,  weight: 910,   price: 10.60, amount: Math.round(910   * 10.60) }, // Акт 2398
  { date: '2026-06-01', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'О957ВО32',  transitPrice: 9.71,  weight: 910,   price: 10.60, amount: Math.round(910   * 10.60) }, // Акт 2395
  { date: '2026-06-01', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'К985АО32',  transitPrice: 9.71,  weight: 3080,  price: 10.60, amount: Math.round(3080  * 10.60) }, // Акт 2394
  { date: '2026-06-01', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'О668РХ32',  transitPrice: 9.71,  weight: 910,   price: 10.60, amount: Math.round(910   * 10.60) }, // Акт 2393
  { date: '2026-06-01', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'О518ММ32',  transitPrice: 10.67, weight: 15980, price: 11.60, amount: Math.round(15980 * 11.60) }, // Акт 2389 тех.обрезь
  { date: '2026-06-01', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'О357РТ32',  transitPrice: 9.71,  weight: 1170,  price: 10.60, amount: Math.round(1170  * 10.60) }, // Акт 2383
  { date: '2026-06-01', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'О668РХ32',  transitPrice: 9.71,  weight: 730,   price: 10.60, amount: Math.round(730   * 10.60) }, // Акт 2382
  { date: '2026-06-01', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'О957ВО32',  transitPrice: 9.71,  weight: 1600,  price: 10.60, amount: Math.round(1600  * 10.60) }, // Акт 2381
  // Акты 02.06.2026 — ЭКОГРАД → ББФ (мал. кипы = картон; без квалификатора = тюк картон)
  { date: '2026-06-02', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'О357РТ32',  transitPrice: 9.71,  weight: 790,   price: 10.60, amount: Math.round(790   * 10.60) }, // Акт 2415
  { date: '2026-06-02', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'О357РТ32',  transitPrice: 9.71,  weight: 910,   price: 10.60, amount: Math.round(910   * 10.60) }, // Акт 2408
  { date: '2026-06-02', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'О957ВО32',  transitPrice: 9.71,  weight: 1650,  price: 10.60, amount: Math.round(1650  * 10.60) }, // Акт 2414
  { date: '2026-06-02', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'К985АО32',  transitPrice: 9.71,  weight: 3140,  price: 10.60, amount: Math.round(3140  * 10.60) }, // Акт 2413
  { date: '2026-06-02', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'Н872УВ32',  transitPrice: 9.71,  weight: 920,   price: 10.60, amount: Math.round(920   * 10.60) }, // Акт 2411
  { date: '2026-06-02', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'Р994ОА32',  transitPrice: 9.71,  weight: 4140,  price: 10.60, amount: Math.round(4140  * 10.60) }, // Акт 2404
  { date: '2026-06-02', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'Р180ЕХ32',  transitPrice: 10.67, weight: 13180, price: 11.60, amount: Math.round(13180 * 11.60) }, // Акт 2409
  { date: '2026-06-02', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'О897КМ32',  transitPrice: 9.71,  weight: 1540,  price: 10.60, amount: Math.round(1540  * 10.60) }, // Акт 2402
  { date: '2026-06-02', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'Р288КО32',  transitPrice: 9.71,  weight: 920,   price: 10.60, amount: Math.round(920   * 10.60) }, // Акт 2406
  { date: '2026-06-02', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'О957ВО32',  transitPrice: 10.67, weight: 2150,  price: 11.60, amount: Math.round(2150  * 11.60) }, // Акт 2407
  // Акт входного контроля ДПЛ Полимер 03.06.2026 — ЭКОГРАД → ДПЛ Полимер, канистры прессованные (Канистра химия), вес за вычетом засора 5723
  { date: '2026-06-03', supplier: 'Транзит', counterparty: 'ДПЛ Полимер', fraction: 'Канистра химия', vehicle: '', transitPrice: 24.91, weight: 5723, price: 32, amount: Math.round(5723 * 32) },
  // Акты 03.06.2026 — ЭКОГРАД → ББФ (мал. кипы → картон; МС-5Б без квал. / тех. обрезь → тюк картон)
  { date: '2026-06-03', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'К750СС750', transitPrice: 9.71,  weight: 3140,  price: 10.60, amount: Math.round(3140  * 10.60) }, // Акт 2436
  { date: '2026-06-03', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'О357РТ32',  transitPrice: 9.71,  weight: 990,   price: 10.60, amount: Math.round(990   * 10.60) }, // Акт 2435
  { date: '2026-06-03', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'О518ММ32',  transitPrice: 10.67, weight: 20752, price: 11.60, amount: Math.round(20752 * 11.60) }, // Акт 2434 (фактически оказалось 20752)
  { date: '2026-06-03', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'Н872УВ32',  transitPrice: 9.71,  weight: 580,   price: 10.60, amount: Math.round(580   * 10.60) }, // Акт 2433
  { date: '2026-06-03', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'Н780СО32',  transitPrice: 9.71,  weight: 2780,  price: 10.60, amount: Math.round(2780  * 10.60) }, // Акт 2432
  { date: '2026-06-03', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'О518ММ32',  transitPrice: 10.67, weight: 11000, price: 11.60, amount: Math.round(11000 * 11.60) }, // Акт 2430
  { date: '2026-06-03', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'О957ВО32',  transitPrice: 9.71,  weight: 1410,  price: 10.60, amount: Math.round(1410  * 10.60) }, // Акт 2431
  { date: '2026-06-03', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'Н872УВ32',  transitPrice: 9.71,  weight: 510,   price: 10.60, amount: Math.round(510   * 10.60) }, // Акт 2429
  { date: '2026-06-03', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'О357РТ32',  transitPrice: 9.71,  weight: 430,   price: 10.60, amount: Math.round(430   * 10.60) }, // Акт 2428
  { date: '2026-06-03', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'О518ММ32',  transitPrice: 10.67, weight: 10700, price: 11.60, amount: Math.round(10700 * 11.60) }, // Акт 2425 тех.обрезь
  { date: '2026-06-03', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'Р994ОА32',  transitPrice: 9.71,  weight: 2880,  price: 10.60, amount: Math.round(2880  * 10.60) }, // Акт 2427
  { date: '2026-06-03', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'Р288КО32',  transitPrice: 9.71,  weight: 980,   price: 10.60, amount: Math.round(980   * 10.60) }, // Акт 2424
  { date: '2026-06-03', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'О668РХ32',  transitPrice: 9.71,  weight: 650,   price: 10.60, amount: Math.round(650   * 10.60) }, // Акт 2423
  // Акт 2439 03.06.2026 — Промсталь → ББФ, МС-5Б (тюк картон), авто У432КХ774
  { date: '2026-06-03', supplier: 'Транзит', counterparty: 'Промсталь', fraction: 'тюк картон', vehicle: 'У432КХ774', transitPrice: 10.17, weight: 19588, price: 10.90, amount: Math.round(19588 * 10.90) }, // Акт 2439
  // Акт по количеству-качеству 03.06.2026 — ЭКОГРАД → Техинвест, Стрейч 2 сорт, вес по факту 16740
  { date: '2026-06-03', supplier: 'Транзит', counterparty: 'Техинвест', fraction: 'Стрейч', vehicle: '', transitPrice: 23.33, weight: 16740, price: 35, amount: Math.round(16740 * 35) },
  // Акт 2225 04.06.2026 (Бумажная мануфактура = Кастор-К) — поставщик Темирус, книга (7Б), авто Н960КК57, вес 19300
  { date: '2026-06-04', supplier: 'Транзит', counterparty: 'Кастор-К', fraction: 'книга', vehicle: 'Н960КК57', transitPrice: 12.15, weight: 19300, price: 13, amount: Math.round(19300 * 13) },
  // ===== Отгрузки Транзит 04.05–21.05.2026 (из Кни.xlsx) =====
  { date: '2026-05-04', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'Р253КУ32', transitPrice: 10.67, weight: 1980, price: 13.5, amount: Math.round(1980 * 13.5) },
  { date: '2026-05-04', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Н872УВ32', transitPrice: 9.71, weight: 670, price: 12.5, amount: Math.round(670 * 12.5) },
  { date: '2026-05-04', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О668РХ32', transitPrice: 9.71, weight: 290, price: 12.5, amount: Math.round(290 * 12.5) },
  { date: '2026-05-04', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'К985АО32', transitPrice: 9.71, weight: 2780, price: 12.5, amount: Math.round(2780 * 12.5) },
  { date: '2026-05-04', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Р994ОА32', transitPrice: 9.71, weight: 3380, price: 12.5, amount: Math.round(3380 * 12.5) },
  { date: '2026-05-04', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О957ВО32', transitPrice: 9.71, weight: 1045, price: 12.5, amount: Math.round(1045 * 12.5) },
  { date: '2026-05-04', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Р288КО32', transitPrice: 9.71, weight: 410, price: 12.5, amount: Math.round(410 * 12.5) },
  { date: '2026-05-04', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'К750СС750', transitPrice: 9.71, weight: 3080, price: 12.5, amount: Math.round(3080 * 12.5) },
  { date: '2026-05-04', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Р288КО32', transitPrice: 9.71, weight: 710, price: 12.5, amount: Math.round(710 * 12.5) },
  { date: '2026-05-04', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Р253КУ32', transitPrice: 9.71, weight: 780, price: 12.5, amount: Math.round(780 * 12.5) },
  { date: '2026-05-04', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О957ВО32', transitPrice: 9.71, weight: 615, price: 12.5, amount: Math.round(615 * 12.5) },
  { date: '2026-05-04', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О357РТ32', transitPrice: 9.71, weight: 860, price: 12.5, amount: Math.round(860 * 12.5) },
  { date: '2026-05-04', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О668РХ32', transitPrice: 9.71, weight: 760, price: 12.5, amount: Math.round(760 * 12.5) },
  { date: '2026-05-05', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О668РХ32', transitPrice: 9.71, weight: 480, price: 12.5, amount: Math.round(480 * 12.5) },
  { date: '2026-05-05', supplier: 'Транзит', counterparty: 'ИП Фиалкаускас', fraction: 'тюк стрейч', vehicle: 'Р875АВ32', transitPrice: 27.43, weight: 0, price: 32, amount: Math.round(0 * 32) },
  { date: '2026-05-05', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'К985АО32', transitPrice: 9.71, weight: 3280, price: 12.5, amount: Math.round(3280 * 12.5) },
  { date: '2026-05-05', supplier: 'Транзит', counterparty: 'ИП Фиалкаускас', fraction: 'Тюк пвд цвет', vehicle: 'Р875АВ32', transitPrice: 21.07, weight: 1196, price: 27, amount: Math.round(1196 * 27) },
  { date: '2026-05-05', supplier: 'Транзит', counterparty: 'ИП Фиалкаускас', fraction: 'тюк стрейч', vehicle: 'Р875АВ32', transitPrice: 27.43, weight: 14786, price: 32, amount: Math.round(14786 * 32) },
  { date: '2026-05-05', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О957ВО32', transitPrice: 9.71, weight: 760, price: 12.5, amount: Math.round(760 * 12.5) },
  { date: '2026-05-05', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: '09650м32', transitPrice: 10.67, weight: 19440, price: 13.5, amount: Math.round(19440 * 13.5) },
  { date: '2026-05-05', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О957ВО32', transitPrice: 9.71, weight: 1220, price: 12.5, amount: Math.round(1220 * 12.5) },
  { date: '2026-05-05', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'МАН О518ММ32, п/п ВА 5251 32', transitPrice: 10.67, weight: 18880, price: 13.5, amount: Math.round(18880 * 13.5) },
  { date: '2026-05-05', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Р253КУ32', transitPrice: 9.71, weight: 1010, price: 12.5, amount: Math.round(1010 * 12.5) },
  { date: '2026-05-05', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Р253КУ32', transitPrice: 9.71, weight: 830, price: 12.5, amount: Math.round(830 * 12.5) },
  { date: '2026-05-05', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О357РТ32', transitPrice: 9.71, weight: 1680, price: 12.5, amount: Math.round(1680 * 12.5) },
  { date: '2026-05-05', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Н872УВ32', transitPrice: 9.71, weight: 400, price: 12.5, amount: Math.round(400 * 12.5) },
  { date: '2026-05-05', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О668РХ32', transitPrice: 9.71, weight: 350, price: 12.5, amount: Math.round(350 * 12.5) },
  { date: '2026-05-06', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'О357РТ32', transitPrice: 10.67, weight: 1020, price: 13.5, amount: Math.round(1020 * 13.5) },
  { date: '2026-05-06', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О957ВО32', transitPrice: 9.71, weight: 502, price: 12.5, amount: Math.round(502 * 12.5) },
  { date: '2026-05-06', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О357РТ32', transitPrice: 9.71, weight: 650, price: 12.5, amount: Math.round(650 * 12.5) },
  { date: '2026-05-06', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'К985АО32', transitPrice: 9.71, weight: 3020, price: 12.5, amount: Math.round(3020 * 12.5) },
  { date: '2026-05-06', supplier: 'Транзит', counterparty: 'ОБК', fraction: 'тюк картон', vehicle: 'Р528УМ57', transitPrice: 12.63, weight: 18020, price: 13.5, amount: Math.round(18020 * 13.5) },
  { date: '2026-05-06', supplier: 'Транзит', counterparty: 'ДПЛ-Полимер', fraction: 'тюк канистра хим', vehicle: 'Р253КУ32', transitPrice: 24.91, weight: 2826, price: 32, amount: Math.round(2826 * 32) },
  { date: '2026-05-06', supplier: 'Транзит', counterparty: 'ОБК', fraction: 'тюк картон', vehicle: 'Р528УМ57', transitPrice: 12.63, weight: 18820, price: 13.5, amount: Math.round(18820 * 13.5) },
  { date: '2026-05-06', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'о677ур32', transitPrice: 10.67, weight: 16000, price: 13.5, amount: Math.round(16000 * 13.5) },
  { date: '2026-05-06', supplier: 'Транзит', counterparty: 'ОБК', fraction: 'тюк картон', vehicle: 'У602УО/57', transitPrice: 12.63, weight: 19700, price: 13.5, amount: Math.round(19700 * 13.5) },
  { date: '2026-05-06', supplier: 'Транзит', counterparty: 'ОБК', fraction: 'тюк картон', vehicle: 'Р528УМ57', transitPrice: 12.63, weight: 18400, price: 13.5, amount: Math.round(18400 * 13.5) },
  { date: '2026-05-06', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'О357РТ32', transitPrice: 10.67, weight: 1100, price: 13.5, amount: Math.round(1100 * 13.5) },
  { date: '2026-05-06', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Р253КУ32', transitPrice: 9.71, weight: 1430, price: 12.5, amount: Math.round(1430 * 12.5) },
  { date: '2026-05-06', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Р288КО32', transitPrice: 9.71, weight: 1480, price: 12.5, amount: Math.round(1480 * 12.5) },
  { date: '2026-05-06', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Н872УВ32', transitPrice: 9.71, weight: 770, price: 12.5, amount: Math.round(770 * 12.5) },
  { date: '2026-05-06', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Н450УТ32', transitPrice: 9.71, weight: 2420, price: 12.5, amount: Math.round(2420 * 12.5) },
  { date: '2026-05-06', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'B157XB/161', transitPrice: 10.67, weight: 19200, price: 13.5, amount: Math.round(19200 * 13.5) },
  { date: '2026-05-06', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'К750СС750', transitPrice: 9.71, weight: 3120, price: 12.5, amount: Math.round(3120 * 12.5) },
  { date: '2026-05-06', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'Р288КО32', transitPrice: 10.67, weight: 617, price: 13.5, amount: Math.round(617 * 13.5) },
  { date: '2026-05-06', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О957ВО32', transitPrice: 9.71, weight: 478, price: 12.5, amount: Math.round(478 * 12.5) },
  { date: '2026-05-06', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'Р288КО32', transitPrice: 10.67, weight: 683, price: 13.5, amount: Math.round(683 * 13.5) },
  { date: '2026-05-06', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О668РХ32', transitPrice: 9.71, weight: 1710, price: 12.5, amount: Math.round(1710 * 12.5) },
  { date: '2026-05-07', supplier: 'Транзит', counterparty: 'ОБК', fraction: 'тюк картон', vehicle: 'Р528УМ57', transitPrice: 12.63, weight: 18390, price: 13.5, amount: Math.round(18390 * 13.5) },
  { date: '2026-05-07', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О668РХ32', transitPrice: 9.71, weight: 668, price: 12.5, amount: Math.round(668 * 12.5) },
  { date: '2026-05-07', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Р288КО32', transitPrice: 9.71, weight: 810, price: 12.5, amount: Math.round(810 * 12.5) },
  { date: '2026-05-07', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О357РТ32', transitPrice: 9.71, weight: 450, price: 12.5, amount: Math.round(450 * 12.5) },
  { date: '2026-05-07', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Н872УВ32', transitPrice: 9.71, weight: 1150, price: 12.5, amount: Math.round(1150 * 12.5) },
  { date: '2026-05-07', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О357РТ32', transitPrice: 9.71, weight: 1130, price: 12.5, amount: Math.round(1130 * 12.5) },
  { date: '2026-05-07', supplier: 'Транзит', counterparty: 'ОБК', fraction: 'тюк картон', vehicle: 'Т589ЕС/57', transitPrice: 12.63, weight: 16820, price: 13.5, amount: Math.round(16820 * 13.5) },
  { date: '2026-05-07', supplier: 'Транзит', counterparty: 'ПЭБМ', fraction: 'тюк картон', vehicle: 'О062МР40', transitPrice: 12.5, weight: 20620, price: 12.5, amount: Math.round(20620 * 12.5) },
  { date: '2026-05-07', supplier: 'Транзит', counterparty: 'ОБК', fraction: 'тюк картон', vehicle: 'У225ХК 57', transitPrice: 12.63, weight: 19760, price: 13.5, amount: Math.round(19760 * 13.5) },
  { date: '2026-05-07', supplier: 'Транзит', counterparty: 'ОБК', fraction: 'тюк картон', vehicle: 'Р528УМ57', transitPrice: 12.63, weight: 18680, price: 13.5, amount: Math.round(18680 * 13.5) },
  { date: '2026-05-07', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Н872УВ32', transitPrice: 9.71, weight: 60, price: 12.5, amount: Math.round(60 * 12.5) },
  { date: '2026-05-07', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'Н590АЕ68', transitPrice: 10.67, weight: 19360, price: 13.5, amount: Math.round(19360 * 13.5) },
  { date: '2026-05-07', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О668РХ32', transitPrice: 9.71, weight: 552, price: 12.5, amount: Math.round(552 * 12.5) },
  { date: '2026-05-07', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Р253КУ32', transitPrice: 9.71, weight: 740, price: 12.5, amount: Math.round(740 * 12.5) },
  { date: '2026-05-07', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О957ВО32', transitPrice: 9.71, weight: 960, price: 12.5, amount: Math.round(960 * 12.5) },
  { date: '2026-05-07', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Р253КУ32', transitPrice: 9.71, weight: 1080, price: 12.5, amount: Math.round(1080 * 12.5) },
  { date: '2026-05-07', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'С946ТО67', transitPrice: 10.67, weight: 19440, price: 13.5, amount: Math.round(19440 * 13.5) },
  { date: '2026-05-07', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Н872УВ32', transitPrice: 9.71, weight: 3300, price: 12.5, amount: Math.round(3300 * 12.5) },
  { date: '2026-05-08', supplier: 'Транзит', counterparty: 'ОБК', fraction: 'тюк картон', vehicle: 'Р528УМ57', transitPrice: 12.63, weight: 18420, price: 13.5, amount: Math.round(18420 * 13.5) },
  { date: '2026-05-08', supplier: 'Транзит', counterparty: 'Промсталь', fraction: 'тюк картон', vehicle: 'О668РХ32', transitPrice: 10.17, weight: 18440, price: 12.9, amount: Math.round(18440 * 12.9) },
  { date: '2026-05-08', supplier: 'Транзит', counterparty: 'ОБК', fraction: 'тюк картон', vehicle: 'М161ТТ32', transitPrice: 12.63, weight: 19560, price: 13.5, amount: Math.round(19560 * 13.5) },
  { date: '2026-05-08', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'МАН О518ММ32, п/п ВА 5251 32', transitPrice: 10.67, weight: 13760, price: 13.5, amount: Math.round(13760 * 13.5) },
  { date: '2026-05-08', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О957ВО32', transitPrice: 9.71, weight: 820, price: 12.5, amount: Math.round(820 * 12.5) },
  { date: '2026-05-08', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О668РХ32', transitPrice: 9.71, weight: 680, price: 12.5, amount: Math.round(680 * 12.5) },
  { date: '2026-05-08', supplier: 'Транзит', counterparty: 'ОБК', fraction: 'тюк картон', vehicle: 'Р528УМ57', transitPrice: 12.63, weight: 18680, price: 13.5, amount: Math.round(18680 * 13.5) },
  { date: '2026-05-08', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Р288КО32', transitPrice: 9.71, weight: 530, price: 12.5, amount: Math.round(530 * 12.5) },
  { date: '2026-05-08', supplier: 'Транзит', counterparty: 'ОБК', fraction: 'тюк картон', vehicle: 'Р628ОС/32', transitPrice: 12.63, weight: 19720, price: 13.5, amount: Math.round(19720 * 13.5) },
  { date: '2026-05-09', supplier: 'Транзит', counterparty: 'Промсталь', fraction: 'тюк картон', vehicle: 'О668РХ32', transitPrice: 10.17, weight: 20820, price: 12.9, amount: Math.round(20820 * 12.9) },
  { date: '2026-05-08', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'МАН О518ММ32, п/п ВА 5251 32', transitPrice: 10.67, weight: 19460, price: 13.5, amount: Math.round(19460 * 13.5) },
  { date: '2026-05-08', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'О357РТ32', transitPrice: 10.67, weight: 1820, price: 13.5, amount: Math.round(1820 * 13.5) },
  { date: '2026-05-08', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Р253КУ32', transitPrice: 9.71, weight: 580, price: 12.5, amount: Math.round(580 * 12.5) },
  { date: '2026-05-08', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'Р253КУ32', transitPrice: 10.67, weight: 1910, price: 13.5, amount: Math.round(1910 * 13.5) },
  { date: '2026-05-08', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'К985АО32', transitPrice: 9.71, weight: 2520, price: 12.5, amount: Math.round(2520 * 12.5) },
  { date: '2026-05-12', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Р288КО32', transitPrice: 9.71, weight: 1810, price: 12.5, amount: Math.round(1810 * 12.5) },
  { date: '2026-05-12', supplier: 'Транзит', counterparty: 'ОБК', fraction: 'тюк картон', vehicle: 'Р528УМ57', transitPrice: 12.63, weight: 22040, price: 13.5, amount: Math.round(22040 * 13.5) },
  { date: '2026-05-12', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О957ВО32', transitPrice: 9.71, weight: 1560, price: 12.5, amount: Math.round(1560 * 12.5) },
  { date: '2026-05-12', supplier: 'Транзит', counterparty: 'ОБК', fraction: 'тюк картон', vehicle: 'Р644ЕВ46', transitPrice: 12.63, weight: 19520, price: 13.5, amount: Math.round(19520 * 13.5) },
  { date: '2026-05-12', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'МАН О518ММ32, п/п ВА 5251 32', transitPrice: 10.67, weight: 13260, price: 13.5, amount: Math.round(13260 * 13.5) },
  { date: '2026-05-12', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'Р253КУ32', transitPrice: 10.67, weight: 2040, price: 13.5, amount: Math.round(2040 * 13.5) },
  { date: '2026-05-12', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О957ВО32', transitPrice: 9.71, weight: 330, price: 12.5, amount: Math.round(330 * 12.5) },
  { date: '2026-05-12', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Р288КО32', transitPrice: 9.71, weight: 1790, price: 12.5, amount: Math.round(1790 * 12.5) },
  { date: '2026-05-12', supplier: 'Транзит', counterparty: 'Л-Пак', fraction: 'тюк картон', vehicle: 'Р718КО/48', transitPrice: 11.18, weight: 20700, price: 13.2, amount: Math.round(20700 * 13.2) },
  { date: '2026-05-12', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О357РТ32', transitPrice: 9.71, weight: 680, price: 12.5, amount: Math.round(680 * 12.5) },
  { date: '2026-05-12', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'К750СС750', transitPrice: 9.71, weight: 2000, price: 12.5, amount: Math.round(2000 * 12.5) },
  { date: '2026-05-12', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О668РХ32', transitPrice: 9.71, weight: 250, price: 12.5, amount: Math.round(250 * 12.5) },
  { date: '2026-05-12', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'К985АО32', transitPrice: 9.71, weight: 3160, price: 12.5, amount: Math.round(3160 * 12.5) },
  { date: '2026-05-12', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'Р253КУ32', transitPrice: 10.67, weight: 2490, price: 13.5, amount: Math.round(2490 * 13.5) },
  { date: '2026-05-12', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'К985АО32', transitPrice: 9.71, weight: 3040, price: 12.5, amount: Math.round(3040 * 12.5) },
  { date: '2026-05-13', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О357РТ32', transitPrice: 9.71, weight: 510, price: 12.5, amount: Math.round(510 * 12.5) },
  { date: '2026-05-13', supplier: 'Транзит', counterparty: 'ОБК', fraction: 'тюк картон', vehicle: 'Р528УМ57', transitPrice: 12.63, weight: 19540, price: 13.5, amount: Math.round(19540 * 13.5) },
  { date: '2026-05-13', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О957ВО32', transitPrice: 9.71, weight: 1100, price: 12.5, amount: Math.round(1100 * 12.5) },
  { date: '2026-05-13', supplier: 'Транзит', counterparty: 'Промсталь', fraction: 'втулка', vehicle: 'В168УУ57', transitPrice: 9.9, weight: 20010, price: 9.9, amount: Math.round(20010 * 9.9) },
  { date: '2026-05-13', supplier: 'Транзит', counterparty: 'ОБК', fraction: 'тюк картон', vehicle: 'Р528УМ57', transitPrice: 12.63, weight: 19980, price: 13.5, amount: Math.round(19980 * 13.5) },
  { date: '2026-05-13', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О957ВО32', transitPrice: 9.71, weight: 2560, price: 12.5, amount: Math.round(2560 * 12.5) },
  { date: '2026-05-13', supplier: 'Транзит', counterparty: 'Рустара', fraction: 'тюк биг бег 4', vehicle: 'В168УУ57', transitPrice: 21.75, weight: 3580, price: 28, amount: Math.round(3580 * 28) },
  { date: '2026-05-13', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Р253КУ32', transitPrice: 9.71, weight: 1000, price: 12.5, amount: Math.round(1000 * 12.5) },
  { date: '2026-05-13', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Н872УВ32', transitPrice: 9.71, weight: 720, price: 12.5, amount: Math.round(720 * 12.5) },
  { date: '2026-05-13', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'Н977ОХ32', transitPrice: 10.67, weight: 19363, price: 13.5, amount: Math.round(19363 * 13.5) },
  { date: '2026-05-13', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Р253КУ32', transitPrice: 9.71, weight: 710, price: 12.5, amount: Math.round(710 * 12.5) },
  { date: '2026-05-13', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Р288КО32', transitPrice: 9.71, weight: 410, price: 12.5, amount: Math.round(410 * 12.5) },
  { date: '2026-05-14', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'Н586ХУ32', transitPrice: 10.67, weight: 18096, price: 13.5, amount: Math.round(18096 * 13.5) },
  { date: '2026-05-14', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Н872УВ32', transitPrice: 9.71, weight: 880, price: 12.5, amount: Math.round(880 * 12.5) },
  { date: '2026-05-14', supplier: 'Транзит', counterparty: 'ОБК', fraction: 'тюк картон', vehicle: 'Т589ЕС/ 57', transitPrice: 12.63, weight: 19320, price: 13.5, amount: Math.round(19320 * 13.5) },
  { date: '2026-05-14', supplier: 'Транзит', counterparty: 'ОБК', fraction: 'тюк картон', vehicle: 'Т589ЕС/ 57', transitPrice: 12.63, weight: 19620, price: 13.5, amount: Math.round(19620 * 13.5) },
  { date: '2026-05-14', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'МАН О518ММ32, п/п ВА 5251 32', transitPrice: 10.67, weight: 18020, price: 13.5, amount: Math.round(18020 * 13.5) },
  { date: '2026-05-14', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Н872УВ32', transitPrice: 9.71, weight: 700, price: 12.5, amount: Math.round(700 * 12.5) },
  { date: '2026-05-14', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Р253КУ32', transitPrice: 9.71, weight: 830, price: 12.5, amount: Math.round(830 * 12.5) },
  { date: '2026-05-14', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О668РХ32', transitPrice: 9.71, weight: 580, price: 12.5, amount: Math.round(580 * 12.5) },
  { date: '2026-05-14', supplier: 'Транзит', counterparty: 'Промсталь', fraction: 'тюк картон', vehicle: 'К852КУ32,', transitPrice: 10.17, weight: 18391, price: 11.75, amount: Math.round(18391 * 11.75) },
  { date: '2026-05-14', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'МАН О518ММ32, п/п ВА 5251 32', transitPrice: 10.67, weight: 20940, price: 13.5, amount: Math.round(20940 * 13.5) },
  { date: '2026-05-14', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Р253КУ32', transitPrice: 9.71, weight: 1890, price: 12.5, amount: Math.round(1890 * 12.5) },
  { date: '2026-05-14', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'К985АО32', transitPrice: 9.71, weight: 3620, price: 12.5, amount: Math.round(3620 * 12.5) },
  { date: '2026-05-14', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Н872УВ32', transitPrice: 9.71, weight: 570, price: 12.5, amount: Math.round(570 * 12.5) },
  { date: '2026-05-14', supplier: 'Транзит', counterparty: 'Промсталь', fraction: 'тюк картон', vehicle: 'Р253КУ32', transitPrice: 10.17, weight: 19940, price: 12.9, amount: Math.round(19940 * 12.9) },
  { date: '2026-05-15', supplier: 'Транзит', counterparty: 'ОБК', fraction: 'тюк картон', vehicle: 'Р528УМ57', transitPrice: 12.63, weight: 20080, price: 13.5, amount: Math.round(20080 * 13.5) },
  { date: '2026-05-15', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О668РХ32', transitPrice: 9.71, weight: 940, price: 11.6, amount: Math.round(940 * 11.6) },
  { date: '2026-05-15', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Н872УВ32', transitPrice: 9.71, weight: 910, price: 11.6, amount: Math.round(910 * 11.6) },
  { date: '2026-05-15', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Р253КУ32', transitPrice: 9.71, weight: 920, price: 11.6, amount: Math.round(920 * 11.6) },
  { date: '2026-05-15', supplier: 'Транзит', counterparty: 'ОБК', fraction: 'тюк картон', vehicle: 'Р528УМ57', transitPrice: 12.63, weight: 17580, price: 13.5, amount: Math.round(17580 * 13.5) },
  { date: '2026-05-15', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'Н351ВН32', transitPrice: 10.67, weight: 19643, price: 12.6, amount: Math.round(19643 * 12.6) },
  { date: '2026-05-15', supplier: 'Транзит', counterparty: 'ОБК', fraction: 'тюк картон', vehicle: 'н453ау57', transitPrice: 12.63, weight: 19820, price: 13.5, amount: Math.round(19820 * 13.5) },
  { date: '2026-05-15', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'Н368КО32', transitPrice: 10.67, weight: 19121, price: 12.6, amount: Math.round(19121 * 12.6) },
  { date: '2026-05-15', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О668РХ32', transitPrice: 9.71, weight: 500, price: 11.6, amount: Math.round(500 * 11.6) },
  { date: '2026-05-15', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Р288КО32', transitPrice: 9.71, weight: 410, price: 11.6, amount: Math.round(410 * 11.6) },
  { date: '2026-05-15', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'Р253КУ32', transitPrice: 10.67, weight: 2410, price: 12.6, amount: Math.round(2410 * 12.6) },
  { date: '2026-05-18', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Р253КУ32', transitPrice: 9.71, weight: 1260, price: 11.6, amount: Math.round(1260 * 11.6) },
  { date: '2026-05-18', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'О357РТ32', transitPrice: 10.67, weight: 1910, price: 12.6, amount: Math.round(1910 * 12.6) },
  { date: '2026-05-18', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'Р608ХР32', transitPrice: 10.67, weight: 18520, price: 12.6, amount: Math.round(18520 * 12.6) },
  { date: '2026-05-18', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Р147КЕ32', transitPrice: 9.71, weight: 4540, price: 11.6, amount: Math.round(4540 * 11.6) },
  { date: '2026-05-18', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'К985АО32', transitPrice: 9.71, weight: 3100, price: 11.6, amount: Math.round(3100 * 11.6) },
  { date: '2026-05-18', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'МАН О518ММ32, п/п ВА 5251 32', transitPrice: 10.67, weight: 20420, price: 12.6, amount: Math.round(20420 * 12.6) },
  { date: '2026-05-18', supplier: 'Транзит', counterparty: 'ОБК', fraction: 'тюк картон', vehicle: 'Н595ТЕ46', transitPrice: 12.63, weight: 19880, price: 13.5, amount: Math.round(19880 * 13.5) },
  { date: '2026-05-18', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О668РХ32', transitPrice: 9.71, weight: 620, price: 11.6, amount: Math.round(620 * 11.6) },
  { date: '2026-05-18', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'К985АО32', transitPrice: 9.71, weight: 3400, price: 11.6, amount: Math.round(3400 * 11.6) },
  { date: '2026-05-18', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Р147КЕ32', transitPrice: 9.71, weight: 3600, price: 11.6, amount: Math.round(3600 * 11.6) },
  { date: '2026-05-18', supplier: 'Транзит', counterparty: 'ОБК', fraction: 'тюк картон', vehicle: 'Р528УМ57', transitPrice: 12.63, weight: 19740, price: 13.5, amount: Math.round(19740 * 13.5) },
  { date: '2026-05-18', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Н872УВ32', transitPrice: 9.71, weight: 1000, price: 11.6, amount: Math.round(1000 * 11.6) },
  { date: '2026-05-18', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'К750СС750', transitPrice: 10.67, weight: 4660, price: 12.6, amount: Math.round(4660 * 12.6) },
  { date: '2026-05-18', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Р253КУ32', transitPrice: 9.71, weight: 890, price: 11.6, amount: Math.round(890 * 11.6) },
  { date: '2026-05-18', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Р253КУ32', transitPrice: 9.71, weight: 1130, price: 11.6, amount: Math.round(1130 * 11.6) },
  { date: '2026-05-18', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О357РТ32', transitPrice: 9.71, weight: 800, price: 11.6, amount: Math.round(800 * 11.6) },
  { date: '2026-05-19', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Н872УВ32', transitPrice: 9.71, weight: 550, price: 11.6, amount: Math.round(550 * 11.6) },
  { date: '2026-05-19', supplier: 'Транзит', counterparty: 'ОБК', fraction: 'тюк картон', vehicle: 'Р528УМ57', transitPrice: 12.63, weight: 20220, price: 13.5, amount: Math.round(20220 * 13.5) },
  { date: '2026-05-19', supplier: 'Транзит', counterparty: 'ОБК', fraction: 'тюк картон', vehicle: 'Р528УМ57', transitPrice: 12.63, weight: 20800, price: 13.5, amount: Math.round(20800 * 13.5) },
  { date: '2026-05-19', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'Р786ЕН/32', transitPrice: 10.67, weight: 8480, price: 12.6, amount: Math.round(8480 * 12.6) },
  { date: '2026-05-19', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Н450УТ32', transitPrice: 9.71, weight: 3660, price: 11.6, amount: Math.round(3660 * 11.6) },
  { date: '2026-05-19', supplier: 'Транзит', counterparty: 'ОБК', fraction: 'тюк картон', vehicle: 'Р528УМ57', transitPrice: 12.63, weight: 19520, price: 13.5, amount: Math.round(19520 * 13.5) },
  { date: '2026-05-19', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Н872УВ32', transitPrice: 9.71, weight: 1680, price: 11.6, amount: Math.round(1680 * 11.6) },
  { date: '2026-05-19', supplier: 'Транзит', counterparty: 'ОБК', fraction: 'тюк картон', vehicle: 'А426СУ57,', transitPrice: 12.63, weight: 19900, price: 13.5, amount: Math.round(19900 * 13.5) },
  { date: '2026-05-19', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Р253КУ32', transitPrice: 9.71, weight: 930, price: 11.6, amount: Math.round(930 * 11.6) },
  { date: '2026-05-19', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'М299РТ32', transitPrice: 10.67, weight: 19520, price: 12.6, amount: Math.round(19520 * 12.6) },
  { date: '2026-05-19', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'МАН О518ММ32, п/п ВА 5251 32', transitPrice: 10.67, weight: 19380, price: 12.6, amount: Math.round(19380 * 12.6) },
  { date: '2026-05-19', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'Р253КУ32', transitPrice: 10.67, weight: 2230, price: 12.6, amount: Math.round(2230 * 12.6) },
  { date: '2026-05-19', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Р253КУ32', transitPrice: 9.71, weight: 940, price: 11.6, amount: Math.round(940 * 11.6) },
  { date: '2026-05-19', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О668РХ32', transitPrice: 9.71, weight: 2680, price: 11.6, amount: Math.round(2680 * 11.6) },
  { date: '2026-05-19', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Н872УВ32', transitPrice: 9.71, weight: 540, price: 11.6, amount: Math.round(540 * 11.6) },
  { date: '2026-05-19', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'МАН О518ММ32, п/п ВА 5251 32', transitPrice: 10.67, weight: 9040, price: 12.6, amount: Math.round(9040 * 12.6) },
  { date: '2026-05-19', supplier: 'Транзит', counterparty: 'Технопласт', fraction: 'тюк пп ящик', vehicle: 'Т631РВ790', transitPrice: 9.09, weight: 12038, price: 12, amount: Math.round(12038 * 12) },
  { date: '2026-05-20', supplier: 'Транзит', counterparty: 'Россош Экопласт', fraction: 'тюк пвд', vehicle: 'Е927ТТ790', transitPrice: 32.82, weight: 13890, price: 42, amount: Math.round(13890 * 42) },
  { date: '2026-05-20', supplier: 'Транзит', counterparty: 'ОБК', fraction: 'тюк картон', vehicle: 'Х882ВН,57', transitPrice: 12.63, weight: 19880, price: 13.5, amount: Math.round(19880 * 13.5) },
  { date: '2026-05-20', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Н872УВ32', transitPrice: 9.71, weight: 2740, price: 11.6, amount: Math.round(2740 * 11.6) },
  { date: '2026-05-20', supplier: 'Транзит', counterparty: 'Промсталь', fraction: 'тюк картон', vehicle: 'P447XK32', transitPrice: 10.17, weight: 17739, price: 11.75, amount: Math.round(17739 * 11.75) },
  { date: '2026-05-20', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'МАН О518ММ32, п/п ВА 5251 32', transitPrice: 10.67, weight: 19320, price: 12.6, amount: Math.round(19320 * 12.6) },
  { date: '2026-05-20', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О357РТ32', transitPrice: 9.71, weight: 590, price: 11.6, amount: Math.round(590 * 11.6) },
  { date: '2026-05-20', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'Р528УМ57', transitPrice: 10.67, weight: 14340, price: 12.6, amount: Math.round(14340 * 12.6) },
  { date: '2026-05-20', supplier: 'Транзит', counterparty: 'Рециклен', fraction: 'ч/б сельхоз.', vehicle: 'Е927ТТ790', transitPrice: 12, weight: 6700, price: 12, amount: Math.round(6700 * 12) },
  { date: '2026-05-20', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Н872УВ32', transitPrice: 9.71, weight: 2760, price: 11.6, amount: Math.round(2760 * 11.6) },
  { date: '2026-05-20', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'К750СС750', transitPrice: 10.67, weight: 2420, price: 12.6, amount: Math.round(2420 * 12.6) },
  { date: '2026-05-20', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О357РТ32', transitPrice: 9.71, weight: 750, price: 11.6, amount: Math.round(750 * 11.6) },
  { date: '2026-05-20', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Р253КУ32', transitPrice: 9.71, weight: 920, price: 11.6, amount: Math.round(920 * 11.6) },
  { date: '2026-05-20', supplier: 'Транзит', counterparty: 'Промсталь', fraction: 'тюк картон', vehicle: 'МАН О518ММ32, п/п ВА 5251 32', transitPrice: 10.17, weight: 19640, price: 11.90, amount: Math.round(19640 * 11.90) },
  { date: '2026-05-20', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'Р253КУ32', transitPrice: 10.67, weight: 1550, price: 12.6, amount: Math.round(1550 * 12.6) },
  { date: '2026-05-20', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Р994ОА32', transitPrice: 9.71, weight: 4180, price: 11.6, amount: Math.round(4180 * 11.6) },
  { date: '2026-05-20', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О897КМ32', transitPrice: 9.71, weight: 1100, price: 11.6, amount: Math.round(1100 * 11.6) },
  { date: '2026-05-20', supplier: 'Транзит', counterparty: 'ОБК', fraction: 'тюк картон', vehicle: 'Р528УМ57', transitPrice: 12.63, weight: 18400, price: 13.5, amount: Math.round(18400 * 13.5) },
  { date: '2026-05-20', supplier: 'Транзит', counterparty: 'Россош Экопласт', fraction: 'тюк биг бег 2', vehicle: 'Е927ТТ790', transitPrice: 25.7, weight: 3400, price: 33, amount: Math.round(3400 * 33) },
  { date: '2026-05-21', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О668РХ32', transitPrice: 9.71, weight: 610, price: 11.6, amount: Math.round(610 * 11.6) },
  { date: '2026-05-21', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О357РТ32', transitPrice: 9.71, weight: 900, price: 11.6, amount: Math.round(900 * 11.6) },
  { date: '2026-05-21', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О668РХ32', transitPrice: 9.71, weight: 490, price: 11.6, amount: Math.round(490 * 11.6) },
  { date: '2026-05-21', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'К985АО32', transitPrice: 9.71, weight: 3060, price: 11.6, amount: Math.round(3060 * 11.6) },
  { date: '2026-05-21', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Р288КО32', transitPrice: 9.71, weight: 1560, price: 11.6, amount: Math.round(1560 * 11.6) },
  { date: '2026-05-21', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О957ВО32', transitPrice: 9.71, weight: 1090, price: 11.6, amount: Math.round(1090 * 11.6) },
  { date: '2026-05-21', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'Р253КУ32', transitPrice: 10.67, weight: 1570, price: 12.6, amount: Math.round(1570 * 12.6) },
  { date: '2026-05-21', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'К750СС750', transitPrice: 10.67, weight: 540, price: 12.6, amount: Math.round(540 * 12.6) },
  { date: '2026-05-21', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Р253КУ32', transitPrice: 9.71, weight: 1270, price: 11.6, amount: Math.round(1270 * 11.6) },
  { date: '2026-05-21', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О668РХ32', transitPrice: 9.71, weight: 140, price: 11.6, amount: Math.round(140 * 11.6) },
  // ===== Доп. отгрузки из «доп отгрузки.xlsx» (только новые даты), 88 шт. =====
  // 2026-06-04
  { date: '2026-06-04', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'О518ММ32', transitPrice: 10.67, weight: 19920, price: 11.6, amount: Math.round(19920 * 11.6) },
  { date: '2026-06-04', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О81УК32', transitPrice: 9.71, weight: 4040, price: 10.6, amount: Math.round(4040 * 10.6) },
  { date: '2026-06-04', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Р994ОА32', transitPrice: 9.71, weight: 2600, price: 10.6, amount: Math.round(2600 * 10.6) },
  { date: '2026-06-04', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Р288КО32', transitPrice: 9.71, weight: 210, price: 10.6, amount: Math.round(210 * 10.6) },
  { date: '2026-06-04', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О668РХ32', transitPrice: 9.71, weight: 2350, price: 10.6, amount: Math.round(2350 * 10.6) },
  { date: '2026-06-04', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О957ВО32', transitPrice: 9.71, weight: 2330, price: 10.6, amount: Math.round(2330 * 10.6) },
  { date: '2026-06-04', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О957ВО32', transitPrice: 9.71, weight: 1210, price: 10.6, amount: Math.round(1210 * 10.6) },
  { date: '2026-06-04', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О668РХ32', transitPrice: 9.71, weight: 1550, price: 10.6, amount: Math.round(1550 * 10.6) },
  { date: '2026-06-04', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Р288КО32', transitPrice: 9.71, weight: 2260, price: 10.6, amount: Math.round(2260 * 10.6) },
  { date: '2026-06-04', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О357РТ32', transitPrice: 9.71, weight: 2450, price: 10.6, amount: Math.round(2450 * 10.6) },
  { date: '2026-06-04', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Р288КО32', transitPrice: 9.71, weight: 250, price: 10.6, amount: Math.round(250 * 10.6) },
  { date: '2026-06-04', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'О518ММ32', transitPrice: 10.67, weight: 12620, price: 11.6, amount: Math.round(12620 * 11.6) },
  { date: '2026-06-04', supplier: 'Транзит', counterparty: 'Л-Пак', fraction: 'тюк картон', vehicle: 'Р718КО/48', transitPrice: 11.18, weight: 20600, price: 12.0, amount: Math.round(20600 * 12.0) },
  // 2026-06-05
  { date: '2026-06-05', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О957ВО32', transitPrice: 9.71, weight: 860, price: 10.6, amount: Math.round(860 * 10.6) },
  { date: '2026-06-05', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О668РХ32', transitPrice: 9.71, weight: 1080, price: 10.6, amount: Math.round(1080 * 10.6) },
  { date: '2026-06-05', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Р288КО32', transitPrice: 9.71, weight: 820, price: 10.6, amount: Math.round(820 * 10.6) },
  { date: '2026-06-05', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О357РТ32', transitPrice: 9.71, weight: 830, price: 10.6, amount: Math.round(830 * 10.6) },
  { date: '2026-06-05', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О357РТ32', transitPrice: 9.71, weight: 1200, price: 10.6, amount: Math.round(1200 * 10.6) },
  { date: '2026-06-05', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'К985АО32', transitPrice: 9.71, weight: 3140, price: 10.6, amount: Math.round(3140 * 10.6) },
  { date: '2026-06-05', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О668РХ32', transitPrice: 9.71, weight: 670, price: 10.6, amount: Math.round(670 * 10.6) },
  { date: '2026-06-05', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О957ВО32', transitPrice: 9.71, weight: 220, price: 10.6, amount: Math.round(220 * 10.6) },
  { date: '2026-06-05', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'В226КР50', transitPrice: 9.71, weight: 4020, price: 10.6, amount: Math.round(4020 * 10.6) },
  { date: '2026-06-05', supplier: 'Транзит', counterparty: 'ДПЛ Полимер', fraction: 'ПП ящик', vehicle: 'P184CE40', transitPrice: 10.14, weight: 11737, price: 13.0, amount: Math.round(11737 * 13.0) },
  { date: '2026-06-05', supplier: 'Транзит', counterparty: 'ТД Бумкард', fraction: 'архив', vehicle: 'О957УН32', transitPrice: 17.94, weight: 15406, price: 19.0, amount: Math.round(15406 * 19.0) },
  { date: '2026-06-05', supplier: 'Транзит', counterparty: 'ТД Бумкард', fraction: 'архив', vehicle: 'О957УН32', transitPrice: 17.94, weight: 1705, price: 14.0, amount: Math.round(1705 * 14.0) },
  // 2026-06-08
  { date: '2026-06-08', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Р994ОА32', transitPrice: 9.71, weight: 3740, price: 10.6, amount: Math.round(3740 * 10.6) },
  { date: '2026-06-08', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О668РХ32', transitPrice: 9.71, weight: 460, price: 10.6, amount: Math.round(460 * 10.6) },
  { date: '2026-06-08', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О957ВО32', transitPrice: 9.71, weight: 1840, price: 10.6, amount: Math.round(1840 * 10.6) },
  { date: '2026-06-08', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Р288КО32', transitPrice: 9.71, weight: 870, price: 10.6, amount: Math.round(870 * 10.6) },
  { date: '2026-06-08', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О668РХ32', transitPrice: 9.71, weight: 500, price: 10.6, amount: Math.round(500 * 10.6) },
  { date: '2026-06-08', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О957ВО32', transitPrice: 9.71, weight: 1020, price: 10.6, amount: Math.round(1020 * 10.6) },
  { date: '2026-06-08', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Р253КУ32', transitPrice: 9.71, weight: 840, price: 10.6, amount: Math.round(840 * 10.6) },
  { date: '2026-06-08', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Н872УВ32', transitPrice: 9.71, weight: 510, price: 10.6, amount: Math.round(510 * 10.6) },
  { date: '2026-06-08', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'К985АО32', transitPrice: 9.71, weight: 3040, price: 10.6, amount: Math.round(3040 * 10.6) },
  { date: '2026-06-08', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Р288КО32', transitPrice: 9.71, weight: 1230, price: 10.6, amount: Math.round(1230 * 10.6) },
  { date: '2026-06-08', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'К750СС750', transitPrice: 9.71, weight: 840, price: 10.6, amount: Math.round(840 * 10.6) },
  { date: '2026-06-08', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'О518ММ32', transitPrice: 10.67, weight: 19960, price: 11.6, amount: Math.round(19960 * 11.6) },
  { date: '2026-06-08', supplier: 'Транзит', counterparty: 'Л-Пак', fraction: 'тюк картон', vehicle: 'MANР718КО/48', transitPrice: 11.18, weight: 13520, price: 12.0, amount: Math.round(13520 * 12.0) },
  { date: '2026-06-08', supplier: 'Транзит', counterparty: 'Техинвест', fraction: 'Пвд цвет', vehicle: 'К195ХА57', transitPrice: 18.58, weight: 1905, price: 30.0, amount: Math.round(1905 * 30.0) },
  { date: '2026-06-08', supplier: 'Транзит', counterparty: 'Техинвест', fraction: 'Пвд', vehicle: 'К195ХА57', transitPrice: 32.82, weight: 1595, price: 45.0, amount: Math.round(1595 * 45.0) },
  // 2026-06-09
  { date: '2026-06-09', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'О518ММ32', transitPrice: 10.67, weight: 16100, price: 11.6, amount: Math.round(16100 * 11.6) },
  { date: '2026-06-09', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Р994ОА32', transitPrice: 9.71, weight: 2620, price: 10.6, amount: Math.round(2620 * 10.6) },
  { date: '2026-06-09', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О668РХ32', transitPrice: 9.71, weight: 1480, price: 10.6, amount: Math.round(1480 * 10.6) },
  { date: '2026-06-09', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'Р253КУ32', transitPrice: 10.67, weight: 1790, price: 11.6, amount: Math.round(1790 * 11.6) },
  { date: '2026-06-09', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Р253КУ32', transitPrice: 9.71, weight: 970, price: 10.6, amount: Math.round(970 * 10.6) },
  { date: '2026-06-09', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Н872УВ32', transitPrice: 9.71, weight: 650, price: 10.6, amount: Math.round(650 * 10.6) },
  { date: '2026-06-09', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Р288КО32', transitPrice: 9.71, weight: 750, price: 10.6, amount: Math.round(750 * 10.6) },
  { date: '2026-06-09', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О357РТ32', transitPrice: 9.71, weight: 690, price: 10.6, amount: Math.round(690 * 10.6) },
  { date: '2026-06-09', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'К985АО32', transitPrice: 9.71, weight: 3160, price: 10.6, amount: Math.round(3160 * 10.6) },
  { date: '2026-06-09', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О357РТ32', transitPrice: 9.71, weight: 660, price: 10.6, amount: Math.round(660 * 10.6) },
  { date: '2026-06-09', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'О518ММ32', transitPrice: 10.67, weight: 14500, price: 11.6, amount: Math.round(14500 * 11.6) },
  { date: '2026-06-09', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О668РХ32', transitPrice: 9.71, weight: 460, price: 10.6, amount: Math.round(460 * 10.6) },
  { date: '2026-06-09', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О957ВО32', transitPrice: 9.71, weight: 780, price: 10.6, amount: Math.round(780 * 10.6) },
  { date: '2026-06-09', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Н150ВЕ32', transitPrice: 9.71, weight: 480, price: 10.6, amount: Math.round(480 * 10.6) },
  // 2026-06-10
  { date: '2026-06-10', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'М299РТ32', transitPrice: 10.67, weight: 19680, price: 11.6, amount: Math.round(19680 * 11.6) },
  { date: '2026-06-10', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Р253КУ32', transitPrice: 9.71, weight: 1140, price: 10.6, amount: Math.round(1140 * 10.6) },
  { date: '2026-06-10', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О668РХ32', transitPrice: 9.71, weight: 730, price: 10.6, amount: Math.round(730 * 10.6) },
  { date: '2026-06-10', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О357РТ32', transitPrice: 9.71, weight: 460, price: 10.6, amount: Math.round(460 * 10.6) },
  { date: '2026-06-10', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Н872УВ32', transitPrice: 9.71, weight: 830, price: 10.6, amount: Math.round(830 * 10.6) },
  { date: '2026-06-10', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'К750СС750', transitPrice: 9.71, weight: 3440, price: 10.6, amount: Math.round(3440 * 10.6) },
  { date: '2026-06-10', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Н450УТ32', transitPrice: 9.71, weight: 4520, price: 10.6, amount: Math.round(4520 * 10.6) },
  { date: '2026-06-10', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О081УК32', transitPrice: 9.71, weight: 4080, price: 10.6, amount: Math.round(4080 * 10.6) },
  // 2026-06-11
  { date: '2026-06-11', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'Р579КН32', transitPrice: 10.67, weight: 5820, price: 11.6, amount: Math.round(5820 * 11.6) },
  { date: '2026-06-11', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'О518ММ32', transitPrice: 10.67, weight: 14660, price: 11.6, amount: Math.round(14660 * 11.6) },
  { date: '2026-06-11', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'Р994АО32', transitPrice: 10.67, weight: 2860, price: 11.6, amount: Math.round(2860 * 11.6) },
  { date: '2026-06-11', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О81УК32', transitPrice: 9.71, weight: 4740, price: 10.6, amount: Math.round(4740 * 10.6) },
  { date: '2026-06-11', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'Р253КУ32', transitPrice: 10.67, weight: 1880, price: 11.6, amount: Math.round(1880 * 11.6) },
  { date: '2026-06-11', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О208ХВ32', transitPrice: 9.71, weight: 710, price: 10.6, amount: Math.round(710 * 10.6) },
  { date: '2026-06-11', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О668РХ32', transitPrice: 9.71, weight: 340, price: 10.6, amount: Math.round(340 * 10.6) },
  { date: '2026-06-11', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'Н348ВЕ32', transitPrice: 10.67, weight: 9580, price: 11.6, amount: Math.round(9580 * 11.6) },
  { date: '2026-06-11', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Н780СО32', transitPrice: 9.71, weight: 2420, price: 10.6, amount: Math.round(2420 * 10.6) },
  { date: '2026-06-11', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О357РТ32', transitPrice: 9.71, weight: 780, price: 10.6, amount: Math.round(780 * 10.6) },
  { date: '2026-06-11', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О957ВО32', transitPrice: 9.71, weight: 1540, price: 10.6, amount: Math.round(1540 * 10.6) },
  { date: '2026-06-11', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Р253КУ32', transitPrice: 9.71, weight: 1240, price: 10.6, amount: Math.round(1240 * 10.6) },
  { date: '2026-06-11', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Н872УВ32', transitPrice: 9.71, weight: 550, price: 10.6, amount: Math.round(550 * 10.6) },
  { date: '2026-06-11', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'О668РХ32', transitPrice: 10.67, weight: 2210, price: 11.6, amount: Math.round(2210 * 11.6) },
  { date: '2026-06-11', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О957ВО32', transitPrice: 9.71, weight: 420, price: 10.6, amount: Math.round(420 * 10.6) },
  { date: '2026-06-11', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'К985АО32', transitPrice: 9.71, weight: 3040, price: 10.6, amount: Math.round(3040 * 10.6) },
  { date: '2026-06-11', supplier: 'Транзит', counterparty: 'Промсталь', fraction: 'тюк картон', vehicle: 'А709МВ57', transitPrice: 10.17, weight: 19121, price: 10.75, amount: Math.round(19121 * 10.75) },
  // 2026-06-15
  { date: '2026-06-15', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'Р253КУ32', transitPrice: 10.67, weight: 1810, price: 11.6, amount: Math.round(1810 * 11.6) },
  { date: '2026-06-15', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'Р253КУ32', transitPrice: 10.67, weight: 1660, price: 11.6, amount: Math.round(1660 * 11.6) },
  { date: '2026-06-15', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Р253КУ32', transitPrice: 9.71, weight: 1090, price: 10.6, amount: Math.round(1090 * 10.6) },
  { date: '2026-06-15', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О668РХ32', transitPrice: 9.71, weight: 780, price: 10.6, amount: Math.round(780 * 10.6) },
  { date: '2026-06-15', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'К985АО32', transitPrice: 9.71, weight: 3380, price: 10.6, amount: Math.round(3380 * 10.6) },
  { date: '2026-06-15', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О668РХ32', transitPrice: 9.71, weight: 820, price: 10.6, amount: Math.round(820 * 10.6) },
  { date: '2026-06-15', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Н872УВ32', transitPrice: 9.71, weight: 850, price: 10.6, amount: Math.round(850 * 10.6) },
  { date: '2026-06-15', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'А709МВ57', transitPrice: 10.67, weight: 8480, price: 11.6, amount: Math.round(8480 * 11.6) },
  { date: '2026-06-15', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'К750СС750', transitPrice: 9.71, weight: 2580, price: 10.6, amount: Math.round(2580 * 10.6) },
  // Акты 17.06 (ББФ, МС-6Б). Цены из прайса: мал.кипы=картон 10.6; МС-6Б база=тюк картон 11.6
  { date: '2026-06-17', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'акт 2628', transitPrice: 10.67, weight: 19460, price: 11.6, amount: Math.round(19460 * 11.6) },
  { date: '2026-06-17', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'акт 2633', transitPrice: 10.67, weight: 19540, price: 11.6, amount: Math.round(19540 * 11.6) },
  { date: '2026-06-17', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'акт 2632', transitPrice: 10.67, weight: 2200,  price: 11.6, amount: Math.round(2200 * 11.6) },
  { date: '2026-06-17', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'акт 2627', transitPrice: 10.67, weight: 2190,  price: 11.6, amount: Math.round(2190 * 11.6) },
  { date: '2026-06-17', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'акт 2621', transitPrice: 9.71, weight: 3740,  price: 10.6, amount: Math.round(3740 * 10.6) },
  { date: '2026-06-17', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'акт 2629', transitPrice: 9.71, weight: 2080,  price: 10.6, amount: Math.round(2080 * 10.6) },
  { date: '2026-06-17', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'акт 2626', transitPrice: 9.71, weight: 880,   price: 10.6, amount: Math.round(880 * 10.6) },
  { date: '2026-06-17', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'акт 2631', transitPrice: 9.71, weight: 660,   price: 10.6, amount: Math.round(660 * 10.6) },
  { date: '2026-06-17', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'акт 2622', transitPrice: 9.71, weight: 520,   price: 10.6, amount: Math.round(520 * 10.6) },
  // Акты стрейч (цена продажи с НДС)
  { date: '2026-06-16', supplier: 'Транзит', counterparty: 'Ресайкл Полимер Групп', fraction: 'стрейч', vehicle: 'акт Ресайкл', transitPrice: 26.63, weight: 15445, price: 34, amount: Math.round(15445 * 34) },
  { date: '2026-06-17', supplier: 'Транзит', counterparty: 'Техинвест',             fraction: 'стрейч', vehicle: 'акт стрейч',  transitPrice: 27.63, weight: 5660,  price: 35, amount: Math.round(5660 * 35) },
  // Акты 18.06 (ББФ). Цена из прайса: тюк картон 11.6 (закупка 10.67), картон 10.6 (закупка 9.71). В исходном файле стояло 14.6 — ошибка
  { date: '2026-06-18', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'акт 2664', transitPrice: 10.67, weight: 17300, price: 11.6, amount: Math.round(17300 * 11.6) },
  { date: '2026-06-18', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'акт 2663', transitPrice: 10.67, weight: 17960, price: 11.6, amount: Math.round(17960 * 11.6) },
  { date: '2026-06-18', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'акт 2662', transitPrice: 10.67, weight: 19969, price: 11.6, amount: Math.round(19969 * 11.6) },
  { date: '2026-06-18', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'акт 2654', transitPrice: 10.67, weight: 18360, price: 11.6, amount: Math.round(18360 * 11.6) },
  { date: '2026-06-18', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'акт 2646', transitPrice: 10.67, weight: 14660, price: 11.6, amount: Math.round(14660 * 11.6) },
  { date: '2026-06-18', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'акт 2648', transitPrice: 10.67, weight: 8180,  price: 11.6, amount: Math.round(8180 * 11.6) },
  { date: '2026-06-18', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'акт 2660', transitPrice: 10.67, weight: 670,   price: 11.6, amount: Math.round(670 * 11.6) },
  { date: '2026-06-18', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'акт 2655', transitPrice: 10.67, weight: 1740,  price: 11.6, amount: Math.round(1740 * 11.6) },
  { date: '2026-06-18', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'акт 2643', transitPrice: 10.67, weight: 1530,  price: 11.6, amount: Math.round(1530 * 11.6) },
  { date: '2026-06-18', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'акт 2656', transitPrice: 9.71, weight: 500,  price: 10.6, amount: Math.round(500 * 10.6) },
  { date: '2026-06-18', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'акт 2642', transitPrice: 9.71, weight: 320,  price: 10.6, amount: Math.round(320 * 10.6) },
  { date: '2026-06-18', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'акт 2661', transitPrice: 9.71, weight: 3080, price: 10.6, amount: Math.round(3080 * 10.6) },
  { date: '2026-06-18', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'акт 2657', transitPrice: 9.71, weight: 780,  price: 10.6, amount: Math.round(780 * 10.6) },
  { date: '2026-06-18', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'акт 2653', transitPrice: 9.71, weight: 2660, price: 10.6, amount: Math.round(2660 * 10.6) },
  { date: '2026-06-18', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'акт 2649', transitPrice: 9.71, weight: 970,  price: 10.6, amount: Math.round(970 * 10.6) },
  { date: '2026-06-18', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'акт 2647', transitPrice: 9.71, weight: 3580, price: 10.6, amount: Math.round(3580 * 10.6) },
  { date: '2026-06-18', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'акт 2644', transitPrice: 9.71, weight: 1240, price: 10.6, amount: Math.round(1240 * 10.6) },
  { date: '2026-06-18', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'акт 2640', transitPrice: 9.71, weight: 1050, price: 10.6, amount: Math.round(1050 * 10.6) },
  { date: '2026-06-18', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'акт 2638', transitPrice: 9.71, weight: 2620, price: 10.6, amount: Math.round(2620 * 10.6) },
  { date: '2026-06-18', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'акт 2636', transitPrice: 9.71, weight: 2320, price: 10.6, amount: Math.round(2320 * 10.6) },
  // Создатель — спанбонд (датирован 17.06)
  { date: '2026-06-17', supplier: 'Транзит', counterparty: 'Создатель', fraction: 'спанбонд', vehicle: 'акт Создатель', transitPrice: 22, weight: 5105, price: 45, amount: Math.round(5105 * 45) },
  // Акты 19.06 (ББФ, Scan3221). МС-5Б база/тех.обрезь = тюк картон 11.6 (закупка 10.67); мал.кипы = картон 10.6 (закупка 9.71)
  { date: '2026-06-19', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'акт 2668', transitPrice: 10.67, weight: 1930,  price: 11.6, amount: Math.round(1930 * 11.6) },
  { date: '2026-06-19', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'акт 2674', transitPrice: 10.67, weight: 13200, price: 11.6, amount: Math.round(13200 * 11.6) },
  { date: '2026-06-19', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'акт 2677', transitPrice: 10.67, weight: 1750,  price: 11.6, amount: Math.round(1750 * 11.6) },
  { date: '2026-06-19', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'акт 2680', transitPrice: 10.67, weight: 1480,  price: 11.6, amount: Math.round(1480 * 11.6) },
  { date: '2026-06-19', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'акт 2683', transitPrice: 10.67, weight: 13120, price: 11.6, amount: Math.round(13120 * 11.6) },
  { date: '2026-06-19', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'акт 2670', transitPrice: 9.71, weight: 460,  price: 10.6, amount: Math.round(460 * 10.6) },
  { date: '2026-06-19', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'акт 2671', transitPrice: 9.71, weight: 560,  price: 10.6, amount: Math.round(560 * 10.6) },
  { date: '2026-06-19', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'акт 2673', transitPrice: 9.71, weight: 1090, price: 10.6, amount: Math.round(1090 * 10.6) },
  { date: '2026-06-19', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'акт 2681', transitPrice: 9.71, weight: 720,  price: 10.6, amount: Math.round(720 * 10.6) },
  // Акты 22.06 (ББФ, CCF_000289). МС-5Б база/тех.обрезь = тюк картон 11.6 (закупка 10.67); мал.кипы = картон 10.6 (закупка 9.71)
  { date: '2026-06-22', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'акт 2690', transitPrice: 10.67, weight: 4760,  price: 11.6, amount: Math.round(4760 * 11.6) },
  { date: '2026-06-22', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'акт 2696', transitPrice: 10.67, weight: 2680,  price: 11.6, amount: Math.round(2680 * 11.6) },
  { date: '2026-06-22', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'акт 2700', transitPrice: 10.67, weight: 2100,  price: 11.6, amount: Math.round(2100 * 11.6) },
  { date: '2026-06-22', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'акт 2704', transitPrice: 10.67, weight: 12980, price: 11.6, amount: Math.round(12980 * 11.6) },
  { date: '2026-06-22', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'акт 2688', transitPrice: 9.71, weight: 2500, price: 10.6, amount: Math.round(2500 * 10.6) },
  { date: '2026-06-22', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'акт 2689', transitPrice: 9.71, weight: 3180, price: 10.6, amount: Math.round(3180 * 10.6) },
  { date: '2026-06-22', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'акт 2691', transitPrice: 9.71, weight: 620,  price: 10.6, amount: Math.round(620 * 10.6) },
  { date: '2026-06-22', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'акт 2693', transitPrice: 9.71, weight: 860,  price: 10.6, amount: Math.round(860 * 10.6) },
  { date: '2026-06-22', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'акт 2698', transitPrice: 9.71, weight: 3680, price: 10.6, amount: Math.round(3680 * 10.6) },
  { date: '2026-06-22', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'акт 2699', transitPrice: 9.71, weight: 1420, price: 10.6, amount: Math.round(1420 * 10.6) },
  { date: '2026-06-22', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'акт 2701', transitPrice: 9.71, weight: 470,  price: 10.6, amount: Math.round(470 * 10.6) },
  { date: '2026-06-22', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'акт 2702', transitPrice: 9.71, weight: 3000, price: 10.6, amount: Math.round(3000 * 10.6) },
  // Акты 23.06 (ББФ, Scan3238). МС-5Б база = тюк картон 11.6 (закупка 10.67); мал.кипы = картон 10.6 (закупка 9.71)
  { date: '2026-06-23', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'акт 2725', transitPrice: 10.67, weight: 17500, price: 11.6, amount: Math.round(17500 * 11.6) },
  { date: '2026-06-23', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'акт 2711', transitPrice: 10.67, weight: 950,   price: 11.6, amount: Math.round(950 * 11.6) },
  { date: '2026-06-23', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'акт 2712', transitPrice: 10.67, weight: 8480,  price: 11.6, amount: Math.round(8480 * 11.6) },
  { date: '2026-06-23', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'акт 2722', transitPrice: 9.71, weight: 590,  price: 10.6, amount: Math.round(590 * 10.6) },
  { date: '2026-06-23', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'акт 2721', transitPrice: 9.71, weight: 920,  price: 10.6, amount: Math.round(920 * 10.6) },
  { date: '2026-06-23', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'акт 2720', transitPrice: 9.71, weight: 630,  price: 10.6, amount: Math.round(630 * 10.6) },
  { date: '2026-06-23', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'акт 2719', transitPrice: 9.71, weight: 2780, price: 10.6, amount: Math.round(2780 * 10.6) },
  { date: '2026-06-23', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'акт 2716', transitPrice: 9.71, weight: 1160, price: 10.6, amount: Math.round(1160 * 10.6) },
  { date: '2026-06-23', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'акт 2715', transitPrice: 9.71, weight: 3260, price: 10.6, amount: Math.round(3260 * 10.6) },
  { date: '2026-06-23', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'акт 2714', transitPrice: 9.71, weight: 380,  price: 10.6, amount: Math.round(380 * 10.6) },
  { date: '2026-06-23', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'акт 2713', transitPrice: 9.71, weight: 1030, price: 10.6, amount: Math.round(1030 * 10.6) },
  { date: '2026-06-23', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'акт 2710', transitPrice: 9.71, weight: 630,  price: 10.6, amount: Math.round(630 * 10.6) },
  { date: '2026-06-23', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'акт 2709', transitPrice: 9.71, weight: 810,  price: 10.6, amount: Math.round(810 * 10.6) },
  // Акты ББФ 24.06 (мал. кипы → тюк картон 11.6; навалом/тех.обрезь → картон 10.6)
  { date: '2026-06-24', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'акт 2726', transitPrice: 10.67, weight: 4820,  price: 11.6, amount: Math.round(4820 * 11.6) },
  { date: '2026-06-24', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'акт 2735', transitPrice: 10.67, weight: 1060,  price: 11.6, amount: Math.round(1060 * 11.6) },
  { date: '2026-06-24', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'акт 2736', transitPrice: 10.67, weight: 1490,  price: 11.6, amount: Math.round(1490 * 11.6) },
  { date: '2026-06-24', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'акт 2737', transitPrice: 10.67, weight: 2440,  price: 11.6, amount: Math.round(2440 * 11.6) },
  { date: '2026-06-24', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'акт 2738', transitPrice: 10.67, weight: 710,   price: 11.6, amount: Math.round(710 * 11.6) },
  { date: '2026-06-24', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'акт 2746', transitPrice: 10.67, weight: 2840,  price: 11.6, amount: Math.round(2840 * 11.6) },
  { date: '2026-06-24', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'акт 2749', transitPrice: 10.67, weight: 930,   price: 11.6, amount: Math.round(930 * 11.6) },
  { date: '2026-06-24', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'акт 2751', transitPrice: 10.67, weight: 1720,  price: 11.6, amount: Math.round(1720 * 11.6) },
  { date: '2026-06-24', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'акт 2740', transitPrice: 9.71, weight: 1950,  price: 10.6, amount: Math.round(1950 * 10.6) },
  { date: '2026-06-24', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'акт 2741', transitPrice: 9.71, weight: 15700, price: 10.6, amount: Math.round(15700 * 10.6) },
  { date: '2026-06-24', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'акт 2750', transitPrice: 9.71, weight: 16864, price: 10.6, amount: Math.round(16864 * 10.6) },
  // Продажа Промсталь 24.06 (акт 2733, цена без НДС)
  { date: '2026-06-24', supplier: 'Транзит', counterparty: 'Промсталь', fraction: 'тюк картон', vehicle: 'О706ТА32', transitPrice: 10.17, weight: 19121, price: 10.75, amount: Math.round(19121 * 10.75) },
  // Продажа Россош Экопласт 23.06 (цена с НДС)
  { date: '2026-06-23', supplier: 'Транзит', counterparty: 'Россош Экопласт', fraction: 'ПВД',    vehicle: 'продажа Россош', transitPrice: 0, weight: 15710, price: 43, amount: Math.round(15710 * 43) },
  { date: '2026-06-23', supplier: 'Транзит', counterparty: 'Россош Экопласт', fraction: 'стрейч', vehicle: 'продажа Россош', transitPrice: 0, weight: 1549,  price: 34, amount: Math.round(1549 * 34) },
  { date: '2026-06-25', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'акт 2772', transitPrice: 9.71, weight: 800, price: 11.10, amount: Math.round(800 * 11.10) },
  { date: '2026-06-25', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'акт 2771', transitPrice: 9.71, weight: 3280, price: 11.10, amount: Math.round(3280 * 11.10) },
  { date: '2026-06-25', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'акт 2769', transitPrice: 9.71, weight: 740, price: 11.10, amount: Math.round(740 * 11.10) },
  { date: '2026-06-25', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'акт 2768', transitPrice: 9.71, weight: 2010, price: 11.10, amount: Math.round(2010 * 11.10) },
  { date: '2026-06-25', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'акт 2765', transitPrice: 9.71, weight: 590, price: 11.10, amount: Math.round(590 * 11.10) },
  { date: '2026-06-25', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'акт 2764', transitPrice: 9.71, weight: 1500, price: 11.10, amount: Math.round(1500 * 11.10) },
  { date: '2026-06-25', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'акт 2762', transitPrice: 9.71, weight: 970, price: 11.10, amount: Math.round(970 * 11.10) },
  { date: '2026-06-25', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'акт 2770', transitPrice: 10.67, weight: 12840, price: 12.10, amount: Math.round(12840 * 12.10) },
  { date: '2026-06-25', supplier: 'Транзит', counterparty: 'Промсталь', fraction: 'тюк картон', vehicle: 'Н474ММ32 акт 2756', transitPrice: 10.17, weight: 18648, price: 11.25, amount: Math.round(18648 * 11.25) },
  { date: '2026-06-25', supplier: 'Транзит', counterparty: 'Софтекс', fraction: 'книга', vehicle: 'продажа Софтекс акт 25.06', transitPrice: 0, weight: 17425, price: 14.5, amount: Math.round(17425 * 14.5) },
  // Акты ББФ 26.06 (цены/транзит зафиксированы с прайса 25.06: картон → продажа 11.10 / транзит факт 10.31; тюк картон → 12.10 / транзит факт 11.28)
  { date: '2026-06-26', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'акт 2790', transitPrice: 10.25, weight: 640,   price: 11.10, amount: Math.round(640 * 11.10) },
  { date: '2026-06-26', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'акт 2779', transitPrice: 10.25, weight: 980,   price: 11.10, amount: Math.round(980 * 11.10) },
  { date: '2026-06-26', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'акт 2780', transitPrice: 10.25, weight: 510,   price: 11.10, amount: Math.round(510 * 11.10) },
  { date: '2026-06-26', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'акт 2786', transitPrice: 10.25, weight: 520,   price: 11.10, amount: Math.round(520 * 11.10) },
  { date: '2026-06-26', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'акт 2787', transitPrice: 10.25, weight: 1400,  price: 11.10, amount: Math.round(1400 * 11.10) },
  { date: '2026-06-26', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'акт 2784', transitPrice: 10.25, weight: 2190,  price: 11.10, amount: Math.round(2190 * 11.10) },
  { date: '2026-06-26', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'акт 2789', transitPrice: 10.25, weight: 12840, price: 11.10, amount: Math.round(12840 * 11.10) },
  { date: '2026-06-26', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'акт 2783', transitPrice: 10.25, weight: 18660, price: 11.10, amount: Math.round(18660 * 11.10) },
  { date: '2026-06-26', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'акт 2778', transitPrice: 10.25, weight: 2960,  price: 11.10, amount: Math.round(2960 * 11.10) },
  { date: '2026-06-26', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'акт 2776', transitPrice: 10.25, weight: 3160,  price: 11.10, amount: Math.round(3160 * 11.10) },
  { date: '2026-06-26', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'акт 2774', transitPrice: 10.25, weight: 9760,  price: 11.10, amount: Math.round(9760 * 11.10) },
  { date: '2026-06-26', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'акт 2788', transitPrice: 11.22, weight: 13580, price: 12.10, amount: Math.round(13580 * 12.10) },
  // Акты ББФ 27.06
  { date: '2026-06-27', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'акт 2794', transitPrice: 10.25, weight: 8580,  price: 11.10, amount: Math.round(8580 * 11.10) },
  { date: '2026-06-27', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'акт 2792', transitPrice: 10.25, weight: 8300,  price: 11.10, amount: Math.round(8300 * 11.10) },
  { date: '2026-06-27', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'акт 2795', transitPrice: 10.25, weight: 4580,  price: 11.10, amount: Math.round(4580 * 11.10) },
  { date: '2026-06-27', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'акт 2793', transitPrice: 10.25, weight: 680,   price: 11.10, amount: Math.round(680 * 11.10) },
  // Акты ББФ 28.06
  { date: '2026-06-28', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'акт 2797', transitPrice: 10.25, weight: 8620,  price: 11.10, amount: Math.round(8620 * 11.10) },
  { date: '2026-06-28', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'акт 2798', transitPrice: 10.25, weight: 2560,  price: 11.10, amount: Math.round(2560 * 11.10) },
  // Продажа Промсталь на полигон 11.25 без НДС (транзит факт 10.46 после пересчёта). 2782 — закупка Коломна (МПК Коломенский); 2796 — закупка Орион
  { date: '2026-06-26', supplier: 'Транзит', counterparty: 'Промсталь', fraction: 'тюк картон', vehicle: 'О706ТА32 акт 2782', transitPrice: 10.51, weight: 18023, price: 11.25, amount: Math.round(18023 * 11.25) },
  { date: '2026-06-28', supplier: 'Транзит', counterparty: 'Промсталь', fraction: 'тюк картон', vehicle: 'Р321ВЕ32 акт 2796', transitPrice: 10.51, weight: 18796, price: 11.25, amount: Math.round(18796 * 11.25) },
  // Продажа ИП Фиалкаускас 26.06 (плёнка, цена по спецификации; отгрузка частично с Кравцова)
  { date: '2026-06-26', supplier: 'Транзит', counterparty: 'ИП Фиалкаускас', fraction: 'ПВД',         vehicle: 'продажа Фиалкаускас', transitPrice: 27.43, weight: 5777,  price: 35, amount: Math.round(5777 * 35) },
  { date: '2026-06-26', supplier: 'Транзит', counterparty: 'ИП Фиалкаускас', fraction: 'стрейч',      vehicle: 'продажа Фиалкаускас', transitPrice: 27.43, weight: 10658, price: 35, amount: Math.round(10658 * 35) },
  { date: '2026-06-26', supplier: 'Транзит', counterparty: 'ИП Фиалкаускас', fraction: 'стрейч цвет', vehicle: 'продажа Фиалкаускас', transitPrice: 21.07, weight: 1407,  price: 27, amount: Math.round(1407 * 27) },
  // Продажа ИП Баладин 29.06 (ПЭТ бутылка, наличка; акт от 29.06, дог. 18/03-25)
  { date: '2026-06-29', supplier: 'Транзит', counterparty: 'ИП Баладин', fraction: 'ПЭТ бутылка', vehicle: 'наличка Баладин', transitPrice: 19, weight: 10215, price: 20, amount: Math.round(10215 * 20) },
  // ББФ/Экобрянск 29.06 — заведено из реестра 1С «Отчёт Транзит за июнь» (этот день в приложении отсутствовал); Экобрянск сведён в ББФ; вес по реестру, цены — стандарт ББФ
  { date: '2026-06-29', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'МАН О518ММ32 (реестр 1С)', transitPrice: 10.67, weight: 20560, price: 11.6, amount: Math.round(20560 * 11.6) },
  { date: '2026-06-29', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'МАН О518ММ32 (реестр 1С)', transitPrice: 10.67, weight: 18960, price: 11.6, amount: Math.round(18960 * 11.6) },
  { date: '2026-06-29', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'М922ОЕ32 (реестр 1С)',    transitPrice: 10.67, weight: 18873, price: 11.6, amount: Math.round(18873 * 11.6) },
  { date: '2026-06-29', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'О327СС32 (реестр 1С)',    transitPrice: 10.67, weight: 18506, price: 11.6, amount: Math.round(18506 * 11.6) },
  { date: '2026-06-29', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'А002РО67 (реестр 1С)',    transitPrice: 10.67, weight: 18338, price: 11.6, amount: Math.round(18338 * 11.6) },
  { date: '2026-06-29', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'МАН О518ММ32 (реестр 1С)', transitPrice: 10.67, weight: 17239, price: 11.6, amount: Math.round(17239 * 11.6) },
  { date: '2026-06-29', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'МАН О518ММ32 (реестр 1С)', transitPrice: 10.67, weight: 13700, price: 11.6, amount: Math.round(13700 * 11.6) },
  { date: '2026-06-29', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'К985АО32 (реестр 1С)', transitPrice: 10.25, weight: 3560, price: 11.10, amount: Math.round(3560 * 11.10) },
  { date: '2026-06-29', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О081УК32 (реестр 1С)', transitPrice: 10.25, weight: 2480, price: 11.10, amount: Math.round(2480 * 11.10) },
  { date: '2026-06-29', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Р288КО32 (реестр 1С)', transitPrice: 10.25, weight: 1970, price: 11.10, amount: Math.round(1970 * 11.10) },
  { date: '2026-06-29', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Р288КО32 (реестр 1С)', transitPrice: 10.25, weight: 1910, price: 11.10, amount: Math.round(1910 * 11.10) },
  { date: '2026-06-29', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О957ВО32 (реестр 1С)', transitPrice: 10.25, weight: 970, price: 11.10, amount: Math.round(970 * 11.10) },
  { date: '2026-06-29', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О957ВО32 (реестр 1С)', transitPrice: 10.25, weight: 970, price: 11.10, amount: Math.round(970 * 11.10) },
  { date: '2026-06-29', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Р288КО32 (реестр 1С)', transitPrice: 10.25, weight: 800, price: 11.10, amount: Math.round(800 * 11.10) },
  { date: '2026-06-29', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Н872УВ32 (реестр 1С)', transitPrice: 10.25, weight: 730, price: 11.10, amount: Math.round(730 * 11.10) },
  { date: '2026-06-29', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Н872УВ32 (реестр 1С)', transitPrice: 10.25, weight: 530, price: 11.10, amount: Math.round(530 * 11.10) },
  // Продажа Рустара 25.06 (без акта; логистика 38 000 с НДС на отгрузку)
  { date: '2026-06-25', supplier: 'Транзит', counterparty: 'Рустара', fraction: 'биг бег 2', vehicle: 'без акта · логистика 38 000 с НДС', transitPrice: 33.79, weight: 4430,  price: 43, amount: Math.round(4430 * 43) },
  { date: '2026-06-25', supplier: 'Транзит', counterparty: 'Рустара', fraction: 'биг бег 4', vehicle: 'без акта',                         transitPrice: 25.84, weight: 11130, price: 33, amount: Math.round(11130 * 33) },
  // Рустара — весовые талоны 29-30.06 (PP; отдельные машины)
  { date: '2026-06-29', supplier: 'Транзит', counterparty: 'Рустара', fraction: 'биг бег 2', vehicle: 'весовой О706ТА32', transitPrice: 33.79, weight: 10750, price: 43, amount: Math.round(10750 * 43) },
  { date: '2026-06-29', supplier: 'Транзит', counterparty: 'Рустара', fraction: 'биг бег 4', vehicle: 'весовой О706ТА32', transitPrice: 25.84, weight: 6850,  price: 33, amount: Math.round(6850 * 33) },
  { date: '2026-06-30', supplier: 'Транзит', counterparty: 'Рустара', fraction: 'биг бег 2', vehicle: 'весовой О023МХ46', transitPrice: 33.79, weight: 7720,  price: 43, amount: Math.round(7720 * 43) },
  { date: '2026-06-30', supplier: 'Транзит', counterparty: 'Рустара', fraction: 'биг бег 4', vehicle: 'весовой О023МХ46', transitPrice: 25.84, weight: 2475,  price: 33, amount: Math.round(2475 * 33) },
  { date: '2026-06-30', supplier: 'Транзит', counterparty: 'Рустара', fraction: 'биг бег 2', vehicle: 'весовой Р164ВС32', transitPrice: 33.79, weight: 6030,  price: 43, amount: Math.round(6030 * 43) },
  { date: '2026-06-30', supplier: 'Транзит', counterparty: 'Рустара', fraction: 'биг бег 4', vehicle: 'весовой Р164ВС32', transitPrice: 25.84, weight: 8710,  price: 33, amount: Math.round(8710 * 33) },
  // Продажа Технопласт-МСК 26.06 (пп ящик пресс; закупка у базы Кравцова 4,71)
  { date: '2026-06-26', supplier: 'Транзит', counterparty: 'Технопласт', fraction: 'пп ящик', vehicle: 'р184СЕ40', transitPrice: 9.14, weight: 10320, price: 12, amount: Math.round(10320 * 12) },
  // Продажа Промсталь 30.06 (тюк картон МС-5Б, полигон; закупка Коломна 3, акт 2826)
  { date: '2026-06-30', supplier: 'Транзит', counterparty: 'Промсталь', fraction: 'тюк картон', vehicle: 'О706ТА32 акт 2826', transitPrice: 10.51, weight: 21980, price: 11.25, amount: Math.round(21980 * 11.25) },
  { date: '2026-06-30', supplier: 'Транзит', counterparty: 'Промсталь', fraction: 'тюк картон', vehicle: 'Н673ММ39 акт 2851', transitPrice: 10.51, weight: 19158, price: 11.25, amount: Math.round(19158 * 11.25) },
  // ББФ 30.06 — 11 актов макулатура МС-5Б (мал.кипы), поставщик ЭКОБРЯНСК; закупка Менеджер Брянск (в долг не идёт)
  { date: '2026-06-30', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Р253КУ32 акт 2833', transitPrice: 10.25, weight: 1500, price: 11.10, amount: Math.round(1500 * 11.10) },
  { date: '2026-06-30', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Н872УВ32 акт 2838', transitPrice: 10.25, weight: 870,  price: 11.10, amount: Math.round(870 * 11.10) },
  { date: '2026-06-30', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'К985АО32 акт 2840', transitPrice: 10.25, weight: 3940, price: 11.10, amount: Math.round(3940 * 11.10) },
  { date: '2026-06-30', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Р225УС32 акт 2841', transitPrice: 10.25, weight: 380,  price: 11.10, amount: Math.round(380 * 11.10) },
  { date: '2026-06-30', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О957ВО32 акт 2843', transitPrice: 10.25, weight: 1510, price: 11.10, amount: Math.round(1510 * 11.10) },
  { date: '2026-06-30', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Р253КУ32 акт 2846', transitPrice: 10.25, weight: 840,  price: 11.10, amount: Math.round(840 * 11.10) },
  { date: '2026-06-30', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О081УК32 акт 2847', transitPrice: 10.25, weight: 2820, price: 11.10, amount: Math.round(2820 * 11.10) },
  { date: '2026-06-30', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Р288КО32 акт 2848', transitPrice: 10.25, weight: 1230, price: 11.10, amount: Math.round(1230 * 11.10) },
  { date: '2026-06-30', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Н872УВ32 акт 2849', transitPrice: 10.25, weight: 1020, price: 11.10, amount: Math.round(1020 * 11.10) },
  { date: '2026-06-30', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О957ВО32 акт 2850', transitPrice: 10.25, weight: 1210, price: 11.10, amount: Math.round(1210 * 11.10) },
  { date: '2026-06-30', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Р994ОА32 акт 2853', transitPrice: 10.25, weight: 2580, price: 11.10, amount: Math.round(2580 * 11.10) },
  // 01.07 из таблицы (цены с 01.07: ББФ картон 12,10/тюк 13,10; Промсталь полигон 12,25). Вес продажи = приёмка.
  { date: '2026-07-01', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'О957ВО32 (Менеджер Брянск)', transitPrice: 11.22, weight: 210,   price: 12.10, amount: Math.round(210 * 12.10) },
  { date: '2026-07-01', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'Н872УВ32 (Менеджер Брянск)', transitPrice: 11.22, weight: 850,   price: 12.10, amount: Math.round(850 * 12.10) },
  { date: '2026-07-01', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'К750СС750 (ГлобалТрейд)',      transitPrice: 12.19, weight: 3020,  price: 13.10, amount: Math.round(3020 * 13.10) },
  { date: '2026-07-01', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'Р253КУ32 (Менеджер Брянск)', transitPrice: 12.19, weight: 1460,  price: 13.10, amount: Math.round(1460 * 13.10) },
  { date: '2026-07-01', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'Р147КЕ32 (Менеджер Брянск)', transitPrice: 12.19, weight: 3720,  price: 13.10, amount: Math.round(3720 * 13.10) },
  { date: '2026-07-01', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'О957ВО32 (Менеджер Брянск)', transitPrice: 12.19, weight: 900,   price: 13.10, amount: Math.round(900 * 13.10) },
  { date: '2026-07-01', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'Р288КО32 (Менеджер Брянск)', transitPrice: 11.22, weight: 380,   price: 12.10, amount: Math.round(380 * 12.10) },
  { date: '2026-07-01', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'МАН О518ММ (Максим гофратара)', transitPrice: 12.19, weight: 13180, price: 13.10, amount: Math.round(13180 * 13.10) },
  { date: '2026-07-01', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'Н079ММ32 (Комоза)',            transitPrice: 12.19, weight: 10740, price: 13.10, amount: Math.round(10740 * 13.10) },
  { date: '2026-07-01', supplier: 'Транзит', counterparty: 'Промсталь', fraction: 'тюк картон', vehicle: 'М185ОА797 (Сергиево-Посадский)', transitPrice: 11.48, weight: 18520, price: 12.25, amount: Math.round(18520 * 12.25) },
  // 02.07 из таблицы. Экобрянск-макулатура → счёт ББФ (мал.кипы=картон 12,10; МС-5Б=тюк картон 13,10). Дина Орёл биг бег → Рустара. Коломинский засор → Промсталь полигон. Менеджер Брянск в долг не идёт. Строка «пп ящик ГлобалТрейд 994» не продана — только закупка (в долг ГлобалТрейд).
  { date: '2026-07-02', supplier: 'Транзит', counterparty: 'Рустара',   fraction: 'биг бег 2',  vehicle: 'A455ЕН67 (Дина Орёл · Башкатов, лог. 17 500)', transitPrice: 33.79, weight: 8200,  price: 43,    amount: Math.round(8200 * 43) },
  { date: '2026-07-02', supplier: 'Транзит', counterparty: 'Рустара',   fraction: 'биг бег 4',  vehicle: 'A455ЕН67 (Дина Орёл · Башкатов, лог. 17 500, приёмка 1 100 из 1 180)', transitPrice: 25.84, weight: 1100,  price: 33,    amount: Math.round(1100 * 33) },
  { date: '2026-07-02', supplier: 'Транзит', counterparty: 'ББФ',       fraction: 'картон',     vehicle: 'H150ВЕ32 (Менеджер Брянск)',                  transitPrice: 11.22, weight: 1460,  price: 12.10, amount: Math.round(1460 * 12.10) },
  { date: '2026-07-02', supplier: 'Транзит', counterparty: 'ББФ',       fraction: 'тюк картон', vehicle: 'МАН О518ММ (Максим гофратара)',               transitPrice: 12.19, weight: 11900, price: 13.10, amount: Math.round(11900 * 13.10) },
  { date: '2026-07-02', supplier: 'Транзит', counterparty: 'ББФ',       fraction: 'тюк картон', vehicle: 'МАН О518ММ (ИП Алексеев)',                     transitPrice: 12.19, weight: 19980, price: 13.10, amount: Math.round(19980 * 13.10) },
  { date: '2026-07-02', supplier: 'Транзит', counterparty: 'ББФ',       fraction: 'картон',     vehicle: 'К985АО32 (Менеджер Брянск · Юрко, лог. 10 000)', transitPrice: 11.22, weight: 3300,  price: 12.10, amount: Math.round(3300 * 12.10) },
  { date: '2026-07-02', supplier: 'Транзит', counterparty: 'ББФ',       fraction: 'картон',     vehicle: 'H150ВЕ32 (Менеджер Брянск)',                  transitPrice: 11.22, weight: 1470,  price: 12.10, amount: Math.round(1470 * 12.10) },
  { date: '2026-06-26', supplier: 'Транзит', counterparty: 'ТД Бумкард', fraction: 'архив',     vehicle: 'FOTON (Брянск Кравцова, лог. 38 000)',        transitPrice: 18.03, weight: 17487, price: 19,    amount: Math.round(17487 * 19) },
  { date: '2026-07-02', supplier: 'Транзит', counterparty: 'Промсталь', fraction: 'тюк картон', vehicle: 'FOTON (МПК Коломинский, лог. 42 000, приёмка 18 538 из 20 100, засор)', transitPrice: 11.48, weight: 18538, price: 12.25, amount: Math.round(18538 * 12.25) },
  { date: '2026-07-02', supplier: 'Транзит', counterparty: 'ББФ',       fraction: 'картон',     vehicle: 'H872УВ32 (Менеджер Брянск)',                  transitPrice: 11.22, weight: 900,   price: 12.10, amount: Math.round(900 * 12.10) },
  { date: '2026-07-02', supplier: 'Транзит', counterparty: 'ББФ',       fraction: 'тюк картон', vehicle: 'H872УВ32 (Менеджер Брянск)',                  transitPrice: 12.19, weight: 360,   price: 13.10, amount: Math.round(360 * 13.10) },
  { date: '2026-07-02', supplier: 'Транзит', counterparty: 'ББФ',       fraction: 'тюк картон', vehicle: 'Р253КУ32 (Менеджер Брянск)',                  transitPrice: 12.19, weight: 1320,  price: 13.10, amount: Math.round(1320 * 13.10) },
  { date: '2026-07-02', supplier: 'Транзит', counterparty: 'ББФ',       fraction: 'тюк картон', vehicle: 'Р253КУ32 (Менеджер Брянск)',                  transitPrice: 12.19, weight: 2090,  price: 13.10, amount: Math.round(2090 * 13.10) },
  // 03.07 из таблицы. Экобрянск-макулатура → счёт ББФ. Орион → Промсталь полигон 12,25. Плёнка Сергей Курск → Техинвест (02.07, НДС 22%). Менеджер Брянск и Брянск Кравцова в долг поставщикам не идут.
  { date: '2026-07-03', supplier: 'Транзит', counterparty: 'Промсталь', fraction: 'тюк картон', vehicle: 'K720ОН32 (Орион)',                          transitPrice: 11.48, weight: 17995, price: 12.25, amount: Math.round(17995 * 12.25) },
  { date: '2026-07-03', supplier: 'Транзит', counterparty: 'Промсталь', fraction: 'тюк картон', vehicle: 'H921КХ32 (Орион)',                          transitPrice: 11.48, weight: 18556, price: 12.25, amount: Math.round(18556 * 12.25) },
  { date: '2026-07-03', supplier: 'Транзит', counterparty: 'ББФ',       fraction: 'тюк картон', vehicle: 'МАН О518ММ (Максим гофратара)',              transitPrice: 12.19, weight: 12000, price: 13.10, amount: Math.round(12000 * 13.10) },
  { date: '2026-07-03', supplier: 'Транзит', counterparty: 'ББФ',       fraction: 'картон',     vehicle: 'Р228РК550 (ГлобалТрейд)',                  transitPrice: 11.22, weight: 2500,  price: 12.10, amount: Math.round(2500 * 12.10) },
  { date: '2026-07-02', supplier: 'Транзит', counterparty: 'Техинвест', fraction: 'Стрейч',     vehicle: 'K480МХ123 (Сергей Курск, лог. 5 000)',     transitPrice: 35,   weight: 4146,  price: 35,   amount: Math.round(4146 * 35) },
  { date: '2026-07-02', supplier: 'Транзит', counterparty: 'Техинвест', fraction: 'Пвд',        vehicle: 'K480МХ123 (Сергей Курск, лог. 5 000)',     transitPrice: 45,   weight: 11151, price: 45,   amount: Math.round(11151 * 45) },
  { date: '2026-07-02', supplier: 'Транзит', counterparty: 'Техинвест', fraction: 'Пвд цвет',   vehicle: 'K480МХ123 (Сергей Курск, лог. 5 000)',     transitPrice: 14,   weight: 447,   price: 14,   amount: Math.round(447 * 14) },
  { date: '2026-07-02', supplier: 'Транзит', counterparty: 'Техинвест', fraction: 'Пвд цвет',   vehicle: 'K480МХ123 (Сергей Курск, лог. 5 000)',     transitPrice: 30,   weight: 356,   price: 30,   amount: Math.round(356 * 30) },
  { date: '2026-07-03', supplier: 'Транзит', counterparty: 'ББФ',       fraction: 'картон',     vehicle: 'Р288КО32 (Менеджер Брянск)',              transitPrice: 11.22, weight: 1570,  price: 12.10, amount: Math.round(1570 * 12.10) },
  { date: '2026-07-03', supplier: 'Транзит', counterparty: 'ББФ',       fraction: 'картон',     vehicle: 'H150ВЕ32 (Менеджер Брянск)',              transitPrice: 11.22, weight: 520,   price: 12.10, amount: Math.round(520 * 12.10) },
  { date: '2026-07-03', supplier: 'Транзит', counterparty: 'ББФ',       fraction: 'картон',     vehicle: 'Р253КУ32 (Менеджер Брянск)',              transitPrice: 11.22, weight: 970,   price: 12.10, amount: Math.round(970 * 12.10) },
  { date: '2026-07-03', supplier: 'Транзит', counterparty: 'ББФ',       fraction: 'картон',     vehicle: 'Р253КУ32 (Менеджер Брянск)',              transitPrice: 11.22, weight: 980,   price: 12.10, amount: Math.round(980 * 12.10) },
  { date: '2026-07-03', supplier: 'Транзит', counterparty: 'ББФ',       fraction: 'картон',     vehicle: 'О957ВО32 (Менеджер Брянск)',              transitPrice: 11.22, weight: 2420,  price: 12.10, amount: Math.round(2420 * 12.10) },
  { date: '2026-07-03', supplier: 'Транзит', counterparty: 'ББФ',       fraction: 'картон',     vehicle: 'О957ВО32 (Менеджер Брянск)',              transitPrice: 11.22, weight: 990,   price: 12.10, amount: Math.round(990 * 12.10) },
  { date: '2026-07-03', supplier: 'Транзит', counterparty: 'ББФ',       fraction: 'тюк картон', vehicle: 'A455ЕН67 (Дина Орёл)',                     transitPrice: 12.19, weight: 8420,  price: 13.10, amount: Math.round(8420 * 13.10) },
  { date: '2026-07-03', supplier: 'Транзит', counterparty: 'ББФ',       fraction: 'картон',     vehicle: 'О081КУ32 (ГлобалТрейд)',                  transitPrice: 11.22, weight: 2420,  price: 12.10, amount: Math.round(2420 * 12.10) },
  { date: '2026-07-03', supplier: 'Транзит', counterparty: 'ББФ',       fraction: 'тюк картон', vehicle: 'K750СС750 (ГлобалТрейд)',                  transitPrice: 12.19, weight: 3020,  price: 13.10, amount: Math.round(3020 * 13.10) },
  { date: '2026-07-03', supplier: 'Транзит', counterparty: 'ББФ',       fraction: 'тюк картон', vehicle: 'Т667НВ67 (Тарас)',                 transitPrice: 12.19, weight: 13180, price: 13.10, amount: Math.round(13180 * 13.10) },
  { date: '2026-07-03', supplier: 'Транзит', counterparty: 'ББФ',       fraction: 'картон',     vehicle: 'К985АО32 (Менеджер Брянск, лог. 10 000)', transitPrice: 11.22, weight: 3520,  price: 12.10, amount: Math.round(3520 * 12.10) },
  { date: '2026-07-03', supplier: 'Транзит', counterparty: 'ББФ',       fraction: 'картон',     vehicle: 'Р288КО32 (Менеджер Брянск)',              transitPrice: 11.22, weight: 565,   price: 12.10, amount: Math.round(565 * 12.10) },
  { date: '2026-07-03', supplier: 'Транзит', counterparty: 'ББФ',       fraction: 'картон',     vehicle: 'H993ВС32 (Менеджер Брянск, лог. 19 672)', transitPrice: 11.22, weight: 16280, price: 12.10, amount: Math.round(16280 * 12.10) },
  { date: '2026-07-03', supplier: 'Транзит', counterparty: 'ББФ',       fraction: 'картон',     vehicle: 'Р288КО32 (Брянск Кравцова)',              transitPrice: 11.22, weight: 185,   price: 12.10, amount: Math.round(185 * 12.10) },
  { date: '2026-07-03', supplier: 'Транзит', counterparty: 'ББФ',       fraction: 'тюк картон', vehicle: 'МАН О518ММ (Тарас, лог. 11 000)',  transitPrice: 12.19, weight: 21300, price: 13.10, amount: Math.round(21300 * 13.10) },
  { date: '2026-07-03', supplier: 'Транзит', counterparty: 'ББФ',       fraction: 'тюк картон', vehicle: 'FOTON (Тарас, лог. 11 000)',       transitPrice: 12.19, weight: 20480, price: 13.10, amount: Math.round(20480 * 13.10) },
  // 06.07 из таблицы (все Экобрянск→ББФ; картон 12,10 / тюк картон 13,10). Менеджер Брянск и Брянск Кравцова в долг поставщикам не идут.
  { date: '2026-07-06', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'O081УК32 (ГлобалТрейд)',                 transitPrice: 11.22, weight: 4560,  price: 12.10, amount: Math.round(4560 * 12.10) },
  { date: '2026-07-06', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'Р288КО32 (Брянск Кравцова)',            transitPrice: 11.22, weight: 643,   price: 12.10, amount: Math.round(643 * 12.10) },
  { date: '2026-07-06', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'O208ХВ32 (Менеджер Брянск)',            transitPrice: 11.22, weight: 900,   price: 12.10, amount: Math.round(900 * 12.10) },
  { date: '2026-07-06', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'Р288КО32 (Менеджер Брянск)',            transitPrice: 11.22, weight: 547,   price: 12.10, amount: Math.round(547 * 12.10) },
  { date: '2026-07-06', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'C142СУ32 (Дина Орёл)',                   transitPrice: 12.19, weight: 6540,  price: 13.10, amount: Math.round(6540 * 13.10) },
  { date: '2026-07-06', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'E545УЕ32 (ГлобалТрейд)',                transitPrice: 11.22, weight: 4300,  price: 12.10, amount: Math.round(4300 * 12.10) },
  { date: '2026-07-06', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'K750СС750 (ГлобалТрейд)',               transitPrice: 11.22, weight: 4880,  price: 12.10, amount: Math.round(4880 * 12.10) },
  { date: '2026-07-06', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'K711ММ32 (Предо, лог. 21 311)',          transitPrice: 12.19, weight: 19940, price: 13.10, amount: Math.round(19940 * 13.10) },
  { date: '2026-07-06', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'Р253КУ32 (Менеджер Брянск)',            transitPrice: 11.22, weight: 830,   price: 12.10, amount: Math.round(830 * 12.10) },
  { date: '2026-07-06', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'H346ХВ32 (Сергей Тула, лог. 28 571)',    transitPrice: 12.19, weight: 22020, price: 13.10, amount: Math.round(22020 * 13.10) },
  { date: '2026-07-06', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'K985АО32 (Менеджер Брянск, лог. 10 000)', transitPrice: 11.22, weight: 3340,  price: 12.10, amount: Math.round(3340 * 12.10) },
  { date: '2026-07-06', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'K750СС750 (ГлобалТрейд)',               transitPrice: 11.22, weight: 1440,  price: 12.10, amount: Math.round(1440 * 12.10) },
  { date: '2026-07-06', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'K985АО32 (Сергей Тула, лог. 10 000)',   transitPrice: 11.22, weight: 2980,  price: 12.10, amount: Math.round(2980 * 12.10) },
  { date: '2026-07-06', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'Р300АК32 (Сергей Тула, лог. 30 000)',   transitPrice: 11.22, weight: 19680, price: 12.10, amount: Math.round(19680 * 12.10) },
  { date: '2026-07-06', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'O957ВО32 (Менеджер Брянск)',            transitPrice: 11.22, weight: 2280,  price: 12.10, amount: Math.round(2280 * 12.10) },
  // 07.07 из таблицы (Экобрянск/ББФ картон+тюк; ОМП — плёнка пвд 46 / стрейч 37). Менеджер Брянск и Брянск Кравцова в долг не идут.
  { date: '2026-07-07', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'МАН О518ММ (Тарас, лог. 11 000)',         transitPrice: 12.19, weight: 21560, price: 13.10, amount: Math.round(21560 * 13.10) },
  { date: '2026-07-07', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'МАН О518ММ (Чистая планета, лог. 11 000)', transitPrice: 12.19, weight: 20440, price: 13.10, amount: Math.round(20440 * 13.10) },
  { date: '2026-07-07', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'AB0795-6 (Менеджер Брянск)',            transitPrice: 11.22, weight: 1420,  price: 12.10, amount: Math.round(1420 * 12.10) },
  { date: '2026-07-07', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'Р288КО32 (Менеджер Брянск)',            transitPrice: 11.22, weight: 1110,  price: 12.10, amount: Math.round(1110 * 12.10) },
  { date: '2026-07-07', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'Р253КУ32 (Менеджер Брянск)',            transitPrice: 11.22, weight: 990,   price: 12.10, amount: Math.round(990 * 12.10) },
  { date: '2026-07-07', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'O081УК32 (ГлобалТрейд)',                transitPrice: 11.22, weight: 3080,  price: 12.10, amount: Math.round(3080 * 12.10) },
  { date: '2026-07-07', supplier: 'Транзит', counterparty: 'ОМП', fraction: 'пвд',        vehicle: 'FOTON (Менеджер Брянск, лог. 11 000)',  transitPrice: 46,    weight: 7821,  price: 46,    amount: Math.round(7821 * 46) },
  { date: '2026-07-07', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'H872УВ32 (Менеджер Брянск)',            transitPrice: 11.22, weight: 690,   price: 12.10, amount: Math.round(690 * 12.10) },
  { date: '2026-07-07', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'O702КР32 (Технопарк СМ, лог. 28 000)',   transitPrice: 12.19, weight: 18487, price: 13.10, amount: Math.round(18487 * 13.10) },
  { date: '2026-07-07', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'Р253КУ32 (Менеджер Брянск)',            transitPrice: 11.22, weight: 920,   price: 12.10, amount: Math.round(920 * 12.10) },
  { date: '2026-07-07', supplier: 'Транзит', counterparty: 'ОМП', fraction: 'стрейч',     vehicle: 'FOTON (Менеджер Брянск, лог. 11 000)',  transitPrice: 37,    weight: 10125, price: 37,    amount: Math.round(10125 * 37) },
  { date: '2026-07-07', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'O957ВО32 (Менеджер Брянск)',            transitPrice: 11.22, weight: 917,   price: 12.10, amount: Math.round(917 * 12.10) },
  { date: '2026-07-07', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'K750СС750 (ГлобалТрейд)',               transitPrice: 11.22, weight: 4920,  price: 12.10, amount: Math.round(4920 * 12.10) },
  { date: '2026-07-07', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'O957ВО32 (Брянск Кравцова)',            transitPrice: 11.22, weight: 643,   price: 12.10, amount: Math.round(643 * 12.10) },
  // 08.07 из таблицы (все Экобрянск/ББФ картон+тюк). Менеджер Брянск и Кравцова в долг не идут.
  { date: '2026-07-08', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'О357ГР32 (Менеджер Брянск)',            transitPrice: 11.22, weight: 870,   price: 12.10, amount: Math.round(870 * 12.10) },
  { date: '2026-07-08', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'Р253КУ32 (Менеджер Брянск)',            transitPrice: 12.19, weight: 2030,  price: 13.10, amount: Math.round(2030 * 13.10) },
  { date: '2026-07-08', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'О957ВО32 (Менеджер Брянск)',            transitPrice: 11.22, weight: 1420,  price: 12.10, amount: Math.round(1420 * 12.10) },
  { date: '2026-07-08', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'О688РХ32 (Менеджер Брянск)',            transitPrice: 11.22, weight: 550,   price: 12.10, amount: Math.round(550 * 12.10) },
  { date: '2026-07-08', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'О957ВО32 (Брянск Кравцова)',            transitPrice: 11.22, weight: 630,   price: 12.10, amount: Math.round(630 * 12.10) },
  { date: '2026-07-08', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'Р288КО32 (Менеджер Брянск)',            transitPrice: 11.22, weight: 540,   price: 12.10, amount: Math.round(540 * 12.10) },
  { date: '2026-07-08', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'О357ГР32 (Менеджер Брянск)',            transitPrice: 11.22, weight: 820,   price: 12.10, amount: Math.round(820 * 12.10) },
  { date: '2026-07-08', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'О957ВО32 (Менеджер Брянск)',            transitPrice: 11.22, weight: 2770,  price: 12.10, amount: Math.round(2770 * 12.10) },
  { date: '2026-07-08', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'Р253КУ32 (Менеджер Брянск)',            transitPrice: 11.22, weight: 2560,  price: 12.10, amount: Math.round(2560 * 12.10) },
  { date: '2026-07-08', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'Н450УТ32 (ГлобалТрейд)',                transitPrice: 11.22, weight: 4600,  price: 12.10, amount: Math.round(4600 * 12.10) },
  { date: '2026-07-08', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'Н150ВЕ32 (Менеджер Брянск)',            transitPrice: 11.22, weight: 570,   price: 12.10, amount: Math.round(570 * 12.10) },
  { date: '2026-07-08', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'О518ММ32 (Максим гофратара)',           transitPrice: 11.22, weight: 12180, price: 12.10, amount: Math.round(12180 * 12.10) },
  { date: '2026-07-08', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'К750СС750 (ГлобалТрейд)',               transitPrice: 11.22, weight: 4280,  price: 12.10, amount: Math.round(4280 * 12.10) },
  // 08.07 доп. из таблицы: биг бег Орел Бурова → Рустара; Р539МА32 картон → ББФ
  { date: '2026-07-08', supplier: 'Транзит', counterparty: 'Рустара', fraction: 'биг бег 4', vehicle: 'FOTON (Орел Бурова, лог. 20 000)',        transitPrice: 25.84, weight: 6690,  price: 33,    amount: Math.round(6690 * 33) },
  { date: '2026-07-08', supplier: 'Транзит', counterparty: 'Рустара', fraction: 'биг бег 2', vehicle: 'FOTON (Орел Бурова, лог. 20 000)',        transitPrice: 33.79, weight: 9350,  price: 43,    amount: Math.round(9350 * 43) },
  { date: '2026-07-08', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'Р539МА32 (Менеджер Брянск)',            transitPrice: 11.22, weight: 6100,  price: 12.10, amount: Math.round(6100 * 12.10) },
  // 09.07 из таблицы
  { date: '2026-07-09', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'МАН О518ММ (Тарас, лог. 11 000)',         transitPrice: 12.19, weight: 20600, price: 13.10, amount: Math.round(20600 * 13.10) },
  { date: '2026-07-09', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'О357РТ32 (Брянск Кравцова)',            transitPrice: 11.22, weight: 980,   price: 12.10, amount: Math.round(980 * 12.10) },
  { date: '2026-07-09', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'О957ВО32 (Брянск Кравцова)',            transitPrice: 11.22, weight: 200,   price: 12.10, amount: Math.round(200 * 12.10) },
  { date: '2026-07-09', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'О081УК32 (ГлобалТрейд)',                transitPrice: 11.22, weight: 2860,  price: 12.10, amount: Math.round(2860 * 12.10) },
  { date: '2026-07-09', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'О668РХ32 (Менеджер Брянск)',            transitPrice: 11.22, weight: 980,   price: 12.10, amount: Math.round(980 * 12.10) },
  { date: '2026-07-09', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'О957ВО32 (Менеджер Брянск)',            transitPrice: 11.22, weight: 1140,  price: 12.10, amount: Math.round(1140 * 12.10) },
  { date: '2026-07-09', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'Р288КО32 (Менеджер Брянск)',            transitPrice: 11.22, weight: 1200,  price: 12.10, amount: Math.round(1200 * 12.10) },
  { date: '2026-07-09', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'Р253КУ32 (Менеджер Брянск)',            transitPrice: 11.22, weight: 660,   price: 12.10, amount: Math.round(660 * 12.10) },
  { date: '2026-07-09', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'О357РТ32 (Менеджер Брянск)',            transitPrice: 11.22, weight: 680,   price: 12.10, amount: Math.round(680 * 12.10) },
  { date: '2026-07-09', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'Н150ВЕ32 (Менеджер Брянск)',            transitPrice: 12.19, weight: 2480,  price: 13.10, amount: Math.round(2480 * 13.10) },
  { date: '2026-07-09', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'Н150ВЕ32 (Менеджер Брянск)',            transitPrice: 11.22, weight: 1550,  price: 12.10, amount: Math.round(1550 * 12.10) },
  { date: '2026-07-09', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'Н150ВЕ32 (Менеджер Брянск)',            transitPrice: 11.22, weight: 1400,  price: 12.10, amount: Math.round(1400 * 12.10) },
  { date: '2026-07-09', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'Р288КО32 (Менеджер Брянск)',            transitPrice: 11.22, weight: 2120,  price: 12.10, amount: Math.round(2120 * 12.10) },
  { date: '2026-07-09', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'О668РХ32 (Менеджер Брянск)',            transitPrice: 11.22, weight: 380,   price: 12.10, amount: Math.round(380 * 12.10) },
  { date: '2026-07-09', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'К985АО32 (Менеджер Брянск, лог. 10 000)', transitPrice: 11.22, weight: 3400,  price: 12.10, amount: Math.round(3400 * 12.10) },
  { date: '2026-07-09', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'О357РТ32 (Менеджер Брянск)',            transitPrice: 11.22, weight: 1360,  price: 12.10, amount: Math.round(1360 * 12.10) },
  { date: '2026-07-09', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'Р253КУ32 (Менеджер Брянск)',            transitPrice: 12.19, weight: 2440,  price: 13.10, amount: Math.round(2440 * 13.10) },
  { date: '2026-07-09', supplier: 'Транзит', counterparty: 'Промсталь', fraction: 'тюк картон', vehicle: 'FOTON (Сергиево-Посадский, лог. 45 000, приёмка 18 189 из 19 540)', transitPrice: 11.48, weight: 18189, price: 12.25, amount: Math.round(18189 * 12.25) },
  { date: '2026-07-09', supplier: 'Транзит', counterparty: 'Промсталь', fraction: 'тюк картон', vehicle: 'K703НН32 (Сергиево-Посадский, лог. 47 000, приёмка 18 545 из 20 480)', transitPrice: 11.48, weight: 18545, price: 12.25, amount: Math.round(18545 * 12.25) },
  { date: '2026-07-09', supplier: 'Транзит', counterparty: 'Россош Экопласт', fraction: 'Пвд',    vehicle: 'МАН О518ММ (Брянск Кравцова)',        transitPrice: 43,   weight: 11214, price: 43,   amount: Math.round(11214 * 43) },
  { date: '2026-07-09', supplier: 'Транзит', counterparty: 'Россош Экопласт', fraction: 'Стрейч', vehicle: 'МАН О518ММ (Брянск Кравцова)',        transitPrice: 32.8, weight: 9296,  price: 32.8, amount: Math.round(9296 * 32.8) },
  // 10.07 из таблицы (Экобрянск→ББФ; Промсталь полигон с засором — вес=приёмка)
  { date: '2026-07-10', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'К985АО32 (Менеджер Брянск, лог. 10 000)', transitPrice: 11.22, weight: 3240,  price: 12.10, amount: Math.round(3240 * 12.10) },
  { date: '2026-07-10', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'Н150ВЕ32 (Менеджер Брянск)',            transitPrice: 11.22, weight: 690,   price: 12.10, amount: Math.round(690 * 12.10) },
  { date: '2026-07-10', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон',     vehicle: 'Р253КУ32 (Менеджер Брянск)',            transitPrice: 11.22, weight: 1260,  price: 12.10, amount: Math.round(1260 * 12.10) },
  { date: '2026-07-10', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'Р253КУ32 (Менеджер Брянск, лог. 1 000)',  transitPrice: 12.19, weight: 1000,  price: 13.10, amount: Math.round(1000 * 13.10) },
  { date: '2026-07-10', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'О957ВО32 (Менеджер Брянск)',            transitPrice: 12.19, weight: 4080,  price: 13.10, amount: Math.round(4080 * 13.10) },
  { date: '2026-07-10', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'О357ВО32 (Менеджер Брянск)',            transitPrice: 12.19, weight: 4620,  price: 13.10, amount: Math.round(4620 * 13.10) },
  { date: '2026-07-10', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'М815РК32 (Технопарк СМ, лог. 28 000)',    transitPrice: 12.19, weight: 18115, price: 13.10, amount: Math.round(18115 * 13.10) },
  { date: '2026-07-10', supplier: 'Транзит', counterparty: 'Промсталь', fraction: 'тюк картон', vehicle: 'Н788ЕС32 (МПК Коломинский, лог. 45 000, приёмка 18 109 из 19 620)', transitPrice: 11.48, weight: 18109, price: 12.25, amount: Math.round(18109 * 12.25) },
  { date: '2026-07-10', supplier: 'Транзит', counterparty: 'Промсталь', fraction: 'тюк картон', vehicle: 'х225ам32 (Сергиево-Посадский, лог. 45 000, приёмка 18 673 из 20 580)', transitPrice: 11.48, weight: 18673, price: 12.25, amount: Math.round(18673 * 12.25) },
  { date: '2026-07-10', supplier: 'Транзит', counterparty: 'Промсталь', fraction: 'тюк картон', vehicle: 'М605АУ32 (МПК Коломинский, лог. 45 000, приёмка 17 891 из 19 860)', transitPrice: 11.48, weight: 17891, price: 12.25, amount: Math.round(17891 * 12.25) },
  // 13.07 из таблицы (Экобрянск→ББФ; Орион полигон + банка жесть → Промсталь)
  { date: '2026-07-13', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О957ВО32 (Менеджер Брянск)', transitPrice: 11.22, weight: 1020, price: 12.10, amount: Math.round(1020 * 12.10) },
  { date: '2026-07-13', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'К985АО32 (Менеджер Брянск, лог. 10 000)', transitPrice: 11.22, weight: 3460, price: 12.10, amount: Math.round(3460 * 12.10) },
  { date: '2026-07-13', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'E545УЕ32 (ГлобалТрейд)', transitPrice: 11.22, weight: 3600, price: 12.10, amount: Math.round(3600 * 12.10) },
  { date: '2026-07-13', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'х750сс750 (ГлобалТрейд)', transitPrice: 11.22, weight: 3440, price: 12.10, amount: Math.round(3440 * 12.10) },
  { date: '2026-07-13', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О957ВО32 (Менеджер Брянск)', transitPrice: 11.22, weight: 3630, price: 12.10, amount: Math.round(3630 * 12.10) },
  { date: '2026-07-13', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Р225УС32 (Менеджер Брянск)', transitPrice: 11.22, weight: 360, price: 12.10, amount: Math.round(360 * 12.10) },
  { date: '2026-07-13', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Р994ОА32 (ГлобалТрейд)', transitPrice: 11.22, weight: 4240, price: 12.10, amount: Math.round(4240 * 12.10) },
  { date: '2026-07-13', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Р253КУ32 (Менеджер Брянск)', transitPrice: 11.22, weight: 890, price: 12.10, amount: Math.round(890 * 12.10) },
  { date: '2026-07-13', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О081УК32 (ГлобалТрейд)', transitPrice: 11.22, weight: 2300, price: 12.10, amount: Math.round(2300 * 12.10) },
  { date: '2026-07-13', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'О652ХС40 (Комоза)', transitPrice: 12.19, weight: 18180, price: 13.10, amount: Math.round(18180 * 13.10) },
  { date: '2026-07-13', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'МАН О518ММ (Технопарк СМ, лог. 11 000)', transitPrice: 12.19, weight: 20340, price: 13.10, amount: Math.round(20340 * 13.10) },
  { date: '2026-07-13', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'Р253КУ32 (Менеджер Брянск)', transitPrice: 12.19, weight: 840, price: 13.10, amount: Math.round(840 * 13.10) },
  { date: '2026-07-13', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'о747мр32 (Менеджер Брянск)', transitPrice: 12.19, weight: 10480, price: 13.10, amount: Math.round(10480 * 13.10) },
  { date: '2026-07-13', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'О357РТ32 (Менеджер Брянск)', transitPrice: 12.19, weight: 520, price: 13.10, amount: Math.round(520 * 13.10) },
  { date: '2026-07-13', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'Р288КО32 (Менеджер Брянск)', transitPrice: 12.19, weight: 1710, price: 13.10, amount: Math.round(1710 * 13.10) },
  { date: '2026-07-13', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'МАН О518ММ (Максим гофратара)', transitPrice: 12.19, weight: 12500, price: 13.10, amount: Math.round(12500 * 13.10) },
  { date: '2026-07-13', supplier: 'Транзит', counterparty: 'Промсталь', fraction: 'тюк картон', vehicle: 'М605АУ32 (Орион, полигон)', transitPrice: 11.48, weight: 18029, price: 12.25, amount: Math.round(18029 * 12.25) },
  { date: '2026-07-13', supplier: 'Транзит', counterparty: 'Промсталь', fraction: 'тюк картон', vehicle: 'М605АУ32 (Орион, полигон)', transitPrice: 11.48, weight: 18636, price: 12.25, amount: Math.round(18636 * 12.25) },
  { date: '2026-07-13', supplier: 'Транзит', counterparty: 'Промсталь', fraction: 'банка жесть', vehicle: 'МАН О518ММ (Менеджер Брянск, лог. 17 200)', transitPrice: 105, weight: 5177, price: 105, amount: Math.round(5177 * 105) },
  // 14.07 из таблицы (Экобрянск→ББФ; Сергиево полигон → Промсталь; Предо тюк → ББФ)
  { date: '2026-07-14', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О957ВО32 (Менеджер Брянск)', transitPrice: 11.22, weight: 850, price: 12.10, amount: Math.round(850 * 12.10) },
  { date: '2026-07-14', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Р253КУ32 (Менеджер Брянск)', transitPrice: 11.22, weight: 1240, price: 12.10, amount: Math.round(1240 * 12.10) },
  { date: '2026-07-14', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О957ВО32 (Менеджер Брянск)', transitPrice: 11.22, weight: 940, price: 12.10, amount: Math.round(940 * 12.10) },
  { date: '2026-07-14', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Р288КО32 (Менеджер Брянск)', transitPrice: 11.22, weight: 460, price: 12.10, amount: Math.round(460 * 12.10) },
  { date: '2026-07-14', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'О357РТ32 (Менеджер Брянск)', transitPrice: 11.22, weight: 690, price: 12.10, amount: Math.round(690 * 12.10) },
  { date: '2026-07-14', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'К985АО32 (Менеджер Брянск, лог. 10 000)', transitPrice: 11.22, weight: 2620, price: 12.10, amount: Math.round(2620 * 12.10) },
  { date: '2026-07-14', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Р253КУ32 (Менеджер Брянск)', transitPrice: 11.22, weight: 1160, price: 12.10, amount: Math.round(1160 * 12.10) },
  { date: '2026-07-14', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'картон', vehicle: 'Н150ВЕ32 (Менеджер Брянск)', transitPrice: 11.22, weight: 1510, price: 12.10, amount: Math.round(1510 * 12.10) },
  { date: '2026-07-14', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'МАН О518ММ (Менеджер Брянск, лог. 18 000)', transitPrice: 12.19, weight: 10140, price: 13.10, amount: Math.round(10140 * 13.10) },
  { date: '2026-07-14', supplier: 'Транзит', counterparty: 'ББФ', fraction: 'тюк картон', vehicle: 'ДАФ О181Г (Предо, лог. 22 131)', transitPrice: 12.19, weight: 20165, price: 13.10, amount: Math.round(20165 * 13.10) },
  { date: '2026-07-14', supplier: 'Транзит', counterparty: 'Промсталь', fraction: 'тюк картон', vehicle: 'FOTON AUMAN (Сергиево-Посадский, лог. 45 000, приёмка 18 200 из 20 120)', transitPrice: 11.48, weight: 18200, price: 12.25, amount: Math.round(18200 * 12.25) },
]

function fmt(n: number, decimals = 2) {
  if (!n && n !== 0) return ''
  return n.toLocaleString('ru-RU', { minimumFractionDigits: decimals, maximumFractionDigits: decimals })
}
function today() { return new Date().toISOString().slice(0, 10) }

const emptyRow = (): Omit<PricingRow, 'id'> => ({
  buyer: '', product: FRACTIONS[0], factoryPrice: 0,
  transitPrice: 0, vatRate: 0, attention: '',
  profit: 0, expenses: 0.40, comment: '',
})

const emptyShipment = (): Omit<Shipment, 'id'> => ({
  date: today(), supplier: 'Транзит', counterparty: '', fraction: FRACTIONS[0],
  vehicle: '', transitPrice: 0, weight: 0, price: 0, amount: 0,
})

// ── inline number cell ───────────────────────────────────────
function NumCell({ value, onChange, className = '' }: {
  value: number; onChange: (v: number) => void; className?: string
}) {
  const [editing, setEditing] = useState(false)
  const [raw, setRaw] = useState('')
  const ref = useRef<HTMLInputElement>(null)

  function start() {
    setRaw(value ? String(value) : '')
    setEditing(true)
    setTimeout(() => ref.current?.select(), 0)
  }
  function commit() {
    onChange(parseFloat(raw.replace(',', '.')) || 0)
    setEditing(false)
  }

  if (editing) {
    return (
      <input ref={ref} autoFocus value={raw}
        onChange={e => setRaw(e.target.value)}
        onBlur={commit}
        onKeyDown={e => { if (e.key === 'Enter' || e.key === 'Tab') commit() }}
        className={`w-full text-right border border-blue-400 rounded px-1 py-0.5 text-sm focus:outline-none ${className}`}
      />
    )
  }
  return (
    <div onClick={start}
      className={`text-right cursor-pointer hover:bg-blue-50 rounded px-1 py-0.5 text-sm min-w-[60px] ${className}`}>
      {value ? fmt(value) : <span className="text-gray-200">0</span>}
    </div>
  )
}

// ── text cell ────────────────────────────────────────────────
function TextCell({ value, onChange, placeholder = '' }: {
  value: string; onChange: (v: string) => void; placeholder?: string
}) {
  const [editing, setEditing] = useState(false)
  const [raw, setRaw] = useState('')
  const ref = useRef<HTMLInputElement>(null)

  function start() { setRaw(value); setEditing(true); setTimeout(() => ref.current?.select(), 0) }
  function commit() { onChange(raw); setEditing(false) }

  if (editing) {
    return (
      <input ref={ref} autoFocus value={raw} placeholder={placeholder}
        onChange={e => setRaw(e.target.value)}
        onBlur={commit}
        onKeyDown={e => { if (e.key === 'Enter') commit() }}
        className="w-full border border-blue-400 rounded px-1 py-0.5 text-sm focus:outline-none"
      />
    )
  }
  return (
    <div onClick={start} className="cursor-pointer hover:bg-blue-50 rounded px-1 py-0.5 text-sm min-h-[24px]">
      {value || <span className="text-gray-200">{placeholder}</span>}
    </div>
  )
}

// ════════════════════════════════════════════════════════════
export default function OfficePage() {
  const [tab, setTab] = useState<'prices' | 'shipments' | 'report' | 'buyers' | 'suppliers'>('prices')
  const [bankTx, setBankTx] = useState<{ counterparty: string; inn: string; credit: number; debit: number; date: string; purpose: string }[]>([])
  const [reportBuyer, setReportBuyer] = useState<string | null>(null)
  // Долги из ежедневного Excel-отчёта (scripts/build_debt_xlsx.py → public/daily-report.json)
  const [dailyReport, setDailyReport] = useState<DailyReport | null>(null)
  const [rows, setRows] = useState<PricingRow[]>([])
  const [shipments, setShipments] = useState<Shipment[]>([])
  const [shipForm, setShipForm] = useState(emptyShipment())
  const [importMsg, setImportMsg] = useState<string | null>(null)
  const importRef = useRef<HTMLInputElement>(null)
  const [shipDateFrom, setShipDateFrom] = useState('')
  const [shipDateTo, setShipDateTo] = useState('')
  const [shipVehicle, setShipVehicle] = useState('')
  const [offsets, setOffsets] = useState<Offset[]>([])
  const [offsetForm, setOffsetForm] = useState<{ buyer: string; date: string; amount: number; note: string }>(
    { buyer: '', date: new Date().toISOString().slice(0, 10), amount: 0, note: '' })

  function addOffset() {
    if (!offsetForm.buyer || !offsetForm.amount || !offsetForm.date) return
    const next = [...offsets, { ...offsetForm, id: crypto.randomUUID() }]
    setOffsets(next); save(LS_OFFSETS, next)
    setOffsetForm({ ...offsetForm, amount: 0, note: '' })
  }
  function delOffset(id: string) {
    const next = offsets.filter(o => o.id !== id)
    setOffsets(next); save(LS_OFFSETS, next)
  }

  useEffect(() => {
    const params = new URLSearchParams(window.location.search)
    let pricing = load<PricingRow[]>(LS_PRICING, [])
    if (pricing.length === 0 || params.get('reset') === '1') {
      pricing = importPricingCSV(DEFAULT_PRICING_TSV)
      save(LS_PRICING, pricing)
      if (params.get('reset') === '1') {
        window.history.replaceState({}, '', '/office')
      }
    } else if (localStorage.getItem('pricing-version') !== PRICING_VERSION) {
      // При бампе версии: обновляем цены (комбинат/транзит/НДС), «Внимание» и «Прибыль» из дефолта,
      // ручные поля (расходы/комментарий) сохраняем; добавляем новые строки.
      const seed = importPricingCSV(DEFAULT_PRICING_TSV)
      const seedByKey = new Map(seed.map(d => [`${d.buyer.toLowerCase()}|${d.product.toLowerCase()}`, d]))
      pricing = pricing.map(r => {
        const d = seedByKey.get(`${r.buyer.toLowerCase()}|${r.product.toLowerCase()}`)
        return d ? { ...r, factoryPrice: d.factoryPrice, transitPrice: d.transitPrice, vatRate: d.vatRate, attention: d.attention, profit: d.profit } : r
      })
      const have = new Set(pricing.map(r => `${r.buyer.toLowerCase()}|${r.product.toLowerCase()}`))
      const missing = seed.filter(d => !have.has(`${d.buyer.toLowerCase()}|${d.product.toLowerCase()}`))
      pricing = [...pricing, ...missing]
      save(LS_PRICING, pricing)
      localStorage.setItem('pricing-version', PRICING_VERSION)
    }
    setRows(pricing)
    let shipments = load<Shipment[]>(LS_SHIPMENTS, [])
    if (shipments.length === 0 || params.get('loadShipments') === '1') {
      shipments = DEFAULT_SHIPMENTS.map(s => ({ ...s, id: crypto.randomUUID() }))
      save(LS_SHIPMENTS, shipments)
      if (params.get('loadShipments') === '1') window.history.replaceState({}, '', '/office')
    } else if (localStorage.getItem('shipments-version') !== SHIPMENTS_VERSION) {
      // Один раз при бампе версии добавляем новые отгрузки из дефолта (ручные правки сохраняются)
      const skey = (s: { date: string; counterparty: string; fraction: string; vehicle: string }) =>
        `${s.date}|${s.counterparty}|${s.fraction}|${s.vehicle}`
      const have = new Set(shipments.map(skey))
      const missing = DEFAULT_SHIPMENTS.filter(d => !have.has(skey(d))).map(s => ({ ...s, id: crypto.randomUUID() }))
      if (missing.length) { shipments = [...shipments, ...missing]; save(LS_SHIPMENTS, shipments) }
      localStorage.setItem('shipments-version', SHIPMENTS_VERSION)
    }
    setShipments(shipments)
    const tabParam = params.get('tab')
    if (tabParam && ['prices', 'shipments', 'report', 'buyers', 'suppliers'].includes(tabParam)) {
      setTab(tabParam as 'prices' | 'shipments' | 'report' | 'buyers' | 'suppliers')
    }
    setOffsets(load<Offset[]>(LS_OFFSETS, []))

    // Подтягиваем долги из ежедневного отчёта (public/daily-report.json)
    fetch('/daily-report.json', { cache: 'no-store' })
      .then(r => (r.ok ? r.json() : null))
      .then((d: DailyReport | null) => { if (d) setDailyReport(d) })
      .catch(() => {})

    // Загружаем банковские транзакции для отчёта
    fetch('/api/bank')
      .then(r => r.json())
      .then(d => {
        const dirs: Record<string, string> = (() => {
          try { return JSON.parse(localStorage.getItem('bank-directions') || '{}') } catch { return {} }
        })()
        setBankTx((d.transactions || []).map((t: { counterparty: string; counterpartyInn: string; credit: number; debit: number; id: string; date: string; purpose: string }) => ({
          counterparty: t.counterparty,
          inn: t.counterpartyInn,
          credit: t.credit,
          debit: t.debit,
          date: t.date,
          purpose: t.purpose,
        })))
      })
      .catch(() => {})
  }, [])

  // ── pricing helpers ──────────────────────────────────────
  function updateRow(id: string, patch: Partial<PricingRow>) {
    const next = rows.map(r => r.id === id ? { ...r, ...patch } : r)
    setRows(next); save(LS_PRICING, next)
  }

  function addRow() {
    const next = [...rows, { ...emptyRow(), id: crypto.randomUUID() }]
    setRows(next); save(LS_PRICING, next)
  }

  function deleteRow(id: string) {
    const next = rows.filter(r => r.id !== id)
    setRows(next); save(LS_PRICING, next)
  }

  // Пересчёт всего прайса: Цена транзита = Цена комбинат ÷ (1+НДС%) × (1−Прибыль%) − Расходы
  // Финансовая стоимость отсрочки: 36% годовых / 365 × дни отсрочки покупателя.
  // Дни берём из справочника (предоплата/нет в справочнике → 0%).
  const DEFER_ANNUAL_RATE = 36
  function deferPct(buyer: string): number {
    const b = findBuyer(buyer)
    if (!b || b.paymentDays == null) return 0
    return DEFER_ANNUAL_RATE / 365 * b.paymentDays
  }

  // Цена транзита «факт оплаты» (без стоимости отсрочки) — к ней привязаны отгрузки
  function transitFact(r: PricingRow): number {
    const base = r.factoryPrice / (1 + (r.vatRate || 0) / 100)
    return base * (1 - (r.profit || 0) / 100) - (r.expenses || 0) - parseNum(r.attention)
  }
  // Цена транзита «постоплата» = факт с вычетом стоимости отсрочки покупателя
  function transitPostpaid(r: PricingRow): number {
    return (r.transitPrice || 0) * (1 - deferPct(r.buyer) / 100)
  }

  function recalcPrices() {
    const next = rows.map(r => ({ ...r, transitPrice: Math.round(transitFact(r) * 100) / 100 }))
    setRows(next); save(LS_PRICING, next)
    setImportMsg(`Пересчитан транзит: ${next.length} строк`)
  }

  // ── shipment helpers ─────────────────────────────────────
  function setShipField<K extends keyof typeof shipForm>(k: K, v: typeof shipForm[K]) {
    setShipForm(prev => {
      const next = { ...prev, [k]: v }
      if (k === 'weight' || k === 'price') next.amount = +(next.weight * next.price).toFixed(2)
      return next
    })
  }

  function addShipment() {
    if (!shipForm.counterparty || !shipForm.weight) return
    const next = [{ ...shipForm, id: crypto.randomUUID() }, ...shipments]
    setShipments(next); save(LS_SHIPMENTS, next)
    setShipForm(emptyShipment())
  }

  function deleteShipment(id: string) {
    const next = shipments.filter(s => s.id !== id)
    setShipments(next); save(LS_SHIPMENTS, next)
  }

  const filteredShipments = shipments.filter(s => {
    if (shipDateFrom && s.date < shipDateFrom) return false
    if (shipDateTo && s.date > shipDateTo) return false
    if (shipVehicle && s.vehicle !== shipVehicle) return false
    return true
  }).sort((a, b) => b.date.localeCompare(a.date))   // новые сверху
  const vehicles = [...new Set(shipments.map(s => s.vehicle).filter(Boolean))]
  const totalWeight = filteredShipments.reduce((s, r) => s + r.weight, 0)
  const totalAmount = filteredShipments.reduce((s, r) => s + r.amount, 0)

  // Нормализация ключей: lowercase + Ё→Е + убираем дефисы/пробелы
  function normKey(s: string) { return s.toLowerCase().replace(/ё/g, 'е').replace(/[-\s]+/g, '') }

  // Карты из прайса: НДС и расходы по "контрагент|фракция"
  const vatMap: Record<string, number> = {}
  const expMap: Record<string, number> = {}
  rows.forEach(r => {
    const key = `${normKey(r.buyer)}|${normKey(r.product)}`
    if (r.vatRate > 0) vatMap[key] = r.vatRate
    if (r.expenses > 0) expMap[key] = r.expenses
  })
  function getVat(s: Shipment): number {
    const key = `${normKey(s.counterparty)}|${normKey(s.fraction)}`
    const rate = vatMap[key] ?? 0
    return rate > 0 ? s.amount * rate / (100 + rate) : 0
  }
  function getExp(s: Shipment): number {
    const key = `${normKey(s.counterparty)}|${normKey(s.fraction)}`
    return (expMap[key] ?? 0) * s.weight
  }

  // Сводка по наименованиям
  const summary = filteredShipments.reduce<Record<string, {
    counterparty: string; fraction: string; weight: number; transitSum: number; factorySum: number; vatSum: number; expSum: number
  }>>((acc, s) => {
    const key = `${s.counterparty}|${s.fraction}`
    if (!acc[key]) acc[key] = { counterparty: s.counterparty, fraction: s.fraction, weight: 0, transitSum: 0, factorySum: 0, vatSum: 0, expSum: 0 }
    acc[key].weight += s.weight
    acc[key].transitSum += s.transitPrice ? s.weight * s.transitPrice : 0
    acc[key].factorySum += s.amount
    acc[key].vatSum += getVat(s)
    acc[key].expSum += getExp(s)
    return acc
  }, {})
  const summaryRows = Object.values(summary)

  // История цен комбинат по фракции (для sparkline в таблице цен)
  const priceHistory: Record<string, number[]> = {}
  shipments.slice().sort((a, b) => a.date.localeCompare(b.date)).forEach(s => {
    if (s.price > 0) {
      if (!priceHistory[s.fraction]) priceHistory[s.fraction] = []
      priceHistory[s.fraction].push(s.price)
    }
  })

  // Данные для графика цен комбинат по дате

  function Sparkline({ values }: { values: number[] }) {
    if (values.length < 2) return <span className="text-gray-200 text-xs">—</span>
    const w = 80, h = 28, pad = 2
    const min = Math.min(...values), max = Math.max(...values)
    const range = max - min || 1
    const pts = values.map((v, i) => {
      const x = pad + (i / (values.length - 1)) * (w - pad * 2)
      const y = h - pad - ((v - min) / range) * (h - pad * 2)
      return `${x},${y}`
    }).join(' ')
    const last = values[values.length - 1]
    const trend = values.length >= 2 ? last - values[values.length - 2] : 0
    const color = trend > 0 ? '#10b981' : trend < 0 ? '#ef4444' : '#9ca3af'
    return (
      <svg width={w} height={h} className="overflow-visible">
        <polyline points={pts} fill="none" stroke={color} strokeWidth={1.5} strokeLinejoin="round" />
      </svg>
    )
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <div className="max-w-[1400px] mx-auto px-4 py-8">

        <div className="mb-6 flex items-center justify-between">
          <h1 className="text-2xl font-semibold text-gray-900">Офис</h1>
          <div className="flex gap-4">
            <Link href="/office/calendar" className="text-sm text-blue-500 hover:text-blue-700">Платёжный календарь →</Link>
            <Link href="/office/dynamics" className="text-sm text-blue-500 hover:text-blue-700">Динамика →</Link>
            <Link href="/office/price-analytics" className="text-sm text-blue-500 hover:text-blue-700">Аналитика цен →</Link>
          </div>
        </div>

        <div className="flex gap-1 bg-gray-200 rounded-xl p-1 w-fit mb-6">
          {(['prices', 'shipments', 'report', 'buyers', 'suppliers'] as const).map(t => (
            <button key={t} onClick={() => setTab(t)}
              className={`px-5 py-2 rounded-lg text-sm font-medium transition-colors
                ${tab === t ? 'bg-white text-gray-900 shadow-sm' : 'text-gray-500 hover:text-gray-700'}`}>
              {t === 'prices' ? 'Цены отгрузок' : t === 'shipments' ? 'Отгрузки' : t === 'report' ? 'Отчёт по покупателям' : t === 'buyers' ? 'Покупатели' : 'Поставщики'}
            </button>
          ))}
        </div>

        {/* ── PRICES ── */}
        {tab === 'prices' && (
          <div className="bg-white rounded-xl border border-gray-200 overflow-x-auto">
            <div className="px-4 py-2.5 border-b border-gray-100 text-sm font-medium text-gray-600">
              Прайс цен <span className="text-gray-900 font-semibold">от {PRICE_DATE}</span>
            </div>
            <table className="w-full text-sm border-collapse">
              <thead>
                <tr className="bg-gray-50 border-b border-gray-200">
                  {['Покупатель','Наименование товара','Цена комбинат,\nс НДС (тюк)','Динамика','Транзит\nфакт','Транзит\nпостоплата','Ставка\nНДС','Внимание','Прибыль','Отсрочка\n%','Расходы','Комментарий',''].map((h, i) => (
                    <th key={i} className="px-3 py-2.5 text-xs text-gray-400 font-medium uppercase tracking-wide text-left whitespace-pre-line border-r border-gray-100 last:border-0">
                      {h}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {rows.length === 0 && (
                  <tr><td colSpan={13} className="px-4 py-10 text-center text-gray-300 text-sm">Нет строк — нажмите «+ Добавить»</td></tr>
                )}
                {rows.map((r, i) => (
                  <tr key={r.id} className={`border-b border-gray-100 hover:bg-gray-50 ${i % 2 === 0 ? '' : 'bg-gray-50/40'}`}>
                    <td className="px-2 py-1 border-r border-gray-100 min-w-[140px]">
                      <TextCell value={r.buyer} onChange={v => updateRow(r.id, { buyer: v })} placeholder="Покупатель" />
                    </td>
                    <td className="px-2 py-1 border-r border-gray-100 min-w-[130px]">
                      <select value={r.product} onChange={e => updateRow(r.id, { product: e.target.value })}
                        className="w-full text-sm bg-transparent focus:outline-none cursor-pointer py-0.5">
                        {FRACTIONS.map(f => <option key={f}>{f}</option>)}
                      </select>
                    </td>
                    <td className="px-2 py-1 border-r border-gray-100 min-w-[100px]">
                      <NumCell value={r.factoryPrice} onChange={v => updateRow(r.id, { factoryPrice: v })} />
                    </td>
                    <td className="px-2 py-1 border-r border-gray-100">
                      <Sparkline values={priceHistory[r.product] || []} />
                    </td>
                    <td className="px-2 py-1 border-r border-gray-100 min-w-[90px]">
                      <NumCell value={r.transitPrice} onChange={v => updateRow(r.id, { transitPrice: v })} />
                    </td>
                    <td className="px-2 py-1 border-r border-gray-100 min-w-[90px] text-sm text-indigo-600" title="Транзит факт × (1 − Отсрочка%)">
                      {r.transitPrice ? (Math.round(transitPostpaid(r) * 100) / 100).toLocaleString('ru-RU', { minimumFractionDigits: 2, maximumFractionDigits: 2 }) : '—'}
                    </td>
                    <td className="px-2 py-1 border-r border-gray-100 min-w-[80px]">
                      <div className="flex items-center gap-0.5">
                        <NumCell value={r.vatRate} onChange={v => updateRow(r.id, { vatRate: v })} />
                        <span className="text-gray-400 text-xs">%</span>
                      </div>
                    </td>
                    <td className="px-2 py-1 border-r border-gray-100 min-w-[90px]">
                      <TextCell value={r.attention} onChange={v => updateRow(r.id, { attention: v })} />
                    </td>
                    <td className="px-2 py-1 border-r border-gray-100 min-w-[80px]">
                      <NumCell value={r.profit} onChange={v => updateRow(r.id, { profit: v })} className="text-green-600" />
                    </td>
                    <td className="px-2 py-1 border-r border-gray-100 min-w-[90px] text-xs">
                      {(() => {
                        const b = findBuyer(r.buyer)
                        if (!b) return <span className="text-gray-300">—</span>
                        if (b.paymentDays == null) return <span className="text-gray-400">предоплата</span>
                        const pct = DEFER_ANNUAL_RATE / 365 * b.paymentDays
                        return <span className="text-amber-600" title={`${DEFER_ANNUAL_RATE}% / 365 × ${b.paymentDays} дн`}>
                          {pct.toFixed(2)}% <span className="text-gray-300">({b.paymentDays}д)</span>
                        </span>
                      })()}
                    </td>
                    <td className="px-2 py-1 border-r border-gray-100 min-w-[80px]">
                      <NumCell value={r.expenses} onChange={v => updateRow(r.id, { expenses: v })} />
                    </td>
                    <td className="px-2 py-1 border-r border-gray-100 min-w-[140px]">
                      <TextCell value={r.comment} onChange={v => updateRow(r.id, { comment: v })} placeholder="Комментарий" />
                    </td>
                    <td className="px-2 py-1 text-center">
                      <button onClick={() => deleteRow(r.id)} className="text-gray-200 hover:text-red-400 text-sm transition-colors">✕</button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            <div className="px-4 py-3 border-t border-gray-100 flex items-center gap-4">
              <button onClick={addRow}
                className="text-sm text-blue-600 hover:text-blue-700 font-medium flex items-center gap-1.5">
                <span className="text-lg leading-none">+</span> Добавить строку
              </button>
              <button onClick={() => importRef.current?.click()}
                className="text-sm text-gray-500 hover:text-gray-700 font-medium flex items-center gap-1.5 border border-gray-200 rounded-lg px-3 py-1.5 hover:bg-gray-50 transition-colors">
                Импорт CSV
              </button>
              <button onClick={recalcPrices}
                className="text-sm text-white bg-gray-900 hover:bg-gray-700 font-medium rounded-lg px-3 py-1.5 transition-colors"
                title="Транзит факт = Цена комбинат ÷ (1+НДС%) × (1−Прибыль%) − Расходы. Постоплата = Транзит факт × (1−Отсрочка%)">
                Пересчитать транзит
              </button>
              <input ref={importRef} type="file" accept=".csv,.txt" className="hidden"
                onChange={e => {
                  const file = e.target.files?.[0]
                  if (!file) return
                  const reader = new FileReader()
                  reader.onload = ev => {
                    try {
                      const imported = importPricingCSV(ev.target?.result as string)
                      if (imported.length === 0) { setImportMsg('Не найдено строк для импорта'); return }
                      const next = [...rows, ...imported]
                      setRows(next); save(LS_PRICING, next)
                      setImportMsg(`Импортировано ${imported.length} строк`)
                    } catch { setImportMsg('Ошибка чтения файла') }
                  }
                  reader.readAsText(file, 'windows-1251')
                  e.target.value = ''
                }}
              />
              {importMsg && (
                <span className="text-xs text-gray-400">{importMsg}</span>
              )}
            </div>
          </div>
        )}

        {/* ── SHIPMENTS ── */}
        {tab === 'shipments' && (
          <div className="flex flex-col gap-5">
            <div className="bg-white rounded-xl border border-gray-200 p-5">
              <h2 className="text-sm font-semibold text-gray-700 mb-4">Новая отгрузка</h2>
              <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-3">
                <div>
                  <label className="text-xs text-gray-400 mb-1 block">Дата</label>
                  <input type="date" value={shipForm.date} onChange={e => setShipField('date', e.target.value)}
                    className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-400" />
                </div>
                <div>
                  <label className="text-xs text-gray-400 mb-1 block">Поставщик</label>
                  <input type="text" value={shipForm.supplier} placeholder="Поставщик"
                    onChange={e => setShipField('supplier', e.target.value)}
                    className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-400" />
                </div>
                <div>
                  <label className="text-xs text-gray-400 mb-1 block">Авто</label>
                  <input type="text" value={shipForm.vehicle} placeholder="О000АА00"
                    onChange={e => setShipField('vehicle', e.target.value)}
                    className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-400" />
                </div>
                <div>
                  <label className="text-xs text-gray-400 mb-1 block">Контрагент</label>
                  <input type="text" value={shipForm.counterparty} placeholder="Название завода"
                    onChange={e => setShipField('counterparty', e.target.value)}
                    className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-400" />
                </div>
                <div>
                  <label className="text-xs text-gray-400 mb-1 block">Наименование</label>
                  <select value={shipForm.fraction} onChange={e => setShipField('fraction', e.target.value)}
                    className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm bg-white focus:outline-none focus:ring-2 focus:ring-blue-400">
                    {FRACTIONS.map(f => <option key={f}>{f}</option>)}
                  </select>
                </div>
                <div>
                  <label className="text-xs text-gray-400 mb-1 block">Цена транзит</label>
                  <input type="number" value={shipForm.transitPrice || ''} placeholder="0"
                    onChange={e => setShipField('transitPrice', +e.target.value)}
                    className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-400" />
                </div>
                <div>
                  <label className="text-xs text-gray-400 mb-1 block">Вес, кг</label>
                  <input type="number" value={shipForm.weight || ''} placeholder="0"
                    onChange={e => setShipField('weight', +e.target.value)}
                    className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-400" />
                </div>
                <div>
                  <label className="text-xs text-gray-400 mb-1 block">Цена, ₽/кг</label>
                  <input type="number" value={shipForm.price || ''} placeholder="0"
                    onChange={e => setShipField('price', +e.target.value)}
                    className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-400" />
                </div>
              </div>
              <div className="flex items-center justify-between mt-4">
                <div className="text-sm text-gray-500">Сумма: <span className="font-semibold text-gray-900">{fmt(shipForm.amount)} ₽</span></div>
                <button onClick={addShipment}
                  className="px-5 py-2 bg-blue-600 text-white text-sm rounded-lg hover:bg-blue-700 transition-colors">
                  Добавить
                </button>
              </div>
            </div>

            {/* Сводка */}
            {summaryRows.length > 0 && (
              <div className="bg-white rounded-xl border border-gray-200 overflow-hidden">
                <div className="px-5 py-3 border-b border-gray-100 text-sm font-semibold text-gray-700">
                  Сводка за период
                </div>
                <table className="w-full text-sm">
                  <thead>
                    <tr className="bg-gray-50 text-xs text-gray-400 uppercase tracking-wide border-b border-gray-100">
                      <th className="px-5 py-2.5 text-left">Контрагент</th>
                      <th className="px-5 py-2.5 text-left">Наименование</th>
                      <th className="px-5 py-2.5 text-right">Вес, кг</th>
                      <th className="px-5 py-2.5 text-right">Куплено (транзит)</th>
                      <th className="px-5 py-2.5 text-right">Продано (комбинат)</th>
                      <th className="px-5 py-2.5 text-right">НДС</th>
                      <th className="px-5 py-2.5 text-right">Прибыль</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-gray-100">
                    {summaryRows.map(d => {
                      const profit = d.factorySum - d.transitSum - d.vatSum
                      return (
                        <tr key={`${d.counterparty}|${d.fraction}`} className="hover:bg-gray-50">
                          <td className="px-5 py-3 font-medium text-gray-800">{d.counterparty}</td>
                          <td className="px-5 py-3 text-gray-600">{d.fraction}</td>
                          <td className="px-5 py-3 text-right">{d.weight.toLocaleString('ru-RU')}</td>
                          <td className="px-5 py-3 text-right text-gray-600">{fmt(d.transitSum)}</td>
                          <td className="px-5 py-3 text-right text-gray-600">{fmt(d.factorySum)}</td>
                          <td className="px-5 py-3 text-right text-orange-500">{d.vatSum > 0 ? fmt(d.vatSum) : '—'}</td>
                          <td className={`px-5 py-3 text-right font-medium ${profit >= 0 ? 'text-green-600' : 'text-red-500'}`}>
                            {fmt(profit)}
                          </td>
                        </tr>
                      )
                    })}
                  </tbody>
                  <tfoot>
                    <tr className="bg-gray-50 border-t border-gray-200 font-semibold text-sm">
                      <td colSpan={2} className="px-5 py-3 text-gray-500">Итого</td>
                      <td className="px-5 py-3 text-right">{summaryRows.reduce((s, d) => s + d.weight, 0).toLocaleString('ru-RU')}</td>
                      <td className="px-5 py-3 text-right">{fmt(summaryRows.reduce((s, d) => s + d.transitSum, 0))}</td>
                      <td className="px-5 py-3 text-right">{fmt(summaryRows.reduce((s, d) => s + d.factorySum, 0))}</td>
                      <td className="px-5 py-3 text-right text-orange-500">{fmt(summaryRows.reduce((s, d) => s + d.vatSum, 0))}</td>
                      <td className="px-5 py-3 text-right text-green-600">
                        {fmt(summaryRows.reduce((s, d) => s + d.factorySum - d.transitSum - d.vatSum, 0))}
                      </td>
                    </tr>
                  </tfoot>
                </table>
              </div>
            )}


            <div className="flex gap-3 items-center flex-wrap">
              <div className="flex items-center gap-2 bg-white border border-gray-200 rounded-xl px-4 py-2">
                <span className="text-xs text-gray-400">Период:</span>
                <input type="date" value={shipDateFrom} onChange={e => setShipDateFrom(e.target.value)}
                  className="border border-gray-200 rounded-lg px-2 py-1 text-xs focus:outline-none focus:ring-2 focus:ring-blue-400" />
                <span className="text-gray-300 text-xs">—</span>
                <input type="date" value={shipDateTo} onChange={e => setShipDateTo(e.target.value)}
                  className="border border-gray-200 rounded-lg px-2 py-1 text-xs focus:outline-none focus:ring-2 focus:ring-blue-400" />
                {(shipDateFrom || shipDateTo) && (
                  <button onClick={() => { setShipDateFrom(''); setShipDateTo('') }}
                    className="text-gray-300 hover:text-gray-500 text-sm">✕</button>
                )}
              </div>
              <select value={shipVehicle} onChange={e => setShipVehicle(e.target.value)}
                className="bg-white border border-gray-200 rounded-xl px-4 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-400">
                <option value="">Все авто</option>
                {vehicles.map(v => <option key={v} value={v}>{v}</option>)}
              </select>
            </div>

            <div className="bg-white rounded-xl border border-gray-200 overflow-hidden">
              <table className="w-full text-sm">
                <thead>
                  <tr className="bg-gray-50 text-xs text-gray-400 uppercase tracking-wide border-b border-gray-100">
                    <th className="px-4 py-3 text-left w-24">Дата</th>
                    <th className="px-4 py-3 text-left">Авто</th>
                    <th className="px-4 py-3 text-left">Контрагент</th>
                    <th className="px-4 py-3 text-left">Наименование</th>
                    <th className="px-4 py-3 text-left">Поставщик</th>
                    <th className="px-4 py-3 text-right">Вес, кг</th>
                    <th className="px-4 py-3 text-right">Цена транзит</th>
                    <th className="px-4 py-3 text-right">Сумма транзит</th>
                    <th className="px-4 py-3 text-right">Цена комбинат</th>
                    <th className="px-4 py-3 text-right">Сумма комбината</th>
                    <th className="px-4 py-3 text-right">НДС</th>
                    <th className="px-4 py-3 text-right">Прибыль</th>
                    <th className="px-4 py-3 w-8" />
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-100">
                  {shipments.length === 0 && (
                    <tr><td colSpan={12} className="px-4 py-10 text-center text-gray-300">Нет отгрузок</td></tr>
                  )}
                  {filteredShipments.map(s => (
                    <tr key={s.id} className="hover:bg-gray-50">
                      <td className="px-4 py-3 text-gray-500">{s.date.split('-').reverse().join('.')}</td>
                      <td className="px-4 py-3 text-gray-500 font-mono text-xs">{s.vehicle || '—'}</td>
                      <td className="px-4 py-3 font-medium text-gray-800">{s.counterparty}</td>
                      <td className="px-4 py-3 text-gray-600">{s.fraction}</td>
                      <td className="px-4 py-3 text-gray-600">{s.supplier || '—'}</td>
                      <td className="px-4 py-3 text-right">{s.weight.toLocaleString('ru-RU')}</td>
                      <td className="px-4 py-3 text-right text-gray-500">{s.transitPrice || '—'}</td>
                      <td className="px-4 py-3 text-right text-gray-700">{s.transitPrice ? fmt(s.weight * s.transitPrice) : '—'}</td>
                      <td className="px-4 py-3 text-right text-gray-500">{s.price}</td>
                      <td className="px-4 py-3 text-right font-medium">{fmt(s.amount)}</td>
                      <td className="px-4 py-3 text-right text-orange-500">
                        {getVat(s) > 0 ? fmt(getVat(s)) : '—'}
                      </td>
                      <td className="px-4 py-3 text-right font-medium text-green-600">
                        {s.transitPrice ? fmt(s.amount - s.weight * s.transitPrice - getVat(s)) : '—'}
                      </td>
                      <td className="px-4 py-3 text-center">
                        <button onClick={() => deleteShipment(s.id)} className="text-gray-200 hover:text-red-400">✕</button>
                      </td>
                    </tr>
                  ))}
                </tbody>
                {shipments.length > 0 && (
                  <tfoot>
                    <tr className="bg-gray-50 border-t border-gray-200 font-semibold">
                      <td colSpan={8} className="px-4 py-3 text-gray-500 text-sm">Итого</td>
                      <td className="px-4 py-3 text-right text-sm">{totalWeight.toLocaleString('ru-RU')} кг</td>
                      <td />
                      <td className="px-4 py-3 text-right text-sm">{fmt(totalAmount)}</td>
                      <td className="px-4 py-3 text-right text-sm text-orange-500">{fmt(filteredShipments.reduce((s, r) => s + getVat(r), 0))}</td>
                      <td />
                    </tr>
                  </tfoot>
                )}
              </table>
            </div>
          </div>
        )}

        {tab === 'report' && (() => {
          function parseLocal(dateStr: string): Date {
            const [y, m, d] = dateStr.split('-').map(Number)
            return new Date(y, m - 1, d)
          }
          function toLocalISO(d: Date): string {
            const y = d.getFullYear(), m = String(d.getMonth() + 1).padStart(2, '0'), day = String(d.getDate()).padStart(2, '0')
            return `${y}-${m}-${day}`
          }
          // Возвращает дату понедельника недели для заданной даты
          function weekMonday(dateStr: string): string {
            const d = parseLocal(dateStr)
            const dow = d.getDay() === 0 ? 6 : d.getDay() - 1 // 0=пн
            d.setDate(d.getDate() - dow)
            return toLocalISO(d)
          }
          // Ближайшая среда >= воскресенье недели + debtDays
          function paymentWednesday(weekMon: string, debtDays: number): string {
            const d = parseLocal(weekMon)
            d.setDate(d.getDate() + 6 + debtDays) // воскресенье + отсрочка
            // найти ближайшую среду: JS 3 = среда
            const dow = d.getDay() // 0=вс,1=пн,2=вт,3=ср,4=чт,5=пт,6=сб
            const daysToWed = dow <= 3 ? 3 - dow : 10 - dow
            d.setDate(d.getDate() + daysToWed)
            return toLocalISO(d)
          }

          // Группировка отгрузок по контрагенту
          const shipByBuyer: Record<string, number> = {}
          const shipRowsByBuyer: Record<string, Shipment[]> = {}
          for (const s of shipments) {
            shipByBuyer[s.counterparty] = (shipByBuyer[s.counterparty] || 0) + s.amount
            shipRowsByBuyer[s.counterparty] = [...(shipRowsByBuyer[s.counterparty] || []), s]
          }
          const buyers = Object.keys(shipByBuyer)

          // Справочный покупатель и его ИНН для каждого контрагента-отгрузки
          const buyerInn: Record<string, string> = {}
          const buyerRegInn: Record<string, string> = {}   // имя-отгрузки -> ИНН справочника
          for (const b of buyers) {
            const dir = findBuyer(b)
            if (dir?.inn) { buyerInn[b] = dir.inn; buyerRegInn[b] = dir.inn }
          }

          // Поступления из банка по покупателю (только с 25.05.2026).
          // Матчинг: ИНН первичен (на весь справочник BUYERS), название — запасной.
          // Покупатели, у кого есть только поступление (без отгрузки), тоже попадают в отчёт.
          const REPORT_DATE_FROM = '2026-05-25'
          const bankByBuyer: Record<string, number> = {}
          const bankRowsByBuyer: Record<string, typeof bankTx> = {}
          const extraBuyers = new Set<string>()   // покупатели только с поступлением
          for (const tx of bankTx) {
            if (tx.date < REPORT_DATE_FROM) continue
            if (tx.credit <= 0) continue
            let key: string | null = null
            // 1) по ИНН на весь справочник — самый надёжный
            const regByInn = tx.inn ? BUYERS.find(b => b.inn && b.inn === tx.inn) : undefined
            if (regByInn) {
              // привязать к строке-отгрузке того же покупателя, иначе — отдельная строка
              key = buyers.find(b => buyerRegInn[b] === regByInn.inn) || regByInn.name
            } else {
              // 2) по названию среди отгрузок
              const txNorm = normKey(tx.counterparty)
              key = buyers.find(b => { const bn = normKey(b); return bn === txNorm || txNorm.includes(bn) || bn.includes(txNorm) }) || null
              // 3) по названию в справочнике (покупатель только с поступлением)
              if (!key) { const reg = findBuyer(tx.counterparty); if (reg) key = reg.name }
            }
            if (key) {
              if (!buyers.includes(key)) extraBuyers.add(key)
              bankByBuyer[key] = (bankByBuyer[key] || 0) + tx.credit
              bankRowsByBuyer[key] = [...(bankRowsByBuyer[key] || []), tx]
            }
          }

          // Взаимозачёты по покупателю (отдельный вид закрытия долга, без банка)
          const offsetByBuyer: Record<string, number> = {}
          const offsetRowsByBuyer: Record<string, Offset[]> = {}
          for (const o of offsets) {
            offsetByBuyer[o.buyer] = (offsetByBuyer[o.buyer] || 0) + o.amount
            offsetRowsByBuyer[o.buyer] = [...(offsetRowsByBuyer[o.buyer] || []), o]
          }

          const allBuyers = [...new Set([...buyers, ...extraBuyers, ...Object.keys(offsetByBuyer)])].sort()
          const totShip = allBuyers.reduce((s, b) => s + (shipByBuyer[b] || 0), 0)
          const totBank = allBuyers.reduce((s, b) => s + (bankByBuyer[b] || 0), 0)
          const totOffset = allBuyers.reduce((s, b) => s + (offsetByBuyer[b] || 0), 0)

          const fmtDate = (iso: string) => { const [y,m,d] = iso.split('-'); return `${d}.${m}.${y}` }

          const money = (n: number) => Math.round(n).toLocaleString('ru-RU') + ' ₽'
          // Выравнивание сальдо по ежедневному отчёту: долг берём из daily-report.json
          const reportDebt: Record<string, number> = {}
          if (dailyReport) for (const a of dailyReport.active) reportDebt[normKey(a.buyer)] = a.debt
          const reportSaldo = (buyer: string): number | null => {
            if (!dailyReport) return null
            let nk = normKey(buyer)
            if (nk === normKey('Экобрянск')) nk = normKey('ББФ')   // отгрузки Экобрянска идут в долг ББФ
            return nk in reportDebt ? reportDebt[nk] : null
          }
          const alignedSaldo = (buyer: string) => {
            const rep = reportSaldo(buyer)
            return rep !== null ? rep : (shipByBuyer[buyer] || 0) - (bankByBuyer[buyer] || 0) - (offsetByBuyer[buyer] || 0)
          }
          const totAligned = allBuyers.reduce((s, b) => s + alignedSaldo(b), 0)
          return (
            <div className="flex flex-col gap-4">
              {/* Долги, подтянутые из ежедневного Excel-отчёта (единый источник правды) */}
              {dailyReport && (
                <div className="rounded-xl border border-emerald-200 bg-emerald-50/40 p-4">
                  <div className="flex items-baseline justify-between mb-3">
                    <div className="text-sm font-semibold text-emerald-800">
                      Долги из ежедневного отчёта · на утро {dailyReport.dateRu}
                    </div>
                    <div className="text-xs text-gray-400">источник: Ежедневный отчёт по покупателям</div>
                  </div>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <div>
                      <div className="text-xs uppercase tracking-wide text-gray-400 mb-1">Активные долги</div>
                      <table className="w-full text-sm">
                        <tbody className="divide-y divide-emerald-100">
                          {dailyReport.active.map(a => (
                            <tr key={a.buyer}>
                              <td className="py-1.5 text-gray-700">{a.buyer}</td>
                              <td className="py-1.5 text-right font-medium text-gray-900">{money(a.debt)}</td>
                            </tr>
                          ))}
                          <tr className="border-t-2 border-emerald-300">
                            <td className="py-1.5 font-semibold text-emerald-800">Итого активные</td>
                            <td className="py-1.5 text-right font-bold text-emerald-800">{money(dailyReport.totals.active)}</td>
                          </tr>
                        </tbody>
                      </table>
                    </div>
                    <div className="flex flex-col gap-3">
                      <div>
                        <div className="text-xs uppercase tracking-wide text-gray-400 mb-1">Сомнительная</div>
                        {dailyReport.doubtful.map(a => (
                          <div key={a.buyer} className="flex justify-between text-sm py-0.5">
                            <span className="text-gray-600">{a.buyer}</span><span className="text-gray-800">{money(a.debt)}</span>
                          </div>
                        ))}
                      </div>
                      <div className="rounded-lg bg-white border border-gray-200 p-3 text-sm">
                        <div className="flex justify-between py-0.5"><span className="text-gray-500">Активные</span><span>{money(dailyReport.totals.active)}</span></div>
                        <div className="flex justify-between py-0.5"><span className="text-gray-500">Сомнительная</span><span>{money(dailyReport.totals.doubtful)}</span></div>
                        <div className="flex justify-between py-0.5"><span className="text-gray-500">Логистика</span><span>{money(dailyReport.totals.logistics)}</span></div>
                        <div className="flex justify-between py-1 border-t mt-1 font-semibold"><span>ВСЕГО дебиторка</span><span>{money(dailyReport.totals.receivables)}</span></div>
                        <div className="flex justify-between py-0.5"><span className="text-gray-500">Авансы подразделений</span><span>{money(dailyReport.totals.advances)}</span></div>
                        <div className="flex justify-between py-1 border-t mt-1 font-bold text-emerald-800"><span>ОБЩАЯ СУММА</span><span>{money(dailyReport.totals.grand)}</span></div>
                      </div>
                    </div>
                  </div>
                </div>
              )}
              <div className="overflow-x-auto rounded-xl border border-gray-200">
                <div className="px-4 pt-3 text-xs text-gray-400">Расчёт по приложению (отгрузка − поступление − взаимозачёт):</div>
                <table className="w-full text-sm">
                  <thead>
                    <tr className="bg-gray-50 text-gray-500 text-xs uppercase tracking-wide">
                      <th className="px-4 py-3 text-left">Покупатель</th>
                      <th className="px-4 py-3 text-left">Срок оплаты</th>
                      <th className="px-4 py-3 text-right">Отгрузка</th>
                      <th className="px-4 py-3 text-right">Поступление</th>
                      <th className="px-4 py-3 text-right">Взаимозачёт</th>
                      <th className="px-4 py-3 text-right">Сальдо</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-gray-100">
                    {allBuyers.map(buyer => {
                      const ship = shipByBuyer[buyer] || 0
                      const bank = bankByBuyer[buyer] || 0
                      const offset = offsetByBuyer[buyer] || 0
                      const rep = reportSaldo(buyer)
                      const saldo = rep !== null ? rep : ship - bank - offset
                      const isOpen = reportBuyer === buyer
                      return <Fragment key={buyer}>
                        <tr
                          className="hover:bg-blue-50 cursor-pointer transition-colors"
                          onClick={() => setReportBuyer(isOpen ? null : buyer)}>
                          <td className="px-4 py-3 font-medium text-blue-700 flex items-center gap-1">
                            <span className="text-xs text-gray-400">{isOpen ? '▼' : '▶'}</span> {buyer}
                          </td>
                          <td className="px-4 py-3 text-sm text-gray-500">
                            {(() => { const b = findBuyer(buyer); return b ? formatPaymentTerm(b) : '—' })()}
                          </td>
                          <td className="px-4 py-3 text-right text-gray-700">{fmt(ship)}</td>
                          <td className="px-4 py-3 text-right text-green-600">{bank ? fmt(bank) : '—'}</td>
                          <td className="px-4 py-3 text-right text-purple-600">{offset ? fmt(offset) : '—'}</td>
                          <td className={`px-4 py-3 text-right font-semibold ${saldo > 0 ? 'text-red-500' : saldo < 0 ? 'text-green-600' : 'text-gray-400'}`}
                            title={rep !== null ? 'сальдо из ежедневного отчёта' : 'расчёт приложения'}>
                            {fmt(Math.abs(saldo))}{saldo > 0 ? ' ▲' : saldo < 0 ? ' ▼' : ''}{rep !== null ? ' •' : ''}
                          </td>
                        </tr>
                        {isOpen && (
                          <tr>
                            <td colSpan={6} className="bg-gray-50 px-6 pb-4 pt-2">
                              <div className="grid grid-cols-2 gap-6">
                                <div>
                                  <div className="text-xs font-semibold text-gray-500 uppercase tracking-wide mb-2">Отгрузки</div>
                                  <table className="w-full text-xs">
                                    <thead>
                                      <tr className="text-gray-400">
                                        <th className="text-left py-1">Дата</th>
                                        <th className="text-left py-1">Фракция</th>
                                        <th className="text-right py-1">Сумма</th>
                                      </tr>
                                    </thead>
                                    <tbody className="divide-y divide-gray-100">
                                      {(shipRowsByBuyer[buyer] || []).sort((a,b) => b.date.localeCompare(a.date)).map(s => (
                                        <tr key={s.id}>
                                          <td className="py-1 text-gray-500 whitespace-nowrap">{fmtDate(s.date)}</td>
                                          <td className="py-1 text-gray-700 px-2">{s.fraction}</td>
                                          <td className="py-1 text-right text-gray-800 font-medium">{fmt(s.amount)}</td>
                                        </tr>
                                      ))}
                                    </tbody>
                                  </table>
                                </div>
                                <div>
                                  <div className="text-xs font-semibold text-gray-500 uppercase tracking-wide mb-2">Поступления</div>
                                  {(bankRowsByBuyer[buyer] || []).length === 0
                                    ? <p className="text-xs text-gray-400">Поступлений не найдено</p>
                                    : (
                                      <table className="w-full text-xs">
                                        <thead>
                                          <tr className="text-gray-400">
                                            <th className="text-left py-1">Дата</th>
                                            <th className="text-left py-1 px-2">Назначение</th>
                                            <th className="text-right py-1">Сумма</th>
                                          </tr>
                                        </thead>
                                        <tbody className="divide-y divide-gray-100">
                                          {(bankRowsByBuyer[buyer] || []).sort((a,b) => b.date.localeCompare(a.date)).map((tx, i) => (
                                            <tr key={i}>
                                              <td className="py-1 text-gray-500 whitespace-nowrap">{fmtDate(tx.date)}</td>
                                              <td className="py-1 text-gray-600 px-2 max-w-xs truncate" title={tx.purpose}>{tx.purpose || '—'}</td>
                                              <td className="py-1 text-right text-green-700 font-medium">{fmt(tx.credit)}</td>
                                            </tr>
                                          ))}
                                        </tbody>
                                      </table>
                                    )
                                  }
                                </div>
                              </div>

                              {(offsetRowsByBuyer[buyer] || []).length > 0 && (
                                <div className="mt-4 border-t border-gray-200 pt-3">
                                  <div className="text-xs font-semibold text-purple-500 uppercase tracking-wide mb-2">Взаимозачёты</div>
                                  <table className="w-full text-xs"><tbody className="divide-y divide-gray-100">
                                    {(offsetRowsByBuyer[buyer] || []).slice().sort((a, b) => b.date.localeCompare(a.date)).map(o => (
                                      <tr key={o.id}>
                                        <td className="py-1 text-gray-500 whitespace-nowrap">{fmtDate(o.date)}</td>
                                        <td className="py-1 text-gray-600 px-2">{o.note || '—'}</td>
                                        <td className="py-1 text-right text-purple-700 font-medium">{fmt(o.amount)}</td>
                                        <td className="py-1 text-right w-6"><button onClick={() => delOffset(o.id)} className="text-gray-200 hover:text-red-400">✕</button></td>
                                      </tr>
                                    ))}
                                  </tbody></table>
                                </div>
                              )}

                              {/* График оплат по неделям — для всех покупателей с отсрочкой из справочника */}
                              {(() => {
                                const buyerData = findBuyer(buyer)
                                if (!buyerData || buyerData.paymentDays === null) return null
                                const debtDays = buyerData.paymentDays
                                const weekMap: Record<string, { mon: string; rows: Shipment[] }> = {}
                                for (const s of (shipRowsByBuyer[buyer] || [])) {
                                  const mon = weekMonday(s.date)
                                  if (!weekMap[mon]) weekMap[mon] = { mon, rows: [] }
                                  weekMap[mon].rows.push(s)
                                }
                                const weeks = Object.values(weekMap).sort((a, b) => a.mon.localeCompare(b.mon))
                                const today = new Date().toISOString().slice(0, 10)
                                return (
                                  <div className="mt-4 border-t border-gray-200 pt-4">
                                    <div className="text-xs font-semibold text-gray-500 uppercase tracking-wide mb-2">
                                      График оплат (отсрочка {debtDays} {buyerData.paymentDayType === 'bank' ? 'банк.дн.' : 'кал.дн.'} · каждая среда)
                                    </div>
                                    <table className="w-full text-xs">
                                      <thead>
                                        <tr className="text-gray-400">
                                          <th className="text-left py-1">Период (пн–вс)</th>
                                          <th className="text-right py-1">Сумма отгрузки</th>
                                          <th className="text-left py-1 px-4">Дата оплаты</th>
                                          <th className="text-left py-1">Статус</th>
                                        </tr>
                                      </thead>
                                      <tbody className="divide-y divide-gray-100">
                                        {weeks.map(w => {
                                          const sun = new Date(w.mon); sun.setDate(sun.getDate() + 6)
                                          const sunStr = sun.toISOString().slice(0, 10)
                                          const payDate = paymentWednesday(w.mon, debtDays)
                                          const weekAmount = w.rows.reduce((s, r) => s + r.amount, 0)
                                          const paid = (bankRowsByBuyer[buyer] || []).some(tx => tx.date === payDate)
                                          const overdue = payDate < today && !paid
                                          return (
                                            <tr key={w.mon}>
                                              <td className="py-1 text-gray-500 whitespace-nowrap">{fmtDate(w.mon)} — {fmtDate(sunStr)}</td>
                                              <td className="py-1 text-right text-gray-800 font-medium">{fmt(weekAmount)}</td>
                                              <td className="py-1 px-4 text-gray-700 whitespace-nowrap font-medium">{fmtDate(payDate)}</td>
                                              <td className="py-1">
                                                {paid
                                                  ? <span className="text-green-600 font-medium">✓ Оплачено</span>
                                                  : overdue
                                                  ? <span className="text-red-500 font-medium">Просрочено</span>
                                                  : <span className="text-amber-500">Ожидается</span>}
                                              </td>
                                            </tr>
                                          )
                                        })}
                                      </tbody>
                                    </table>
                                  </div>
                                )
                              })()}
                            </td>
                          </tr>
                        )}
                      </Fragment>
                    })}
                  </tbody>
                  <tfoot>
                    <tr className="bg-gray-50 font-semibold text-sm border-t border-gray-200">
                      <td className="px-4 py-3 text-gray-500">Итого</td>
                      <td className="px-4 py-3"></td>
                      <td className="px-4 py-3 text-right text-gray-800">{fmt(totShip)}</td>
                      <td className="px-4 py-3 text-right text-green-700">{fmt(totBank)}</td>
                      <td className="px-4 py-3 text-right text-purple-700">{totOffset ? fmt(totOffset) : '—'}</td>
                      <td className={`px-4 py-3 text-right ${totAligned > 0 ? 'text-red-600' : 'text-green-700'}`}
                        title={dailyReport ? 'выровнено по ежедневному отчёту' : 'расчёт приложения'}>{fmt(Math.abs(totAligned))}{totAligned > 0 ? ' ▲' : ' ▼'}</td>
                    </tr>
                  </tfoot>
                </table>
              </div>

              {/* Добавить взаимозачёт */}
              <div className="bg-white rounded-xl border border-gray-200 p-4">
                <div className="text-sm font-semibold text-gray-700 mb-3">Добавить взаимозачёт</div>
                <div className="flex items-end gap-3 flex-wrap">
                  <div>
                    <label className="text-xs text-gray-400 block mb-1">Покупатель</label>
                    <input list="offset-buyers" value={offsetForm.buyer} placeholder="Покупатель"
                      onChange={e => setOffsetForm({ ...offsetForm, buyer: e.target.value })}
                      className="border border-gray-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-400" />
                    <datalist id="offset-buyers">{allBuyers.map(b => <option key={b} value={b} />)}</datalist>
                  </div>
                  <div>
                    <label className="text-xs text-gray-400 block mb-1">Дата</label>
                    <input type="date" value={offsetForm.date} onChange={e => setOffsetForm({ ...offsetForm, date: e.target.value })}
                      className="border border-gray-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-400" />
                  </div>
                  <div>
                    <label className="text-xs text-gray-400 block mb-1">Сумма, ₽</label>
                    <input type="number" value={offsetForm.amount || ''} placeholder="0" onChange={e => setOffsetForm({ ...offsetForm, amount: +e.target.value })}
                      className="w-32 border border-gray-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-400" />
                  </div>
                  <div className="flex-1 min-w-[160px]">
                    <label className="text-xs text-gray-400 block mb-1">Примечание</label>
                    <input type="text" value={offsetForm.note} placeholder="основание взаимозачёта"
                      onChange={e => setOffsetForm({ ...offsetForm, note: e.target.value })}
                      className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-400" />
                  </div>
                  <button onClick={addOffset} className="px-5 py-2 bg-purple-600 text-white text-sm rounded-lg hover:bg-purple-700 transition-colors">Добавить</button>
                </div>
              </div>
            </div>
          )
        })()}

        {/* ── BUYERS DIRECTORY ── */}
        {tab === 'buyers' && (
          <div className="bg-white rounded-xl border border-gray-200 overflow-x-auto">
            <table className="w-full text-sm border-collapse">
              <thead>
                <tr className="bg-gray-50 border-b border-gray-200">
                  {['Название компании', 'ИНН', 'Срок оплаты'].map((h, i) => (
                    <th key={i} className="px-4 py-2.5 text-xs text-gray-400 font-medium uppercase tracking-wide text-left border-r border-gray-100 last:border-0">
                      {h}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {BUYERS.map(b => (
                  <tr key={b.inn + b.name} className="hover:bg-gray-50 transition-colors">
                    <td className="px-4 py-2.5 font-medium text-gray-800">{b.name}</td>
                    <td className="px-4 py-2.5 text-gray-500 font-mono text-xs">{b.inn || '—'}</td>
                    <td className="px-4 py-2.5">
                      {b.paymentDays === null
                        ? <span className="inline-block px-2 py-0.5 rounded-full bg-blue-50 text-blue-700 text-xs font-medium">Предоплата</span>
                        : <span className="inline-block px-2 py-0.5 rounded-full bg-amber-50 text-amber-700 text-xs font-medium">
                            {b.paymentDays} {b.paymentDayType === 'bank' ? 'банк.дн.' : 'кал.дн.'}
                          </span>
                      }
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {/* ── SUPPLIERS DIRECTORY ── */}
        {tab === 'suppliers' && (
          <div className="bg-white rounded-xl border border-gray-200 overflow-x-auto">
            <table className="w-full text-sm border-collapse">
              <thead>
                <tr className="bg-gray-50 border-b border-gray-200">
                  {['Название компании', 'Контакт', 'Что продаёт', 'Оплата', 'Телефон'].map((h, i) => (
                    <th key={i} className="px-4 py-2.5 text-xs text-gray-400 font-medium uppercase tracking-wide text-left border-r border-gray-100 last:border-0">
                      {h}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {SUPPLIERS.map(s => (
                  <tr key={s.name} className="hover:bg-gray-50 transition-colors">
                    <td className="px-4 py-2.5 font-medium text-gray-800">{s.name}</td>
                    <td className="px-4 py-2.5 text-gray-600">{s.contact || '—'}</td>
                    <td className="px-4 py-2.5 text-gray-500 text-xs">
                      {s.sells
                        ? <span className="flex flex-wrap gap-1">
                            {s.sells.split('/').map(part => (
                              <span key={part} className="inline-block px-1.5 py-0.5 rounded bg-gray-100 text-gray-600">{part}</span>
                            ))}
                          </span>
                        : '—'}
                    </td>
                    <td className="px-4 py-2.5">
                      {(() => {
                        const cls = s.payment === 'cash' ? 'bg-green-50 text-green-700'
                          : s.payment === 'bank' ? 'bg-blue-50 text-blue-700'
                          : 'bg-purple-50 text-purple-700'
                        return <span className={`inline-block px-2 py-0.5 rounded-full text-xs font-medium ${cls}`}>{formatPayment(s.payment)}</span>
                      })()}
                    </td>
                    <td className="px-4 py-2.5 text-gray-600 font-mono text-xs whitespace-nowrap">
                      {s.phone
                        ? <a href={`tel:+7${s.phone.replace(/\D/g, '').slice(1)}`} className="hover:text-blue-600">{formatPhone(s.phone)}</a>
                        : '—'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  )
}

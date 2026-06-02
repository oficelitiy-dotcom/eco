'use client'

import { useEffect, useRef, useState } from 'react'
import Link from 'next/link'
import { FRACTIONS, PricingRow, Shipment } from '@/lib/office-config'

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

const DEFAULT_PRICING_TSV = `ББФ\tтюк картон\t11,6\t10,67\t\t0,12\t3,50%\t0,40
ББФ\tкартон\t10,60\t9,71\t\t0,12\t3,50%\t0,40
Промсталь\tтюк картон\t10,90\t10,17\t\t0,10\t3,00%\t0,40
Промсталь\tкартон\t0,00\t-0,50\t\t0,10\t3,00%\t0,40
ОБК\tтюк картон\t13,50\t12,63\t\t0,00\t3,50%\t0,40
ОБК\tкартон\t0,00\t-0,40\t\t0,00\t3,50%\t0,40
ТД Бумкард\tархив\t19,00\t17,94\t\t0,00\t3,50%\t0,40
РРКЦ\tархив\t20,00\t18,90\t\t0,00\t3,50%\t0,40
Кастор-К\tархив\t18,50\t17,45\t\t0,00\t3,50%\t0,40
Кастор-К\tкнига\t13,00\t12,15\t\t0,00\t3,50%\t0,40
Экотрейдресурс\tкнига\t14,50\t13,59\t\t0,00\t3,50%\t0,40
Софтекс\tкнига\t13,50\t12,63\t\t0,00\t3,50%\t0,40
Техинвест\tСтрейч\t30,00\t23,33\t22,00%\t0,00\t3,50%\t0,40
Техинвест\tПвд\t42,00\t32,82\t22,00%\t0,00\t3,50%\t0,40
Техинвест\tПвд цвет\t24,00\t18,58\t22,00%\t0,00\t3,50%\t0,40
Техинвест\tСтрейч цвет\t24,00\t18,58\t22,00%\t0,00\t3,50%\t0,40
ИП Фиалкаускас\tСтрейч\t32,00\t24,91\t22,00%\t0,00\t3,50%\t0,40
ИП Фиалкаускас\tПвд\t35,00\t27,28\t22,00%\t0,00\t3,50%\t0,40
ИП Фиалкаускас\tПвд цвет\t27,00\t20,96\t22,00%\t0,00\t3,50%\t0,40
ИП Фиалкаускас\tСтрейч цвет\t27,00\t20,96\t22,00%\t0,00\t3,50%\t0,40
Россош Экопласт\tСтрейч\t29,00\t22,54\t22,00%\t0,00\t3,50%\t0,40
Россош Экопласт\tПвд\t42,00\t32,82\t22,00%\t0,00\t3,50%\t0,40
Россош Экопласт\tбиг бег 2\t33,00\t25,70\t22,00%\t0,00\t3,50%\t0,40
Минеральные воды\tСтрейч\t33,00\t25,70\t22,00%\t0,00\t3,50%\t0,40
Минеральные воды\tПвд\t38,00\t29,66\t22,00%\t0,00\t3,50%\t0,40
Минеральные воды\tПвд цвет\t20,00\t15,42\t22,00%\t0,00\t3,50%\t0,40
Минеральные воды\tСтрейч цвет\t20,00\t15,42\t22,00%\t0,00\t3,50%\t0,40
Рустара\tбиг бег 2\t38,00\t29,66\t22,00%\t0,00\t3,50%\t0,40
Рустара\tбиг бег 4\t28,00\t21,75\t22,00%\t0,00\t3,50%\t0,40
ИП Зарубин\tбиг бег 2\t30,00\t28,55\t0,00%\t0,00\t3,50%\t0,40
Федор Мценск\tбиг бег 4\t12,00\t11,60\t0,00%\t0,00\t0,00%\t0,40
Технопласт\tпп ящик\t12,00\t9,09\t22,00%\t0,00\t3,50%\t0,40
Идеалпласт\tпп ящик\t13,00\t9,88\t22,00%\t0,00\t3,50%\t0,40
ДПЛ-Полимер\tканистра\t35,00\t27,28\t22,00%\t0,00\t3,50%\t0,40
ДПЛ-Полимер\tканистра хим\t32,00\t24,91\t22,00%\t0,00\t3,50%\t0,40
ЭкоЛайнВторпласт\tканистра\t35,00\t27,28\t22,00%\t0,00\t3,50%\t0,40
Полимерлист\tПНД труба\t58,00\t45,48\t22,00%\t\t3,50%\t0,40
Создатель\tпп ящик\t25,00\t19,37\t22,00%\t\t3,50%\t0,40`

const DEFAULT_SHIPMENTS: Omit<Shipment, 'id'>[] = [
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
  const [tab, setTab] = useState<'prices' | 'shipments' | 'report'>('prices')
  const [bankTx, setBankTx] = useState<{ counterparty: string; credit: number; debit: number; date: string; purpose: string }[]>([])
  const [reportBuyer, setReportBuyer] = useState<string | null>(null)
  const [rows, setRows] = useState<PricingRow[]>([])
  const [shipments, setShipments] = useState<Shipment[]>([])
  const [shipForm, setShipForm] = useState(emptyShipment())
  const [importMsg, setImportMsg] = useState<string | null>(null)
  const importRef = useRef<HTMLInputElement>(null)
  const [shipDateFrom, setShipDateFrom] = useState('')
  const [shipDateTo, setShipDateTo] = useState('')
  const [shipVehicle, setShipVehicle] = useState('')

  useEffect(() => {
    const params = new URLSearchParams(window.location.search)
    let pricing = load<PricingRow[]>(LS_PRICING, [])
    if (pricing.length === 0 || params.get('reset') === '1') {
      pricing = importPricingCSV(DEFAULT_PRICING_TSV)
      save(LS_PRICING, pricing)
      if (params.get('reset') === '1') {
        window.history.replaceState({}, '', '/office')
      }
    }
    setRows(pricing)
    let shipments = load<Shipment[]>(LS_SHIPMENTS, [])
    if (shipments.length === 0 || params.get('loadShipments') === '1') {
      shipments = DEFAULT_SHIPMENTS.map(s => ({ ...s, id: crypto.randomUUID() }))
      save(LS_SHIPMENTS, shipments)
      if (params.get('loadShipments') === '1') window.history.replaceState({}, '', '/office')
    }
    setShipments(shipments)

    // Загружаем банковские транзакции для отчёта
    fetch('/api/bank')
      .then(r => r.json())
      .then(d => {
        const dirs: Record<string, string> = (() => {
          try { return JSON.parse(localStorage.getItem('bank-directions') || '{}') } catch { return {} }
        })()
        setBankTx((d.transactions || []).map((t: { counterparty: string; credit: number; debit: number; id: string; date: string; purpose: string }) => ({
          counterparty: t.counterparty,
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
  })
  const vehicles = [...new Set(shipments.map(s => s.vehicle).filter(Boolean))]
  const totalWeight = filteredShipments.reduce((s, r) => s + r.weight, 0)
  const totalAmount = filteredShipments.reduce((s, r) => s + r.amount, 0)

  // Нормализация ключей: lowercase + убираем дефисы/пробелы
  function normKey(s: string) { return s.toLowerCase().replace(/[-\s]+/g, '') }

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
          </div>
        </div>

        <div className="flex gap-1 bg-gray-200 rounded-xl p-1 w-fit mb-6">
          {(['prices', 'shipments', 'report'] as const).map(t => (
            <button key={t} onClick={() => setTab(t)}
              className={`px-5 py-2 rounded-lg text-sm font-medium transition-colors
                ${tab === t ? 'bg-white text-gray-900 shadow-sm' : 'text-gray-500 hover:text-gray-700'}`}>
              {t === 'prices' ? 'Цены отгрузок' : t === 'shipments' ? 'Отгрузки' : 'Отчёт по покупателям'}
            </button>
          ))}
        </div>

        {/* ── PRICES ── */}
        {tab === 'prices' && (
          <div className="bg-white rounded-xl border border-gray-200 overflow-x-auto">
            <table className="w-full text-sm border-collapse">
              <thead>
                <tr className="bg-gray-50 border-b border-gray-200">
                  {['Покупатель','Наименование товара','Цена комбинат,\nс НДС (тюк)','Динамика','Цена\nтранзита','Ставка\nНДС','Внимание','Прибыль','Расходы','Комментарий',''].map((h, i) => (
                    <th key={i} className="px-3 py-2.5 text-xs text-gray-400 font-medium uppercase tracking-wide text-left whitespace-pre-line border-r border-gray-100 last:border-0">
                      {h}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {rows.length === 0 && (
                  <tr><td colSpan={10} className="px-4 py-10 text-center text-gray-300 text-sm">Нет строк — нажмите «+ Добавить»</td></tr>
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

          // Поступления из банка по контрагенту (только с 25.05.2026)
          const REPORT_DATE_FROM = '2026-05-25'
          const bankByBuyer: Record<string, number> = {}
          const bankRowsByBuyer: Record<string, typeof bankTx> = {}
          for (const tx of bankTx) {
            if (tx.date < REPORT_DATE_FROM) continue
            const txNorm = normKey(tx.counterparty)
            const matched = buyers.find(b => normKey(b) === txNorm || txNorm.includes(normKey(b)) || normKey(b).includes(txNorm))
            if (matched && tx.credit > 0) {
              bankByBuyer[matched] = (bankByBuyer[matched] || 0) + tx.credit
              bankRowsByBuyer[matched] = [...(bankRowsByBuyer[matched] || []), tx]
            }
          }

          const allBuyers = [...new Set([...buyers])].sort()
          const totShip = allBuyers.reduce((s, b) => s + (shipByBuyer[b] || 0), 0)
          const totBank = allBuyers.reduce((s, b) => s + (bankByBuyer[b] || 0), 0)
          const totSaldo = totShip - totBank

          const fmtDate = (iso: string) => { const [y,m,d] = iso.split('-'); return `${d}.${m}.${y}` }

          return (
            <div className="flex flex-col gap-4">
              <div className="overflow-x-auto rounded-xl border border-gray-200">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="bg-gray-50 text-gray-500 text-xs uppercase tracking-wide">
                      <th className="px-4 py-3 text-left">Покупатель</th>
                      <th className="px-4 py-3 text-right">Отгрузка</th>
                      <th className="px-4 py-3 text-right">Поступление</th>
                      <th className="px-4 py-3 text-right">Сальдо</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-gray-100">
                    {allBuyers.map(buyer => {
                      const ship = shipByBuyer[buyer] || 0
                      const bank = bankByBuyer[buyer] || 0
                      const saldo = ship - bank
                      const isOpen = reportBuyer === buyer
                      return <>
                        <tr key={buyer}
                          className="hover:bg-blue-50 cursor-pointer transition-colors"
                          onClick={() => setReportBuyer(isOpen ? null : buyer)}>
                          <td className="px-4 py-3 font-medium text-blue-700 flex items-center gap-1">
                            <span className="text-xs text-gray-400">{isOpen ? '▼' : '▶'}</span> {buyer}
                          </td>
                          <td className="px-4 py-3 text-right text-gray-700">{fmt(ship)}</td>
                          <td className="px-4 py-3 text-right text-green-600">{bank ? fmt(bank) : '—'}</td>
                          <td className={`px-4 py-3 text-right font-semibold ${saldo > 0 ? 'text-red-500' : saldo < 0 ? 'text-green-600' : 'text-gray-400'}`}>
                            {fmt(Math.abs(saldo))}{saldo > 0 ? ' ▲' : saldo < 0 ? ' ▼' : ''}
                          </td>
                        </tr>
                        {isOpen && (
                          <tr key={buyer + '-detail'}>
                            <td colSpan={4} className="bg-gray-50 px-6 pb-4 pt-2">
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
                                      {(shipRowsByBuyer[buyer] || []).sort((a,b) => a.date.localeCompare(b.date)).map(s => (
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
                                          {(bankRowsByBuyer[buyer] || []).sort((a,b) => a.date.localeCompare(b.date)).map((tx, i) => (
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

                              {/* График платежей ББФ и Промсталь: группировка по неделям, оплата в среду +30 дней */}
                              {['ББФ', 'Промсталь', 'ОБК'].includes(buyer) && (() => {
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
                                    <div className="text-xs font-semibold text-gray-500 uppercase tracking-wide mb-2">График оплат (отсрочка 30 дн · каждая среда)</div>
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
                                          const payDate = paymentWednesday(w.mon, 30)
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
                      </>
                    })}
                  </tbody>
                  <tfoot>
                    <tr className="bg-gray-50 font-semibold text-sm border-t border-gray-200">
                      <td className="px-4 py-3 text-gray-500">Итого</td>
                      <td className="px-4 py-3 text-right text-gray-800">{fmt(totShip)}</td>
                      <td className="px-4 py-3 text-right text-green-700">{fmt(totBank)}</td>
                      <td className={`px-4 py-3 text-right ${totSaldo > 0 ? 'text-red-600' : 'text-green-700'}`}>{fmt(Math.abs(totSaldo))}{totSaldo > 0 ? ' ▲' : ' ▼'}</td>
                    </tr>
                  </tfoot>
                </table>
              </div>
            </div>
          )
        })()}
      </div>
    </div>
  )
}

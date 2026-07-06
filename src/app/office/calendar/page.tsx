'use client'

import { useEffect, useMemo, useState } from 'react'
import Link from 'next/link'
import { MANUAL_ACCOUNTS } from '@/lib/accounts-config'

interface Shipment {
  id: string
  date: string
  counterparty: string
  amount: number
  weight: number
  fraction: string
  transitPrice: number
  price: number
}

interface BankTx {
  id: string
  date: string
  counterparty: string
  credit: number
  debit: number
  purpose: string
  account: string
}

interface CalendarEvent {
  date: string
  type: 'income_expected' | 'income_actual' | 'expense_actual' | 'expense_planned'
  label: string
  amount: number
  note?: string
  overdue?: boolean
}

// Ручной плановый платёж/поступление (хранится в localStorage)
interface Planned {
  id: string
  date: string
  label: string
  amount: number
  kind: 'in' | 'out'
}
const LS_PLANNED = 'office-planned-payments'

function parseLocal(s: string): Date {
  const [y, m, d] = s.split('-').map(Number)
  return new Date(y, m - 1, d)
}
function toISO(d: Date): string {
  return [d.getFullYear(), String(d.getMonth() + 1).padStart(2, '0'), String(d.getDate()).padStart(2, '0')].join('-')
}
function fmtDate(iso: string) {
  const [y, m, d] = iso.split('-')
  return `${d}.${m}.${y}`
}
function ddmm(iso: string) {
  const [, m, d] = iso.split('-')
  return `${d}.${m}`
}
function fmtMoney(n: number) {
  return Math.round(n).toLocaleString('ru-RU')
}
function weekMonday(dateStr: string): string {
  const d = parseLocal(dateStr)
  const dow = d.getDay() === 0 ? 6 : d.getDay() - 1
  d.setDate(d.getDate() - dow)
  return toISO(d)
}
function paymentWednesday(weekMon: string, debtDays: number): string {
  const d = parseLocal(weekMon)
  d.setDate(d.getDate() + 6 + debtDays)
  const dow = d.getDay()
  const toWed = dow <= 3 ? 3 - dow : 10 - dow
  d.setDate(d.getDate() + toWed)
  return toISO(d)
}
function normKey(s: string) { return s.toLowerCase().replace(/[-\s]+/g, '') }

const MONTHS = ['Январь', 'Февраль', 'Март', 'Апрель', 'Май', 'Июнь', 'Июль', 'Август', 'Сентябрь', 'Октябрь', 'Ноябрь', 'Декабрь']

const DEFERRED_BUYERS: { name: string; days: number; weekly: boolean }[] = [
  { name: 'ББФ',        days: 27, weekly: true },
  { name: 'Промсталь',  days: 27, weekly: true },
  { name: 'ОБК',        days: 30, weekly: true },
  { name: 'ДПЛ Полимер', days: 14, weekly: false },
  { name: 'Техинвест',   days: 21, weekly: false },
  { name: 'Создатель',   days: 14, weekly: false },
  { name: 'Кастор-К',    days: 5,  weekly: false },
  { name: 'Л-Пак',       days: 5,  weekly: false },
  { name: 'ТД Бумкард',  days: 30, weekly: false },
]

interface Period { key: string; start: string; end: string; label: string }

function buildPeriods(bucket: 'week' | 'month', today: string, horizonDays: number): Period[] {
  const startD = parseLocal(today)
  const endD = new Date(startD); endD.setDate(endD.getDate() + horizonDays)
  const periods: Period[] = []
  if (bucket === 'week') {
    const cur = parseLocal(weekMonday(today))
    while (cur <= endD) {
      const s = toISO(cur)
      const e = new Date(cur); e.setDate(e.getDate() + 6)
      periods.push({ key: s, start: s, end: toISO(e), label: `${ddmm(s)}–${ddmm(toISO(e))}` })
      cur.setDate(cur.getDate() + 7)
    }
  } else {
    const cur = new Date(startD.getFullYear(), startD.getMonth(), 1)
    while (cur <= endD) {
      const s = toISO(cur)
      const e = new Date(cur.getFullYear(), cur.getMonth() + 1, 0)
      periods.push({ key: s, start: s, end: toISO(e), label: `${MONTHS[cur.getMonth()]} ${cur.getFullYear()}` })
      cur.setMonth(cur.getMonth() + 1)
    }
  }
  return periods
}

export default function CalendarPage() {
  const [events, setEvents] = useState<CalendarEvent[]>([])
  const [startBalance, setStartBalance] = useState(0)
  const [balanceDate, setBalanceDate] = useState('')
  const [loading, setLoading] = useState(true)
  const [horizon, setHorizon] = useState(60)
  const [view, setView] = useState<'matrix' | 'list'>('matrix')
  const [bucket, setBucket] = useState<'week' | 'month'>('week')

  const [planned, setPlanned] = useState<Planned[]>([])
  const [pForm, setPForm] = useState<{ date: string; label: string; amount: number; kind: 'in' | 'out' }>(
    { date: toISO(new Date()), label: '', amount: 0, kind: 'out' })

  useEffect(() => {
    try { setPlanned(JSON.parse(localStorage.getItem(LS_PLANNED) || '[]')) } catch { /* noop */ }
  }, [])
  function savePlanned(next: Planned[]) { setPlanned(next); localStorage.setItem(LS_PLANNED, JSON.stringify(next)) }
  function addPlanned() {
    if (!pForm.label || !pForm.amount || !pForm.date) return
    savePlanned([...planned, { ...pForm, id: crypto.randomUUID() }])
    setPForm({ ...pForm, label: '', amount: 0 })
  }
  function delPlanned(id: string) { savePlanned(planned.filter(p => p.id !== id)) }

  useEffect(() => {
    async function load() {
      const shipments: Shipment[] = (() => {
        try { return JSON.parse(localStorage.getItem('office-shipments') || '[]') } catch { return [] }
      })()

      const bankRes = await fetch('/api/bank').then(r => r.json()).catch(() => ({ transactions: [], balances: {} }))
      const txList: BankTx[] = bankRes.transactions || []
      const balances: Record<string, { closing: number; date: string }> = bankRes.balances || {}
      const dirs: Record<string, string> = (() => {
        try { return JSON.parse(localStorage.getItem('bank-directions') || '{}') } catch { return {} }
      })()

      // Стартовый баланс: сумма остатков по всем счетам (кроме овердрафта)
      let balance = 0
      let latestDate = ''
      for (const [acc, bal] of Object.entries(balances)) {
        if (!MANUAL_ACCOUNTS.find(m => m.account === acc)) {
          balance += bal.closing
          if (bal.date > latestDate) latestDate = bal.date
        }
      }
      setStartBalance(balance)
      setBalanceDate(latestDate)

      const ev: CalendarEvent[] = []
      const today = toISO(new Date())

      for (const { name: buyer, days, weekly } of DEFERRED_BUYERS) {
        const buyerShipments = shipments.filter(s => s.counterparty === buyer)
        const buyerNorm = normKey(buyer)
        const bankCredits = txList.filter(tx => {
          const txNorm = normKey(tx.counterparty)
          return tx.credit > 0 && txNorm.length > 3 && txNorm.includes(buyerNorm)
        })

        if (weekly) {
          const weekMap: Record<string, { mon: string; amount: number }> = {}
          for (const s of buyerShipments) {
            const mon = weekMonday(s.date)
            if (!weekMap[mon]) weekMap[mon] = { mon, amount: 0 }
            weekMap[mon].amount += s.amount
          }
          for (const w of Object.values(weekMap)) {
            const payDate = paymentWednesday(w.mon, days)
            const isPaid = bankCredits.some(t => t.date >= payDate)
            if (!isPaid) ev.push({ date: payDate, type: 'income_expected', label: `${buyer} · оплата за нед. ${fmtDate(w.mon)}`, amount: w.amount, overdue: payDate < today })
          }
        } else {
          for (const s of buyerShipments) {
            const d = parseLocal(s.date); d.setDate(d.getDate() + days)
            const payDate = toISO(d)
            const isPaid = bankCredits.some(t => t.date >= payDate)
            if (!isPaid) ev.push({ date: payDate, type: 'income_expected', label: `${buyer} · оплата (отг. ${fmtDate(s.date)})`, amount: s.amount, overdue: payDate < today })
          }
        }
        for (const tx of bankCredits) ev.push({ date: tx.date, type: 'income_actual', label: `${buyer} · поступление`, amount: tx.credit })
      }

      const deferredNames = DEFERRED_BUYERS.map(d => d.name)
      const otherBuyers = [...new Set(shipments.map(s => s.counterparty).filter(b => !deferredNames.includes(b)))]
      for (const buyer of otherBuyers) {
        const buyerTx = txList.filter(tx => {
          const txNorm = normKey(tx.counterparty)
          return tx.credit > 0 && (txNorm.includes(normKey(buyer)) || normKey(buyer).includes(txNorm))
        })
        for (const tx of buyerTx) ev.push({ date: tx.date, type: 'income_actual', label: `${buyer} · поступление`, amount: tx.credit })
      }

      const cutoff = toISO(new Date(Date.now() - 60 * 86400000))
      for (const tx of txList.filter(t => t.debit > 0 && t.date >= cutoff)) {
        const dir = dirs[tx.id] || ''
        ev.push({ date: tx.date, type: 'expense_actual', label: tx.counterparty || dir || 'Расход', amount: tx.debit, note: tx.purpose?.slice(0, 60) })
      }

      setEvents(ev)
      setLoading(false)
    }
    load()
  }, [])

  const today = toISO(new Date())
  const endDate = toISO(new Date(Date.now() + horizon * 86400000))

  // ── Матрица «как в 1С» ───────────────────────────────────────────────
  const matrix = useMemo(() => {
    const periods = buildPeriods(bucket, today, horizon)
    const buyerOf = (label: string) => label.split(' · ')[0]
    const periodIdx = (date: string) => periods.findIndex(p => date >= p.start && date <= p.end)

    // Поступления (план) по покупателям
    const incBuyers = new Set<string>()
    const inc: Record<string, Record<number, number>> = {}   // buyer -> periodIdx -> sum
    for (const e of events) {
      if (e.type !== 'income_expected') continue
      const i = periodIdx(e.date); if (i < 0) continue
      const b = buyerOf(e.label); incBuyers.add(b)
      ;(inc[b] ||= {})[i] = (inc[b]?.[i] || 0) + e.amount
    }
    // Ручные плановые поступления/платежи
    const plIn: Record<string, Record<number, number>> = {}
    const plOut: Record<string, Record<number, number>> = {}
    const plInRows = new Set<string>(), plOutRows = new Set<string>()
    for (const p of planned) {
      const i = periodIdx(p.date); if (i < 0) continue
      if (p.kind === 'in') { plInRows.add(p.label); (plIn[p.label] ||= {})[i] = (plIn[p.label]?.[i] || 0) + p.amount }
      else { plOutRows.add(p.label); (plOut[p.label] ||= {})[i] = (plOut[p.label]?.[i] || 0) + p.amount }
    }

    const incTotal: number[] = periods.map((_, i) =>
      [...incBuyers].reduce((s, b) => s + (inc[b]?.[i] || 0), 0) +
      [...plInRows].reduce((s, l) => s + (plIn[l]?.[i] || 0), 0))
    const expTotal: number[] = periods.map((_, i) =>
      [...plOutRows].reduce((s, l) => s + (plOut[l]?.[i] || 0), 0))

    const startBal: number[] = [], endBal: number[] = []
    let bal = startBalance
    periods.forEach((_, i) => { startBal[i] = bal; bal = bal + incTotal[i] - expTotal[i]; endBal[i] = bal })

    return {
      periods,
      incBuyers: [...incBuyers].sort(), inc, incTotal,
      plInRows: [...plInRows].sort(), plIn,
      plOutRows: [...plOutRows].sort(), plOut, expTotal,
      startBal, endBal,
      hasGap: endBal.some(b => b < 0),
    }
  }, [events, planned, bucket, horizon, startBalance, today])

  // ── Список (старый вид) ──────────────────────────────────────────────
  const listRows = useMemo(() => {
    const byDate: Record<string, CalendarEvent[]> = {}
    for (const e of events) { if (e.date >= today && e.date <= endDate) (byDate[e.date] ||= []).push(e) }
    let running = startBalance
    return Object.keys(byDate).sort().map(date => {
      const evs = byDate[date]
      const before = running
      for (const e of evs) {
        if (e.type === 'income_expected') running += e.amount
        else if (e.type === 'expense_planned') running -= e.amount
      }
      return { date, evs, before, after: running }
    })
  }, [events, startBalance, today, endDate])

  const num = (n: number, cls = '') => n ? <span className={cls}>{fmtMoney(n)}</span> : <span className="text-gray-200">·</span>

  return (
    <div className="min-h-screen bg-gray-50">
      <div className="max-w-[1400px] mx-auto px-4 py-8">
        <div className="flex items-center justify-between mb-6 flex-wrap gap-3">
          <div>
            <h1 className="text-2xl font-semibold text-gray-900">Платёжный календарь</h1>
            <p className="text-sm text-gray-400 mt-0.5">Движение денежных средств: остаток → поступления → платежи → остаток</p>
          </div>
          <div className="flex items-center gap-2 flex-wrap">
            <div className="inline-flex rounded-lg border border-gray-300 overflow-hidden text-sm">
              <button onClick={() => setView('matrix')} className={`px-3 py-1.5 ${view === 'matrix' ? 'bg-gray-900 text-white' : 'bg-white text-gray-600'}`}>Календарь 1С</button>
              <button onClick={() => setView('list')} className={`px-3 py-1.5 ${view === 'list' ? 'bg-gray-900 text-white' : 'bg-white text-gray-600'}`}>Список</button>
            </div>
            {view === 'matrix' && (
              <div className="inline-flex rounded-lg border border-gray-300 overflow-hidden text-sm">
                <button onClick={() => setBucket('week')} className={`px-3 py-1.5 ${bucket === 'week' ? 'bg-blue-600 text-white' : 'bg-white text-gray-600'}`}>Недели</button>
                <button onClick={() => setBucket('month')} className={`px-3 py-1.5 ${bucket === 'month' ? 'bg-blue-600 text-white' : 'bg-white text-gray-600'}`}>Месяцы</button>
              </div>
            )}
            <select value={horizon} onChange={e => setHorizon(Number(e.target.value))}
              className="border border-gray-300 rounded-lg px-3 py-1.5 text-sm bg-white focus:outline-none">
              <option value={30}>30 дней</option>
              <option value={60}>60 дней</option>
              <option value={90}>90 дней</option>
              <option value={120}>120 дней</option>
            </select>
            <Link href="/office" className="text-sm text-blue-500 hover:text-blue-700">← Офис</Link>
          </div>
        </div>

        {loading && <div className="text-gray-400 text-sm">Загружаю данные...</div>}

        {!loading && (
          <>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
              <div className="bg-white rounded-xl border border-gray-200 px-4 py-3">
                <div className="text-xs text-gray-400 mb-1">Остаток на начало</div>
                <div className={`text-lg font-semibold ${startBalance >= 0 ? 'text-gray-900' : 'text-red-600'}`}>{fmtMoney(startBalance)} ₽</div>
                {balanceDate && <div className="text-xs text-gray-400 mt-1">на {fmtDate(balanceDate)}</div>}
              </div>
              <div className="bg-white rounded-xl border border-gray-200 px-4 py-3">
                <div className="text-xs text-gray-400 mb-1">Ожидается поступлений</div>
                <div className="text-lg font-semibold text-green-600">{fmtMoney(matrix.incTotal.reduce((s, n) => s + n, 0))} ₽</div>
              </div>
              <div className="bg-white rounded-xl border border-gray-200 px-4 py-3">
                <div className="text-xs text-gray-400 mb-1">Плановые платежи</div>
                <div className="text-lg font-semibold text-red-500">{fmtMoney(matrix.expTotal.reduce((s, n) => s + n, 0))} ₽</div>
              </div>
              <div className={`rounded-xl border px-4 py-3 ${matrix.hasGap ? 'bg-red-50 border-red-200' : 'bg-green-50 border-green-200'}`}>
                <div className="text-xs text-gray-400 mb-1">Кассовый разрыв</div>
                <div className={`text-lg font-semibold ${matrix.hasGap ? 'text-red-600' : 'text-green-600'}`}>{matrix.hasGap ? 'Есть' : 'Нет'}</div>
              </div>
            </div>

            {view === 'matrix' ? (
              <>
                <div className="bg-white rounded-xl border border-gray-200 overflow-x-auto">
                  <table className="text-sm border-collapse min-w-full">
                    <thead>
                      <tr className="bg-gray-50 border-b border-gray-200">
                        <th className="px-3 py-2.5 text-left text-xs text-gray-400 font-medium uppercase tracking-wide sticky left-0 bg-gray-50 z-10 min-w-[200px]">Статья</th>
                        {matrix.periods.map(p => (
                          <th key={p.key} className="px-3 py-2.5 text-right text-xs text-gray-500 font-medium whitespace-nowrap min-w-[96px]">{p.label}</th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {/* Остаток на начало */}
                      <tr className="border-b border-gray-100 bg-gray-50/60">
                        <td className="px-3 py-2 font-medium text-gray-600 sticky left-0 bg-gray-50/60 z-10">Остаток на начало</td>
                        {matrix.periods.map((_, i) => (
                          <td key={i} className={`px-3 py-2 text-right font-medium ${matrix.startBal[i] < 0 ? 'text-red-600' : 'text-gray-700'}`}>{fmtMoney(matrix.startBal[i])}</td>
                        ))}
                      </tr>

                      {/* Поступления */}
                      <tr className="bg-green-50/40"><td className="px-3 py-1.5 text-xs font-semibold text-green-700 uppercase tracking-wide sticky left-0 bg-green-50/40 z-10" colSpan={1}>Поступления</td><td colSpan={matrix.periods.length} className="bg-green-50/40" /></tr>
                      {matrix.incBuyers.map(b => (
                        <tr key={`in-${b}`} className="border-b border-gray-50 hover:bg-gray-50">
                          <td className="px-3 py-1.5 text-gray-600 pl-6 sticky left-0 bg-white z-10">{b}</td>
                          {matrix.periods.map((_, i) => <td key={i} className="px-3 py-1.5 text-right text-green-600">{num(matrix.inc[b]?.[i] || 0)}</td>)}
                        </tr>
                      ))}
                      {matrix.plInRows.map(l => (
                        <tr key={`pin-${l}`} className="border-b border-gray-50 hover:bg-gray-50">
                          <td className="px-3 py-1.5 text-gray-600 pl-6 sticky left-0 bg-white z-10">{l} <span className="text-[10px] text-gray-300">план</span></td>
                          {matrix.periods.map((_, i) => <td key={i} className="px-3 py-1.5 text-right text-green-600">{num(matrix.plIn[l]?.[i] || 0)}</td>)}
                        </tr>
                      ))}
                      <tr className="border-b border-gray-200 font-medium">
                        <td className="px-3 py-1.5 text-gray-700 sticky left-0 bg-white z-10">Итого поступления</td>
                        {matrix.incTotal.map((n, i) => <td key={i} className="px-3 py-1.5 text-right text-green-700">{num(n)}</td>)}
                      </tr>

                      {/* Платежи */}
                      <tr className="bg-red-50/40"><td className="px-3 py-1.5 text-xs font-semibold text-red-700 uppercase tracking-wide sticky left-0 bg-red-50/40 z-10">Платежи</td><td colSpan={matrix.periods.length} className="bg-red-50/40" /></tr>
                      {matrix.plOutRows.length === 0 && (
                        <tr><td className="px-3 py-1.5 text-gray-300 pl-6 sticky left-0 bg-white z-10" colSpan={1}>нет плановых платежей</td><td colSpan={matrix.periods.length} /></tr>
                      )}
                      {matrix.plOutRows.map(l => (
                        <tr key={`out-${l}`} className="border-b border-gray-50 hover:bg-gray-50">
                          <td className="px-3 py-1.5 text-gray-600 pl-6 sticky left-0 bg-white z-10">{l}</td>
                          {matrix.periods.map((_, i) => <td key={i} className="px-3 py-1.5 text-right text-red-500">{num(matrix.plOut[l]?.[i] || 0)}</td>)}
                        </tr>
                      ))}
                      <tr className="border-b border-gray-200 font-medium">
                        <td className="px-3 py-1.5 text-gray-700 sticky left-0 bg-white z-10">Итого платежи</td>
                        {matrix.expTotal.map((n, i) => <td key={i} className="px-3 py-1.5 text-right text-red-600">{num(n)}</td>)}
                      </tr>

                      {/* Остаток на конец */}
                      <tr className="bg-gray-50 border-t-2 border-gray-300 font-semibold">
                        <td className="px-3 py-2 text-gray-800 sticky left-0 bg-gray-50 z-10">Остаток на конец</td>
                        {matrix.periods.map((_, i) => (
                          <td key={i} className={`px-3 py-2 text-right ${matrix.endBal[i] < 0 ? 'text-red-600 bg-red-100' : 'text-gray-900'}`}>{fmtMoney(matrix.endBal[i])}</td>
                        ))}
                      </tr>
                    </tbody>
                  </table>
                </div>

                {/* Форма планового платежа */}
                <div className="bg-white rounded-xl border border-gray-200 p-4 mt-4">
                  <div className="text-sm font-semibold text-gray-700 mb-3">Добавить плановый платёж / поступление</div>
                  <div className="flex items-end gap-3 flex-wrap">
                    <div>
                      <label className="text-xs text-gray-400 block mb-1">Дата</label>
                      <input type="date" value={pForm.date} onChange={e => setPForm({ ...pForm, date: e.target.value })}
                        className="border border-gray-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-400" />
                    </div>
                    <div className="flex-1 min-w-[180px]">
                      <label className="text-xs text-gray-400 block mb-1">Статья / контрагент</label>
                      <input type="text" value={pForm.label} placeholder="Налоги, зарплата, поставщик…" onChange={e => setPForm({ ...pForm, label: e.target.value })}
                        className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-400" />
                    </div>
                    <div>
                      <label className="text-xs text-gray-400 block mb-1">Сумма, ₽</label>
                      <input type="number" value={pForm.amount || ''} placeholder="0" onChange={e => setPForm({ ...pForm, amount: +e.target.value })}
                        className="w-32 border border-gray-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-400" />
                    </div>
                    <div>
                      <label className="text-xs text-gray-400 block mb-1">Тип</label>
                      <select value={pForm.kind} onChange={e => setPForm({ ...pForm, kind: e.target.value as 'in' | 'out' })}
                        className="border border-gray-200 rounded-lg px-3 py-2 text-sm bg-white focus:outline-none focus:ring-2 focus:ring-blue-400">
                        <option value="out">Платёж</option>
                        <option value="in">Поступление</option>
                      </select>
                    </div>
                    <button onClick={addPlanned} className="px-5 py-2 bg-blue-600 text-white text-sm rounded-lg hover:bg-blue-700 transition-colors">Добавить</button>
                  </div>
                  {planned.length > 0 && (
                    <div className="mt-4 flex flex-col gap-1">
                      {planned.slice().sort((a, b) => a.date.localeCompare(b.date)).map(p => (
                        <div key={p.id} className="flex items-center gap-3 text-sm text-gray-600 border-b border-gray-50 py-1">
                          <span className="text-gray-400 w-20">{fmtDate(p.date)}</span>
                          <span className="flex-1">{p.label}</span>
                          <span className={p.kind === 'in' ? 'text-green-600' : 'text-red-500'}>{p.kind === 'in' ? '+' : '−'}{fmtMoney(p.amount)} ₽</span>
                          <button onClick={() => delPlanned(p.id)} className="text-gray-200 hover:text-red-400">✕</button>
                        </div>
                      ))}
                    </div>
                  )}
                </div>

                <div className="flex gap-6 mt-4 text-xs text-gray-500 flex-wrap">
                  <span className="flex items-center gap-1.5"><span className="w-2 h-2 rounded-full bg-green-500 inline-block" /> Ожидаемое поступление (по сроку покупателя)</span>
                  <span className="flex items-center gap-1.5"><span className="w-2 h-2 rounded-full bg-red-400 inline-block" /> Плановый платёж</span>
                  <span className="flex items-center gap-1.5"><span className="w-3 h-3 rounded bg-red-100 inline-block border border-red-300" /> Кассовый разрыв (остаток &lt; 0)</span>
                </div>
              </>
            ) : (
              <div className="bg-white rounded-xl border border-gray-200 overflow-hidden">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="bg-gray-50 text-gray-500 text-xs uppercase tracking-wide">
                      <th className="px-4 py-3 text-left w-28">Дата</th>
                      <th className="px-4 py-3 text-left">Событие</th>
                      <th className="px-4 py-3 text-right w-32">Приход</th>
                      <th className="px-4 py-3 text-right w-32">Расход</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-gray-100">
                    {listRows.length === 0 && <tr><td colSpan={4} className="px-4 py-8 text-center text-gray-400">Нет событий в выбранном периоде</td></tr>}
                    {listRows.flatMap(row => {
                      const isGap = row.after < 0
                      const isToday = row.date === today
                      return row.evs.map((ev, ei) => (
                        <tr key={`${row.date}-${ei}`} className={`${isGap ? 'bg-red-50' : isToday ? 'bg-blue-50' : 'hover:bg-gray-50'} transition-colors`}>
                          <td className="px-4 py-2.5 text-gray-500 whitespace-nowrap font-medium text-xs">
                            {ei === 0 ? (isToday ? <span className="text-blue-600 text-sm">Сегодня</span> : fmtDate(row.date)) : <span className="text-gray-200">↳</span>}
                          </td>
                          <td className="px-4 py-2.5">
                            <div className="flex items-center gap-2">
                              <span className={`inline-block w-2 h-2 rounded-full flex-shrink-0 ${ev.type === 'income_expected' ? (ev.overdue ? 'bg-red-400' : 'bg-amber-400') : ev.type === 'income_actual' ? 'bg-green-400' : ev.type === 'expense_actual' ? 'bg-gray-300' : 'bg-orange-400'}`} />
                              <span className={ev.type === 'income_expected' && ev.overdue ? 'text-red-600 font-medium' : 'text-gray-700'}>{ev.label}{ev.overdue ? ' · Просрочено' : ''}</span>
                            </div>
                            {ev.note && <div className="text-xs text-gray-400 mt-0.5 ml-4">{ev.note}</div>}
                          </td>
                          <td className="px-4 py-2.5 text-right">{(ev.type === 'income_expected' || ev.type === 'income_actual') && <span className={`font-medium ${ev.type === 'income_expected' ? 'text-amber-600' : 'text-green-600'}`}>{fmtMoney(ev.amount)}</span>}</td>
                          <td className="px-4 py-2.5 text-right">{(ev.type === 'expense_actual' || ev.type === 'expense_planned') && <span className="text-red-500 font-medium">{fmtMoney(ev.amount)}</span>}</td>
                        </tr>
                      ))
                    })}
                  </tbody>
                </table>
              </div>
            )}
          </>
        )}
      </div>
    </div>
  )
}

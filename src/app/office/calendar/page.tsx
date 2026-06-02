'use client'

import { useEffect, useState } from 'react'
import Link from 'next/link'
import { MANUAL_ACCOUNTS, ACCOUNT_BANKS } from '@/lib/accounts-config'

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
function fmtMoney(n: number) {
  return n.toLocaleString('ru-RU', { minimumFractionDigits: 0, maximumFractionDigits: 0 })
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

const DEFERRED_BUYERS: { name: string; days: number; weekly: boolean }[] = [
  { name: 'ББФ',        days: 30, weekly: true },
  { name: 'Промсталь',  days: 30, weekly: true },
  { name: 'ОБК',        days: 30, weekly: true },
  { name: 'ДПЛ Полимер', days: 14, weekly: false },
  { name: 'Техинвест',   days: 21, weekly: false },
  { name: 'Создатель',   days: 14, weekly: false },
]

export default function CalendarPage() {
  const [events, setEvents] = useState<CalendarEvent[]>([])
  const [startBalance, setStartBalance] = useState(0)
  const [balanceDate, setBalanceDate] = useState('')
  const [loading, setLoading] = useState(true)
  const [horizon, setHorizon] = useState(60)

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

      // 1. Ожидаемые поступления от покупателей с отсрочкой
      for (const { name: buyer, days, weekly } of DEFERRED_BUYERS) {
        const buyerShipments = shipments.filter(s => s.counterparty === buyer)
        const buyerNorm = normKey(buyer)
        const bankCredits = txList.filter(tx => {
          const txNorm = normKey(tx.counterparty)
          return tx.credit > 0 && txNorm.length > 3 && txNorm.includes(buyerNorm)
        })

        if (weekly) {
          // Группировка по неделям → оплата в среду через days дней
          const weekMap: Record<string, { mon: string; amount: number }> = {}
          for (const s of buyerShipments) {
            const mon = weekMonday(s.date)
            if (!weekMap[mon]) weekMap[mon] = { mon, amount: 0 }
            weekMap[mon].amount += s.amount
          }
          for (const w of Object.values(weekMap)) {
            const payDate = paymentWednesday(w.mon, days)
            const isPaid = bankCredits.some(t => t.date >= payDate)
            if (!isPaid) {
              ev.push({
                date: payDate,
                type: 'income_expected',
                label: `${buyer} · оплата за нед. ${fmtDate(w.mon)}`,
                amount: w.amount,
                overdue: payDate < today,
              })
            }
          }
        } else {
          // Отдельная отгрузка → дата оплаты = дата отгрузки + days
          for (const s of buyerShipments) {
            const d = parseLocal(s.date)
            d.setDate(d.getDate() + days)
            const payDate = toISO(d)
            const isPaid = bankCredits.some(t => t.date >= payDate)
            if (!isPaid) {
              ev.push({
                date: payDate,
                type: 'income_expected',
                label: `${buyer} · оплата (отг. ${fmtDate(s.date)})`,
                amount: s.amount,
                overdue: payDate < today,
              })
            }
          }
        }

        // Фактические поступления
        for (const tx of bankCredits) {
          ev.push({
            date: tx.date,
            type: 'income_actual',
            label: `${buyer} · поступление`,
            amount: tx.credit,
          })
        }
      }

      // 2. Прочие фактические поступления
      const deferredNames = DEFERRED_BUYERS.map(d => d.name)
      const otherBuyers = [...new Set(shipments.map(s => s.counterparty).filter(b => !deferredNames.includes(b)))]
      for (const buyer of otherBuyers) {
        const buyerTx = txList.filter(tx => {
          const txNorm = normKey(tx.counterparty)
          return tx.credit > 0 && (txNorm.includes(normKey(buyer)) || normKey(buyer).includes(txNorm))
        })
        for (const tx of buyerTx) {
          ev.push({ date: tx.date, type: 'income_actual', label: `${buyer} · поступление`, amount: tx.credit })
        }
      }

      // 3. Фактические расходы из банка (только за последние 60 дней)
      const cutoff = toISO(new Date(Date.now() - 60 * 86400000))
      for (const tx of txList.filter(t => t.debit > 0 && t.date >= cutoff)) {
        const dir = dirs[tx.id] || ''
        ev.push({
          date: tx.date,
          type: 'expense_actual',
          label: tx.counterparty || dir || 'Расход',
          amount: tx.debit,
          note: tx.purpose?.slice(0, 60),
        })
      }

      // 4. Налоги и зарплата — повторяющиеся расходы (прогноз)
      // Паттерн из истории: берём крупные дебеты и проецируем вперёд
      const recurringCandidates: Record<string, number[]> = {}
      for (const tx of txList.filter(t => t.debit > 10000)) {
        const key = normKey(tx.counterparty || tx.purpose?.slice(0, 30) || '')
        if (!recurringCandidates[key]) recurringCandidates[key] = []
        recurringCandidates[key].push(tx.debit)
      }

      setEvents(ev)
      setLoading(false)
    }
    load()
  }, [])

  const today = toISO(new Date())
  const endDate = toISO(new Date(Date.now() + horizon * 86400000))

  // Строим временную шкалу: все уникальные даты от сегодня до горизонта
  const allDates = [...new Set([
    ...events.map(e => e.date),
    today,
  ])].filter(d => d >= today && d <= endDate).sort()

  // Считаем баланс по дням (накопительно)
  // Начинаем с текущего баланса + уже прошедшие фактические поступления уже учтены в балансе
  let running = startBalance

  // Группируем события по дате
  const byDate: Record<string, CalendarEvent[]> = {}
  for (const e of events) {
    if (!byDate[e.date]) byDate[e.date] = []
    byDate[e.date].push(e)
  }

  // Строим строки таблицы (только будущие + сегодня)
  const rows: { date: string; evs: CalendarEvent[]; balanceBefore: number; balanceAfter: number }[] = []
  const futureDates = allDates.filter(d => d >= today)

  for (const date of futureDates) {
    const evs = byDate[date] || []
    const balBefore = running
    for (const e of evs) {
      if (e.type === 'income_expected') running += e.amount
      else if (e.type === 'expense_planned') running -= e.amount
    }
    rows.push({ date, evs, balanceBefore: balBefore, balanceAfter: running })
  }

  // Найдём кассовые разрывы
  const gapDates = rows.filter(r => r.balanceAfter < 0).map(r => r.date)

  return (
    <div className="min-h-screen bg-gray-50">
      <div className="max-w-5xl mx-auto px-4 py-8">
        <div className="flex items-center justify-between mb-6">
          <div>
            <h1 className="text-2xl font-semibold text-gray-900">Платёжный календарь</h1>
            <p className="text-sm text-gray-400 mt-0.5">Прогноз поступлений и кассовых разрывов</p>
          </div>
          <div className="flex items-center gap-3">
            <select
              value={horizon}
              onChange={e => setHorizon(Number(e.target.value))}
              className="border border-gray-300 rounded-lg px-3 py-2 text-sm bg-white focus:outline-none"
            >
              <option value={30}>30 дней</option>
              <option value={60}>60 дней</option>
              <option value={90}>90 дней</option>
            </select>
            <Link href="/office" className="text-sm text-blue-500 hover:text-blue-700">← Офис</Link>
          </div>
        </div>

        {loading && <div className="text-gray-400 text-sm">Загружаю данные...</div>}

        {!loading && (
          <>
            {/* Сводка */}
            <div className="grid grid-cols-3 gap-4 mb-6">
              <div className="bg-white rounded-xl border border-gray-200 px-4 py-3">
                <div className="text-xs text-gray-400 mb-1">Текущий баланс</div>
                <div className={`text-lg font-semibold ${startBalance >= 0 ? 'text-gray-900' : 'text-red-600'}`}>
                  {fmtMoney(startBalance)} ₽
                </div>
                {balanceDate && <div className="text-xs text-gray-400 mt-1">на {fmtDate(balanceDate)}</div>}
              </div>
              <div className="bg-white rounded-xl border border-gray-200 px-4 py-3">
                <div className="text-xs text-gray-400 mb-1">Ожидается поступлений</div>
                <div className="text-lg font-semibold text-green-600">
                  {fmtMoney(events.filter(e => e.type === 'income_expected' && e.date <= endDate).reduce((s, e) => s + e.amount, 0))} ₽
                </div>
              </div>
              <div className={`rounded-xl border px-4 py-3 ${gapDates.length > 0 ? 'bg-red-50 border-red-200' : 'bg-green-50 border-green-200'}`}>
                <div className="text-xs text-gray-400 mb-1">Кассовые разрывы</div>
                <div className={`text-lg font-semibold ${gapDates.length > 0 ? 'text-red-600' : 'text-green-600'}`}>
                  {gapDates.length > 0 ? `${gapDates.length} периодов` : 'Нет разрывов'}
                </div>
              </div>
            </div>

            {/* Предупреждение о разрывах */}
            {gapDates.length > 0 && (
              <div className="bg-red-50 border border-red-200 rounded-xl px-4 py-3 mb-6 text-sm text-red-700">
                ⚠️ Возможный кассовый разрыв: {gapDates.map(fmtDate).join(', ')}
              </div>
            )}

            {/* Таблица */}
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
                  {rows.length === 0 && (
                    <tr><td colSpan={4} className="px-4 py-8 text-center text-gray-400">Нет событий в выбранном периоде</td></tr>
                  )}
                  {rows.flatMap(row => {
                    const isGap = row.balanceAfter < 0
                    const isToday = row.date === today
                    return row.evs.map((ev, ei) => (
                      <tr key={`${row.date}-${ei}`} className={`${isGap ? 'bg-red-50' : isToday ? 'bg-blue-50' : 'hover:bg-gray-50'} transition-colors`}>
                        <td className="px-4 py-2.5 text-gray-500 whitespace-nowrap font-medium text-xs">
                          {ei === 0
                            ? isToday ? <span className="text-blue-600 text-sm">Сегодня</span> : fmtDate(row.date)
                            : <span className="text-gray-200">↳</span>}
                        </td>
                        <td className="px-4 py-2.5">
                          <div className="flex items-center gap-2">
                            <span className={`inline-block w-2 h-2 rounded-full flex-shrink-0 ${
                              ev.type === 'income_expected' ? (ev.overdue ? 'bg-red-400' : 'bg-amber-400') :
                              ev.type === 'income_actual' ? 'bg-green-400' :
                              ev.type === 'expense_actual' ? 'bg-gray-300' : 'bg-orange-400'
                            }`} />
                            <span className={ev.type === 'income_expected' && ev.overdue ? 'text-red-600 font-medium' : 'text-gray-700'}>
                              {ev.label}{ev.overdue ? ' · Просрочено' : ''}
                            </span>
                          </div>
                          {ev.note && <div className="text-xs text-gray-400 mt-0.5 ml-4">{ev.note}</div>}
                        </td>
                        <td className="px-4 py-2.5 text-right">
                          {(ev.type === 'income_expected' || ev.type === 'income_actual') && (
                            <span className={`font-medium ${ev.type === 'income_expected' ? 'text-amber-600' : 'text-green-600'}`}>
                              {fmtMoney(ev.amount)}
                            </span>
                          )}
                        </td>
                        <td className="px-4 py-2.5 text-right">
                          {(ev.type === 'expense_actual' || ev.type === 'expense_planned') && (
                            <span className="text-red-500 font-medium">{fmtMoney(ev.amount)}</span>
                          )}
                        </td>
                      </tr>
                    ))
                  })}
                </tbody>
              </table>
            </div>

            {/* Легенда */}
            <div className="flex gap-6 mt-4 text-xs text-gray-500 flex-wrap">
              <span className="flex items-center gap-1.5"><span className="w-2 h-2 rounded-full bg-green-400 inline-block" /> Фактическое поступление</span>
              <span className="flex items-center gap-1.5"><span className="w-2 h-2 rounded-full bg-amber-400 inline-block" /> Ожидаемое поступление</span>
              <span className="flex items-center gap-1.5"><span className="w-2 h-2 rounded-full bg-red-400 inline-block" /> Просроченная оплата</span>
              <span className="flex items-center gap-1.5"><span className="w-2 h-2 rounded-full bg-gray-300 inline-block" /> Фактический расход</span>
            </div>
          </>
        )}
      </div>
    </div>
  )
}

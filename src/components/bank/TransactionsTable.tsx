'use client'

import { useEffect, useState } from 'react'
import { BankTransaction } from '@/lib/parsers/1c-bank-server'
import { DIRECTIONS } from '@/lib/directions-config'
import { ACCOUNT_BANKS } from '@/lib/accounts-config'

type TxWithAccount = BankTransaction & { account?: string }

interface TransactionsTableProps {
  transactions: TxWithAccount[]
}

function formatMoney(n: number) {
  if (!n) return '—'
  return n.toLocaleString('ru-RU', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
}

function formatDate(iso: string) {
  if (!iso) return '—'
  const [y, m, d] = iso.split('-')
  return `${d}.${m}.${y}`
}

const LS_KEY = 'bank-directions'
const LS_MANUAL_KEY = 'bank-directions-manual'

function loadDirections(): Record<string, string> {
  try { return JSON.parse(localStorage.getItem(LS_KEY) || '{}') } catch { return {} }
}

function saveDirections(d: Record<string, string>) {
  localStorage.setItem(LS_KEY, JSON.stringify(d))
}

// Операции, у которых направление выставлено вручную — авто-правила их не трогают
function loadManual(): Record<string, true> {
  try { return JSON.parse(localStorage.getItem(LS_MANUAL_KEY) || '{}') } catch { return {} }
}

function saveManual(m: Record<string, true>) {
  localStorage.setItem(LS_MANUAL_KEY, JSON.stringify(m))
}

export default function TransactionsTable({ transactions }: TransactionsTableProps) {
  const [search, setSearch] = useState('')
  const [filter, setFilter] = useState<'all' | 'debit' | 'credit'>('all')
  const [dirFilter, setDirFilter] = useState<string>('all')
  const [directions, setDirections] = useState<Record<string, string>>({})
  const [manual, setManual] = useState<Record<string, true>>({})
  const [savedFlag, setSavedFlag] = useState(false)

  useEffect(() => {
    const saved = loadDirections()
    const manualSaved = loadManual()
    const next = { ...saved }
    let changed = false

    const OFFICE_DEBIT_KEYWORDS = [
      'Комиссия по переводам за пределы Банка',
      'Комиссия за выдачу справок',
      'Гашение кредита согласно кредитного договора',
      'Уплата процентов за кредит в соответствии с условиями договора',
      'Гашение комиссии на сумму продукта овердрафта',
    ]

    const DIRECTION_KEYWORDS: { keywords: string[]; direction: string }[] = [
      {
        keywords: ['0235-8G1'],
        direction: 'Офис',
      },
      {
        // Ежемесячная комиссия за обслуживание системы "ВТБ Бизнес" — всегда на Офис
        keywords: ['ВТБ Бизнес'],
        direction: 'Офис',
      },
      {
        keywords: ['АВАНЕСЯН АННА ВАЛЕРЬЕВНА'],
        direction: 'Менеджер Брянск',
      },
      {
        // Карта 2****5770 — снятия/переводы Петрушина В.М. всегда на Кравцова
        keywords: ['ПЕТРУШИН ВЛАДИМИР МИХАЙЛОВИЧ'],
        direction: 'Брянск Кравцова',
      },
      {
        keywords: ['ГУРОВА КРИСТИНА АНАТОЛЬЕВНА'],
        direction: 'Транзит',
      },
      {
        keywords: ['2310031475', 'ТАНДЕР'],
        direction: 'Транзит',
      },
      {
        keywords: ['9725076437', 'АЛЬЯНС ЭКО'],
        direction: 'Транзит',
      },
      {
        // ПАО "БАНК УРАЛСИБ" (комиссии, гашение кредита и т.п.) — всегда на Офис.
        // Стоит последним: карточные снятия Петрушина (тоже от Уралсиба) ловит
        // правило выше и уходят на «Брянск Кравцова».
        keywords: ['0274062111'],
        direction: 'Офис',
      },
    ]

    for (const tx of transactions) {
      // Ручной выбор пользователя приоритетнее любых авто-правил
      if (manualSaved[tx.id]) continue

      const purpose = tx.purpose.toLowerCase()

      // Always apply keyword rules (overwrite auto-assignments)
      const searchText = [purpose, tx.counterparty.toLowerCase(), tx.counterpartyInn].join(' ')
      const matched = DIRECTION_KEYWORDS.find(rule =>
        rule.keywords.some(kw => searchText.includes(kw.toLowerCase()))
      )
      if (matched) {
        if (next[tx.id] !== matched.direction) { next[tx.id] = matched.direction; changed = true }
        continue
      }

      const officeMatch = tx.debit > 0 && OFFICE_DEBIT_KEYWORDS.some(kw => purpose.includes(kw.toLowerCase()))
      if (officeMatch) {
        if (next[tx.id] !== 'Офис') { next[tx.id] = 'Офис'; changed = true }
        continue
      }

      if (next[tx.id]) continue

      if (tx.credit > 0) {
        next[tx.id] = 'Офис'; changed = true
      }
    }

    if (changed) saveDirections(next)
    setDirections(next)
    setManual(manualSaved)
  }, [transactions])

  function setDirection(id: string, value: string) {
    const next = { ...directions, [id]: value }
    setDirections(next)
    saveDirections(next)
    // Помечаем как ручной выбор — авто-правила больше не перезапишут
    const nextManual = { ...manual, [id]: true as const }
    setManual(nextManual)
    saveManual(nextManual)
  }

  function handleSave() {
    saveDirections(directions)
    saveManual(manual)
    setSavedFlag(true)
    setTimeout(() => setSavedFlag(false), 2000)
  }

  const filtered = transactions.filter(tx => {
    if (filter === 'debit' && !tx.debit) return false
    if (filter === 'credit' && !tx.credit) return false
    if (dirFilter !== 'all' && directions[tx.id] !== dirFilter) return false
    if (search) {
      const q = search.toLowerCase()
      return (
        tx.counterparty.toLowerCase().includes(q) ||
        tx.purpose.toLowerCase().includes(q) ||
        tx.docNumber.includes(q)
      )
    }
    return true
  })

  const totalDebit = filtered.reduce((s, t) => s + t.debit, 0)
  const totalCredit = filtered.reduce((s, t) => s + t.credit, 0)
  const assignedCount = filtered.filter(t => directions[t.id]).length

  return (
    <div className="flex flex-col gap-4">
      <div className="flex gap-3 flex-wrap">
        <input
          type="text"
          placeholder="Поиск по контрагенту, назначению..."
          value={search}
          onChange={e => setSearch(e.target.value)}
          className="flex-1 min-w-48 border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
        />
        <div className="flex rounded-lg border border-gray-300 overflow-hidden text-sm">
          {(['all', 'debit', 'credit'] as const).map(f => (
            <button
              key={f}
              onClick={() => setFilter(f)}
              className={`px-4 py-2 transition-colors ${filter === f ? 'bg-blue-600 text-white' : 'bg-white text-gray-600 hover:bg-gray-50'}`}
            >
              {f === 'all' ? 'Все' : f === 'debit' ? 'Расход' : 'Приход'}
            </button>
          ))}
        </div>
        <select
          value={dirFilter}
          onChange={e => setDirFilter(e.target.value)}
          className="border border-gray-300 rounded-lg px-3 py-2 text-sm bg-white focus:outline-none focus:ring-2 focus:ring-blue-500"
        >
          <option value="all">Все направления</option>
          <option value="">— без направления</option>
          {DIRECTIONS.map(d => (
            <option key={d} value={d}>{d}</option>
          ))}
        </select>
        <button
          onClick={handleSave}
          className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors whitespace-nowrap ${
            savedFlag ? 'bg-green-600 text-white' : 'bg-gray-900 text-white hover:bg-gray-700'
          }`}
        >
          {savedFlag ? 'Сохранено ✓' : 'Сохранить'}
        </button>
      </div>


      <div className="overflow-x-auto rounded-xl border border-gray-200">
        <table className="w-full text-sm">
          <thead>
            <tr className="bg-gray-50 text-gray-500 text-xs uppercase tracking-wide">
              <th className="px-4 py-3 text-left w-24">Дата</th>
              <th className="px-4 py-3 text-left">Контрагент</th>
              <th className="px-4 py-3 text-left">Назначение</th>
              <th className="px-4 py-3 text-left w-44">Направление</th>
              <th className="px-4 py-3 text-left w-28">Банк</th>
              <th className="px-4 py-3 text-right w-32">Приход</th>
              <th className="px-4 py-3 text-right w-32">Расход</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-100">
            {filtered.length === 0 && (
              <tr>
                <td colSpan={7} className="px-4 py-8 text-center text-gray-400">Нет операций</td>
              </tr>
            )}
            {filtered.map(tx => (
              <tr key={tx.id} className="hover:bg-gray-50 transition-colors">
                <td className="px-4 py-3 text-gray-500 whitespace-nowrap">{formatDate(tx.date)}</td>
                <td className="px-4 py-3 max-w-xs">
                  <div className="font-medium text-gray-900 leading-snug" title={tx.counterparty}>
                    {tx.counterparty || '—'}
                  </div>
                  <div className="flex gap-2 mt-0.5 flex-wrap">
                    {tx.counterpartyInn && (
                      <span className="text-xs text-gray-400">ИНН {tx.counterpartyInn}</span>
                    )}
                    {tx.counterpartyAccount && (
                      <span className="text-xs text-gray-300">{tx.counterpartyAccount}</span>
                    )}
                  </div>
                </td>
                <td className="px-4 py-3 text-gray-600 max-w-xs">
                  <div className="whitespace-normal break-words">{tx.purpose || '—'}</div>
                  <div className="text-xs text-gray-400">№{tx.docNumber}</div>
                </td>
                <td className="px-4 py-2">
                  <select
                    value={directions[tx.id] || ''}
                    onChange={e => setDirection(tx.id, e.target.value)}
                    className={`w-full rounded-lg px-2 py-1.5 text-xs border focus:outline-none focus:ring-2 focus:ring-blue-400 transition-colors
                      ${directions[tx.id]
                        ? 'border-blue-200 bg-blue-50 text-blue-800'
                        : 'border-gray-200 bg-white text-gray-400'}`}
                  >
                    <option value="">— выбрать</option>
                    {DIRECTIONS.map(d => (
                      <option key={d} value={d}>{d}</option>
                    ))}
                  </select>
                </td>
                <td className="px-4 py-3 text-xs text-gray-500 whitespace-nowrap">
                  {tx.account ? (ACCOUNT_BANKS[tx.account] || tx.account.slice(-4)) : '—'}
                </td>
                <td className="px-4 py-3 text-right">
                  {tx.credit > 0 && (
                    <span className="text-green-600 font-medium">{formatMoney(tx.credit)}</span>
                  )}
                </td>
                <td className="px-4 py-3 text-right">
                  {tx.debit > 0 && (
                    <span className="text-red-500 font-medium">{formatMoney(tx.debit)}</span>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
          <tfoot>
            <tr className="bg-gray-50 font-medium text-sm border-t border-gray-200">
              <td colSpan={3} className="px-4 py-3 text-gray-500">
                Итого: {filtered.length} операций · разнесено {assignedCount}
              </td>
              <td /><td />
              <td className="px-4 py-3 text-right text-green-600">{formatMoney(totalCredit)}</td>
              <td className="px-4 py-3 text-right text-red-500">{formatMoney(totalDebit)}</td>
            </tr>
          </tfoot>
        </table>
      </div>
    </div>
  )
}

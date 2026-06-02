'use client'

import { useEffect, useState } from 'react'
import { BankTransaction } from '@/lib/parsers/1c-bank-server'
import { DIRECTIONS } from '@/lib/directions-config'
import Link from 'next/link'

type TxWithMeta = BankTransaction & { account: string }

interface Row {
  counterparty: string
  counterpartyInn: string
  debit: number
  credit: number
  count: number
}

function formatMoney(n: number) {
  if (!n) return '—'
  return n.toLocaleString('ru-RU', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
}

const LS_KEY = 'bank-directions'

function buildGrouped(txs: TxWithMeta[], saved: Record<string, string>, dateFrom: string, dateTo: string) {
  const map: Record<string, Record<string, Row>> = {}
  for (const tx of txs) {
    if (dateFrom && tx.date < dateFrom) continue
    if (dateTo && tx.date > dateTo) continue
    const dir = saved[tx.id]
    if (!dir) continue
    if (!map[dir]) map[dir] = {}
    const key = tx.counterpartyInn || tx.counterparty || '—'
    if (!map[dir][key]) {
      map[dir][key] = { counterparty: tx.counterparty || '—', counterpartyInn: tx.counterpartyInn, debit: 0, credit: 0, count: 0 }
    }
    map[dir][key].debit += tx.debit
    map[dir][key].credit += tx.credit
    map[dir][key].count++
  }
  const result: Record<string, Row[]> = {}
  for (const dir of Object.keys(map)) {
    result[dir] = Object.values(map[dir]).sort((a, b) => (b.debit + b.credit) - (a.debit + a.credit))
  }
  return result
}

export default function DirectionsPage() {
  const [allTxs, setAllTxs] = useState<TxWithMeta[]>([])
  const [saved, setSaved] = useState<Record<string, string>>({})
  const [grouped, setGrouped] = useState<Record<string, Row[]>>({})
  const [loading, setLoading] = useState(true)
  const [open, setOpen] = useState<Record<string, boolean>>({})
  const [dateFrom, setDateFrom] = useState('')
  const [dateTo, setDateTo] = useState('')
  const [defaultFrom, setDefaultFrom] = useState('')
  const [defaultTo, setDefaultTo] = useState('')

  useEffect(() => {
    const s: Record<string, string> = (() => {
      try { return JSON.parse(localStorage.getItem(LS_KEY) || '{}') } catch { return {} }
    })()
    setSaved(s)

    fetch('/api/bank')
      .then(r => r.json())
      .then(data => {
        const txs: TxWithMeta[] = data.transactions || []
        setAllTxs(txs)
        setDateFrom(data.dateFrom || '')
        setDateTo(data.dateTo || '')
        setDefaultFrom(data.dateFrom || '')
        setDefaultTo(data.dateTo || '')
        const result = buildGrouped(txs, s, data.dateFrom || '', data.dateTo || '')
        setGrouped(result)
        const openState: Record<string, boolean> = {}
        for (const dir of Object.keys(result)) openState[dir] = true
        setOpen(openState)
      })
      .finally(() => setLoading(false))
  }, [])

  useEffect(() => {
    if (!allTxs.length) return
    const result = buildGrouped(allTxs, saved, dateFrom, dateTo)
    setGrouped(result)
  }, [dateFrom, dateTo, allTxs, saved])

  const orderedDirs = [
    ...DIRECTIONS.filter(d => grouped[d]),
    ...Object.keys(grouped).filter(d => !DIRECTIONS.includes(d as never)),
  ]

  return (
    <div className="min-h-screen bg-gray-50">
      <div className="max-w-5xl mx-auto px-4 py-8">

        <div className="flex items-center gap-4 mb-8 flex-wrap">
          <Link href="/bank" className="text-sm text-gray-400 hover:text-gray-600">← Выписка</Link>
          <div className="flex-1">
            <h1 className="text-2xl font-semibold text-gray-900">Контрагенты по направлениям</h1>
            <p className="text-sm text-gray-400 mt-0.5">Технический лист</p>
          </div>
          <div className="flex items-center gap-2 bg-white border border-gray-200 rounded-xl px-4 py-2">
            <span className="text-xs text-gray-400">Период:</span>
            <input
              type="date" value={dateFrom} onChange={e => setDateFrom(e.target.value)}
              className="border border-gray-200 rounded-lg px-2 py-1 text-xs focus:outline-none focus:ring-2 focus:ring-blue-400"
            />
            <span className="text-gray-300 text-xs">—</span>
            <input
              type="date" value={dateTo} onChange={e => setDateTo(e.target.value)}
              className="border border-gray-200 rounded-lg px-2 py-1 text-xs focus:outline-none focus:ring-2 focus:ring-blue-400"
            />
            {(dateFrom !== defaultFrom || dateTo !== defaultTo) && (
              <button
                onClick={() => { setDateFrom(defaultFrom); setDateTo(defaultTo) }}
                title="Сбросить"
                className="text-gray-300 hover:text-gray-500 text-sm leading-none"
              >✕</button>
            )}
          </div>
        </div>

        {loading && (
          <div className="text-gray-400 text-center py-16">Загружаю...</div>
        )}

        {!loading && orderedDirs.length === 0 && (
          <div className="text-gray-400 text-center py-16">
            Нет разнесённых операций. Сначала назначьте направления в{' '}
            <Link href="/bank" className="text-blue-500 underline">выписке</Link>.
          </div>
        )}

        <div className="flex flex-col gap-4">
          {orderedDirs.map(dir => {
            const rows = grouped[dir] || []
            const totalDebit = rows.reduce((s, r) => s + r.debit, 0)
            const totalCredit = rows.reduce((s, r) => s + r.credit, 0)
            const isOpen = open[dir]

            return (
              <div key={dir} className="bg-white rounded-xl border border-gray-200 overflow-hidden">
                <button
                  onClick={() => setOpen(p => ({ ...p, [dir]: !p[dir] }))}
                  className="w-full flex items-center justify-between px-5 py-4 hover:bg-gray-50 transition-colors"
                >
                  <div className="flex items-center gap-3">
                    <span className="font-semibold text-gray-900">{dir}</span>
                    <span className="text-xs text-gray-400 bg-gray-100 rounded-full px-2 py-0.5">
                      {rows.length} контрагентов
                    </span>
                  </div>
                  <div className="flex items-center gap-6 text-sm">
                    {totalCredit > 0 && (
                      <span className="text-green-600 font-medium">{formatMoney(totalCredit)} ₽</span>
                    )}
                    {totalDebit > 0 && (
                      <span className="text-red-500 font-medium">{formatMoney(totalDebit)} ₽</span>
                    )}
                    <span className="text-gray-400">{isOpen ? '▲' : '▼'}</span>
                  </div>
                </button>

                {isOpen && (
                  <table className="w-full text-sm border-t border-gray-100">
                    <thead>
                      <tr className="bg-gray-50 text-xs text-gray-400 uppercase tracking-wide">
                        <th className="px-5 py-2 text-left">Контрагент</th>
                        <th className="px-5 py-2 text-left">ИНН</th>
                        <th className="px-5 py-2 text-right">Операций</th>
                        <th className="px-5 py-2 text-right">Приход</th>
                        <th className="px-5 py-2 text-right">Расход</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-gray-100">
                      {rows.map(row => (
                        <tr key={row.counterpartyInn || row.counterparty} className="hover:bg-gray-50">
                          <td className="px-5 py-3 font-medium text-gray-800">{row.counterparty}</td>
                          <td className="px-5 py-3 text-gray-400 text-xs">{row.counterpartyInn || '—'}</td>
                          <td className="px-5 py-3 text-right text-gray-500">{row.count}</td>
                          <td className="px-5 py-3 text-right text-green-600">
                            {row.credit > 0 ? formatMoney(row.credit) : '—'}
                          </td>
                          <td className="px-5 py-3 text-right text-red-500">
                            {row.debit > 0 ? formatMoney(row.debit) : '—'}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                    <tfoot>
                      <tr className="bg-gray-50 border-t border-gray-200 font-medium text-sm">
                        <td colSpan={3} className="px-5 py-3 text-gray-400">Итого</td>
                        <td className="px-5 py-3 text-right text-green-600">
                          {totalCredit > 0 ? formatMoney(totalCredit) : '—'}
                        </td>
                        <td className="px-5 py-3 text-right text-red-500">
                          {totalDebit > 0 ? formatMoney(totalDebit) : '—'}
                        </td>
                      </tr>
                    </tfoot>
                  </table>
                )}
              </div>
            )
          })}
        </div>
      </div>
    </div>
  )
}

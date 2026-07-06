'use client'

import { useEffect, useState } from 'react'
import { BankTransaction } from '@/lib/parsers/1c-bank-server'
import TransactionsTable from '@/components/bank/TransactionsTable'
import { MANUAL_ACCOUNTS, ACCOUNT_BANKS, HIDDEN_ACCOUNTS } from '@/lib/accounts-config'
import Link from 'next/link'

type TxWithMeta = BankTransaction & { account: string; fileName: string }

interface ApiResponse {
  transactions: TxWithMeta[]
  accounts: string[]
  balances: Record<string, { opening: number; closing: number; date: string }>
  dateFrom: string
  dateTo: string
  totalFiles: number
  error?: string
}

function formatMoney(n: number) {
  return n.toLocaleString('ru-RU', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
}

function formatDate(iso: string) {
  if (!iso) return '—'
  const [y, m, d] = iso.split('-')
  return `${d}.${m}.${y}`
}

export default function BankPage() {
  const [data, setData] = useState<ApiResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [selectedAccount, setSelectedAccount] = useState<string>('all')
  const [dateFrom, setDateFrom] = useState('')
  const [dateTo, setDateTo] = useState('')

  useEffect(() => {
    fetch('/api/bank')
      .then(r => r.json())
      .then((d: ApiResponse) => {
        if (d.error) setError(d.error)
        else {
          setData(d)
          const savedFrom = localStorage.getItem('bank-date-from')
          const savedTo = localStorage.getItem('bank-date-to')
          setDateFrom(savedFrom || d.dateFrom)
          setDateTo(savedTo || d.dateTo)
        }
      })
      .catch(e => setError(String(e)))
      .finally(() => setLoading(false))
  }, [])

  const transactions = data
    ? data.transactions.filter(t => {
        if (selectedAccount !== 'all' && t.account !== selectedAccount) return false
        if (dateFrom && t.date < dateFrom) return false
        if (dateTo && t.date > dateTo) return false
        return true
      })
    : []

  const totalCredit = transactions.reduce((s, t) => s + t.credit, 0)
  const totalDebit = transactions.reduce((s, t) => s + t.debit, 0)

  return (
    <div className="min-h-screen bg-gray-50">
      <div className="max-w-7xl mx-auto px-4 py-8">

        <div className="mb-8">
          <h1 className="text-2xl font-semibold text-gray-900">Банковская выписка</h1>
          <p className="text-sm text-gray-500 mt-1">Уралсиб · ВТБ — все счета</p>
          <Link href="/bank/directions" className="text-sm text-blue-500 hover:text-blue-700 mt-1 inline-block">
            Контрагенты по направлениям →
          </Link>
        </div>

        {loading && (
          <div className="flex items-center justify-center h-48 text-gray-400">
            Загружаю выписки...
          </div>
        )}

        {error && (
          <div className="bg-red-50 border border-red-200 rounded-xl p-4 text-red-600 text-sm">
            {error}
          </div>
        )}

        {data && (
          <>
            {/* Stats */}
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-4">
              <div className="bg-white rounded-xl border border-gray-200 px-4 py-3">
                <div className="text-xs text-gray-400 mb-1">Файлов загружено</div>
                <div className="text-lg font-semibold text-gray-900">{data.totalFiles}</div>
              </div>
              <div className="bg-white rounded-xl border border-gray-200 px-4 py-3">
                <div className="text-xs text-gray-400 mb-2">Период</div>
                <div className="flex items-center gap-1.5">
                  <input
                    type="date"
                    value={dateFrom}
                    onChange={e => { setDateFrom(e.target.value); localStorage.setItem('bank-date-from', e.target.value) }}
                    className="w-full border border-gray-200 rounded-lg px-2 py-1 text-xs focus:outline-none focus:ring-2 focus:ring-blue-400"
                  />
                  <span className="text-gray-300 text-xs">—</span>
                  <input
                    type="date"
                    value={dateTo}
                    onChange={e => { setDateTo(e.target.value); localStorage.setItem('bank-date-to', e.target.value) }}
                    className="w-full border border-gray-200 rounded-lg px-2 py-1 text-xs focus:outline-none focus:ring-2 focus:ring-blue-400"
                  />
                  {(dateFrom !== data.dateFrom || dateTo !== data.dateTo) && (
                    <button
                      onClick={() => { setDateFrom(data.dateFrom); setDateTo(data.dateTo); localStorage.removeItem('bank-date-from'); localStorage.removeItem('bank-date-to') }}
                      title="Сбросить"
                      className="text-gray-300 hover:text-gray-500 text-sm leading-none flex-shrink-0"
                    >✕</button>
                  )}
                </div>
              </div>
              <div className="bg-white rounded-xl border border-gray-200 px-4 py-3">
                <div className="text-xs text-gray-400 mb-1">Итого приход</div>
                <div className="text-sm font-semibold text-green-600">{formatMoney(totalCredit)} ₽</div>
              </div>
              <div className="bg-white rounded-xl border border-gray-200 px-4 py-3">
                <div className="text-xs text-gray-400 mb-1">Итого расход</div>
                <div className="text-sm font-semibold text-red-500">{formatMoney(totalDebit)} ₽</div>
              </div>
            </div>

            {/* Договорные остатки (кредит/овердрафт): база + выдачи − гашения по договору из выписок */}
            {MANUAL_ACCOUNTS.length > 0 && (
              <div className="flex gap-4 mb-6 flex-wrap">
                {MANUAL_ACCOUNTS.map(acc => {
                  const key = acc.contractKey.replace(/\s/g, '')
                  const moves = data.transactions.filter(
                    t => t.date > acc.baseDate && (t.purpose || '').replace(/\s/g, '').includes(key)
                  )
                  const adj = moves.reduce((s, t) => s + (t.credit || 0) - (t.debit || 0), 0)
                  const balance = acc.baseBalance + adj
                  return (
                    <div key={acc.id} className="bg-amber-50 border border-amber-200 rounded-xl px-4 py-3 flex gap-6 items-center">
                      <div>
                        <div className="text-xs text-amber-600 font-medium uppercase tracking-wide mb-0.5">
                          {acc.label} · {acc.bank}
                        </div>
                        <div className="text-xs text-gray-400">
                          остаток на {formatDate(acc.baseDate)}{adj !== 0 ? ` ${adj > 0 ? '+' : '−'} ${formatMoney(Math.abs(adj))} по выпискам` : ''}
                        </div>
                      </div>
                      <div className="text-right">
                        <div className="text-sm font-semibold text-red-600">
                          {formatMoney(balance)} ₽
                        </div>
                      </div>
                    </div>
                  )
                })}
              </div>
            )}

            {/* Account filter */}
            <div className="flex gap-2 mb-4 flex-wrap">
              <button
                onClick={() => setSelectedAccount('all')}
                className={`px-4 py-1.5 rounded-full text-sm border transition-colors ${selectedAccount === 'all' ? 'bg-gray-900 text-white border-gray-900' : 'bg-white text-gray-600 border-gray-300 hover:bg-gray-50'}`}
              >
                Все счета
              </button>
              {data.accounts.filter(acc => !HIDDEN_ACCOUNTS.includes(acc)).map(acc => {
                const bal = data.balances?.[acc]
                return (
                  <div key={acc} className="flex flex-col items-start">
                    <button
                      onClick={() => setSelectedAccount(acc)}
                      className={`px-4 py-1.5 rounded-full text-sm border transition-colors ${selectedAccount === acc ? 'bg-gray-900 text-white border-gray-900' : 'bg-white text-gray-600 border-gray-300 hover:bg-gray-50'}`}
                    >
                      {ACCOUNT_BANKS[acc] ? `${ACCOUNT_BANKS[acc]} · ${acc}` : acc}
                    </button>
                    {bal && (
                      <span className={`text-xs mt-0.5 ml-1 font-medium ${bal.closing >= 0 ? 'text-green-600' : 'text-red-500'}`}>
                        {bal.closing.toLocaleString('ru-RU', { minimumFractionDigits: 2 })} ₽
                      </span>
                    )}
                  </div>
                )
              })}
            </div>

            <p className="text-xs text-gray-400 mb-4">{transactions.length} операций</p>

            <TransactionsTable transactions={transactions} />
          </>
        )}
      </div>
    </div>
  )
}

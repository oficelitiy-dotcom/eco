'use client'

import { useMemo, useState } from 'react'
import Link from 'next/link'
import {
  LineChart, Line, XAxis, YAxis, Tooltip, Legend,
  CartesianGrid, ResponsiveContainer, BarChart, Bar, Cell, LabelList,
} from 'recharts'
import { MONTHS, PRICE_ROWS, PriceRow } from '@/lib/price-analytics-data'

const COLORS = ['#3b82f6','#10b981','#f59e0b','#ef4444','#8b5cf6','#ec4899','#06b6d4','#84cc16','#f97316','#0ea5e9','#a855f7','#14b8a6','#eab308','#f43f5e']

function fmt(n: number): string {
  return (Math.round(n * 100) / 100).toString().replace('.', ',')
}
function pct(first: number, last: number): number {
  return first ? Math.round((last - first) / first * 1000) / 10 : 0
}

interface Stat extends PriceRow {
  first: number; last: number; delta: number; pctYoY: number; min: number; max: number; amp: number
}

function computeStats(rows: PriceRow[]): Stat[] {
  return rows.map(r => {
    const first = r.prices[0], last = r.prices[r.prices.length - 1]
    const min = Math.min(...r.prices), max = Math.max(...r.prices)
    return {
      ...r, first, last,
      delta: Math.round((last - first) * 100) / 100,
      pctYoY: pct(first, last),
      min, max,
      amp: min ? Math.round((max - min) / min * 1000) / 10 : 0,
    }
  })
}

export default function PriceAnalyticsPage() {
  const [buyer, setBuyer] = useState<string>('Все')
  const [view, setView] = useState<'table' | 'charts'>('table')

  const buyers = useMemo(() => ['Все', ...[...new Set(PRICE_ROWS.map(r => r.buyer))]], [])
  const rows = useMemo(
    () => PRICE_ROWS.filter(r => buyer === 'Все' || r.buyer === buyer),
    [buyer],
  )
  const stats = useMemo(() => computeStats(rows), [rows])
  const allStats = useMemo(() => computeStats(PRICE_ROWS), [])

  const fell = allStats.filter(s => s.delta < 0).length
  const rose = allStats.filter(s => s.delta > 0).length
  const flat = allStats.filter(s => s.delta === 0).length
  const biggestDrop = [...allStats].sort((a, b) => a.pctYoY - b.pctYoY)[0]

  // chart data: [{ month, "<product>": price, ... }]
  const chartData = MONTHS.map((m, i) => {
    const row: Record<string, number | string> = { month: m }
    for (const r of rows) row[r.product] = r.prices[i]
    return row
  })
  const moversData = [...stats].sort((a, b) => a.pctYoY - b.pctYoY)
    .map(s => ({ name: s.product, pct: s.pctYoY }))

  return (
    <div className="min-h-screen bg-gray-50">
      <div className="max-w-[1400px] mx-auto px-4 py-8">

        <div className="flex items-center gap-4 mb-6 flex-wrap">
          <Link href="/office" className="text-sm text-gray-400 hover:text-gray-600">← Офис</Link>
          <div className="flex-1">
            <h1 className="text-2xl font-semibold text-gray-900">Аналитика цен</h1>
            <p className="text-sm text-gray-400 mt-0.5">{MONTHS[0]} — {MONTHS[MONTHS.length - 1]} · цена продажи, ₽/кг</p>
          </div>
          <a href="/price-export/prices-analytics.xlsx" download
            className="text-sm bg-emerald-600 text-white px-3 py-1.5 rounded-lg hover:bg-emerald-700">↓ Excel</a>
        </div>

        {/* KPI */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mb-6">
          <div className="bg-white rounded-xl border border-gray-200 p-4">
            <div className="text-xs text-gray-400">Подешевело за год</div>
            <div className="text-2xl font-semibold text-red-600">{fell}</div>
            <div className="text-xs text-gray-400">позиций</div>
          </div>
          <div className="bg-white rounded-xl border border-gray-200 p-4">
            <div className="text-xs text-gray-400">Подорожало за год</div>
            <div className="text-2xl font-semibold text-green-600">{rose}</div>
            <div className="text-xs text-gray-400">позиций</div>
          </div>
          <div className="bg-white rounded-xl border border-gray-200 p-4">
            <div className="text-xs text-gray-400">Без изменений</div>
            <div className="text-2xl font-semibold text-gray-500">{flat}</div>
            <div className="text-xs text-gray-400">позиций</div>
          </div>
          <div className="bg-white rounded-xl border border-gray-200 p-4">
            <div className="text-xs text-gray-400">Сильнее всего упало</div>
            <div className="text-2xl font-semibold text-red-600">{biggestDrop.pctYoY}%</div>
            <div className="text-xs text-gray-400 truncate">{biggestDrop.product}</div>
          </div>
        </div>

        {/* controls */}
        <div className="flex items-center gap-3 mb-4 flex-wrap">
          <select value={buyer} onChange={e => setBuyer(e.target.value)}
            className="border border-gray-200 rounded-lg px-3 py-1.5 text-sm bg-white focus:outline-none focus:ring-2 focus:ring-blue-400">
            {buyers.map(b => <option key={b} value={b}>{b}</option>)}
          </select>
          <div className="flex gap-1 bg-gray-200 rounded-xl p-1">
            {(['table', 'charts'] as const).map(v => (
              <button key={v} onClick={() => setView(v)}
                className={`px-4 py-1.5 rounded-lg text-sm font-medium transition-colors
                  ${view === v ? 'bg-white text-gray-900 shadow-sm' : 'text-gray-500 hover:text-gray-700'}`}>
                {v === 'table' ? 'Таблица' : 'Графики'}
              </button>
            ))}
          </div>
          <div className="flex items-center gap-3 text-xs text-gray-400 ml-auto">
            <span className="flex items-center gap-1"><span className="w-3 h-3 rounded bg-green-100 inline-block" /> рост к пред. мес.</span>
            <span className="flex items-center gap-1"><span className="w-3 h-3 rounded bg-red-100 inline-block" /> падение</span>
          </div>
        </div>

        {view === 'table' && (
          <div className="bg-white rounded-xl border border-gray-200 overflow-x-auto">
            <table className="w-full text-sm border-collapse">
              <thead>
                <tr className="bg-gray-50 text-gray-500">
                  <th className="text-left font-medium px-3 py-2 sticky left-0 bg-gray-50 z-10">Покупатель</th>
                  <th className="text-left font-medium px-3 py-2 sticky left-0 bg-gray-50">Вид</th>
                  {MONTHS.map(m => <th key={m} className="text-right font-medium px-2 py-2 whitespace-nowrap">{m}</th>)}
                  <th className="text-right font-medium px-3 py-2 whitespace-nowrap">Δ год</th>
                  <th className="text-right font-medium px-3 py-2 whitespace-nowrap">% год</th>
                </tr>
              </thead>
              <tbody>
                {stats.map((s, ri) => (
                  <tr key={ri} className="border-t border-gray-100">
                    <td className="px-3 py-1.5 text-gray-500 whitespace-nowrap">{s.buyer}</td>
                    <td className="px-3 py-1.5 font-medium text-gray-800 whitespace-nowrap">{s.product}</td>
                    {s.prices.map((p, j) => {
                      const d = j === 0 ? 0 : p - s.prices[j - 1]
                      const cls = d > 0 ? 'bg-green-50 text-green-700'
                        : d < 0 ? 'bg-red-50 text-red-700' : 'text-gray-600'
                      return <td key={j} className={`px-2 py-1.5 text-right tabular-nums ${cls}`}>{fmt(p)}</td>
                    })}
                    <td className={`px-3 py-1.5 text-right tabular-nums font-medium
                      ${s.delta > 0 ? 'text-green-700' : s.delta < 0 ? 'text-red-700' : 'text-gray-400'}`}>
                      {s.delta > 0 ? '+' : ''}{fmt(s.delta)}
                    </td>
                    <td className={`px-3 py-1.5 text-right tabular-nums font-semibold
                      ${s.pctYoY > 0 ? 'text-green-700' : s.pctYoY < 0 ? 'text-red-700' : 'text-gray-400'}`}>
                      {s.pctYoY > 0 ? '+' : ''}{s.pctYoY}%
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {view === 'charts' && (
          <div className="flex flex-col gap-6">
            <div className="bg-white rounded-xl border border-gray-200 p-5">
              <div className="text-base font-semibold text-gray-800 mb-4">Динамика цен (₽/кг)</div>
              <ResponsiveContainer width="100%" height={360}>
                <LineChart data={chartData} margin={{ top: 4, right: 20, left: 0, bottom: 4 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#f3f4f6" />
                  <XAxis dataKey="month" tick={{ fontSize: 11, fill: '#9ca3af' }} />
                  <YAxis tick={{ fontSize: 11, fill: '#9ca3af' }} unit=" ₽" width={55} />
                  <Tooltip formatter={(v) => [`${v} ₽/кг`]} />
                  <Legend wrapperStyle={{ fontSize: 12 }} />
                  {rows.map((r, i) => (
                    <Line key={r.product} type="monotone" dataKey={r.product}
                      stroke={COLORS[i % COLORS.length]} strokeWidth={2} dot={{ r: 3 }} connectNulls />
                  ))}
                </LineChart>
              </ResponsiveContainer>
            </div>

            <div className="bg-white rounded-xl border border-gray-200 p-5">
              <div className="text-base font-semibold text-gray-800 mb-4">Изменение за год, %</div>
              <ResponsiveContainer width="100%" height={Math.max(220, moversData.length * 34)}>
                <BarChart data={moversData} layout="vertical" margin={{ top: 4, right: 40, left: 60, bottom: 4 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#f3f4f6" horizontal={false} />
                  <XAxis type="number" tick={{ fontSize: 11, fill: '#9ca3af' }} unit="%" />
                  <YAxis type="category" dataKey="name" tick={{ fontSize: 11, fill: '#6b7280' }} width={90} />
                  <Tooltip formatter={(v) => [`${v}%`]} />
                  <Bar dataKey="pct" radius={[0, 4, 4, 0]}>
                    {moversData.map((d, i) => (
                      <Cell key={i} fill={d.pct > 0 ? '#16a34a' : d.pct < 0 ? '#dc2626' : '#94a3b8'} />
                    ))}
                    <LabelList dataKey="pct" position="right" formatter={(v: unknown) => { const n = Number(v); return `${n > 0 ? '+' : ''}${n}%` }}
                      style={{ fontSize: 11, fill: '#4b5563' }} />
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}

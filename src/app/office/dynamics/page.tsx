'use client'

import { useEffect, useState } from 'react'
import Link from 'next/link'
import {
  LineChart, Line, XAxis, YAxis, Tooltip, Legend,
  CartesianGrid, ResponsiveContainer,
} from 'recharts'
import { Shipment } from '@/lib/office-config'

const LS_SHIPMENTS = 'office-shipments'
const COLORS = ['#3b82f6','#10b981','#f59e0b','#ef4444','#8b5cf6','#ec4899','#06b6d4','#84cc16','#f97316']

function load<T>(key: string, def: T): T {
  try { return JSON.parse(localStorage.getItem(key) || 'null') ?? def } catch { return def }
}

function fmtDate(iso: string) {
  return iso.split('-').reverse().join('.')
}

export default function DynamicsPage() {
  const [shipments, setShipments] = useState<Shipment[]>([])
  const [dateFrom, setDateFrom] = useState('')
  const [dateTo, setDateTo] = useState('')
  const [defaultFrom, setDefaultFrom] = useState('')
  const [defaultTo, setDefaultTo] = useState('')

  useEffect(() => {
    const s = load<Shipment[]>(LS_SHIPMENTS, [])
    setShipments(s)
    if (s.length) {
      const dates = s.map(x => x.date).sort()
      setDateFrom(dates[0])
      setDateTo(dates[dates.length - 1])
      setDefaultFrom(dates[0])
      setDefaultTo(dates[dates.length - 1])
    }
  }, [])

  const filtered = shipments.filter(s =>
    (!dateFrom || s.date >= dateFrom) &&
    (!dateTo || s.date <= dateTo) &&
    s.price > 0
  )

  // Group by counterparty
  const counterparties = [...new Set(filtered.map(s => s.counterparty))].sort()

  // For each counterparty build chart data: [{date, fraction1: price, fraction2: price, ...}]
  function buildChart(cp: string) {
    const cpShipments = filtered
      .filter(s => s.counterparty === cp)
      .sort((a, b) => a.date.localeCompare(b.date))

    const fractions = [...new Set(cpShipments.map(s => s.fraction))]

    const byDate: Record<string, Record<string, number | string>> = {}
    for (const s of cpShipments) {
      const label = fmtDate(s.date)
      if (!byDate[label]) byDate[label] = { date: label }
      byDate[label][s.fraction] = s.price
    }

    return { data: Object.values(byDate), fractions }
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <div className="max-w-5xl mx-auto px-4 py-8">

        <div className="flex items-center gap-4 mb-8 flex-wrap">
          <Link href="/office" className="text-sm text-gray-400 hover:text-gray-600">← Офис</Link>
          <div className="flex-1">
            <h1 className="text-2xl font-semibold text-gray-900">Динамика цен по контрагентам</h1>
            <p className="text-sm text-gray-400 mt-0.5">Цена комбинат (₽/кг) из листа отгрузок</p>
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
                className="text-gray-300 hover:text-gray-500 text-sm"
              >✕</button>
            )}
          </div>
        </div>

        {shipments.length === 0 && (
          <div className="text-gray-400 text-center py-16">
            Нет данных. Добавьте отгрузки в{' '}
            <Link href="/office" className="text-blue-500 underline">листе отгрузок</Link>.
          </div>
        )}

        <div className="flex flex-col gap-6">
          {counterparties.map(cp => {
            const { data, fractions } = buildChart(cp)
            if (data.length === 0) return null
            return (
              <div key={cp} className="bg-white rounded-xl border border-gray-200 p-5">
                <div className="text-base font-semibold text-gray-800 mb-4">{cp}</div>
                <ResponsiveContainer width="100%" height={200}>
                  <LineChart data={data} margin={{ top: 4, right: 20, left: 0, bottom: 4 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#f3f4f6" />
                    <XAxis dataKey="date" tick={{ fontSize: 11, fill: '#9ca3af' }} />
                    <YAxis tick={{ fontSize: 11, fill: '#9ca3af' }} unit=" ₽" width={55} />
                    <Tooltip formatter={(v) => [`${v} ₽/кг`]} />
                    <Legend wrapperStyle={{ fontSize: 12 }} />
                    {fractions.map((f, i) => (
                      <Line
                        key={f}
                        type="monotone"
                        dataKey={f}
                        stroke={COLORS[i % COLORS.length]}
                        strokeWidth={2}
                        dot={{ r: 4 }}
                        connectNulls
                      />
                    ))}
                  </LineChart>
                </ResponsiveContainer>
              </div>
            )
          })}
        </div>
      </div>
    </div>
  )
}

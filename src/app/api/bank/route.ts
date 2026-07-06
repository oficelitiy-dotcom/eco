import { NextResponse } from 'next/server'
import fs from 'fs'
import path from 'path'
import { parse1CStatementText, BankTransaction } from '@/lib/parsers/1c-bank-server'

const STATEMENTS_DIR = path.join(process.env.HOME || '', 'Downloads')

export async function GET() {
  try {
    const files = fs.readdirSync(STATEMENTS_DIR)
      .filter(f => f.startsWith('Выписка') && f.endsWith('.txt'))
      .map(f => path.join(STATEMENTS_DIR, f))

    const allTransactions: (BankTransaction & { account: string; fileName: string })[] = []
    const accounts = new Set<string>()
    const balances: Record<string, { opening: number; closing: number; date: string }> = {}
    let minDate = '', maxDate = ''
    // Дедуп: одна и та же операция из перекрывающихся выписок (напр. счёт 4167
    // и в файле «по счетам», и в отдельной выписке) считается один раз.
    const seen = new Set<string>()

    for (const filePath of files) {
      const buf = fs.readFileSync(filePath)
      const text = buf.toString('latin1')
        .split('')
        .map((c: string) => {
          const code = c.charCodeAt(0)
          if (code >= 0xC0 && code <= 0xFF) return String.fromCharCode(code + 0x350)
          if (code === 0xA8) return 'Ё'
          if (code === 0xB8) return 'ё'
          return c
        })
        .join('')

      const stmt = parse1CStatementText(text)
      accounts.add(stmt.account)
      // Keep the latest closing balance per account
      if (!balances[stmt.account] || stmt.dateTo > balances[stmt.account].date) {
        balances[stmt.account] = { opening: stmt.openingBalance, closing: stmt.closingBalance, date: stmt.dateTo }
      }

      const fileKey = path.basename(filePath).replace(/[^a-zA-Z0-9]/g, '_')
      for (const tx of stmt.transactions) {
        // ключ по содержимому операции (не зависит от того, под каким счётом
        // её разобрал парсер в двухсчётных файлах)
        const dupKey = tx.docNumber
          ? `${tx.date}|${tx.docNumber}|${tx.debit}|${tx.credit}|${tx.counterpartyInn}|${tx.counterpartyAccount}`
          : ''
        if (dupKey && seen.has(dupKey)) continue
        if (dupKey) seen.add(dupKey)
        allTransactions.push({
          ...tx,
          id: `${fileKey}_${tx.id}`,
          account: stmt.account,
          fileName: path.basename(filePath),
        })
        if (!minDate || tx.date < minDate) minDate = tx.date
        if (!maxDate || tx.date > maxDate) maxDate = tx.date
      }
    }

    // Sort by date desc
    allTransactions.sort((a, b) => b.date.localeCompare(a.date) || b.id.localeCompare(a.id))

    return NextResponse.json({
      transactions: allTransactions,
      accounts: Array.from(accounts),
      balances,
      dateFrom: minDate,
      dateTo: maxDate,
      totalFiles: files.length,
    })
  } catch (e) {
    return NextResponse.json({ error: String(e) }, { status: 500 })
  }
}

export interface BankTransaction {
  id: string
  date: string
  docNumber: string
  debit: number
  credit: number
  balance: number
  counterparty: string
  counterpartyInn: string
  counterpartyAccount: string
  counterpartyBank: string
  purpose: string
  docType: string
}

export interface BankStatement {
  account: string
  bank: string
  dateFrom: string
  dateTo: string
  openingBalance: number
  closingBalance: number
  transactions: BankTransaction[]
}

function parseDate(raw: string): string {
  // DD.MM.YYYY → YYYY-MM-DD
  const parts = raw.trim().split('.')
  if (parts.length === 3) return `${parts[2]}-${parts[1]}-${parts[0]}`
  return raw.trim()
}

function parseAmount(raw: string): number {
  if (!raw || raw.trim() === '') return 0
  return parseFloat(raw.trim().replace(/\s/g, '').replace(',', '.')) || 0
}

export function parse1CStatement(text: string): BankStatement {
  const lines = text.split('\n').map(l => l.trim()).filter(Boolean)

  const header: Record<string, string> = {}
  const transactions: BankTransaction[] = []

  let inDocument = false
  let currentDoc: Record<string, string> = {}
  let txIndex = 0

  for (const line of lines) {
    if (line === 'СекцияДокумент' || line.startsWith('СекцияДокумент=')) {
      inDocument = true
      currentDoc = { docType: line.includes('=') ? line.split('=')[1] : 'Документ' }
      continue
    }

    if (line === 'КонецДокумента') {
      if (Object.keys(currentDoc).length > 0) {
        const debit = parseAmount(currentDoc['СуммаДт'] || currentDoc['Сумма'] || '')
        const credit = parseAmount(currentDoc['СуммаКт'] || '')

        // For ВТБ: single Сумма field + flag direction
        let finalDebit = debit
        let finalCredit = credit
        if (debit > 0 && credit === 0 && !currentDoc['СуммаДт']) {
          // Check ВидОперации or payer/receiver to determine direction
          const payerAccount = currentDoc['ПлательщикСчет'] || ''
          const mainAccount = header['РасчСчет'] || ''
          if (payerAccount === mainAccount) {
            finalDebit = debit
            finalCredit = 0
          } else {
            finalDebit = 0
            finalCredit = debit
          }
        }

        // Determine direction: if our account is the receiver → credit (incoming)
        const mainAccount = header['РасчСчет'] || ''
        const isIncoming =
          currentDoc['ПолучательСчет'] === mainAccount ||
          currentDoc['ПолучательИНН'] === header['ИНН'] ||
          finalCredit > 0

        // For incoming: counterparty = Плательщик (the one who sent us money)
        // For outgoing: counterparty = Получатель (the one we paid)
        const cpName = isIncoming
          ? currentDoc['Плательщик1'] || currentDoc['Плательщик'] || currentDoc['ПлательщикНазвание'] || ''
          : currentDoc['Получатель1'] || currentDoc['Получатель'] || currentDoc['ПолучательНазвание'] || ''

        const cpInn = isIncoming
          ? currentDoc['ПлательщикИНН'] || ''
          : currentDoc['ПолучательИНН'] || ''

        const cpAccount = isIncoming
          ? currentDoc['ПлательщикСчет'] || ''
          : currentDoc['ПолучательСчет'] || ''

        const cpBank = isIncoming
          ? currentDoc['ПлательщикБанк1'] || currentDoc['ПлательщикБанк'] || ''
          : currentDoc['ПолучательБанк1'] || currentDoc['ПолучательБанк'] || ''

        transactions.push({
          id: `tx-${txIndex++}`,
          date: parseDate(currentDoc['Дата'] || ''),
          docNumber: currentDoc['Номер'] || '',
          debit: finalDebit,
          credit: finalCredit,
          balance: parseAmount(currentDoc['ОстатокДт'] || currentDoc['ОстатокКт'] || ''),
          counterparty: cpName,
          counterpartyInn: cpInn,
          counterpartyAccount: cpAccount,
          counterpartyBank: cpBank,
          purpose: currentDoc['НазначениеПлатежа'] || '',
          docType: currentDoc['docType'] || '',
        })
      }
      inDocument = false
      currentDoc = {}
      continue
    }

    const eqIdx = line.indexOf('=')
    if (eqIdx === -1) continue
    const key = line.slice(0, eqIdx).trim()
    const value = line.slice(eqIdx + 1).trim()

    if (inDocument) {
      currentDoc[key] = value
    } else {
      header[key] = value
    }
  }

  return {
    account: header['РасчСчет'] || '',
    bank: header['Получатель'] || header['Отправитель'] || 'ВТБ',
    dateFrom: parseDate(header['ДатаНачала'] || ''),
    dateTo: parseDate(header['ДатаКонца'] || ''),
    openingBalance: parseAmount(header['НачальныйОстаток'] || ''),
    closingBalance: parseAmount(header['КонечныйОстаток'] || ''),
    transactions,
  }
}

export async function readFileAs1251(file: File): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader()
    reader.onload = (e) => resolve(e.target?.result as string)
    reader.onerror = reject
    reader.readAsText(file, 'windows-1251')
  })
}

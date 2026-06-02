export interface BankTransaction {
  id: string
  date: string
  docNumber: string
  debit: number
  credit: number
  counterparty: string
  counterpartyInn: string
  counterpartyAccount: string
  counterpartyBank: string
  purpose: string
}

export interface BankStatement {
  account: string
  dateFrom: string
  dateTo: string
  openingBalance: number
  closingBalance: number
  transactions: BankTransaction[]
}

function parseDate(raw: string): string {
  const parts = raw.trim().split('.')
  if (parts.length === 3) return `${parts[2]}-${parts[1]}-${parts[0]}`
  return raw.trim()
}

function parseAmount(raw: string): number {
  if (!raw || raw.trim() === '') return 0
  return parseFloat(raw.trim().replace(/\s/g, '').replace(',', '.')) || 0
}

export function parse1CStatementText(text: string): BankStatement {
  const lines = text.split('\n').map((l: string) => l.trim()).filter(Boolean)

  const header: Record<string, string> = {}
  const transactions: BankTransaction[] = []

  let inDocument = false
  let currentDoc: Record<string, string> = {}
  let txIndex = 0

  for (const line of lines) {
    if (line === 'КонецРасчСчет') { inDocument = false; continue }

    if (line.startsWith('СекцияДокумент')) {
      inDocument = true
      currentDoc = { docType: line.includes('=') ? line.split('=')[1] : 'Документ' }
      continue
    }

    if (line === 'КонецДокумента') {
      if (Object.keys(currentDoc).length > 0) {
        const debit = parseAmount(currentDoc['СуммаДт'] || currentDoc['Сумма'] || '')
        const credit = parseAmount(currentDoc['СуммаКт'] || '')

        let finalDebit = debit
        let finalCredit = credit

        if (debit > 0 && credit === 0 && !currentDoc['СуммаДт']) {
          const payerAccount = currentDoc['ПлательщикСчет'] || ''
          const mainAccount = header['РасчСчет'] || ''
          if (payerAccount === mainAccount) {
            finalDebit = debit; finalCredit = 0
          } else {
            finalDebit = 0; finalCredit = debit
          }
        }

        const mainAccount = header['РасчСчет'] || ''
        const isIncoming =
          currentDoc['ПолучательСчет'] === mainAccount ||
          finalCredit > 0

        const cpName = isIncoming
          ? currentDoc['Плательщик1'] || currentDoc['Плательщик'] || ''
          : currentDoc['Получатель1'] || currentDoc['Получатель'] || ''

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
          id: `${mainAccount}-${txIndex++}`,
          date: parseDate(currentDoc['Дата'] || ''),
          docNumber: currentDoc['Номер'] || '',
          debit: finalDebit,
          credit: finalCredit,
          counterparty: cpName,
          counterpartyInn: cpInn,
          counterpartyAccount: cpAccount,
          counterpartyBank: cpBank,
          purpose: currentDoc['НазначениеПлатежа'] || '',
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
    dateFrom: parseDate(header['ДатаНачала'] || ''),
    dateTo: parseDate(header['ДатаКонца'] || ''),
    openingBalance: parseAmount(header['НачальныйОстаток'] || ''),
    closingBalance: parseAmount(header['КонечныйОстаток'] || ''),
    transactions,
  }
}

export interface ManualAccount {
  id: string            // ключ для React
  label: string
  type: 'overdraft' | 'loan' | 'deposit'
  baseBalance: number   // остаток-долг на baseDate (положительный = долг банку)
  baseDate: string      // дата остатка; выписки ПОСЛЕ неё авто-корректируют (выдача +, гашение −)
  bank: string
  contractKey: string   // подстрока № договора в назначении платежа для авто-зачисления/списания
}

export const ACCOUNT_BANKS: Record<string, string> = {
  '40702810302350004551': 'Уралсиб',
  '40702810602350004167': 'Уралсиб',
  '40702810602359004168': 'Уралсиб',
  '40702810900810100775': 'ВТБ',
  '40702810413660000046': 'ВТБ',
  '40702810908000056667': 'Сбербанк',
}

// Счета, которые не показываем в фильтре выписок (служебный овердрафтный счёт)
export const HIDDEN_ACCOUNTS: string[] = ['45201810302350000187']

// Договорные остатки. baseBalance — долг на baseDate; выписки после baseDate
// авто-корректируют остаток (выдача по договору +, гашение −) по contractKey.
export const MANUAL_ACCOUNTS: ManualAccount[] = [
  {
    id: 'GD1-00013',
    label: 'Кредит ВКЛ №13',
    type: 'loan',
    baseBalance: 7_338_000,   // 8 038 000 − выдача 700 000 (выписка 29.06); выдача по ВКЛ идёт В МИНУС
    baseDate: '2026-06-30',
    bank: 'Уралсиб',
    contractKey: 'GD1/00013',
  },
  {
    id: '8G1-00023',
    label: 'Овердрафт №23',
    type: 'overdraft',
    baseBalance: 11_473_609,   // ДОЛГ = лимит 11 600 000 − свободный остаток 126 391 (гашение 123 115 от 01.07)
    baseDate: '2026-07-01',
    bank: 'Уралсиб',
    contractKey: '8G1/00023',
  },
]

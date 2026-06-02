export interface ManualAccount {
  account: string
  label: string
  type: 'overdraft' | 'loan' | 'deposit'
  balance: number
  balanceDate: string
  bank: string
}

export const ACCOUNT_BANKS: Record<string, string> = {
  '40702810302350004551': 'Уралсиб',
  '40702810602350004167': 'Уралсиб',
  '40702810602359004168': 'Уралсиб',
  '40702810900810100775': 'ВТБ',
  '40702810413660000046': 'ВТБ',
  '40702810908000056667': 'Сбербанк',
  '45201810302350000187': 'Уралсиб · Овердрафт',
}

export const MANUAL_ACCOUNTS: ManualAccount[] = [
  {
    account: '45201810302350000187',
    label: 'Овердрафт',
    type: 'overdraft',
    balance: -6_198_475.61,
    balanceDate: '2026-05-27',
    bank: 'Уралсиб',
  },
]

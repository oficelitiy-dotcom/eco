import type { Metadata } from 'next'

export const metadata: Metadata = {
  title: 'ЭКОГРАД — банк / выписки',
  description: 'Движения по счетам, остатки, кредит ВКЛ и овердрафт — из выписок 1С',
}

export default function BankLayout({ children }: { children: React.ReactNode }) {
  return children
}

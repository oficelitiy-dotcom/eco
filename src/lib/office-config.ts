export const FRACTIONS = [
  'тюк картон', 'картон', 'архив', 'книга', 'газета',
  'Стрейч', 'Пвд', 'Пвд цвет', 'Стрейч цвет', 'пвд пупырка',
  'биг бег 2', 'биг бег 4', 'ПЭТ', 'Канистра', 'канистра пищ',
  'Канистра химия', 'ПП ящик', 'ПНД труба', 'флаконы', 'пнд пленка прозрачная',
] as const

export type Fraction = string

export interface PricingRow {
  id: string
  buyer: string         // Покупатель
  product: Fraction     // Наименование товара
  factoryPrice: number  // Цена комбинат, с НДС (тюк)
  transitPrice: number  // Цена транзита
  vatRate: number       // Ставка НДС (%)
  attention: string     // Внимание
  profit: number        // Прибыль
  expenses: number      // Расходы
  comment: string       // Комментарий
}

export interface Shipment {
  id: string
  date: string
  supplier: string      // Поставщик
  counterparty: string
  fraction: string
  vehicle: string       // Авто
  transitPrice: number  // Цена транзита
  weight: number
  price: number
  amount: number
}

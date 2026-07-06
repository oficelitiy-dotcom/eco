export type PaymentDayType = 'calendar' | 'bank' | 'prepayment'

export interface Buyer {
  name: string
  inn: string
  paymentDays: number | null   // null = предоплата
  paymentDayType: PaymentDayType
}

export const BUYERS: Buyer[] = [
  { name: 'ББФ',                          inn: '3254005978', paymentDays: 27, paymentDayType: 'calendar' },
  { name: 'ВЗП-Композит',                 inn: '3525372170', paymentDays: 10, paymentDayType: 'calendar' },
  { name: 'Вторсырье',                    inn: '3123330702', paymentDays: 60, paymentDayType: 'calendar' },
  { name: 'ДПЛ-ПОЛИМЕР',                  inn: '4015004527', paymentDays: 10, paymentDayType: 'bank' },
  { name: 'Кастор-К',                     inn: '6732162970', paymentDays: 5,  paymentDayType: 'bank' },
  { name: 'Л-Пак',                        inn: '4825047455', paymentDays: 5,  paymentDayType: 'bank' },
  { name: 'ОБК',                          inn: '5751051368', paymentDays: 60, paymentDayType: 'calendar' },
  { name: 'ОМП Групп',                    inn: '5720023917', paymentDays: 14, paymentDayType: 'calendar' },
  { name: 'ПЗБМ',                         inn: '4028051436', paymentDays: 30, paymentDayType: 'calendar' },
  { name: 'Полимерика',                   inn: '6700039879', paymentDays: 30, paymentDayType: 'calendar' },
  { name: 'Пролетарий',                   inn: '3229000246', paymentDays: 7,  paymentDayType: 'bank' },
  { name: 'Промсталь',                    inn: '7751276020', paymentDays: 27, paymentDayType: 'calendar' },
  { name: 'Рециклен',                     inn: '7727181433', paymentDays: 30, paymentDayType: 'calendar' },
  { name: 'Рустара плюс',                 inn: '9728061252', paymentDays: 30, paymentDayType: 'calendar' },
  { name: 'РЗП',                          inn: '3627033307', paymentDays: 14, paymentDayType: 'bank' },
  { name: 'Создатель',                    inn: '4000005077', paymentDays: 14, paymentDayType: 'calendar' },
  { name: 'Софтекс',                      inn: '5754023545', paymentDays: 14, paymentDayType: 'calendar' },
  { name: 'Сырьевая Самарская компания',  inn: '6312187309', paymentDays: 5,  paymentDayType: 'bank' },
  { name: 'ТД Бумкарт',                   inn: '9721064984', paymentDays: 30, paymentDayType: 'calendar' },
  { name: 'Техинвест плюс',               inn: '5751037349', paymentDays: 30, paymentDayType: 'calendar' },
  { name: 'Технопласт',                   inn: '4025083912', paymentDays: 5,  paymentDayType: 'bank' },
  { name: 'Технопласт МСК',               inn: '7751146373', paymentDays: 5,  paymentDayType: 'bank' },
  { name: 'ИП Фиалкаускас Саулюс Витаутасович', inn: '575207302703', paymentDays: 5, paymentDayType: 'bank' },
  { name: 'Экотрейдресурс',               inn: '3662216906', paymentDays: 14, paymentDayType: 'calendar' },
  { name: 'РРК СПБ',                      inn: '7805740113', paymentDays: 14, paymentDayType: 'calendar' },
  { name: 'ПСК Геодор',                   inn: '6449033965', paymentDays: 14, paymentDayType: 'calendar' },
  { name: 'ПК Миропласт',                 inn: '4029062670', paymentDays: 14, paymentDayType: 'calendar' },
  { name: 'ЭкоСтрой',                     inn: '9719087864', paymentDays: 30, paymentDayType: 'calendar' },
  { name: 'Экополимер',                   inn: '6700026598', paymentDays: 21, paymentDayType: 'calendar' },
  { name: 'Федор Мценск',                 inn: '',           paymentDays: 10, paymentDayType: 'calendar' },
  { name: 'ИП Зарубин',                   inn: '',           paymentDays: 60, paymentDayType: 'calendar' },
  { name: 'Минеральный завод',            inn: '',           paymentDays: null, paymentDayType: 'prepayment' },
  { name: 'Фабрика пленок Воронеж',       inn: '',           paymentDays: null, paymentDayType: 'prepayment' },
  { name: 'Ресайкл Полимер Групп',        inn: '6800008641', paymentDays: 14, paymentDayType: 'calendar' },  // ИНН из банка; срок уточнить
  { name: 'Россош Экопласт',              inn: '',           paymentDays: 14, paymentDayType: 'calendar' },  // нужен ИНН (в банке платит как «ООО РосЭкопласт»)
]

export const BUYERS_BY_NAME = Object.fromEntries(BUYERS.map(b => [b.name.toLowerCase(), b]))

// Нормализация имени: lowercase, Ё→Е, убираем ведущую правовую форму
// (ООО/ИП/...), кавычки, дефисы и пробелы
function normName(s: string): string {
  return s
    .toLowerCase()
    .replace(/ё/g, 'е')
    .replace(/^(ооо|оао|зао|ао|ип|пк|тд)\s+/, '')   // ведущая правовая форма
    .replace(/["'«».,]/g, '')
    .replace(/[-\s]+/g, '')
}

const BUYERS_NORM = BUYERS.map(b => ({ key: normName(b.name), buyer: b }))

export function findBuyer(name: string): Buyer | undefined {
  const n = normName(name)
  if (!n) return undefined
  // 1) точное совпадение нормализованных имён
  const exact = BUYERS_NORM.find(x => x.key === n)
  if (exact) return exact.buyer
  // 2) поиск по подстроке (только для имён ≥4 символов, чтобы избежать ложных)
  if (n.length >= 4) {
    const part = BUYERS_NORM.find(x => x.key.length >= 4 && (x.key.includes(n) || n.includes(x.key)))
    if (part) return part.buyer
  }
  return undefined
}

// Поиск покупателя по ИНН (надёжнее имени)
export function findBuyerByInn(inn: string): Buyer | undefined {
  if (!inn) return undefined
  return BUYERS.find(b => b.inn === inn)
}

export function formatPaymentTerm(buyer: Buyer): string {
  if (buyer.paymentDays === null) return 'Предоплата'
  const type = buyer.paymentDayType === 'calendar' ? 'кал.дн.' : 'банк.дн.'
  return `${buyer.paymentDays} ${type}`
}

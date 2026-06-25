export type PaymentMethod = 'cash' | 'bank' | 'both'

export interface Supplier {
  name: string          // Название компании
  contact: string       // Имя контакта
  sells: string         // Что продаёт
  payment: PaymentMethod // нал / безнал / нал-безнал
  phone: string         // Номер телефона
}

export const SUPPLIERS: Supplier[] = [
  { name: 'Агроторг Брянск',        contact: 'Евгений',            sells: 'Картон',                                   payment: 'bank', phone: '89605518812' },
  { name: 'Агроторг Курск',         contact: 'Антон',              sells: 'Картон',                                   payment: 'bank', phone: '89085117225' },
  { name: 'Магнит Орел',            contact: 'Константин',         sells: 'Картон',                                   payment: 'bank', phone: '89536118551' },
  { name: 'Магнит Смоленск',        contact: 'Марина Игоревна',    sells: 'Картон',                                   payment: 'bank', phone: '89206642234' },
  { name: 'Тандем Калуга',          contact: 'Сергей',             sells: 'Картон',                                   payment: 'bank', phone: '89109123415' },
  { name: 'Сергей Тула',            contact: 'Сергей',             sells: 'Картон',                                   payment: 'bank', phone: '89639314999' },
  { name: 'Тарас',                  contact: '',                   sells: '',                                         payment: 'cash', phone: '89206096999' },
  { name: 'Гофротара',              contact: 'Максим',             sells: 'Картон',                                   payment: 'cash', phone: '89532995709' },
  { name: 'Чистая планета',         contact: 'Антон',              sells: '',                                         payment: 'bank', phone: '89191918000' },
  { name: 'Метро Курск',            contact: 'Роман',              sells: 'картон/пленка/ящики',                      payment: 'bank', phone: '89611905672' },
  { name: 'Глобалтрейд',            contact: 'Ольга',              sells: 'картон/пленка/ящики',                      payment: 'bank', phone: '89632122200' },
  { name: 'ИП Голафаев',            contact: 'Юлия',               sells: 'картон',                                   payment: 'bank', phone: '89206010305' },
  { name: 'ИП Алексеев',            contact: 'Валерий Леонидович', sells: 'картон',                                   payment: 'bank', phone: '89802963113' },
  { name: 'Владимир Людиново',      contact: 'Владимир',           sells: 'картон/пленка/книги/шпагат',               payment: 'cash', phone: '89533250606' },
  { name: 'Брянконфи',              contact: 'Ольга',              sells: 'картон',                                   payment: 'bank', phone: '89610028258' },
  { name: 'Комоза',                 contact: 'Анатолий Васильевич', sells: 'картон',                                  payment: 'cash', phone: '89102374700' },
  { name: 'Сергей Курск (ИП Исаев)', contact: 'Сергей',            sells: 'картон/пленка/бэги',                       payment: 'both', phone: '89207030652' },
  { name: 'Александр Саб Курск',    contact: 'Александр',          sells: 'картон/пленка/канистра/пэт',               payment: 'both', phone: '89300373031' },
  { name: 'Марина Курск Экологика', contact: 'Марина',             sells: 'картон/пленка/архив',                      payment: 'both', phone: '89066926066' },
  { name: 'Пропласт',               contact: 'Андрей',             sells: 'картон/пленка/ящики/архив/книги/пнд',      payment: 'both', phone: '89222897770' },
  { name: 'Антон Сухиничи',         contact: 'Антон',              sells: 'картон/пленка/ящики/архив/книги/пнд',      payment: 'cash', phone: '89206121196' },
  { name: 'Предо',                  contact: 'Владимир',           sells: 'картон/пленка',                            payment: 'both', phone: '89251302315' },
  { name: 'Цессор',                 contact: 'Святослав',          sells: 'картон',                                   payment: 'both', phone: '89999809212' },
  { name: 'Дина Орел',              contact: 'Дина',               sells: 'картон',                                   payment: 'bank', phone: '89103083900' },
  { name: 'Виталий',                contact: 'Виталий',            sells: 'картон',                                   payment: 'bank', phone: '89036443299' },
  { name: 'СелемНорд',              contact: 'Елена',              sells: 'картон',                                   payment: 'bank', phone: '89066263689' },
  { name: 'СМ Технопарк',           contact: 'Александр',          sells: 'картон',                                   payment: 'bank', phone: '89107874790' },
  { name: 'Зафар Калуга-Тара',      contact: 'Зафар',              sells: 'картон/пленка/биг-беги',                   payment: 'both', phone: '89036350994' },
  { name: 'Юрий Орел',              contact: 'Юрий',               sells: 'картон/пленка',                            payment: 'cash', phone: '89155002036' },
  { name: 'Анатолий Орел',          contact: 'Анатолий',           sells: 'картон/пленка/архив/биг-беги',             payment: 'both', phone: '8920088438' },
  { name: 'Алексей, Производственный завод', contact: 'Алексей',   sells: 'картон',                                   payment: 'cash', phone: '89534708456' },
  { name: 'Сергей Орел',            contact: 'Сергей',             sells: 'картон',                                   payment: 'cash', phone: '89038818348' },
  { name: 'Аня менеджер',           contact: 'Аня',                sells: 'картон/пленка',                            payment: 'both', phone: '8962139246' },
]

export const SUPPLIERS_BY_NAME = Object.fromEntries(SUPPLIERS.map(s => [s.name.toLowerCase(), s]))

export function findSupplier(name: string): Supplier | undefined {
  return SUPPLIERS_BY_NAME[name.toLowerCase()]
}

export function formatPayment(p: PaymentMethod): string {
  return p === 'cash' ? 'нал' : p === 'bank' ? 'безнал' : 'нал/безнал'
}

export function formatPhone(phone: string): string {
  if (!phone) return '—'
  // 89605518812 -> +7 (960) 551-88-12
  const d = phone.replace(/\D/g, '')
  if (d.length === 11) return `+7 (${d.slice(1, 4)}) ${d.slice(4, 7)}-${d.slice(7, 9)}-${d.slice(9)}`
  return phone
}

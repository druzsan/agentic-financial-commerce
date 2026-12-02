// Numbers, amounts and dates the German way.

const euros = new Intl.NumberFormat('de-DE', { style: 'currency', currency: 'EUR' })
const numbers = new Intl.NumberFormat('de-DE', { maximumFractionDigits: 0 })
const percents = new Intl.NumberFormat('de-DE', {
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
})
const days = new Intl.DateTimeFormat('de-DE', { dateStyle: 'medium' })
const months = new Intl.DateTimeFormat('de-DE', { month: 'short', year: 'numeric' })
const moments = new Intl.DateTimeFormat('de-DE', { dateStyle: 'short', timeStyle: 'medium' })

export const euro = (amount: string | number) => euros.format(Number(amount))
export const whole = (value: number) => numbers.format(value)
export const percent = (value: string | number) => `${percents.format(Number(value))} %`
export const day = (date: string) => days.format(new Date(date))
export const month = (date: string) => months.format(new Date(date))
export const moment = (date: string) => moments.format(new Date(date))

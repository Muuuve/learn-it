/**
 * Russian pluralization: 1 отзыв, 2 отзыва, 5 отзывов.
 * @param {number} count
 * @param {[string, string, string]} forms [one, few, many]
 */
export function pluralize(count, forms) {
  const n = Math.abs(Number(count)) || 0
  const n100 = n % 100
  const n10 = n % 10
  const [one, few, many] = forms

  if (n100 >= 11 && n100 <= 14) return many
  if (n10 === 1) return one
  if (n10 >= 2 && n10 <= 4) return few
  return many
}

export function pluralPhrase(count, forms) {
  return `${count} ${pluralize(count, forms)}`
}

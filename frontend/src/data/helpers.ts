import {
  DEMO_TODAY,
  UNIT_KG,
  archives,
  communes,
  departments,
  markets,
  products,
  releves,
} from './mock'
import type { Commune, Department, Market, PriceType, Product, ProductId, Releve, Unit } from './mock'

export { historyFor } from './mock'

// ---------- Fraîcheur ----------
export type Freshness = 'recent' | 'prudence' | 'ancien'

/** Seuils provisoires (à fixer avec SLAC sarl) : < 7 j récent, 7 à 15 j prudence, > 15 j ancien. */
export function daysSince(date: string): number {
  const ms = new Date(DEMO_TODAY + 'T00:00:00').getTime() - new Date(date + 'T00:00:00').getTime()
  return Math.round(ms / 86_400_000)
}

export function freshness(date: string): Freshness {
  const d = daysSince(date)
  if (d < 7) return 'recent'
  if (d <= 15) return 'prudence'
  return 'ancien'
}

export function agoLabel(date: string): string {
  const d = daysSince(date)
  if (d <= 0) return "aujourd'hui"
  if (d === 1) return 'hier'
  return `il y a ${d} j`
}

// ---------- Formatage ----------
const MONTHS = ['janv.', 'févr.', 'mars', 'avr.', 'mai', 'juin', 'juil.', 'août', 'sept.', 'oct.', 'nov.', 'déc.']

export function formatDate(date: string, withYear = true): string {
  const d = new Date(date + 'T00:00:00')
  return `${d.getDate()} ${MONTHS[d.getMonth()]}${withYear ? ' ' + d.getFullYear() : ''}`
}

export function fcfa(n: number): string {
  return Math.round(n).toLocaleString('fr-FR').replace(/\s/g, ' ')
}

export function convert(pricePerKg: number, unit: Unit): number {
  return pricePerKg * UNIT_KG[unit]
}

export const UNIT_LABEL: Record<Unit, string> = {
  kg: 'kg',
  sac: 'sac de 100 kg',
  bassine: 'bassine (~25 kg)',
}

export const UNIT_SHORT: Record<Unit, string> = { kg: 'Au kilo', sac: 'Sac (100 kg)', bassine: 'Bassine (~25 kg)' }

export const TYPE_LABEL: Record<PriceType, string> = {
  'bord-champ': 'Bord-champ',
  gros: 'Gros',
  detail: 'Détail',
}

export const TYPE_HINT: Record<PriceType, string> = {
  'bord-champ': 'Payé au producteur, au champ ou à la ferme',
  gros: 'Sac entier, au magasin du marché',
  detail: 'Petites quantités, au consommateur',
}

export function rangeText(min: number, max: number, unit: Unit = 'kg'): string {
  const a = fcfa(convert(min, unit))
  const b = fcfa(convert(max, unit))
  return a === b ? `${a} FCFA` : `${a} – ${b} FCFA`
}

// ---------- Accès aux référentiels ----------
export const getProduct = (id: string | undefined): Product | undefined => products.find((p) => p.id === id)
export const getDepartment = (id: string | undefined): Department | undefined => departments.find((d) => d.id === id)
export const getCommune = (id: string | undefined): Commune | undefined => communes.find((c) => c.id === id)
export const getMarket = (id: string | undefined): Market | undefined => markets.find((m) => m.id === id)

export const communesOf = (departmentId: string) => communes.filter((c) => c.departmentId === departmentId)
export const marketsOfCommune = (communeId: string) => markets.filter((m) => m.communeId === communeId)
export const marketsOfDepartment = (departmentId: string) =>
  markets.filter((m) => getCommune(m.communeId)?.departmentId === departmentId)

export function marketPath(m: Market) {
  const c = getCommune(m.communeId)!
  const d = getDepartment(c.departmentId)!
  return { commune: c, department: d }
}

// ---------- Relevés ----------
export function relevesFor(opts: { productId?: ProductId; marketIds?: string[]; type?: PriceType }): Releve[] {
  return releves.filter(
    (r) =>
      (!opts.productId || r.productId === opts.productId) &&
      (!opts.marketIds || opts.marketIds.includes(r.marketId)) &&
      (!opts.type || r.type === opts.type),
  )
}

/** Relevé à afficher pour un produit dans un marché : type demandé, sinon le plus récent. */
export function releveFor(productId: ProductId, marketId: string, type?: PriceType): Releve | undefined {
  const list = relevesFor({ productId, marketIds: [marketId] })
  if (type) return list.find((r) => r.type === type)
  return [...list].sort((a, b) => b.date.localeCompare(a.date))[0]
}

export function archiveFor(productId: ProductId, marketId: string): Releve | undefined {
  return archives.find((r) => r.productId === productId && r.marketId === marketId)
}

export const median = (r: { min: number; max: number }) => (r.min + r.max) / 2

// ---------- Synthèse de zone ----------
export interface Synthesis {
  min: number
  max: number
  median: number
  marketCount: number
  releveCount: number
  from: string
  to: string
  releves: Releve[]
}

/** Une synthèse ne mélange jamais produits ni types de prix ; elle dit sur quoi elle repose. */
export function synthesize(productId: ProductId, marketIds: string[], type: PriceType): Synthesis | undefined {
  const list = relevesFor({ productId, marketIds, type })
  if (list.length === 0) return undefined
  const dates = list.map((r) => r.date).sort()
  const medians = list.map(median).sort((a, b) => a - b)
  const mid = Math.floor(medians.length / 2)
  return {
    min: Math.min(...list.map((r) => r.min)),
    max: Math.max(...list.map((r) => r.max)),
    median: medians.length % 2 ? medians[mid] : (medians[mid - 1] + medians[mid]) / 2,
    marketCount: new Set(list.map((r) => r.marketId)).size,
    releveCount: list.length,
    from: dates[0],
    to: dates[dates.length - 1],
    releves: list,
  }
}

/** Type de prix le mieux couvert pour un produit dans une zone (pour l'affichage par défaut). */
export function bestType(productId: ProductId, marketIds: string[]): PriceType {
  const counts: Record<PriceType, number> = { 'bord-champ': 0, gros: 0, detail: 0 }
  relevesFor({ productId, marketIds }).forEach((r) => counts[r.type]++)
  return (Object.keys(counts) as PriceType[]).sort((a, b) => counts[b] - counts[a])[0]
}

export function synthesisText(s: Synthesis): string {
  const m = s.marketCount > 1 ? `${s.marketCount} marchés` : '1 marché'
  return s.from === s.to
    ? `${m}, relevé du ${formatDate(s.to, false)}`
    : `${m}, relevés du ${formatDate(s.from, false)} au ${formatDate(s.to, false)}`
}

// ---------- Recherche tolérante aux fautes et aux accents ----------
export function normalize(s: string): string {
  return s
    .normalize('NFD')
    .replace(/[̀-ͯ]/g, '')
    .toLowerCase()
    .replace(/[^a-z0-9 ]/g, ' ')
    .trim()
}

function distance(a: string, b: string): number {
  const dp = Array.from({ length: a.length + 1 }, (_, i) => [i, ...Array(b.length).fill(0)])
  for (let j = 1; j <= b.length; j++) dp[0][j] = j
  for (let i = 1; i <= a.length; i++)
    for (let j = 1; j <= b.length; j++)
      dp[i][j] = Math.min(dp[i - 1][j] + 1, dp[i][j - 1] + 1, dp[i - 1][j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1))
  return dp[a.length][b.length]
}

/** Vrai si chaque mot de la requête ressemble à un mot du texte (préfixe ou au plus 1–2 fautes). */
export function fuzzyMatch(query: string, text: string): boolean {
  const words = normalize(text).split(/\s+/)
  return normalize(query)
    .split(/\s+/)
    .filter(Boolean)
    .some((q) =>
      words.some((w) => w.startsWith(q) || (q.length >= 4 && distance(q, w.slice(0, q.length + 1)) <= (q.length > 6 ? 2 : 1))),
    )
}

export interface SearchResults {
  products: Product[]
  departments: Department[]
  communes: Commune[]
  markets: Market[]
}

export function search(query: string): SearchResults {
  if (!normalize(query)) return { products: [], departments: [], communes: [], markets: [] }
  return {
    products: products.filter((p) => fuzzyMatch(query, `${p.fr} ${p.yo} ${p.variety} ${p.varietyYo}`)),
    departments: departments.filter((d) => fuzzyMatch(query, `${d.fr} ${d.yo}`)),
    communes: communes.filter((c) => fuzzyMatch(query, `${c.fr} ${c.yo}`)),
    markets: markets.filter((m) => fuzzyMatch(query, `${m.fr} ${m.yo} ${m.locality}`)),
  }
}

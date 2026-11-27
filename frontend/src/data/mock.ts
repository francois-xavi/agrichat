// Données FACTICES de la maquette (cahier des charges, section 10).
// Aucun de ces prix n'est réel : ils servent uniquement à tester le parcours.
// Hiérarchie : département > commune > localité > marché. Le prix vit au niveau du marché.

export type ProductId = 'mais' | 'soja'
export type PriceType = 'bord-champ' | 'gros' | 'detail'
export type Unit = 'kg' | 'sac' | 'bassine'

export interface Product {
  id: ProductId
  fr: string
  yo: string
  variety: string
  varietyYo: string
  category: string
}

export interface Department {
  id: string
  fr: string
  yo: string
  tagline: string
  description: string
}

export interface Commune {
  id: string
  departmentId: string
  fr: string
  yo: string
  tagline: string
}

export interface Market {
  id: string
  communeId: string
  locality: string
  fr: string
  yo: string
  days: string
  products: ProductId[]
  /** Statut de la collecte : active ou suspendue */
  active: boolean
}

export interface Releve {
  id: string
  productId: ProductId
  marketId: string
  /** Prix en FCFA par kilogramme */
  min: number
  max: number
  type: PriceType
  /** Date du relevé (jamais la date d'import), format AAAA-MM-JJ */
  date: string
  source: string
  ref: string
  agent: string
}

/** Date de référence figée pour que les badges de fraîcheur restent stables en démonstration. */
export const DEMO_TODAY = '2024-11-26'

/** Conversions d'unités (kg par unité). */
export const UNIT_KG: Record<Unit, number> = { kg: 1, sac: 100, bassine: 25 }

export const products: Product[] = [
  {
    id: 'mais',
    fr: 'Maïs',
    yo: 'Àgbàdo',
    variety: 'Maïs blanc grain sec',
    varietyYo: 'Àgbàdo funfun',
    category: 'Céréale vivrière',
  },
  {
    id: 'soja',
    fr: 'Soja',
    yo: 'Sòyà',
    variety: 'Soja grain',
    varietyYo: 'Ẹ̀wà sòyà',
    category: 'Oléagineux & protéine',
  },
]

export const departments: Department[] = [
  {
    id: 'plateau',
    fr: 'Plateau',
    yo: 'Ẹ̀ka Plateau',
    tagline: 'Pôle céréalier & frontalier',
    description:
      "Bassin de production majeur pour le maïs blanc et le soja grain. Carrefour d'échanges agricoles frontalier avec le Nigeria.",
  },
  {
    id: 'oueme',
    fr: 'Ouémé',
    yo: 'Ẹ̀ka Ouémé',
    tagline: 'Grands marchés de consommation',
    description:
      "Point d'articulation vers les grands pôles urbains du sud. Pression constante sur les prix au détail et les approvisionnements.",
  },
]

export const communes: Commune[] = [
  { id: 'ketou', departmentId: 'plateau', fr: 'Kétou', yo: 'Ìlú Kétu', tagline: 'Pôle céréalier' },
  { id: 'sakete', departmentId: 'plateau', fr: 'Sakété', yo: 'Ìlú Sakété', tagline: 'Plateau Sud' },
  { id: 'pobe', departmentId: 'plateau', fr: 'Pobè', yo: 'Ìlú Pobè', tagline: 'Carrefour frontalier' },
  { id: 'ifangni', departmentId: 'plateau', fr: 'Ifangni', yo: 'Ìlú Ifangni', tagline: 'Frontière Nigeria' },
  { id: 'adjarra', departmentId: 'oueme', fr: 'Adjarra', yo: 'Ìlú Adjarra', tagline: 'Grand marché périodique' },
  { id: 'porto-novo', departmentId: 'oueme', fr: 'Porto-Novo', yo: 'Àjàṣẹ́', tagline: 'Marché urbain' },
]

export const markets: Market[] = [
  {
    id: 'ketou-central',
    communeId: 'ketou',
    locality: 'Kétou centre',
    fr: 'Marché central de Kétou',
    yo: 'Ọjà Ńlá Kétu',
    days: 'Tous les 4 jours',
    products: ['mais', 'soja'],
    active: true,
  },
  {
    id: 'idigny',
    communeId: 'ketou',
    locality: 'Idigny',
    fr: "Marché d'Idigny",
    yo: 'Ọjà Idigny',
    days: 'Hebdomadaire (vendredi)',
    products: ['mais'],
    active: true,
  },
  {
    id: 'sakete',
    communeId: 'sakete',
    locality: 'Sakété centre',
    fr: 'Marché de Sakété',
    yo: 'Ọjà Sakété',
    days: 'Tous les 5 jours',
    products: ['mais', 'soja'],
    active: true,
  },
  {
    id: 'pobe',
    communeId: 'pobe',
    locality: 'Pobè centre',
    fr: 'Marché central de Pobè',
    yo: 'Ọjà Pobè',
    days: 'Hebdomadaire (jeudi)',
    products: ['mais', 'soja'],
    active: true,
  },
  {
    id: 'ifangni-centre',
    communeId: 'ifangni',
    locality: 'Ifangni centre',
    fr: "Marché d'Ifangni",
    yo: 'Ọjà Ifangni',
    days: 'Tous les 4 jours',
    products: ['mais', 'soja'],
    active: true,
  },
  {
    id: 'ikpinle',
    communeId: 'ifangni',
    locality: 'Ikpinlè',
    fr: "Marché d'Ikpinlè",
    yo: 'Ọjà Ìkpinlè',
    days: 'Tous les 4 jours',
    products: ['mais', 'soja'],
    active: false,
  },
  {
    id: 'adjarra',
    communeId: 'adjarra',
    locality: 'Adjarra centre',
    fr: "Grand marché d'Adjarra",
    yo: 'Ọjà Ńlá Adjarra',
    days: 'Grand marché périodique',
    products: ['mais'],
    active: true,
  },
  {
    id: 'ouando',
    communeId: 'porto-novo',
    locality: 'Ouando',
    fr: 'Marché Ouando (Porto-Novo)',
    yo: 'Ọjà Ouando',
    days: 'Quotidien',
    products: ['mais', 'soja'],
    active: true,
  },
]

/** Derniers relevés (un par produit × marché × type de prix). */
export const releves: Releve[] = [
  { id: 'r1', productId: 'mais', marketId: 'ketou-central', min: 140, max: 150, type: 'gros', date: '2024-11-24', source: 'Coopérative céréalière de Kétou (exemple)', ref: 'KT-2411', agent: 'I. Dossou' },
  { id: 'r2', productId: 'mais', marketId: 'ketou-central', min: 135, max: 145, type: 'bord-champ', date: '2024-11-24', source: 'Coopérative céréalière de Kétou (exemple)', ref: 'KT-2412', agent: 'I. Dossou' },
  { id: 'r3', productId: 'soja', marketId: 'ketou-central', min: 380, max: 400, type: 'gros', date: '2024-11-23', source: 'Coopérative céréalière de Kétou (exemple)', ref: 'KT-2413', agent: 'I. Dossou' },
  { id: 'r4', productId: 'mais', marketId: 'idigny', min: 135, max: 140, type: 'bord-champ', date: '2024-11-22', source: 'Observateur de zone Idigny (exemple)', ref: 'ID-0911', agent: 'A. Salami' },
  { id: 'r5', productId: 'mais', marketId: 'sakete', min: 145, max: 150, type: 'gros', date: '2024-11-25', source: 'Groupement des producteurs de Sakété (exemple)', ref: 'SK-1102', agent: 'B. Adéyèmi' },
  { id: 'r6', productId: 'soja', marketId: 'sakete', min: 370, max: 385, type: 'bord-champ', date: '2024-11-25', source: 'Groupement des producteurs de Sakété (exemple)', ref: 'SK-1103', agent: 'B. Adéyèmi' },
  { id: 'r7', productId: 'mais', marketId: 'pobe', min: 150, max: 160, type: 'gros', date: '2024-11-23', source: 'Relais agricole de Pobè (exemple)', ref: 'PB-3301', agent: 'K. Adebayo' },
  // Cas de test : relevé ancien (gris)
  { id: 'r8', productId: 'soja', marketId: 'pobe', min: 385, max: 395, type: 'gros', date: '2024-11-04', source: 'Enquêteur communal (exemple)', ref: 'PB-3288', agent: 'K. Adebayo' },
  { id: 'r9', productId: 'mais', marketId: 'ifangni-centre', min: 155, max: 165, type: 'gros', date: '2024-11-24', source: 'Relais agraire Ifangni (exemple)', ref: 'IF-0412', agent: 'S. Ogoun' },
  { id: 'r10', productId: 'soja', marketId: 'ifangni-centre', min: 360, max: 370, type: 'bord-champ', date: '2024-11-25', source: 'Relais agraire Ifangni (exemple)', ref: 'IF-0413', agent: 'S. Ogoun' },
  // Cas de test : relevé de prudence (orange)
  { id: 'r11', productId: 'mais', marketId: 'adjarra', min: 175, max: 185, type: 'detail', date: '2024-11-16', source: 'Collectif des marchandes d’Adjarra (exemple)', ref: 'AJ-0207', agent: 'M. Houngbo' },
  { id: 'r12', productId: 'mais', marketId: 'ouando', min: 185, max: 195, type: 'gros', date: '2024-11-23', source: 'Union des commerçants de l’Ouémé (exemple)', ref: 'PN-7710', agent: 'F. Agbo' },
  { id: 'r13', productId: 'soja', marketId: 'ouando', min: 410, max: 430, type: 'detail', date: '2024-11-24', source: 'Union des commerçants de l’Ouémé (exemple)', ref: 'PN-7711', agent: 'F. Agbo' },
]

/** Relevés archivés trop anciens pour négocier (marché sans donnée récente). */
export const archives: Releve[] = [
  { id: 'a1', productId: 'soja', marketId: 'ikpinle', min: 335, max: 345, type: 'bord-champ', date: '2024-09-19', source: 'Équipe d’enquête rurale Plateau-Sud (exemple)', ref: 'IKP-0919', agent: 'Équipe Plateau-Sud' },
]

/**
 * Historique hebdomadaire (jusqu'à 12 semaines) de chaque relevé courant, du plus ancien au plus récent.
 * Données factices construites à partir de petits écarts fixes, identiques à chaque chargement.
 */
const HISTORY_OFFSETS = [-22, -20, -21, -18, -18, -15, -12, -10, -6, 2, -2, 0]

export interface HistoryPoint {
  date: string
  min: number
  max: number
  ref: string
}

export function historyFor(r: Releve, weeks = 8): HistoryPoint[] {
  const scale = r.min > 300 ? 2 : 1
  // Calcul en UTC : évite qu'un fuseau horaire décale les dates d'un jour.
  const end = new Date(r.date + 'T00:00:00Z')
  const points: HistoryPoint[] = HISTORY_OFFSETS.map((off, i) => {
    const d = new Date(end)
    d.setUTCDate(d.getUTCDate() - 7 * (HISTORY_OFFSETS.length - 1 - i))
    const delta = off * scale
    return {
      date: d.toISOString().slice(0, 10),
      min: r.min + delta,
      max: r.max + delta,
      ref: `${r.ref.split('-')[0]}-${String(40 + i).padStart(2, '0')}`,
    }
  })
  return points.slice(-weeks)
}

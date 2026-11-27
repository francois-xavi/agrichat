import { Link, useSearchParams } from 'react-router-dom'
import { ChevronDown, Scale, TrendingDown, TrendingUp } from 'lucide-react'
import { markets, products } from '../data/mock'
import type { PriceType, ProductId, Unit } from '../data/mock'
import { convert, fcfa, formatDate, getCommune, getMarket, getProduct, historyFor, median, releveFor, TYPE_LABEL, UNIT_LABEL } from '../data/helpers'
import { FreshBadge, ListenButton, PageHero, PriceRange, Segmented, Select, UnitToggle } from '../components/ui'
import { LineChart } from '../components/LineChart'

/** Phrase de lecture en une ligne, purement descriptive. */
function readingSentence(values: number[]): string {
  let up = 0
  let down = 0
  for (let i = values.length - 1; i > 0 && values[i] > values[i - 1]; i--) up++
  for (let i = values.length - 1; i > 0 && values[i] < values[i - 1]; i--) down++
  if (up >= 2) return `Le prix monte depuis ${up} semaines.`
  if (down >= 2) return `Le prix baisse depuis ${down} semaines.`
  const first = values[0]
  const last = values[values.length - 1]
  if (Math.abs(last - first) < 3) return 'Le prix est resté stable.'
  return last > first ? 'Le prix est plus haut qu’au début, avec des variations.' : 'Le prix est plus bas qu’au début, avec des variations.'
}

/** P-07 : montrer comment le prix a évolué, sans rien prédire. */
export default function Trends() {
  const [params, setParams] = useSearchParams()
  const product = getProduct(params.get('produit') ?? undefined) ?? getProduct('mais')!
  const withData = markets.filter((m) => releveFor(product.id, m.id))
  const market = withData.find((m) => m.id === params.get('marche')) ?? withData[0]
  const askedType = params.get('type') as PriceType | null
  const releve = (askedType && releveFor(product.id, market.id, askedType)) || releveFor(product.id, market.id)!
  const weeks = Number(params.get('periode') ?? 8)
  const unit = (params.get('unite') as Unit | null) ?? 'kg'
  const set = (patch: Record<string, string>) => {
    const p = new URLSearchParams(params)
    Object.entries(patch).forEach(([k, v]) => p.set(k, v))
    setParams(p, { replace: true })
  }

  const history = historyFor(releve, weeks)
  const values = history.map((h) => Math.round(convert(median(h), unit)))
  const first = values[0]
  const last = values[values.length - 1]
  const delta = last - first
  const pct = ((delta / first) * 100).toFixed(1).replace('.', ',')
  const periodMedian = [...values].sort((a, b) => a - b)[Math.floor(values.length / 2)]
  const reading = readingSentence(values)
  const commune = getCommune(getMarket(market.id)!.communeId)!

  return (
    <div className="space-y-6">
      <PageHero
        title="Comment le prix évolue"
        yo="Báwo ni iye owó ṣe ń yípadà"
        right={<ListenButton text={`${product.variety} au ${market.fr}, prix ${TYPE_LABEL[releve.type].toLowerCase()}. ${reading} Il est passé de ${first} à ${last} francs par ${UNIT_LABEL[unit]} en ${weeks} semaines. Cette courbe montre le passé, pas l'avenir.`} />}
      >
        Le passé des prix, jamais de prévision.
      </PageHero>

      <div className="space-y-4 rounded-3xl bg-white p-4 shadow-sm sm:p-5">
        <div className="flex flex-wrap items-center gap-3">
          <Segmented label="Produit" value={product.id} onChange={(v: ProductId) => set({ produit: v })} dark options={products.map((p) => ({ value: p.id, label: p.fr }))} />
          <Segmented label="Période" value={String(weeks)} onChange={(v) => set({ periode: v })} dark options={['4', '8', '12'].map((w) => ({ value: w, label: `${w} sem.` }))} />
          <UnitToggle unit={unit} onChange={(u) => set({ unite: u })} />
        </div>
        <Select
          label="Marché"
          value={market.id}
          onChange={(v) => set({ marche: v })}
          options={markets.map((m) => ({ value: m.id, label: `${m.fr} (${getCommune(m.communeId)!.fr})${releveFor(product.id, m.id) ? '' : ' — pas de relevé'}`, disabled: !releveFor(product.id, m.id) }))}
        />
      </div>

      <section className="rounded-3xl bg-white p-5 shadow-[0_4px_20px_rgba(18,59,41,0.07)] sm:p-8">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <p className="font-bold text-ink-soft">{market.fr} · prix {TYPE_LABEL[releve.type].toLowerCase()}</p>
            <PriceRange min={releve.min} max={releve.max} unit={unit} size="lg" />
            <div className="mt-2"><FreshBadge date={releve.date} /></div>
          </div>
          <div className={`rounded-2xl px-5 py-3 text-right ${delta > 0 ? 'bg-ocre-pale text-ocre-ink' : delta < 0 ? 'bg-[#dff3e6] text-[#1d6b41]' : 'bg-leaf-soft text-lumen-deep'}`}>
            <p className="flex items-center justify-end gap-1.5 text-2xl font-extrabold">
              {delta > 0 ? <TrendingUp aria-hidden="true" /> : delta < 0 ? <TrendingDown aria-hidden="true" /> : null}
              {delta >= 0 ? '+' : ''}{fcfa(delta)} F
            </p>
            <p className="text-sm font-semibold">{delta >= 0 ? '+' : ''}{pct} % en {weeks} semaines</p>
          </div>
        </div>

        <p className="mt-6 text-lg font-extrabold text-lumen-deep">{reading}</p>
        <LineChart
          title={`Évolution du prix du ${product.fr.toLowerCase()} au ${market.fr} sur ${weeks} semaines`}
          points={history.map((h) => ({
            label: formatDate(h.date, false),
            value: Math.round(convert(median(h), unit)),
            min: convert(h.min, unit),
            max: convert(h.max, unit),
          }))}
          reference={periodMedian}
          referenceLabel={`Milieu ${fcfa(periodMedian)} F`}
        />
        <p className="text-sm text-ink-soft">FCFA / {UNIT_LABEL[unit]} · ligne : prix du milieu de la semaine · zone claire : du plus bas au plus haut.</p>

        <details className="group mt-5 rounded-2xl bg-leaf-soft">
          <summary className="flex min-h-12 cursor-pointer list-none items-center justify-between gap-2 px-4 font-bold text-lumen-deep">
            Voir tous les relevés
            <ChevronDown size={18} className="transition-transform group-open:rotate-180" aria-hidden="true" />
          </summary>
          <div className="overflow-x-auto px-4 pb-4">
            <table className="w-full min-w-[420px] text-left text-sm">
              <thead className="text-ink-soft">
                <tr>
                  <th scope="col" className="py-2">Date</th>
                  <th scope="col" className="py-2">Fourchette</th>
                  <th scope="col" className="py-2">Variation</th>
                </tr>
              </thead>
              <tbody>
                {[...history].reverse().map((h, i, arr) => {
                  const v = Math.round(convert(median(h), unit))
                  const prev = arr[i + 1] ? Math.round(convert(median(arr[i + 1]), unit)) : undefined
                  return (
                    <tr key={h.date} className="border-t border-leaf">
                      <td className="py-2 font-bold">{formatDate(h.date)}</td>
                      <td className="py-2">{fcfa(convert(h.min, unit))} – {fcfa(convert(h.max, unit))} F</td>
                      <td className="py-2">{prev === undefined ? '—' : v === prev ? 'Stable' : `${v > prev ? '+' : ''}${fcfa(v - prev)} F`}</td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
            <p className="mt-2 text-xs text-ink-soft">Source : {releve.source}</p>
          </div>
        </details>
      </section>

      <p className="text-center">
        <Link to={`/comparer?produit=${product.id}&niveau=marches-dept&zone=${commune.departmentId}&type=${releve.type}`} className="inline-flex min-h-11 items-center gap-1.5 font-bold text-lumen hover:underline">
          <Scale size={18} aria-hidden="true" /> Comparer {market.fr} avec les autres marchés
        </Link>
      </p>
    </div>
  )
}

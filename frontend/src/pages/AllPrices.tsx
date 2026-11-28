import { useSearchParams } from 'react-router-dom'
import { RotateCcw, Search } from 'lucide-react'
import { departments, products, releves } from '../data/mock'
import type { PriceType, Unit } from '../data/mock'
import { fuzzyMatch, getMarket, marketPath, TYPE_LABEL } from '../data/helpers'
import { PageHero, Segmented, UnitToggle } from '../components/ui'
import { PriceCard } from '../components/PriceCard'

/** Tous les prix vérifiés, filtrables, du plus récent au plus ancien. */
export default function AllPrices() {
  const [params, setParams] = useSearchParams()
  const produit = params.get('produit') ?? 'tous'
  const dept = params.get('dept') ?? 'tous'
  const type = params.get('type') ?? 'tous'
  const unit = (params.get('unite') as Unit | null) ?? 'kg'
  const q = params.get('q') ?? ''
  const set = (k: string, v: string) => {
    const p = new URLSearchParams(params)
    if (v && v !== 'tous') p.set(k, v)
    else p.delete(k)
    setParams(p, { replace: true })
  }
  const filtered = params.toString() !== ''

  const list = releves
    .filter((r) => produit === 'tous' || r.productId === produit)
    .filter((r) => type === 'tous' || r.type === type)
    .filter((r) => dept === 'tous' || marketPath(getMarket(r.marketId)!).department.id === dept)
    .filter((r) => {
      if (!q) return true
      const m = getMarket(r.marketId)!
      return fuzzyMatch(q, `${m.fr} ${m.locality} ${marketPath(m).commune.fr}`)
    })
    .sort((a, b) => b.date.localeCompare(a.date))

  return (
    <div className="space-y-6">
      <PageHero title="Tous les prix" yo="Gbogbo iye owó">
        Du plus récent au plus ancien.
      </PageHero>

      {/* Filtres */}
      <div className="space-y-3 rounded-3xl bg-white p-4 shadow-sm sm:p-5">
        <div className="relative">
          <Search size={20} className="pointer-events-none absolute left-4 top-1/2 -translate-y-1/2 text-ink-soft" aria-hidden="true" />
          <label htmlFor="price-q" className="sr-only">Rechercher un marché ou une commune</label>
          <input id="price-q" value={q} onChange={(e) => set('q', e.target.value)} placeholder="Marché ou commune : Kétou, Sakété…" className="min-h-12 w-full rounded-2xl border-0 bg-leaf-soft pl-12 pr-4" />
        </div>
        <div className="flex flex-wrap items-center gap-3">
          <Segmented
            label="Produit"
            value={produit}
            onChange={(v) => set('produit', v)}
            dark
            options={[{ value: 'tous', label: 'Tout' }, ...products.map((p) => ({ value: p.id, label: p.fr }))]}
          />
          <Segmented
            label="Département"
            value={dept}
            onChange={(v) => set('dept', v)}
            dark
            options={[{ value: 'tous', label: 'Partout' }, ...departments.map((d) => ({ value: d.id, label: d.fr }))]}
          />
          <Segmented
            label="Type de prix"
            value={type}
            onChange={(v) => set('type', v)}
            dark
            options={[{ value: 'tous', label: 'Tous types' }, ...(['bord-champ', 'gros', 'detail'] as PriceType[]).map((t) => ({ value: t, label: TYPE_LABEL[t] }))]}
          />
          <UnitToggle unit={unit} onChange={(u) => set('unite', u === 'kg' ? '' : u)} />
        </div>
      </div>

      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="font-bold text-ink-soft" aria-live="polite">{list.length} prix</p>
        {filtered && (
          <button type="button" onClick={() => setParams({}, { replace: true })} className="inline-flex min-h-11 items-center gap-1.5 font-bold text-lumen">
            <RotateCcw size={16} aria-hidden="true" /> Tout effacer
          </button>
        )}
      </div>
      <div className="grid gap-5 sm:grid-cols-2 xl:grid-cols-3">
        {list.map((r) => <PriceCard key={r.id} releve={r} unit={unit} />)}
      </div>
      {list.length === 0 && <p className="rounded-3xl bg-white p-8 text-center text-ink-soft">Aucun prix ne correspond. Essayez d'élargir la recherche.</p>}
    </div>
  )
}

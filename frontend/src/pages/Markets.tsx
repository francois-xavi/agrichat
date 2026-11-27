import { useState } from 'react'
import { Link } from 'react-router-dom'
import { ArrowRight, CalendarDays, Search } from 'lucide-react'
import { departments, markets, products } from '../data/mock'
import type { Market } from '../data/mock'
import { fcfa, fuzzyMatch, getCommune, marketPath, relevesFor } from '../data/helpers'
import { FreshBadge, PageHero, PhotoPlaceholder, Segmented } from '../components/ui'

function lastDate(m: Market) {
  return relevesFor({ marketIds: [m.id] }).map((r) => r.date).sort().pop() ?? ''
}

function MarketCard({ m }: { m: Market }) {
  const { commune } = marketPath(m)
  const list = relevesFor({ marketIds: [m.id] }).sort((a, b) => b.date.localeCompare(a.date))
  const latest = list[0]
  const product = latest && products.find((p) => p.id === latest.productId)!

  return (
    <Link
      to={`/marche/${m.id}`}
      className="group flex flex-col overflow-hidden rounded-3xl bg-white shadow-[0_4px_20px_rgba(18,59,41,0.07)] transition hover:-translate-y-0.5 hover:shadow-[0_8px_30px_rgba(18,59,41,0.12)]"
    >
      <div className="relative">
        <PhotoPlaceholder className="h-32" productId={latest?.productId} />
        <div className="absolute inset-0 bg-gradient-to-t from-black/65 to-transparent" aria-hidden="true" />
        <div className="absolute right-3 top-3">
          {latest ? <FreshBadge date={latest.date} showAgo={false} /> : <span className="rounded-full bg-white px-2.5 py-1 text-sm font-bold text-old">Pas de relevé</span>}
        </div>
        <div className="absolute bottom-3 left-4 text-white">
          <h3 className="text-xl font-extrabold">{m.fr}</h3>
          <p className="text-sm text-white/85">{commune.fr}</p>
        </div>
      </div>
      <div className="flex flex-1 flex-col p-5">
        <p className="flex items-center gap-1.5 text-sm text-ink-soft">
          <CalendarDays size={16} className="text-ocre-ink" aria-hidden="true" /> {m.days}
        </p>
        {latest ? (
          <p className="mt-3 text-2xl font-extrabold text-lumen-deep">
            {fcfa(latest.min)} – {fcfa(latest.max)} <span className="text-sm font-semibold text-ink-soft">F/kg · {product.fr}</span>
          </p>
        ) : (
          <p className="mt-3 font-bold text-old">Collecte suspendue</p>
        )}
        <span className="mt-auto inline-flex items-center gap-1.5 pt-4 font-bold text-lumen">
          Voir ce marché <ArrowRight size={18} className="transition-transform group-hover:translate-x-1" aria-hidden="true" />
        </span>
      </div>
    </Link>
  )
}

/** Répertoire des marchés, filtrable par département ou par nom. */
export default function Markets() {
  const [dept, setDept] = useState('tous')
  const [q, setQ] = useState('')
  const list = markets
    .filter((m) => dept === 'tous' || marketPath(m).department.id === dept)
    .filter((m) => !q || fuzzyMatch(q, `${m.fr} ${m.locality} ${getCommune(m.communeId)!.fr}`))
    .sort((a, b) => lastDate(b).localeCompare(lastDate(a)))

  return (
    <div className="space-y-6">
      <PageHero title="Les marchés" yo="Àwọn Ọjà">
        {markets.length} marchés suivis au Plateau et dans l'Ouémé.
      </PageHero>

      <div className="flex flex-wrap items-center gap-3 rounded-3xl bg-white p-4 shadow-sm">
        <Segmented
          label="Département"
          value={dept}
          onChange={setDept}
          dark
          options={[{ value: 'tous', label: 'Tous' }, ...departments.map((d) => ({ value: d.id, label: d.fr }))]}
        />
        <div className="relative min-w-60 flex-1">
          <Search size={18} className="pointer-events-none absolute left-4 top-1/2 -translate-y-1/2 text-ink-soft" aria-hidden="true" />
          <label htmlFor="mkt-q" className="sr-only">Chercher un marché ou une commune</label>
          <input id="mkt-q" value={q} onChange={(e) => setQ(e.target.value)} placeholder="Chercher un marché…" className="min-h-12 w-full rounded-2xl border-0 bg-leaf-soft pl-11 pr-4" />
        </div>
      </div>

      <div className="grid gap-5 sm:grid-cols-2 xl:grid-cols-3">
        {list.map((m) => <MarketCard key={m.id} m={m} />)}
      </div>
      {list.length === 0 && <p className="rounded-3xl bg-white p-8 text-center text-ink-soft">Aucun marché trouvé.</p>}

      <p className="text-center text-sm text-ink-soft">
        Astuce : beaucoup de marchés ont lieu tous les 4 ou 5 jours. Les prix sont plus frais juste après un jour de marché.
      </p>
    </div>
  )
}

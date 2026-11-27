import { Link, useParams } from 'react-router-dom'
import { ArrowRight, CalendarDays, MapPin } from 'lucide-react'
import { products } from '../data/mock'
import type { Product, Releve } from '../data/mock'
import { fcfa, getMarket, marketPath, relevesFor, TYPE_LABEL } from '../data/helpers'
import { Breadcrumb, FreshBadge, ListenButton, PageHero, ProductIcon } from '../components/ui'
import NotFound from './NotFound'

/** P-04 : connaître un marché avant de s'y rendre. */
export default function MarketPage() {
  const { id } = useParams()
  const market = getMarket(id)
  if (!market) return <NotFound />
  const { commune, department } = marketPath(market)
  const lines = products.flatMap((p): { p: Product; r?: Releve }[] => {
    const list = relevesFor({ productId: p.id, marketIds: [market.id] })
    return list.length ? list.map((r) => ({ p, r })) : [{ p, r: undefined }]
  })
  const sentence = `${market.fr}, commune de ${commune.fr}, département ${department.fr}. Jours de marché : ${market.days}. ` +
    lines.map(({ p, r }) => (r ? `${p.fr}, prix ${TYPE_LABEL[r.type].toLowerCase()} : ${fcfa(r.min)} à ${fcfa(r.max)} francs le kilo.` : `${p.fr} : pas de relevé.`)).join(' ')

  return (
    <div className="mx-auto max-w-5xl space-y-6">
      <Breadcrumb
        items={[
          { label: department.fr, to: `/zone/departement/${department.id}` },
          { label: commune.fr, to: `/zone/commune/${commune.id}` },
          { label: market.fr },
        ]}
      />
      <PageHero title={market.fr} yo={market.yo} right={<ListenButton text={sentence} />}>
        <span className="flex flex-wrap gap-x-6 gap-y-1 text-base">
          <span className="inline-flex items-center gap-1.5"><MapPin size={18} aria-hidden="true" /> {commune.fr}, {department.fr}</span>
          <span className="inline-flex items-center gap-1.5"><CalendarDays size={18} aria-hidden="true" /> {market.days}</span>
        </span>
      </PageHero>

      {!market.active && (
        <p className="rounded-2xl bg-[#f1f2f1] p-4 font-semibold text-[#4f5551]">Collecte suspendue : pas de prix récent sur ce marché.</p>
      )}

      <ul className="grid gap-3">
        {lines.map(({ p, r }) => (
          <li key={p.id + (r?.id ?? '')}>
            <Link
              to={`/prix/${p.id}/${market.id}${r ? `?type=${r.type}` : ''}`}
              className={`group flex flex-wrap items-center justify-between gap-4 rounded-3xl p-5 shadow-[0_4px_20px_rgba(18,59,41,0.07)] transition hover:-translate-y-0.5 ${r ? 'bg-white' : 'bg-[#f1f2f1] text-old'}`}
            >
              <span className="flex items-center gap-4">
                <ProductIcon id={p.id} />
                <span>
                  <span className="block text-lg font-extrabold text-ink">{p.fr} <span lang="yo" className="font-semibold text-ocre-ink">{p.yo}</span></span>
                  <span className="text-sm text-ink-soft">{r ? `Prix ${TYPE_LABEL[r.type].toLowerCase()}` : 'Pas de relevé récent'}</span>
                </span>
              </span>
              <span className="flex flex-wrap items-center gap-3">
                {r && (
                  <>
                    <span className="text-2xl font-extrabold text-lumen-deep">{fcfa(r.min)} – {fcfa(r.max)} <span className="text-sm font-semibold text-ink-soft">F/kg</span></span>
                    <FreshBadge date={r.date} showAgo={false} />
                  </>
                )}
                <ArrowRight size={20} className="text-lumen transition-transform group-hover:translate-x-1" aria-hidden="true" />
              </span>
            </Link>
          </li>
        ))}
      </ul>
    </div>
  )
}

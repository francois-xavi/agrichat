import { Link, useParams, useSearchParams } from 'react-router-dom'
import { ArrowRight, LineChart as LineIcon, Scale } from 'lucide-react'
import { products } from '../data/mock'
import type { PriceType, ProductId, Unit } from '../data/mock'
import {
  communesOf,
  convert,
  fcfa,
  getCommune,
  getDepartment,
  getProduct,
  marketsOfCommune,
  marketsOfDepartment,
  releveFor,
  synthesize,
  synthesisText,
  bestType,
  TYPE_HINT,
  TYPE_LABEL,
  UNIT_LABEL,
} from '../data/helpers'
import { Breadcrumb, FreshBadge, LinkButton, ListenButton, PageHero, PriceRange, Segmented, UnitToggle } from '../components/ui'
import NotFound from './NotFound'

export default function Zone() {
  const { level, id } = useParams()
  const [params, setParams] = useSearchParams()
  const isDept = level === 'departement'
  const dept = isDept ? getDepartment(id) : getDepartment(getCommune(id)?.departmentId)
  const commune = isDept ? undefined : getCommune(id)
  if (!dept || (!isDept && !commune)) return <NotFound />

  const zoneMarkets = isDept ? marketsOfDepartment(dept.id) : marketsOfCommune(commune!.id)
  const ids = zoneMarkets.map((m) => m.id)
  const product = getProduct(params.get('produit') ?? undefined) ?? getProduct('mais')!
  const type = (params.get('type') as PriceType | null) ?? bestType(product.id, ids)
  const unit = (params.get('unite') as Unit | null) ?? 'kg'
  const s = synthesize(product.id, ids, type)
  const name = isDept ? dept.fr : commune!.fr
  const set = (k: string, v: string) => {
    const p = new URLSearchParams(params)
    p.set(k, v)
    setParams(p, { replace: true })
  }

  /** Lignes : communes pour un département, marchés pour une commune. */
  const rows = isDept
    ? communesOf(dept.id).map((c) => ({
        key: c.id,
        label: c.fr,
        s: synthesize(product.id, marketsOfCommune(c.id).map((m) => m.id), type),
        to: `/zone/commune/${c.id}?produit=${product.id}&type=${type}`,
      }))
    : zoneMarkets.map((m) => ({
        key: m.id,
        label: m.fr,
        s: releveFor(product.id, m.id, type) ? synthesize(product.id, [m.id], type) : undefined,
        to: `/prix/${product.id}/${m.id}?type=${type}`,
      }))

  const sentence = s
    ? `${name}. ${product.variety}, prix ${TYPE_LABEL[type].toLowerCase()} : entre ${fcfa(convert(s.min, unit))} et ${fcfa(convert(s.max, unit))} francs CFA par ${UNIT_LABEL[unit]}. ${synthesisText(s)}.`
    : `${name}. Pas de relevé fiable pour le ${product.fr.toLowerCase()}.`

  return (
    <div className="mx-auto max-w-5xl space-y-6">
      <Breadcrumb
        items={[
          { label: dept.fr, to: `/zone/departement/${dept.id}?produit=${product.id}` },
          ...(commune ? [{ label: commune.fr }] : []),
        ]}
      />

      <PageHero title={isDept ? `Département ${dept.id === 'oueme' ? "de l'" : 'du '}${dept.fr}` : `Commune de ${commune!.fr}`} yo={isDept ? dept.yo : commune!.yo} right={<ListenButton text={sentence} />}>
        {zoneMarkets.length} marchés suivis{isDept ? ` dans ${communesOf(dept.id).length} communes` : ''}.
      </PageHero>

      {/* Résumé */}
      <section className="rounded-3xl bg-white p-5 shadow-[0_4px_20px_rgba(18,59,41,0.07)] sm:p-8">
        <div className="flex flex-wrap items-center gap-3">
          <Segmented label="Produit" value={product.id} onChange={(v: ProductId) => set('produit', v)} dark options={products.map((p) => ({ value: p.id, label: p.fr }))} />
          <Segmented label="Type de prix" value={type} onChange={(v: PriceType) => set('type', v)} dark options={(['bord-champ', 'gros', 'detail'] as PriceType[]).map((t) => ({ value: t, label: TYPE_LABEL[t] }))} />
          <UnitToggle unit={unit} onChange={(u) => set('unite', u)} />
        </div>

        {s ? (
          <div className="mt-6">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <PriceRange min={s.min} max={s.max} unit={unit} size="xl" />
              <FreshBadge date={s.to} />
            </div>
            <p className="mt-1 text-ink-soft">{TYPE_HINT[type]} · {synthesisText(s)}</p>
          </div>
        ) : (
          <div className="mt-6 rounded-2xl bg-[#f1f2f1] p-5">
            <p className="text-lg font-extrabold">Pas de prix {TYPE_LABEL[type].toLowerCase()} pour le {product.fr.toLowerCase()} ici.</p>
            <p className="text-ink-soft">Essayez un autre type de prix.</p>
          </div>
        )}

        <div className="mt-6 flex flex-wrap gap-3">
          <LinkButton to={`/comparer?produit=${product.id}&niveau=${isDept ? 'communes' : 'marches'}&zone=${isDept ? dept.id : commune!.id}&type=${type}`} variant="soft">
            <Scale size={18} aria-hidden="true" /> Comparer
          </LinkButton>
          <LinkButton to={`/tendances?produit=${product.id}&marche=${ids[0]}`} variant="soft">
            <LineIcon size={18} aria-hidden="true" /> Tendance
          </LinkButton>
        </div>
      </section>

      {/* Sous-zones */}
      <section>
        <h2 className="mb-3 text-2xl font-extrabold text-lumen-deep">{isDept ? 'Ses communes' : 'Ses marchés'}</h2>
        <ul className="grid gap-3 sm:grid-cols-2">
          {rows.map((r) => (
            <li key={r.key}>
              <Link to={r.to} className={`group flex items-center justify-between gap-3 rounded-2xl p-4 shadow-sm transition hover:ring-2 hover:ring-lumen ${r.s ? 'bg-white' : 'bg-[#f1f2f1] text-old'}`}>
                <span>
                  <span className="block text-lg font-extrabold text-ink">{r.label}</span>
                  {r.s ? (
                    <span className="text-lg font-extrabold text-lumen-deep">{fcfa(convert(r.s.min, unit))} – {fcfa(convert(r.s.max, unit))} F</span>
                  ) : (
                    <span className="text-sm font-bold">Pas de relevé</span>
                  )}
                </span>
                <span className="flex items-center gap-2">
                  {r.s && <FreshBadge date={r.s.to} showAgo={false} />}
                  <ArrowRight size={18} className="text-lumen transition-transform group-hover:translate-x-1" aria-hidden="true" />
                </span>
              </Link>
            </li>
          ))}
        </ul>
      </section>
    </div>
  )
}

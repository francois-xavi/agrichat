import { Link, useParams, useSearchParams } from 'react-router-dom'
import { ArrowRight, ChevronDown, LineChart as LineIcon, MapPin, Scale, TrendingDown, TrendingUp } from 'lucide-react'
import type { PriceType, Unit } from '../data/mock'
import {
  convert,
  fcfa,
  formatDate,
  getMarket,
  getProduct,
  historyFor,
  marketPath,
  marketsOfDepartment,
  median,
  rangeText,
  releveFor,
  relevesFor,
  TYPE_HINT,
  TYPE_LABEL,
  UNIT_LABEL,
} from '../data/helpers'
import { Breadcrumb, FreshBadge, ListenButton, PhotoPlaceholder, PriceRange, Segmented, ShareWhatsApp, UnitToggle } from '../components/ui'
import { LineChart } from '../components/LineChart'
import NoData from './NoData'
import NotFound from './NotFound'

export default function PriceSheet() {
  const { produit, marche } = useParams()
  const [params, setParams] = useSearchParams()
  const product = getProduct(produit)
  const market = getMarket(marche)
  if (!product || !market) return <NotFound />

  const askedType = params.get('type') as PriceType | null
  const releve = (askedType && releveFor(product.id, market.id, askedType)) || releveFor(product.id, market.id)
  if (!releve) return <NoData product={product} market={market} />

  const unit = (params.get('unite') as Unit | null) ?? 'kg'
  const setParam = (k: string, v: string) => {
    const p = new URLSearchParams(params)
    p.set(k, v)
    setParams(p, { replace: true })
  }
  const { commune, department } = marketPath(market)
  const otherTypes = relevesFor({ productId: product.id, marketIds: [market.id] }).map((r) => r.type)
  const history = historyFor(releve, 6)
  const prev = history[history.length - 2]
  const delta = median(releve) - median(prev)
  const nearby = marketsOfDepartment(department.id)
    .filter((m) => m.id !== market.id)
    .map((m) => ({ m, r: releveFor(product.id, m.id, releve.type) }))
    .filter(({ r }) => r)
    .slice(0, 4)

  const price = rangeText(releve.min, releve.max, unit)
  const sentence = `Au ${market.fr}, le ${formatDate(releve.date)}, le ${product.variety.toLowerCase()} au prix ${TYPE_LABEL[releve.type].toLowerCase()} s'échange entre ${fcfa(convert(releve.min, unit))} et ${fcfa(convert(releve.max, unit))} francs CFA par ${UNIT_LABEL[unit]}. Source : ${releve.source}.`
  const share = `LumenTech : ${product.variety} (${product.varietyYo}), ${market.fr} (${commune.fr}) : ${price} / ${UNIT_LABEL[unit]}, prix ${TYPE_LABEL[releve.type].toLowerCase()}, relevé du ${formatDate(releve.date)}. Source : ${releve.source}. [Données de démonstration]`

  return (
    <div className="mx-auto max-w-5xl space-y-8">
      <Breadcrumb
        items={[
          { label: department.fr, to: `/zone/departement/${department.id}?produit=${product.id}` },
          { label: commune.fr, to: `/zone/commune/${commune.id}?produit=${product.id}` },
          { label: market.fr },
        ]}
      />

      {/* Carte principale : photo, prix, actions */}
      <article className="overflow-hidden rounded-3xl bg-white shadow-[0_4px_24px_rgba(18,59,41,0.08)]">
        <div className="relative">
          <PhotoPlaceholder productId={product.id} className="h-40 sm:h-48" />
          <div className="absolute inset-0 bg-gradient-to-t from-lumen-deep/90 via-lumen-deep/40 to-transparent" aria-hidden="true" />
          <div className="absolute inset-x-0 bottom-0 p-5 text-white sm:p-7">
            <h1 className="text-2xl font-extrabold sm:text-4xl">
              {product.variety} <span lang="yo" className="text-lg font-semibold text-ocre-soft sm:text-xl">{product.varietyYo}</span>
            </h1>
            <p className="mt-1 flex items-center gap-1.5 font-semibold text-white/90">
              <MapPin size={17} aria-hidden="true" /> {market.fr}, {commune.fr}
            </p>
          </div>
        </div>

        <div className="p-5 sm:p-8">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <FreshBadge date={releve.date} />
            <UnitToggle unit={unit} onChange={(u) => setParam('unite', u)} />
          </div>

          <div className="mt-6 text-center sm:text-left">
            <PriceRange min={releve.min} max={releve.max} unit={unit} size="xl" />
            <p className="mt-2 text-lg font-bold text-ocre-ink">
              Prix {TYPE_LABEL[releve.type].toLowerCase()} <span className="font-normal text-ink-soft">· {TYPE_HINT[releve.type].toLowerCase()}</span>
            </p>
            <p className="mt-3 inline-flex items-center gap-1.5 rounded-full bg-leaf-soft px-3 py-1 text-sm font-bold">
              {delta > 0 ? <TrendingUp size={16} className="text-ocre-ink" aria-hidden="true" /> : delta < 0 ? <TrendingDown size={16} className="text-fresh" aria-hidden="true" /> : <ArrowRight size={16} aria-hidden="true" />}
              {delta === 0 ? 'Stable depuis la semaine dernière' : `${delta > 0 ? '+' : ''}${fcfa(convert(delta, unit))} F depuis la semaine dernière`}
            </p>
          </div>

          {otherTypes.length > 1 && (
            <div className="mt-5">
              <Segmented label="Type de prix" value={releve.type} onChange={(v: PriceType) => setParam('type', v)} options={otherTypes.map((t) => ({ value: t, label: TYPE_LABEL[t] }))} />
            </div>
          )}

          <div className="mt-7 grid gap-3 sm:grid-cols-2">
            <ListenButton text={sentence} className="w-full !min-h-14 text-lg" />
            <ShareWhatsApp text={share} className="w-full !min-h-14 text-lg" />
          </div>

          <p className="mt-5 text-sm text-ink-soft">
            Source : <strong className="text-ink">{releve.source}</strong> · relevé du {formatDate(releve.date)}
          </p>

          <details className="group mt-4 rounded-2xl bg-leaf-soft">
            <summary className="flex min-h-12 cursor-pointer list-none items-center justify-between gap-2 px-4 font-bold text-lumen-deep">
              Plus de détails
              <ChevronDown size={18} className="transition-transform group-open:rotate-180" aria-hidden="true" />
            </summary>
            <dl className="grid gap-x-6 gap-y-2 px-4 pb-4 text-sm sm:grid-cols-2">
              <div><dt className="inline text-ink-soft">Enquêteur : </dt><dd className="inline font-bold">{releve.agent}</dd></div>
              <div><dt className="inline text-ink-soft">Bordereau : </dt><dd className="inline font-bold">N° {releve.ref}</dd></div>
              <div><dt className="inline text-ink-soft">Jours de marché : </dt><dd className="inline font-bold">{market.days}</dd></div>
              <div><dt className="inline text-ink-soft">Prix du milieu : </dt><dd className="inline font-bold">{fcfa(convert(median(releve), unit))} F / {UNIT_LABEL[unit]}</dd></div>
              <div className="sm:col-span-2"><dt className="inline text-ink-soft">Mesures : </dt><dd className="inline">1 sac = 100 kg = 4 bassines</dd></div>
              <div className="flex flex-wrap gap-x-5 gap-y-1 pt-2 font-bold sm:col-span-2">
                <Link to="/comment-lire" className="text-lumen underline">Comment lire ce prix</Link>
                <Link to={`/contact?sujet=${encodeURIComponent(`${product.fr} – ${market.fr} – ${releve.ref}`)}`} className="text-ocre-ink underline">Signaler une erreur</Link>
              </div>
            </dl>
          </details>
        </div>
      </article>

      {/* Tendance */}
      <section className="rounded-3xl bg-white p-5 shadow-[0_4px_20px_rgba(18,59,41,0.07)] sm:p-8">
        <div className="flex flex-wrap items-end justify-between gap-3">
          <div>
            <h2 className="text-2xl font-extrabold text-lumen-deep">Les 6 dernières semaines</h2>
            <p className="text-sm text-ink-soft">Le passé, pas une prévision.</p>
          </div>
          <Link to={`/tendances?produit=${product.id}&marche=${market.id}&type=${releve.type}`} className="inline-flex min-h-11 items-center gap-1.5 font-bold text-lumen hover:underline">
            <LineIcon size={18} aria-hidden="true" /> Tendance complète
          </Link>
        </div>
        <LineChart
          title={`Évolution du prix ${TYPE_LABEL[releve.type].toLowerCase()} du ${product.fr.toLowerCase()} au ${market.fr}`}
          points={history.map((h) => ({
            label: formatDate(h.date, false),
            value: Math.round(convert(median(h), unit)),
            min: convert(h.min, unit),
            max: convert(h.max, unit),
          }))}
        />
      </section>

      {/* Marchés voisins */}
      {nearby.length > 0 && (
        <section>
          <div className="mb-4 flex flex-wrap items-end justify-between gap-3">
            <h2 className="text-2xl font-extrabold text-lumen-deep">Ailleurs dans le {department.fr}</h2>
            <Link to={`/comparer?produit=${product.id}&niveau=marches-dept&zone=${department.id}&type=${releve.type}`} className="inline-flex min-h-11 items-center gap-1.5 font-bold text-lumen hover:underline">
              <Scale size={18} aria-hidden="true" /> Comparer
            </Link>
          </div>
          <ul className="grid gap-3 sm:grid-cols-2">
            {nearby.map(({ m, r }) => {
              const diff = median(r!) - median(releve)
              return (
                <li key={m.id}>
                  <Link to={`/prix/${product.id}/${m.id}?type=${releve.type}`} className="flex items-center justify-between gap-3 rounded-2xl bg-white p-4 shadow-sm transition hover:ring-2 hover:ring-lumen">
                    <span>
                      <span className="block font-extrabold">{m.fr}</span>
                      <span className="text-sm text-ink-soft">{rangeText(r!.min, r!.max, unit)} / {UNIT_LABEL[unit]}</span>
                    </span>
                    <span className={`rounded-full px-3 py-1 text-sm font-extrabold ${diff > 0 ? 'bg-ocre-pale text-ocre-ink' : diff < 0 ? 'bg-[#dff3e6] text-[#1d6b41]' : 'bg-leaf-soft'}`}>
                      {diff === 0 ? 'Même prix' : `${diff > 0 ? '+' : ''}${fcfa(convert(diff, unit))} F`}
                    </span>
                  </Link>
                </li>
              )
            })}
          </ul>
        </section>
      )}
    </div>
  )
}

import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { ArrowRight, BadgeCheck, CalendarCheck, Ear, Languages, MapPin, ShieldCheck, Store, Wheat } from 'lucide-react'
import { markets, products, releves } from '../data/mock'
import type { ProductId } from '../data/mock'
import { fcfa, getCommune, synthesize } from '../data/helpers'
import { FieldPhoto, FreshBadge, LinkButton, ProductIcon, SectionTitle } from '../components/ui'
import { PriceCard } from '../components/PriceCard'
import { useLang } from '../i18n/LangContext'

const STEPS = [
  { icon: Wheat, title: 'Choisissez un produit', text: 'Maïs ou soja, en une touche.' },
  { icon: MapPin, title: 'Choisissez un marché', text: 'Du département au marché.' },
  { icon: Ear, title: 'Lisez ou écoutez', text: 'Le prix, sa date et sa source.' },
]

const PROMISES = [
  { icon: ShieldCheck, title: 'Une source', text: 'Coopérative ou groupement identifié' },
  { icon: CalendarCheck, title: 'Une date', text: 'Le jour exact du relevé' },
  { icon: Store, title: 'Un lieu', text: 'Un marché physique précis' },
  { icon: BadgeCheck, title: 'Un type', text: 'Bord-champ, gros ou détail' },
]

function Hero() {
  const navigate = useNavigate()
  const { t } = useLang()
  const [productId, setProductId] = useState<ProductId>('mais')
  const [marketId, setMarketId] = useState('ketou-central')

  return (
    <section className="relative isolate overflow-hidden text-white">
      <picture>
        <source media="(min-width: 640px)" srcSet="/images/hero.jpg" />
        <img src="/images/hero-sm.jpg" alt="" className="absolute inset-0 -z-10 h-full w-full object-cover object-[70%_center]" />
      </picture>
      <div className="absolute inset-0 -z-10 bg-gradient-to-b from-lumen-deep/70 via-lumen-deep/35 to-lumen-deep/85" aria-hidden="true" />

      <div className="mx-auto flex min-h-[calc(100svh-7rem)] max-w-5xl flex-col items-center justify-center px-4 py-16 text-center sm:px-6">
        <h1 className="text-4xl font-extrabold leading-tight tracking-tight [text-shadow:0_2px_16px_rgba(0,0,0,0.35)] sm:text-6xl">{t('tagline')}</h1>
        <p lang="yo" className="mt-3 text-xl font-bold text-ocre-soft sm:text-2xl">Iye owó tó tọ́, ní èdè rẹ.</p>
        <p className="mt-4 max-w-xl text-lg text-white [text-shadow:0_1px_8px_rgba(0,0,0,0.4)]">Les prix du maïs et du soja sur les marchés du Bénin. Gratuit, sans compte.</p>

        <form
          onSubmit={(e) => {
            e.preventDefault()
            navigate(`/prix/${productId}/${marketId}`)
          }}
          className="mt-10 w-full max-w-4xl rounded-3xl bg-white p-3 text-left text-ink shadow-2xl sm:p-4"
        >
          <div className="grid gap-3 md:grid-cols-[auto_minmax(15rem,1fr)_auto] md:items-center">
            <div role="radiogroup" aria-label="Produit" className="grid grid-cols-2 gap-2">
              {products.map((p) => (
                <button
                  key={p.id}
                  type="button"
                  role="radio"
                  aria-checked={productId === p.id}
                  onClick={() => setProductId(p.id)}
                  className={`flex min-h-14 items-center justify-center gap-2 rounded-2xl px-4 font-extrabold transition-colors ${
                    productId === p.id ? 'bg-lumen-dark text-white' : 'bg-leaf-soft text-lumen-deep hover:bg-leaf'
                  }`}
                >
                  {p.fr}
                  <span lang="yo" className={`text-sm font-semibold ${productId === p.id ? 'text-ocre-soft' : 'text-ink-soft'}`}>{p.yo}</span>
                </button>
              ))}
            </div>
            <label className="relative block">
              <span className="sr-only">Marché</span>
              <MapPin size={20} className="pointer-events-none absolute left-4 top-1/2 -translate-y-1/2 text-lumen" aria-hidden="true" />
              <select
                value={marketId}
                onChange={(e) => setMarketId(e.target.value)}
                className="min-h-14 w-full rounded-2xl border-0 bg-leaf-soft pl-12 pr-4 font-bold text-ink"
              >
                {markets.map((m) => (
                  <option key={m.id} value={m.id}>
                    {m.fr} ({getCommune(m.communeId)!.fr})
                  </option>
                ))}
              </select>
            </label>
            <button type="submit" className="inline-flex min-h-14 items-center justify-center gap-2 rounded-2xl bg-ocre-soft px-7 text-lg font-extrabold text-ink transition-colors hover:bg-ocre">
              Voir le prix <ArrowRight size={20} aria-hidden="true" />
            </button>
          </div>
        </form>

        <ul className="mt-8 flex flex-wrap justify-center gap-x-6 gap-y-2 text-sm font-semibold text-white/90">
          <li className="inline-flex items-center gap-1.5"><CalendarCheck size={16} aria-hidden="true" /> Prix datés</li>
          <li className="inline-flex items-center gap-1.5"><ShieldCheck size={16} aria-hidden="true" /> Sources vérifiées</li>
          <li className="inline-flex items-center gap-1.5"><Languages size={16} aria-hidden="true" /> Français & Yorùbá</li>
        </ul>
      </div>
    </section>
  )
}

export default function Home() {
  const latest = [...releves].sort((a, b) => b.date.localeCompare(a.date)).slice(0, 4)
  const allMarketIds = markets.map((m) => m.id)

  return (
    <>
      <Hero />

      <div className="mx-auto max-w-7xl space-y-20 px-4 py-16 sm:px-6">
        {/* ---------- Produits ---------- */}
        <section>
          <SectionTitle title="Quel produit cherchez-vous ?" />
          <div className="grid gap-5 md:grid-cols-2">
            {products.map((p) => {
              const s = synthesize(p.id, allMarketIds, 'gros')
              return (
                <Link
                  key={p.id}
                  to={`/lieu?produit=${p.id}`}
                  className="group relative isolate flex min-h-72 flex-col justify-end overflow-hidden rounded-3xl p-6 text-white shadow-lg sm:p-8"
                >
                  <FieldPhoto focus={p.id} className="absolute inset-0 -z-10 transition-transform duration-500 group-hover:scale-105" />
                  <div className="absolute inset-0 -z-10 bg-gradient-to-t from-lumen-deep via-lumen-deep/60 to-transparent" aria-hidden="true" />
                  <h3 className="text-3xl font-extrabold">
                    {p.fr} <span lang="yo" className="text-xl font-semibold text-ocre-soft">{p.yo}</span>
                  </h3>
                  {s && (
                    <p className="mt-1 text-lg">
                      <strong className="text-3xl font-extrabold">{fcfa(s.min)} – {fcfa(s.max)}</strong> FCFA/kg
                      <span className="ml-2 text-sm text-white/80">prix de gros</span>
                    </p>
                  )}
                  <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
                    {s && <FreshBadge date={s.to} />}
                    <span className="inline-flex items-center gap-1.5 rounded-full bg-ocre-soft px-5 py-2.5 font-extrabold text-ink transition-colors group-hover:bg-ocre">
                      Voir les marchés <ArrowRight size={18} aria-hidden="true" />
                    </span>
                  </div>
                </Link>
              )
            })}
          </div>
          <p className="mt-4 text-center text-sm text-ink-soft">
            Bientôt : manioc, igname, huile de palme…{' '}
            <Link to="/contact" className="font-bold text-lumen underline-offset-2 hover:underline">Suggérer un produit</Link>
          </p>
        </section>

        {/* ---------- Prix du jour ---------- */}
        <section>
          <SectionTitle
            title="Les derniers prix"
            subtitle="Relevés sur les marchés cette semaine."
            right={<LinkButton to="/prix" variant="soft">Tous les prix <ArrowRight size={18} aria-hidden="true" /></LinkButton>}
          />
          <div className="grid gap-5 sm:grid-cols-2 xl:grid-cols-4">
            {latest.map((r) => (
              <PriceCard key={r.id} releve={r} />
            ))}
          </div>
        </section>

        {/* ---------- Comment ça marche ---------- */}
        <section className="text-center">
          <h2 className="text-2xl font-extrabold text-lumen-deep sm:text-3xl">Simple comme 1, 2, 3</h2>
          <ol className="mx-auto mt-10 grid max-w-4xl gap-10 sm:grid-cols-3">
            {STEPS.map((s, i) => (
              <li key={s.title} className="flex flex-col items-center">
                <span className="relative inline-flex h-20 w-20 items-center justify-center rounded-full bg-white text-lumen shadow-md">
                  <s.icon size={34} aria-hidden="true" />
                  <span className="absolute -right-1 -top-1 inline-flex h-8 w-8 items-center justify-center rounded-full bg-ocre-soft text-sm font-extrabold text-ink">{i + 1}</span>
                </span>
                <h3 className="mt-4 text-lg font-extrabold">{s.title}</h3>
                <p className="text-ink-soft">{s.text}</p>
              </li>
            ))}
          </ol>
        </section>

        {/* ---------- Confiance ---------- */}
        <section className="relative isolate overflow-hidden rounded-3xl px-6 py-14 text-white sm:px-12">
          <FieldPhoto focus="hero" className="absolute inset-0 -z-10" />
          <div className="absolute inset-0 -z-10 bg-lumen-deep/90" aria-hidden="true" />
          <h2 className="text-center text-2xl font-extrabold sm:text-4xl">« Un prix, une source, une date, un lieu. »</h2>
          <p className="mt-3 text-center text-white/80">L'outil informe, vous décidez. Aucune prévision, aucun prix inventé.</p>
          <ul className="mt-10 grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
            {PROMISES.map((p) => (
              <li key={p.title} className="flex items-start gap-3">
                <span className="inline-flex h-11 w-11 shrink-0 items-center justify-center rounded-full bg-ocre-soft text-ink">
                  <p.icon size={22} aria-hidden="true" />
                </span>
                <div>
                  <h3 className="font-extrabold text-ocre-soft">{p.title}</h3>
                  <p className="text-sm text-white/80">{p.text}</p>
                </div>
              </li>
            ))}
          </ul>
          <div className="mt-10 text-center">
            <LinkButton to="/sources" variant="ghost-light">Notre méthode <ArrowRight size={18} aria-hidden="true" /></LinkButton>
          </div>
        </section>

        {/* ---------- Appel final ---------- */}
        <section className="flex flex-col items-center gap-6 rounded-3xl bg-white px-6 py-12 text-center shadow-sm sm:flex-row sm:justify-between sm:text-left">
          <div className="flex items-center gap-4">
            <ProductIcon id="mais" size={26} />
            <div>
              <h2 className="text-2xl font-extrabold text-lumen-deep">Prêt à vendre au juste prix ?</h2>
              <p lang="yo" className="font-semibold text-ocre-ink">Ṣé o ti ṣetán láti mọ iye owó tó tọ́?</p>
            </div>
          </div>
          <div className="flex flex-wrap justify-center gap-3">
            <LinkButton to="/lieu?produit=mais" variant="accent">Trouver un prix <ArrowRight size={18} aria-hidden="true" /></LinkButton>
            <LinkButton to="/comment-lire" variant="soft">Comment lire un prix</LinkButton>
          </div>
        </section>
      </div>
    </>
  )
}

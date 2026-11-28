import { useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { ArrowRight, Check, ChevronRight, MapPin, Search, Store, X } from 'lucide-react'
import { departments, products } from '../data/mock'
import {
  bestType,
  communesOf,
  fcfa,
  getCommune,
  getDepartment,
  getProduct,
  marketsOfCommune,
  marketsOfDepartment,
  releveFor,
  search,
  synthesize,
  TYPE_LABEL,
} from '../data/helpers'
import { FreshBadge } from '../components/ui'

const cx = (...c: (string | false | undefined)[]) => c.filter(Boolean).join(' ')

/** Pastille d'étape : 1 Département › 2 Commune › 3 Marché */
function Steps({ current, onBack }: { current: 1 | 2 | 3; onBack: (step: 1 | 2) => void }) {
  const labels = ['Département', 'Commune', 'Marché'] as const
  return (
    <ol className="flex flex-wrap items-center gap-2 text-sm font-bold">
      {labels.map((l, i) => {
        const n = (i + 1) as 1 | 2 | 3
        const done = n < current
        const active = n === current
        const content = (
          <>
            <span className={cx('inline-flex h-6 w-6 items-center justify-center rounded-full text-xs', done ? 'bg-fresh text-white' : active ? 'bg-ocre-soft text-ink' : 'bg-white text-ink-soft')}>
              {done ? <Check size={14} aria-hidden="true" /> : n}
            </span>
            {l}
          </>
        )
        return (
          <li key={l} className="flex items-center gap-2">
            {done ? (
              <button type="button" onClick={() => onBack(n as 1 | 2)} className="inline-flex min-h-10 items-center gap-2 rounded-full bg-white px-3 text-lumen-deep shadow-sm hover:bg-leaf">
                {content}
              </button>
            ) : (
              <span aria-current={active ? 'step' : undefined} className={cx('inline-flex min-h-10 items-center gap-2 rounded-full px-3', active ? 'bg-lumen-dark text-white' : 'text-ink-soft')}>
                {content}
              </span>
            )}
            {i < 2 && <ChevronRight size={16} className="text-ink-soft" aria-hidden="true" />}
          </li>
        )
      })}
    </ol>
  )
}

/** Tuile cliquable : nom du lieu, prix et fraîcheur. */
function PlaceTile({ title, yo, meta, price, date, selected, onClick }: { title: string; yo?: string; meta: string; price?: string; date?: string; selected?: boolean; onClick: () => void }) {
  return (
    <button
      type="button"
      onClick={onClick}
      aria-pressed={selected}
      className={cx(
        'group flex w-full flex-col rounded-3xl bg-white p-5 text-left shadow-[0_4px_20px_rgba(18,59,41,0.07)] transition hover:-translate-y-0.5 hover:shadow-[0_8px_30px_rgba(18,59,41,0.12)]',
        selected && 'ring-4 ring-lumen-dark',
      )}
    >
      <span className="flex items-start justify-between gap-2">
        <span>
          <span className="block text-xl font-extrabold text-lumen-deep">{title}</span>
          {yo && <span lang="yo" className="block text-sm font-semibold text-ocre-ink">{yo}</span>}
        </span>
        <ChevronRight size={22} className="mt-1 shrink-0 text-lumen transition-transform group-hover:translate-x-1" aria-hidden="true" />
      </span>
      <span className="mt-1 text-sm text-ink-soft">{meta}</span>
      <span className="mt-4 flex flex-wrap items-center justify-between gap-2">
        {price ? <span className="text-2xl font-extrabold text-lumen-deep">{price}</span> : <span className="font-bold text-old">Pas de relevé</span>}
        {date && <FreshBadge date={date} showAgo={false} />}
      </span>
    </button>
  )
}

export default function ChooseLocation() {
  const [params, setParams] = useSearchParams()
  const product = getProduct(params.get('produit') ?? undefined) ?? getProduct('mais')!
  const dept = getDepartment(params.get('dept') ?? undefined)
  const commune = getCommune(params.get('commune') ?? undefined)
  const [q, setQ] = useState('')
  const results = search(q)
  const step: 1 | 2 | 3 = commune ? 3 : dept ? 2 : 1

  const go = (next: Record<string, string | undefined>) => {
    const p = new URLSearchParams()
    p.set('produit', next.produit ?? product.id)
    if (next.dept) p.set('dept', next.dept)
    if (next.commune) p.set('commune', next.commune)
    setParams(p)
  }
  const zoneLink = (level: 'departement' | 'commune', id: string) => `/zone/${level}/${id}?produit=${product.id}`

  return (
    <div className="mx-auto max-w-5xl space-y-8">
      {/* Titre + produit */}
      <div className="text-center">
        <h1 className="text-3xl font-extrabold text-lumen-deep sm:text-4xl">Où cherchez-vous le prix ?</h1>
        <p lang="yo" className="mt-1 text-lg font-bold text-ocre-ink">Níbo ni ẹ ti fẹ́ mọ iye owó?</p>
        <div role="radiogroup" aria-label="Produit" className="mt-5 inline-flex gap-2 rounded-2xl bg-white p-1.5 shadow-sm">
          {products.map((p) => (
            <button
              key={p.id}
              type="button"
              role="radio"
              aria-checked={p.id === product.id}
              onClick={() => go({ produit: p.id, dept: dept?.id, commune: commune?.id })}
              className={cx('inline-flex min-h-12 items-center gap-2 rounded-xl px-5 font-extrabold transition-colors', p.id === product.id ? 'bg-lumen-dark text-white' : 'text-ink hover:bg-leaf-soft')}
            >
              {p.fr} <span lang="yo" className="text-sm font-semibold opacity-75">{p.yo}</span>
            </button>
          ))}
        </div>
      </div>

      {/* Recherche directe */}
      <div className="relative">
        <label htmlFor="place-search" className="sr-only">Chercher un lieu par son nom</label>
        <Search size={20} className="pointer-events-none absolute left-5 top-7 -translate-y-1/2 text-ink-soft" aria-hidden="true" />
        <input
          id="place-search"
          value={q}
          onChange={(e) => setQ(e.target.value)}
          placeholder="Tapez un nom : Kétou, Sakété, Adjarra…"
          className="min-h-14 w-full rounded-2xl border-0 bg-white pl-13 pr-14 text-base shadow-sm"
        />
        {q && (
          <button type="button" onClick={() => setQ('')} className="absolute right-2 top-1 inline-flex min-h-12 min-w-12 items-center justify-center text-ink-soft" aria-label="Effacer la recherche">
            <X size={20} aria-hidden="true" />
          </button>
        )}
        {q && (
          <ul className="mt-2 divide-y divide-leaf overflow-hidden rounded-2xl bg-white shadow-lg">
            {results.markets.map((m) => {
              const r = releveFor(product.id, m.id)
              return (
                <li key={m.id}>
                  <Link to={`/prix/${product.id}/${m.id}`} className="flex min-h-14 items-center justify-between gap-3 px-5 py-2 hover:bg-leaf-soft">
                    <span className="flex items-center gap-3">
                      <Store size={20} className="text-lumen" aria-hidden="true" />
                      <span><strong>{m.fr}</strong> <span className="text-sm text-ink-soft">{getCommune(m.communeId)!.fr}</span></span>
                    </span>
                    {r ? <span className="font-extrabold text-lumen-deep">{fcfa(r.min)} – {fcfa(r.max)} F/kg</span> : <span className="text-sm text-old">Pas de relevé</span>}
                  </Link>
                </li>
              )
            })}
            {results.communes.map((c) => (
              <li key={c.id}>
                <button type="button" onClick={() => { go({ dept: c.departmentId, commune: c.id }); setQ('') }} className="flex min-h-14 w-full items-center justify-between px-5 py-2 text-left hover:bg-leaf-soft">
                  <span><strong>Commune de {c.fr}</strong></span>
                  <ChevronRight size={18} aria-hidden="true" />
                </button>
              </li>
            ))}
            {results.departments.map((d) => (
              <li key={d.id}>
                <button type="button" onClick={() => { go({ dept: d.id }); setQ('') }} className="flex min-h-14 w-full items-center justify-between px-5 py-2 text-left hover:bg-leaf-soft">
                  <span><strong>Département {d.fr}</strong></span>
                  <ChevronRight size={18} aria-hidden="true" />
                </button>
              </li>
            ))}
            {results.markets.length + results.communes.length + results.departments.length === 0 && (
              <li className="px-5 py-4 text-ink-soft">Aucun lieu trouvé. Vérifiez l'orthographe.</li>
            )}
          </ul>
        )}
      </div>

      {/* Étapes */}
      <div className="flex justify-center">
        <Steps current={step} onBack={(n) => (n === 1 ? go({}) : go({ dept: dept?.id }))} />
      </div>

      {step === 1 && (
        <section aria-label="Départements">
          <div className="grid gap-4 sm:grid-cols-2">
            {departments.map((d) => {
              const ids = marketsOfDepartment(d.id).map((m) => m.id)
              const s = synthesize(product.id, ids, bestType(product.id, ids))
              return (
                <PlaceTile
                  key={d.id}
                  title={d.fr}
                  yo={d.yo}
                  meta={`${communesOf(d.id).length} communes · ${ids.length} marchés`}
                  price={s ? `${fcfa(s.min)} – ${fcfa(s.max)} F/kg` : undefined}
                  date={s?.to}
                  onClick={() => go({ dept: d.id })}
                />
              )
            })}
          </div>
          <p className="mt-4 text-center text-sm text-ink-soft">Pour l'instant, seuls le Plateau et l'Ouémé sont suivis.</p>
        </section>
      )}

      {step === 2 && dept && (
        <section aria-label={`Communes du ${dept.fr}`}>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {communesOf(dept.id).map((c) => {
              const ids = marketsOfCommune(c.id).map((m) => m.id)
              const s = synthesize(product.id, ids, bestType(product.id, ids))
              return (
                <PlaceTile
                  key={c.id}
                  title={c.fr}
                  yo={c.yo}
                  meta={`${ids.length} marché${ids.length > 1 ? 's' : ''}`}
                  price={s ? `${fcfa(s.min)} – ${fcfa(s.max)} F/kg` : undefined}
                  date={s?.to}
                  onClick={() => go({ dept: dept.id, commune: c.id })}
                />
              )
            })}
          </div>
          <p className="mt-5 text-center">
            <Link to={zoneLink('departement', dept.id)} className="font-bold text-lumen underline-offset-2 hover:underline">
              Voir le résumé de tout le département {dept.fr}
            </Link>
          </p>
        </section>
      )}

      {step === 3 && commune && (
        <section aria-label={`Marchés de ${commune.fr}`}>
          <ul className="grid gap-4 sm:grid-cols-2">
            {marketsOfCommune(commune.id).map((m) => {
              const r = releveFor(product.id, m.id)
              return (
                <li key={m.id}>
                  <Link
                    to={`/prix/${product.id}/${m.id}`}
                    className={cx(
                      'group flex h-full flex-col rounded-3xl p-5 shadow-[0_4px_20px_rgba(18,59,41,0.07)] transition hover:-translate-y-0.5',
                      r ? 'bg-white' : 'bg-[#f1f2f1] text-old',
                    )}
                  >
                    <span className="flex items-start justify-between gap-2">
                      <span className="flex items-center gap-2 text-xl font-extrabold text-ink">
                        <MapPin size={20} className="text-lumen" aria-hidden="true" /> {m.fr}
                      </span>
                      {r && <FreshBadge date={r.date} showAgo={false} />}
                    </span>
                    <span className="mt-1 text-sm text-ink-soft">{m.days}</span>
                    {r ? (
                      <span className="mt-4 text-3xl font-extrabold text-lumen-deep">
                        {fcfa(r.min)} – {fcfa(r.max)} <span className="text-base font-semibold text-ink-soft">F/kg · {TYPE_LABEL[r.type]}</span>
                      </span>
                    ) : (
                      <span className="mt-4">Pas de relevé récent pour le {product.fr.toLowerCase()}.</span>
                    )}
                    <span className={cx('mt-5 inline-flex min-h-12 items-center justify-center gap-2 rounded-full font-bold', r ? 'bg-lumen-dark text-white group-hover:bg-lumen' : 'bg-white text-ink-soft')}>
                      {r ? 'Voir le prix' : 'Voir le dernier relevé'} <ArrowRight size={18} aria-hidden="true" />
                    </span>
                  </Link>
                </li>
              )
            })}
          </ul>
          <p className="mt-5 text-center">
            <Link to={zoneLink('commune', commune.id)} className="font-bold text-lumen underline-offset-2 hover:underline">
              Voir le résumé de la commune de {commune.fr}
            </Link>
          </p>
        </section>
      )}

      <p className="text-center text-sm text-ink-soft">Aucune géolocalisation : vous choisissez le lieu vous-même.</p>
    </div>
  )
}

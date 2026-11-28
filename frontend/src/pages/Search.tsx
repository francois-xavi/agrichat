import { useState } from 'react'
import type { FormEvent } from 'react'
import { useSearchParams } from 'react-router-dom'
import { ArrowRight, Map, MapPin, Search as SearchIcon, Store, X, Zap } from 'lucide-react'
import { markets } from '../data/mock'
import {
  bestType,
  communesOf,
  fcfa,
  getCommune,
  marketsOfCommune,
  marketsOfDepartment,
  releveFor,
  search,
  synthesize,
  TYPE_LABEL,
} from '../data/helpers'
import { Card, FreshBadge, LinkButton, PriceRange, ProductIcon } from '../components/ui'

const SUGGESTIONS = ['Maïs', 'Sòyà', 'Kétou', 'Plateau', 'Adjarra', 'Ouémé', 'ketou mais']

/** P-08 : retrouver un produit ou un lieu en tapant son nom (tolère fautes et accents). */
export default function Search() {
  const [params, setParams] = useSearchParams()
  const query = params.get('q') ?? ''
  const [draft, setDraft] = useState(query)
  const [tab, setTab] = useState<'all' | 'products' | 'places'>('all')
  const r = search(query)
  const placeCount = r.departments.length + r.communes.length + r.markets.length
  const total = r.products.length + placeCount
  const allIds = markets.map((m) => m.id)

  const submit = (e: FormEvent) => {
    e.preventDefault()
    setParams(draft.trim() ? { q: draft.trim() } : {})
  }
  const pick = (s: string) => {
    setDraft(s)
    setParams({ q: s })
  }

  return (
    <div className="space-y-8">
      <Card>
                <h1 className="text-3xl font-extrabold text-lumen-deep sm:text-4xl">Que recherchez-vous aujourd'hui ?</h1>
        <p lang="yo" className="mt-1 text-lg font-bold italic text-ocre-ink">« Kí ni ẹ ń wá lónìí ? »</p>
        <form role="search" onSubmit={submit} className="mt-5 flex flex-wrap items-center gap-2 rounded-2xl bg-leaf-soft p-2">
          <label htmlFor="q" className="sr-only">Produit ou lieu</label>
          <SearchIcon size={22} className="ml-2 text-ink-soft" aria-hidden="true" />
          <input
            id="q"
            type="search"
            autoFocus
            value={draft}
            onChange={(e) => setDraft(e.target.value)}
            placeholder="Ex. : maïs, sòyà, Kétou, Plateau…"
            className="min-h-12 min-w-0 flex-1 border-0 bg-transparent text-lg outline-none"
          />
          {draft && (
            <button type="button" onClick={() => { setDraft(''); setParams({}) }} className="min-h-11 min-w-11 text-ink-soft" aria-label="Effacer">
              <X className="mx-auto" aria-hidden="true" />
            </button>
          )}
          <button type="submit" className="inline-flex min-h-12 items-center gap-2 rounded-xl bg-ocre-soft px-5 font-extrabold hover:bg-ocre">
            Explorer <ArrowRight size={18} aria-hidden="true" />
          </button>
        </form>
        <div className="mt-4 flex flex-wrap items-center gap-2 text-sm">
          <span className="flex items-center gap-1 font-semibold text-ink-soft"><Zap size={15} aria-hidden="true" /> Suggestions :</span>
          {SUGGESTIONS.map((s) => (
            <button key={s} type="button" onClick={() => pick(s)} className="min-h-10 rounded-full bg-leaf-soft px-3 font-semibold hover:bg-leaf">
              {s}
            </button>
          ))}
        </div>
              </Card>

      {query && (
        <>
          <div role="tablist" aria-label="Filtrer les résultats" className="inline-flex flex-wrap gap-1 rounded-xl bg-leaf-soft p-1">
            {([
              ['all', 'Tous les résultats', total],
              ['products', 'Produits', r.products.length],
              ['places', 'Lieux & marchés', placeCount],
            ] as const).map(([id, label, n]) => (
              <button key={id} role="tab" type="button" aria-selected={tab === id} onClick={() => setTab(id)} className={`min-h-11 rounded-lg px-4 font-bold ${tab === id ? 'bg-white text-lumen-deep shadow-sm' : 'text-ink-soft'}`}>
                {label} <span className="ml-1 rounded-full bg-leaf px-2 text-sm">{n}</span>
              </button>
            ))}
          </div>

          {total === 0 && (
            <Card className="text-center">
              <h2 className="text-2xl font-extrabold">Aucun résultat pour « {query} »</h2>
              <p className="mt-2 text-ink-soft">Essayez le nom en français ou en yoruba, ou parcourez les lieux niveau par niveau.</p>
              <div className="mt-5 flex flex-wrap justify-center gap-3">
                <LinkButton to="/lieu?produit=mais" variant="accent">Choisir un lieu</LinkButton>
                <LinkButton to="/prix" variant="soft">Voir tous les prix du jour</LinkButton>
              </div>
            </Card>
          )}

          {tab !== 'places' && r.products.length > 0 && (
            <section>
              <h2 className="mb-3 text-2xl font-extrabold text-lumen-deep">Produits correspondants</h2>
              <div className="grid gap-4 md:grid-cols-2">
                {r.products.map((p) => {
                  const s = synthesize(p.id, allIds, bestType(p.id, allIds))
                  return (
                    <Card key={p.id} className="flex flex-col">
                      <div className="flex items-center gap-3">
                        <ProductIcon id={p.id} />
                        <div>
                          <h3 className="text-xl font-extrabold">{p.variety}</h3>
                          <p lang="yo" className="font-bold text-ocre-ink">{p.varietyYo}</p>
                        </div>
                      </div>
                      {s && (
                        <div className="mt-4 rounded-xl bg-leaf-soft p-4">
                          <p className="text-sm font-bold uppercase text-ink-soft">Fourchette sur le périmètre pilote • {TYPE_LABEL[bestType(p.id, allIds)]}</p>
                          <PriceRange min={s.min} max={s.max} />
                          <p className="text-sm text-ink-soft">{s.marketCount} marchés, du {s.from.slice(8)}/{s.from.slice(5, 7)} au {s.to.slice(8)}/{s.to.slice(5, 7)}</p>
                        </div>
                      )}
                      <LinkButton to={`/lieu?produit=${p.id}`} className="mt-4">Choisir le lieu <ArrowRight size={18} aria-hidden="true" /></LinkButton>
                    </Card>
                  )
                })}
              </div>
            </section>
          )}

          {tab !== 'products' && placeCount > 0 && (
            <section>
              <h2 className="mb-3 text-2xl font-extrabold text-lumen-deep">Lieux et marchés correspondants</h2>
              <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
                {r.markets.map((m) => {
                  const pid = r.products[0]?.id ?? 'mais'
                  const rel = releveFor(pid, m.id)
                  return (
                    <Card key={m.id} className="flex flex-col">
                      <p className="flex items-center gap-1.5 text-sm font-semibold text-ink-soft"><Store size={15} aria-hidden="true" /> Marché • {getCommune(m.communeId)!.fr}</p>
                      <h3 className="mt-1 text-xl font-extrabold">{m.fr}</h3>
                      <p className="text-sm text-ink-soft">{m.days}</p>
                      {rel ? (
                        <div className="mt-3 rounded-xl bg-leaf-soft p-3">
                          <p className="text-sm text-ink-soft">{pid === 'mais' ? 'Maïs' : 'Soja'} • {TYPE_LABEL[rel.type]}</p>
                          <p className="text-2xl font-extrabold text-lumen-deep">{fcfa(rel.min)} – {fcfa(rel.max)} <span className="text-sm text-ink-soft">FCFA/kg</span></p>
                          <FreshBadge date={rel.date} />
                        </div>
                      ) : (
                        <p className="mt-3 rounded-xl bg-[#f1f2f1] p-3 font-bold text-old">Pas de relevé récent</p>
                      )}
                      <LinkButton to={`/prix/${pid}/${m.id}`} variant={rel ? 'accent' : 'soft'} className="mt-4">Voir le prix</LinkButton>
                    </Card>
                  )
                })}
                {r.communes.map((c) => (
                  <Card key={c.id} className="flex flex-col bg-leaf-soft">
                    <p className="flex items-center gap-1.5 text-sm font-semibold text-ink-soft"><MapPin size={15} aria-hidden="true" /> Commune</p>
                    <h3 className="mt-1 text-xl font-extrabold">Commune de {c.fr}</h3>
                    <p className="text-sm text-ink-soft">{marketsOfCommune(c.id).length} marché(s) suivi(s)</p>
                    <LinkButton to={`/zone/commune/${c.id}?produit=${r.products[0]?.id ?? 'mais'}`} className="mt-auto">Fiche communale</LinkButton>
                  </Card>
                ))}
                {r.departments.map((d) => (
                  <Card key={d.id} className="flex flex-col bg-leaf-soft">
                    <p className="flex items-center gap-1.5 text-sm font-semibold text-ink-soft"><Map size={15} aria-hidden="true" /> Département</p>
                    <h3 className="mt-1 text-xl font-extrabold">Département {d.fr}</h3>
                    <p className="text-sm text-ink-soft">{communesOf(d.id).length} communes • {marketsOfDepartment(d.id).length} marchés</p>
                    <LinkButton to={`/zone/departement/${d.id}?produit=${r.products[0]?.id ?? 'mais'}`} className="mt-auto">Synthèse du département</LinkButton>
                  </Card>
                ))}
              </div>
            </section>
          )}
        </>
      )}
    </div>
  )
}

import { Link, useSearchParams } from 'react-router-dom'
import { ArrowRight } from 'lucide-react'
import { communes, departments, products } from '../data/mock'
import type { PriceType, ProductId, Unit } from '../data/mock'
import {
  communesOf,
  convert,
  fcfa,
  getCommune,
  getProduct,
  marketsOfCommune,
  marketsOfDepartment,
  median,
  rangeText,
  synthesize,
  TYPE_LABEL,
  UNIT_LABEL,
} from '../data/helpers'
import type { Synthesis } from '../data/helpers'
import { FreshBadge, ListenButton, PageHero, Segmented, Select, UnitToggle } from '../components/ui'

type Level = 'marches' | 'marches-dept' | 'communes' | 'departements'
const LEVELS: { value: Level; label: string }[] = [
  { value: 'marches-dept', label: "Marchés d'un département" },
  { value: 'marches', label: "Marchés d'une commune" },
  { value: 'communes', label: "Communes d'un département" },
  { value: 'departements', label: 'Départements' },
]

interface Row {
  key: string
  label: string
  sub: string
  to: string
  s?: Synthesis
}

/** P-06 : classer les lieux d'un même niveau, sans désigner de « meilleur choix ». */
export default function Compare() {
  const [params, setParams] = useSearchParams()
  const product = getProduct(params.get('produit') ?? undefined) ?? getProduct('mais')!
  const level = (params.get('niveau') as Level | null) ?? 'marches-dept'
  const type = (params.get('type') as PriceType | null) ?? 'gros'
  const unit = (params.get('unite') as Unit | null) ?? 'kg'
  const zoneParam = params.get('zone')
  const set = (patch: Record<string, string>) => {
    const p = new URLSearchParams(params)
    Object.entries(patch).forEach(([k, v]) => p.set(k, v))
    setParams(p, { replace: true })
  }

  const zoneOptions =
    level === 'marches'
      ? communes.map((c) => ({ value: c.id, label: c.fr }))
      : level === 'departements'
        ? [{ value: 'benin', label: 'Bénin (zone pilote)' }]
        : departments.map((d) => ({ value: d.id, label: d.fr }))
  const zone = zoneOptions.some((o) => o.value === zoneParam) ? zoneParam! : zoneOptions[0].value

  let rows: Row[]
  if (level === 'marches' || level === 'marches-dept') {
    const list = level === 'marches' ? marketsOfCommune(zone) : marketsOfDepartment(zone)
    rows = list.map((m) => ({
      key: m.id,
      label: m.fr,
      sub: getCommune(m.communeId)!.fr,
      to: `/prix/${product.id}/${m.id}?type=${type}`,
      s: synthesize(product.id, [m.id], type),
    }))
  } else if (level === 'communes') {
    rows = communesOf(zone).map((c) => ({
      key: c.id,
      label: c.fr,
      sub: `${marketsOfCommune(c.id).length} marché(s)`,
      to: `/zone/commune/${c.id}?produit=${product.id}&type=${type}`,
      s: synthesize(product.id, marketsOfCommune(c.id).map((m) => m.id), type),
    }))
  } else {
    rows = departments.map((d) => ({
      key: d.id,
      label: d.fr,
      sub: `${communesOf(d.id).length} communes`,
      to: `/zone/departement/${d.id}?produit=${product.id}&type=${type}`,
      s: synthesize(product.id, marketsOfDepartment(d.id).map((m) => m.id), type),
    }))
  }
  // Du prix le plus haut au plus bas ; les lieux sans relevé en bas.
  const withData = rows.filter((r) => r.s).sort((a, b) => median(b.s!) - median(a.s!))
  const without = rows.filter((r) => !r.s)
  // Barres : le moins cher à 25 %, le plus cher à 100 %, pour que les écarts se voient.
  const top = Math.max(0, ...withData.map((r) => r.s!.max))
  const low = Math.min(top, ...withData.map((r) => r.s!.max))
  const barWidth = (v: number) => (top === low ? 100 : 25 + (75 * (v - low)) / (top - low))
  const zoneLabel = zoneOptions.find((o) => o.value === zone)?.label ?? ''
  const sentence =
    `Comparaison du ${product.fr.toLowerCase()}, prix ${TYPE_LABEL[type].toLowerCase()}, ${zoneLabel}. ` +
    withData.map((r) => `${r.label} : ${fcfa(convert(r.s!.min, unit))} à ${fcfa(convert(r.s!.max, unit))} francs.`).join(' ')

  return (
    <div className="space-y-6">
      <PageHero title="Comparer les prix" yo="Ṣe àfiwé iye owó" right={withData.length > 0 ? <ListenButton text={sentence} /> : undefined}>
        Du plus cher au moins cher. Vous décidez.
      </PageHero>

      <div className="space-y-4 rounded-3xl bg-white p-4 shadow-sm sm:p-5">
        <div className="flex flex-wrap items-center gap-3">
          <Segmented label="Produit" value={product.id} onChange={(v: ProductId) => set({ produit: v })} dark options={products.map((p) => ({ value: p.id, label: p.fr }))} />
          <Segmented label="Type de prix" value={type} onChange={(v: PriceType) => set({ type: v })} dark options={(['bord-champ', 'gros', 'detail'] as PriceType[]).map((t) => ({ value: t, label: TYPE_LABEL[t] }))} />
          <UnitToggle unit={unit} onChange={(u) => set({ unite: u })} />
        </div>
        <div className="grid gap-3 sm:grid-cols-2">
          <Select label="Comparer" value={level} onChange={(v) => set({ niveau: v })} options={LEVELS} />
          <Select label="Dans" value={zone} onChange={(v) => set({ zone: v })} options={zoneOptions} />
        </div>
      </div>

      <ol className="grid gap-3" aria-label={`${product.fr}, prix ${TYPE_LABEL[type].toLowerCase()}, en FCFA par ${UNIT_LABEL[unit]}`}>
        {withData.map((r, i) => (
          <li key={r.key}>
            <Link to={r.to} className="group block rounded-3xl bg-white p-4 shadow-[0_4px_20px_rgba(18,59,41,0.07)] transition hover:-translate-y-0.5 sm:p-5">
              <span className="flex flex-wrap items-center justify-between gap-3">
                <span className="flex items-center gap-3">
                  <span className="inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-leaf-soft font-extrabold text-lumen-deep">{i + 1}</span>
                  <span>
                    <span className="block text-lg font-extrabold">{r.label}</span>
                    <span className="text-sm text-ink-soft">{r.sub}</span>
                  </span>
                </span>
                <span className="flex flex-wrap items-center gap-3">
                  <span className="text-xl font-extrabold text-lumen-deep sm:text-2xl">{rangeText(r.s!.min, r.s!.max, unit)}</span>
                  <FreshBadge date={r.s!.to} showAgo={false} />
                  <ArrowRight size={20} className="text-lumen transition-transform group-hover:translate-x-1" aria-hidden="true" />
                </span>
              </span>
              {/* Barre de lecture rapide : longueur proportionnelle au prix */}
              <span className="mt-3 block h-2.5 overflow-hidden rounded-full bg-leaf-soft" aria-hidden="true">
                <span className="block h-full rounded-full bg-gradient-to-r from-lumen to-ocre-soft" style={{ width: `${barWidth(r.s!.max)}%` }} />
              </span>
            </Link>
          </li>
        ))}
        {without.map((r) => (
          <li key={r.key} className="flex flex-wrap items-center justify-between gap-3 rounded-3xl bg-[#f1f2f1] p-4 text-old sm:p-5">
            <span className="font-extrabold">{r.label}</span>
            <span className="text-sm font-bold">Pas de relevé</span>
          </li>
        ))}
      </ol>
      {withData.length === 0 && <p className="rounded-3xl bg-white p-8 text-center text-ink-soft">Aucun prix de ce type ici. Essayez un autre type de prix.</p>}

      <p className="text-center text-sm text-ink-soft">Vérifiez toujours la date. Le prix bord-champ ne comprend pas le transport.</p>
    </div>
  )
}

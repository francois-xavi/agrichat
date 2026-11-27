import { useState } from 'react'
import type { FormEvent, ReactNode } from 'react'
import { ArrowLeftRight, BadgeCheck, CloudRain, Copy, Download, Eye, LayoutDashboard, MessageSquare, Pencil, Plus, Scale, Share2, Tractor, TrendingUp } from 'lucide-react'
import { departments, markets } from '../data/mock'
import {
  communesOf,
  daysSince,
  fcfa,
  formatDate,
  freshness,
  getCommune,
  historyFor,
  marketsOfCommune,
  marketsOfDepartment,
  median,
  normalize,
  releveFor,
  relevesFor,
  synthesize,
} from '../data/helpers'
import { Card, Kicker, ListenButton, PageHero, Pill } from '../components/ui'
import { LineChart } from '../components/LineChart'

interface Answer {
  title: string
  kpis: { label: string; value: string; hint: string }[]
  visual: ReactNode
  reading: string
  how: { produit: string; zone: string; periode: string; releves: number; sources: string[] }
}

function Bars({ rows, max }: { rows: { label: string; value: number; tag?: string }[]; max: number }) {
  const lowest = Math.min(...rows.map((r) => r.value))
  return (
    <ul className="space-y-4">
      {rows.map((r) => (
        <li key={r.label}>
          <div className="flex justify-between font-semibold">
            <span>{r.label} {r.value === lowest && <span className="ml-1 rounded bg-lumen-dark px-1.5 text-xs text-white">Le plus bas</span>}</span>
            <span className="font-extrabold">{fcfa(r.value)} FCFA</span>
          </div>
          <div className="mt-1 h-3 rounded-full bg-white" aria-hidden="true">
            <div className="h-3 rounded-full bg-lumen-dark" style={{ width: `${(r.value / max) * 100}%` }} />
          </div>
        </li>
      ))}
    </ul>
  )
}

/** Réponses préparées à l'avance (maquette), toutes calculées sur les données de démonstration. */
function buildAnswers(): Record<string, Answer> {
  // Q1 : commune la moins chère du Plateau (maïs, prix de gros)
  const q1rows = communesOf('plateau')
    .map((c) => ({ c, s: synthesize('mais', marketsOfCommune(c.id).map((m) => m.id), 'gros') }))
    .filter((x) => x.s)
    .map((x) => ({ label: x.c.fr, value: x.s!.median, s: x.s! }))
    .sort((a, b) => a.value - b.value)
  const q1rel = q1rows.flatMap((r) => r.s.releves)

  // Q2 : soja à Kétou sur 12 semaines
  const soja = releveFor('soja', 'ketou-central', 'gros')!
  const h = historyFor(soja, 12)

  // Q3 : Plateau vs Ouémé (maïs, gros)
  const q3 = departments.map((d) => ({ d, s: synthesize('mais', marketsOfDepartment(d.id).map((m) => m.id), 'gros')! }))

  // Q4 : marchés sans relevé récent
  const stale = markets
    .map((m) => {
      const list = relevesFor({ marketIds: [m.id] })
      const last = list.map((r) => r.date).sort().pop()
      return { m, last }
    })
    .filter((x) => !x.last || freshness(x.last) !== 'recent')

  return {
    q1: {
      title: `Synthèse factuelle : ${q1rows[0].label} affiche le prix de gros du maïs le plus bas du Plateau`,
      kpis: [
        { label: 'Prix médian le plus bas', value: `${fcfa(q1rows[0].value)} FCFA/kg`, hint: `Commune de ${q1rows[0].label}` },
        { label: 'Écart avec le plus haut', value: `${fcfa(q1rows[q1rows.length - 1].value - q1rows[0].value)} FCFA/kg`, hint: `par rapport à ${q1rows[q1rows.length - 1].label}` },
        { label: 'Relevés utilisés', value: String(q1rel.length), hint: 'prix de gros uniquement' },
      ],
      visual: <Bars rows={q1rows} max={Math.max(...q1rows.map((r) => r.value)) * 1.1} />,
      reading: `Cette semaine, le maïs (gros) est le moins cher à ${q1rows[0].label} (${fcfa(q1rows[0].value)} FCFA/kg) et le plus cher à ${q1rows[q1rows.length - 1].label}. Aucun conseil d'achat ou de vente n'en découle.`,
      how: { produit: 'Maïs blanc, prix de gros', zone: `Plateau (${q1rows.length} communes avec relevé)`, periode: `${formatDate(q1rel.map((r) => r.date).sort()[0])} au ${formatDate(q1rel.map((r) => r.date).sort().pop()!)}`, releves: q1rel.length, sources: [...new Set(q1rel.map((r) => r.source))] },
    },
    q2: {
      title: 'Évolution du soja (gros) au marché central de Kétou sur 12 semaines',
      kpis: [
        { label: 'Au début', value: `${fcfa(median(h[0]))} FCFA/kg`, hint: formatDate(h[0].date) },
        { label: 'Aujourd’hui', value: `${fcfa(median(h[h.length - 1]))} FCFA/kg`, hint: formatDate(h[h.length - 1].date) },
        { label: 'Variation', value: `+${fcfa(median(h[h.length - 1]) - median(h[0]))} FCFA/kg`, hint: 'constat arithmétique' },
      ],
      visual: <LineChart title="Soja à Kétou sur 12 semaines" points={h.map((p) => ({ label: formatDate(p.date, false), value: median(p), min: p.min, max: p.max }))} />,
      reading: 'Le prix du soja de gros à Kétou a progressé sur la période, avec un pic il y a trois semaines. La courbe décrit le passé et ne prédit rien.',
      how: { produit: 'Soja grain, prix de gros', zone: 'Marché central de Kétou', periode: `${formatDate(h[0].date)} au ${formatDate(h[h.length - 1].date)}`, releves: h.length, sources: [soja.source] },
    },
    q3: {
      title: 'Maïs (gros) : Plateau et Ouémé côte à côte',
      kpis: q3.map(({ d, s }) => ({ label: `Département ${d.fr}`, value: `${fcfa(s.min)} – ${fcfa(s.max)} F/kg`, hint: `médiane ${fcfa(s.median)} F • ${s.marketCount} marché(s)` })),
      visual: <Bars rows={q3.map(({ d, s }) => ({ label: d.fr, value: s.median }))} max={Math.max(...q3.map((x) => x.s.median)) * 1.1} />,
      reading: `La médiane du maïs de gros est de ${fcfa(q3[0].s.median)} F/kg dans le Plateau et de ${fcfa(q3[1].s.median)} F/kg dans l'Ouémé. L'écart reflète notamment le transport vers les marchés urbains.`,
      how: { produit: 'Maïs blanc, prix de gros', zone: 'Plateau et Ouémé', periode: 'Derniers relevés disponibles', releves: q3.reduce((n, x) => n + x.s.releveCount, 0), sources: [...new Set(q3.flatMap((x) => x.s.releves.map((r) => r.source)))] },
    },
    q4: {
      title: `${stale.length} marchés n'ont pas de relevé récent (moins de 7 jours)`,
      kpis: [
        { label: 'Marchés concernés', value: String(stale.length), hint: `sur ${markets.length} suivis` },
        { label: 'Sans aucun relevé', value: String(stale.filter((s) => !s.last).length), hint: 'collecte suspendue' },
        { label: 'Seuil utilisé', value: '7 jours', hint: 'provisoire, à fixer avec SLAC sarl' },
      ],
      visual: (
        <ul className="space-y-2">
          {stale.map(({ m, last }) => (
            <li key={m.id} className="flex flex-wrap items-center justify-between gap-2 rounded-xl bg-white p-3">
              <span className="font-bold">{m.fr} <span className="font-normal text-ink-soft">({getCommune(m.communeId)!.fr})</span></span>
              <span className="text-sm">{last ? `Dernier relevé il y a ${daysSince(last)} j` : 'Aucun relevé'}</span>
            </li>
          ))}
        </ul>
      ),
      reading: "Ces marchés ne doivent pas servir de référence de prix tant qu'un nouveau relevé n'est pas publié. La cause (pluies, pistes, saison) n'est pas connue des données.",
      how: { produit: 'Tous produits', zone: 'Périmètre pilote', periode: `Au ${formatDate('2024-11-26')}`, releves: relevesFor({}).length, sources: ['Dates des relevés publiés'] },
    },
  }
}

const QUESTIONS = [
  { id: 'q1', icon: Tractor, q: 'Dans quelle commune du Plateau le maïs est-il le moins cher cette semaine ?', meta: 'Maïs • Plateau • prix de gros', keys: ['moins cher', 'commune', 'plateau'] },
  { id: 'q2', icon: TrendingUp, q: 'Comment le soja a-t-il évolué à Kétou depuis trois mois ?', meta: 'Soja • Kétou • 12 semaines', keys: ['soja', 'evolu', 'ketou'] },
  { id: 'q3', icon: ArrowLeftRight, q: 'Compare le prix du maïs entre les départements Plateau et Ouémé', meta: 'Maïs • 2 départements', keys: ['compar', 'departement', 'oueme'] },
  { id: 'q4', icon: CloudRain, q: "Quels marchés n'ont pas de relevé récent ?", meta: 'Fraîcheur • tous marchés', keys: ['releve recent', 'pas de releve', 'sans releve'] },
]

/** D-01 à D-03 : coque du tableau de bord génératif (phase 3), réponses fictives préparées. */
export default function Analyses() {
  const answers = buildAnswers()
  const [active, setActive] = useState('q1')
  const [text, setText] = useState(QUESTIONS[0].q)
  const [misunderstood, setMisunderstood] = useState(false)
  const a = answers[active]

  const ask = (e: FormEvent) => {
    e.preventDefault()
    const n = normalize(text)
    const found = QUESTIONS.map((q) => ({ q, score: q.keys.filter((k) => n.includes(k)).length })).sort((x, y) => y.score - x.score)[0]
    if (found.score === 0) {
      setMisunderstood(true)
      return
    }
    setMisunderstood(false)
    setActive(found.q.id)
  }

  return (
    <div className="space-y-10">
      <PageHero
        kicker={<><LayoutDashboard size={16} aria-hidden="true" /> Observatoire • aperçu de la phase 3</>}
        title="Observatoire & analyses"
        right={<Pill className="bg-ocre-pale text-ocre-ink">Réponses préparées pour la maquette</Pill>}
      >
        Posez une question en langage courant. Chaque chiffre vient d'un calcul sur les relevés publiés : aucune prévision, aucun conseil.
      </PageHero>

      <Card>
        <form onSubmit={ask} className="flex flex-wrap items-center gap-2 rounded-2xl bg-leaf-soft p-2">
          <MessageSquare className="ml-2 text-ink-soft" aria-hidden="true" />
          <label htmlFor="question" className="sr-only">Votre question</label>
          <input id="question" value={text} onChange={(e) => setText(e.target.value)} className="min-h-12 min-w-0 flex-1 border-0 bg-transparent text-lg font-semibold outline-none" />
          <button type="submit" className="min-h-12 rounded-xl bg-ocre-soft px-5 font-extrabold hover:bg-ocre">Analyser</button>
        </form>
        {misunderstood && (
          <p role="alert" className="mt-3 rounded-xl bg-ocre-pale p-3 text-[#5c3b06]">
            Je n'ai pas compris la question. Reformulez avec un produit (maïs, soja), un lieu et une période, ou choisissez un exemple ci-dessous. Aucune réponse approximative n'est donnée.
          </p>
        )}
      </Card>

      <section>
        <Kicker>Requêtes fréquentes</Kicker>
        <h2 className="mb-4 text-2xl font-extrabold text-lumen-deep">Questions posées par les producteurs et coopératives</h2>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {QUESTIONS.map((q) => (
            <button
              key={q.id}
              type="button"
              onClick={() => { setActive(q.id); setText(q.q); setMisunderstood(false) }}
              aria-pressed={active === q.id}
              className={`rounded-2xl bg-white p-5 text-left shadow-sm transition hover:ring-2 hover:ring-lumen ${active === q.id ? 'ring-2 ring-lumen-deep' : ''}`}
            >
              <span className="flex items-center justify-between">
                <span className="rounded-lg bg-leaf p-2 text-lumen"><q.icon size={20} aria-hidden="true" /></span>
                {active === q.id && <span className="rounded-full bg-lumen-dark px-2 py-0.5 text-sm font-bold text-white">Active</span>}
              </span>
              <span className="mt-3 block text-lg font-bold">{q.q}</span>
              <span className="mt-1 block text-sm text-ink-soft">{q.meta}</span>
            </button>
          ))}
        </div>
      </section>

      <Card>
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-leaf pb-3 text-sm">
          <p className="flex items-center gap-2 font-semibold"><span className="h-2.5 w-2.5 rounded-full bg-lumen-dark" aria-hidden="true" /> Calcul effectué sur {a.how.releves} relevés publiés</p>
          <div className="flex gap-2">
            <button type="button" onClick={() => navigator.clipboard?.writeText(`${a.title}\n${a.reading}`)} className="inline-flex min-h-11 items-center gap-1.5 rounded-lg px-3 font-semibold hover:bg-leaf-soft"><Copy size={16} aria-hidden="true" /> Copier</button>
            <ListenButton text={`${a.title}. ${a.reading}`} compact />
          </div>
        </div>
        <Kicker icon={<BadgeCheck size={15} aria-hidden="true" />}>Synthèse calculée</Kicker>
        <h2 className="text-2xl font-extrabold text-lumen-deep">{a.title}</h2>
        <div className="mt-5 grid gap-4 md:grid-cols-3">
          {a.kpis.map((k) => (
            <div key={k.label} className="rounded-xl bg-leaf-soft p-4">
              <p className="text-sm text-ink-soft">{k.label}</p>
              <p className="text-2xl font-extrabold text-lumen-deep">{k.value}</p>
              <p className="text-sm text-ink-soft">{k.hint}</p>
            </div>
          ))}
        </div>
        <div className="mt-5 grid gap-5 lg:grid-cols-[1.5fr_1fr]">
          <div className="rounded-2xl bg-leaf-soft p-5">{a.visual}</div>
          <div className="space-y-4">
            <div className="rounded-2xl bg-leaf-soft p-5">
              <p className="flex items-center gap-1.5 text-sm font-bold uppercase text-ocre-ink"><Eye size={15} aria-hidden="true" /> Phrase de lecture</p>
              <p className="mt-2 text-lg">{a.reading}</p>
            </div>
            <p className="flex gap-2 rounded-2xl bg-leaf-soft p-4 text-sm">
              <Scale size={18} className="mt-0.5 shrink-0" aria-hidden="true" /> L'observatoire décrit le passé et le présent. Il ne dit jamais quand vendre ou acheter.
            </p>
          </div>
        </div>
        <div className="mt-5 rounded-2xl bg-leaf-soft p-5">
          <p className="font-extrabold">Comment c'est calculé</p>
          <dl className="mt-3 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            {[
              ['Produit', a.how.produit],
              ['Zone', a.how.zone],
              ['Période', a.how.periode],
              ['Sources', a.how.sources.join(' ; ')],
            ].map(([k, v]) => (
              <div key={k} className="rounded-xl bg-white p-3">
                <dt className="text-sm text-ink-soft">{k}</dt>
                <dd className="font-bold">{v}</dd>
              </div>
            ))}
          </dl>
        </div>
      </Card>

      <section>
        <div className="mb-4 flex flex-wrap items-end justify-between gap-3">
          <div>
            <Kicker>Espace de travail</Kicker>
            <h2 className="text-2xl font-extrabold text-lumen-deep">Mes tableaux d'analyse</h2>
            <p className="text-ink-soft">Enregistrer un tableau demandera un compte (phase 3). La consultation reste libre.</p>
          </div>
          <button type="button" disabled className="inline-flex min-h-12 items-center gap-2 rounded-xl bg-leaf-soft px-4 font-bold text-ink-soft opacity-70"><Plus size={18} aria-hidden="true" /> Nouveau tableau (bientôt)</button>
        </div>
        <div className="grid gap-5 md:grid-cols-2">
          {[
            ['Suivi hebdomadaire maïs Plateau vs Ouémé', 'Mis à jour hier • 8 marchés suivis', "Différentiel de prix entre les zones de production du Plateau et les marchés urbains de l'Ouémé."],
            ['Surveillance du soja frontalier', 'Mis à jour il y a 3 jours • Kétou & Ifangni', 'Cours du soja de gros et bord-champ observés près de la frontière.'],
          ].map(([t, m, d]) => (
            <Card key={t}>
              <h3 className="text-lg font-extrabold">{t}</h3>
              <p className="text-sm text-ink-soft">{m}</p>
              <p className="mt-3 text-ink-soft">{d}</p>
              <div className="mt-4 flex flex-wrap gap-2 border-t border-leaf pt-4 text-sm">
                {[[Pencil, 'Renommer'], [Share2, 'Partager'], [Download, 'Exporter (CSV)']].map(([Icon, l]) => {
                  const I = Icon as typeof Pencil
                  return (
                    <button key={l as string} type="button" disabled className="inline-flex min-h-11 items-center gap-1.5 rounded-lg bg-leaf-soft px-3 font-semibold text-ink-soft opacity-70">
                      <I size={15} aria-hidden="true" /> {l as string}
                    </button>
                  )
                })}
                <span className="self-center rounded-full bg-ocre-pale px-2 py-0.5 text-xs font-bold text-ocre-ink">BIENTÔT</span>
              </div>
            </Card>
          ))}
        </div>
      </section>
    </div>
  )
}

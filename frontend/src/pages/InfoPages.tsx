import { useState } from 'react'
import type { FormEvent } from 'react'
import { useSearchParams } from 'react-router-dom'
import { Ban, BadgeCheck, CheckCircle2, Clock, FileSearch, MessageCircle, Ruler, Send, Sprout, Store, Tag, Warehouse } from 'lucide-react'
import { products, releves } from '../data/mock'
import { Card, Kicker, ListenButton, PageHero, Pill, Select } from '../components/ui'

// ---------------- C-01 Sources et méthode ----------------
export function Sources() {
  const sources = [...new Set(releves.map((r) => r.source))]
  return (
    <div className="space-y-8">
      <PageHero title="D'où viennent les prix ?" yo="Níbo ni iye owó ti wá ?">
        Chaque prix a une source, une date et un lieu.
      </PageHero>

      <section>
        <h2 className="mb-1 text-2xl font-extrabold text-lumen-deep">Sources de prix</h2>
        <p className="mb-4 text-ink-soft">En démonstration, toutes les sources ci-dessous sont des <strong>exemples</strong>. Les accords avec les vraies sources sont en cours.</p>
        <div className="grid gap-4 md:grid-cols-2">
          {[
            ['SIM de l’ONASA / CT-SAGSA', 'Système d’information sur les marchés', 'Hebdomadaire'],
            ['SLAC sarl', 'Relevés de terrain', 'Selon les jours de marché'],
            ['AgroPrix', 'Plateforme de prix agricoles', 'À confirmer'],
            ['AgriFlux', 'Données de flux agricoles', 'À confirmer'],
          ].map(([n, d, f]) => (
            <Card key={n} className="flex items-start gap-4">
              <span className="rounded-xl bg-leaf p-3 text-lumen"><FileSearch size={22} aria-hidden="true" /></span>
              <div>
                <h3 className="text-lg font-extrabold">{n} <Pill className="ml-1 bg-ocre-pale text-ocre-ink">accord à confirmer</Pill></h3>
                <p className="text-ink-soft">{d}</p>
                <p className="mt-1 text-sm"><strong>Mise à jour :</strong> {f}</p>
              </div>
            </Card>
          ))}
        </div>
        <details className="mt-4 rounded-2xl bg-white p-5">
          <summary className="cursor-pointer font-bold">Sources fictives utilisées dans la maquette ({sources.length})</summary>
          <ul className="mt-3 list-disc space-y-1 pl-6 text-ink-soft">{sources.map((s) => <li key={s}>{s}</li>)}</ul>
        </details>
      </section>

      <section className="grid gap-5 lg:grid-cols-2">
        <Card>
          <h2 className="text-2xl font-extrabold text-lumen-deep">Contrôle appliqué à chaque prix</h2>
          <ol className="mt-4 space-y-3">
            {[
              ['Champs obligatoires', 'Produit, marché, prix minimum et maximum, unité, type de prix, date du relevé, source. Sinon : quarantaine.'],
              ['Date réelle', "La date du relevé n'est jamais remplacée par la date d'import."],
              ['Écarts suspects', 'Un écart important, une unité incohérente ou une date manquante bloque la publication jusqu’à vérification.'],
              ['Décision tracée', 'Le validateur accepte, corrige ou refuse ; chaque décision est journalisée.'],
            ].map(([t, d], i) => (
              <li key={t} className="flex gap-3">
                <span className="inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-ocre-soft font-extrabold">{i + 1}</span>
                <p><strong>{t} :</strong> <span className="text-ink-soft">{d}</span></p>
              </li>
            ))}
          </ol>
        </Card>
        <Card className="bg-lumen-deep text-white">
          <h2 className="text-2xl font-extrabold text-ocre-soft">Ce que la plateforme ne fait pas</h2>
          <ul className="mt-4 space-y-3 text-lg">
            {['Aucune recommandation de vente ou d’achat', 'Aucune prédiction de prix', 'Aucun prix inventé, estimé ou moyenné pour combler un vide', 'Aucune donnée personnelle demandée pour consulter'].map((x) => (
              <li key={x} className="flex gap-3"><Ban className="mt-1 shrink-0 text-ocre-soft" aria-hidden="true" /> {x}</li>
            ))}
          </ul>
        </Card>
      </section>
    </div>
  )
}

// ---------------- C-02 Comment lire un prix ----------------
const TERMS = [
  { icon: Sprout, t: 'Prix bord-champ', d: 'Prix payé au producteur, au champ ou à la ferme. Il ne comprend pas le transport.' },
  { icon: Warehouse, t: 'Prix de gros', d: 'Prix d’un sac entier, au magasin du marché, entre producteurs, collecteurs et grossistes.' },
  { icon: Store, t: 'Prix de détail', d: 'Prix des petites quantités vendues au consommateur, par exemple à la bassine ou au kilo.' },
  { icon: Tag, t: 'Fourchette', d: 'Le prix le plus bas et le plus haut constatés le jour du relevé, par exemple 140 – 150 FCFA par kilo.' },
  { icon: Ruler, t: 'Unité', d: 'Kilo, sac de 100 kg ou bassine d’environ 25 kg. La conversion utilisée est toujours affichée.' },
  { icon: Clock, t: 'Badge de fraîcheur', d: 'Vert « Récent » : moins de 7 jours. Orange « Prudence » : 7 à 15 jours, à vérifier. Gris « Ancien » : plus de 15 jours, indicatif seulement.' },
]

export function HowToRead() {
  return (
    <div className="space-y-8">
      <PageHero title="Comment lire un prix" yo="Báwo ni a ṣe ń ka iye owó">
        Six mots à connaître. Touchez « Écouter » pour entendre chaque explication.
      </PageHero>
      <div className="grid gap-5 md:grid-cols-2 lg:grid-cols-3">
        {TERMS.map((x) => (
          <Card key={x.t} className="flex flex-col">
            <span className="w-fit rounded-xl bg-leaf p-3 text-lumen"><x.icon size={28} aria-hidden="true" /></span>
            <h2 className="mt-3 text-xl font-extrabold">{x.t}</h2>
            <p className="mt-1 flex-1 text-ink-soft">{x.d}</p>
            <ListenButton text={`${x.t}. ${x.d}`} compact className="mt-4 w-fit" />
          </Card>
        ))}
      </div>
      <Card className="bg-ocre-pale">
        <p className="text-lg"><strong>Règle d'or :</strong> ne comparez que des prix du même type (bord-champ avec bord-champ, gros avec gros), de la même unité, et regardez toujours la date.</p>
      </Card>
    </div>
  )
}

// ---------------- C-03 À propos ----------------
export function About() {
  return (
    <div className="space-y-8">
      <PageHero title="À propos de LumenTech" yo="Nípa LumenTech">
        Les prix agricoles vérifiés du Bénin, en français et en yoruba.
      </PageHero>
      <div className="grid gap-5 md:grid-cols-2">
        <Card>
          <h2 className="text-2xl font-extrabold text-lumen-deep">Notre mission</h2>
          <p className="mt-2 text-ink-soft">
            Aujourd'hui, il faut environ deux jours pour obtenir un prix de référence. Un producteur peut accepter une offre trop basse sans le savoir. LumenTech veut ramener ce délai à moins de 10 secondes, à partir de prix vérifiables, datés et sourcés.
          </p>
        </Card>
        <Card>
          <h2 className="text-2xl font-extrabold text-lumen-deep">Partenaires</h2>
          <ul className="mt-2 space-y-2 text-ink-soft">
            <li><strong className="text-ink">Samedis de l'IA</strong> : cadre du projet.</li>
            <li><strong className="text-ink">SLAC sarl</strong> : défi proposé par M. François Théodore AMOUSSOU, relevés de terrain.</li>
            <li><strong className="text-ink">iSHEERO</strong> : hébergement de la plateforme.</li>
            <li><strong className="text-ink">Partenaires de données</strong> : ONASA / CT-SAGSA, AgroPrix, AgriFlux (accords à confirmer).</li>
          </ul>
        </Card>
      </div>
      <Card className="bg-leaf-soft">
        <Kicker>Étapes du projet</Kicker>
        <ol className="mt-2 grid gap-4 md:grid-cols-3">
          {[
            ['Maquette', 'Prototype cliquable avec des données factices (vous êtes ici).'],
            ['Plateforme', 'API, back-office et vraies données vérifiées.'],
            ['Tableau de bord génératif', 'Analyses en posant une question, uniquement sur données vérifiées.'],
          ].map(([t, d], i) => (
            <li key={t} className={`rounded-xl p-4 ${i === 0 ? 'bg-lumen-dark text-white' : 'bg-white'}`}>
              <p className="font-extrabold">{i + 1}. {t}</p>
              <p className={i === 0 ? 'text-white/85' : 'text-ink-soft'}>{d}</p>
            </li>
          ))}
        </ol>
      </Card>
    </div>
  )
}

// ---------------- C-04 Signaler une erreur / contact ----------------
export function Contact() {
  const [params] = useSearchParams()
  const [produit, setProduit] = useState('mais')
  const [lieu, setLieu] = useState(params.get('sujet') ?? '')
  const [message, setMessage] = useState('')
  const [sent, setSent] = useState(false)
  const submit = (e: FormEvent) => {
    e.preventDefault()
    setSent(true)
  }
  const wa = `https://wa.me/?text=${encodeURIComponent(`LumenTech – signalement : ${produit}, ${lieu}. ${message}`)}`

  return (
    <div className="mx-auto max-w-3xl space-y-8">
      <PageHero title="Signaler une erreur" yo="Sọ fún wa nípa àṣìṣe">
        Un prix vous semble faux ? Dites-le nous en quelques mots.
      </PageHero>
      {sent ? (
        <Card className="text-center">
          <CheckCircle2 size={48} className="mx-auto text-fresh" aria-hidden="true" />
          <h2 className="mt-3 text-2xl font-extrabold">Merci, votre signalement est noté</h2>
          <p className="mt-2 text-ink-soft">Dans la maquette, rien n'est envoyé. En production, l'équipe de données vérifiera le relevé avant toute correction.</p>
        </Card>
      ) : (
        <Card>
          <form onSubmit={submit} className="space-y-5">
            <Select label="Produit" value={produit} onChange={setProduit} options={products.map((p) => ({ value: p.id, label: `${p.fr} (${p.yo})` }))} />
            <label className="block">
              <span className="mb-1.5 block text-sm font-bold uppercase tracking-wide text-ink-soft">Lieu ou relevé concerné</span>
              <input required value={lieu} onChange={(e) => setLieu(e.target.value)} placeholder="Ex. : Marché central de Kétou" className="min-h-12 w-full rounded-xl border-0 bg-leaf-soft px-4" />
            </label>
            <label className="block">
              <span className="mb-1.5 block text-sm font-bold uppercase tracking-wide text-ink-soft">Ce qui semble faux</span>
              <textarea required value={message} onChange={(e) => setMessage(e.target.value)} rows={4} placeholder="Ex. : le prix de gros est plutôt 160 F le kilo depuis mardi" className="w-full rounded-xl border-0 bg-leaf-soft p-4" />
            </label>
            <div className="flex flex-wrap gap-3">
              <button type="submit" className="inline-flex min-h-12 items-center gap-2 rounded-xl bg-lumen-dark px-5 font-bold text-white hover:bg-lumen"><Send size={18} aria-hidden="true" /> Envoyer</button>
              <a href={wa} target="_blank" rel="noopener noreferrer" className="inline-flex min-h-12 items-center gap-2 rounded-xl bg-ocre-soft px-5 font-bold hover:bg-ocre"><MessageCircle size={18} aria-hidden="true" /> Écrire sur WhatsApp</a>
            </div>
          </form>
        </Card>
      )}
    </div>
  )
}

// ---------------- C-05 Confidentialité et mentions ----------------
export function Privacy() {
  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <PageHero title="Confidentialité et mentions" yo="Àṣírí rẹ">
        Ni compte, ni géolocalisation, ni donnée personnelle.
      </PageHero>
      {[
        ['Pas de compte', 'Toutes les pages de prix sont accessibles sans inscription.'],
        ['Pas de géolocalisation', 'Vous choisissez le lieu à la main. Votre position n’est jamais demandée.'],
        ['Statistiques anonymes', 'Seules des statistiques de visite anonymes sont mesurées, pour améliorer le service.'],
        ['Préférence de langue', 'Votre choix FR / YO est gardé sur votre appareil uniquement.'],
        ['Alertes (phase 2)', 'Elles demanderont un consentement explicite et pourront être arrêtées en un geste.'],
      ].map(([t, d]) => (
        <Card key={t} className="flex gap-4">
          <BadgeCheck className="mt-1 shrink-0 text-fresh" aria-hidden="true" />
          <div>
            <h2 className="text-lg font-extrabold">{t}</h2>
            <p className="text-ink-soft">{d}</p>
          </div>
        </Card>
      ))}
      <Card className="bg-leaf-soft">
        <h2 className="text-lg font-extrabold">Mentions légales</h2>
        <p className="text-ink-soft">LumenTech, projet des Samedis de l'IA. Hébergement : iSHEERO. Éditeur et contact légal à compléter avant la mise en production.</p>
      </Card>
    </div>
  )
}

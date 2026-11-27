import { Link } from 'react-router-dom'
import { ArrowRight, Clock, EyeOff, MessageSquarePlus, Search } from 'lucide-react'
import type { Market, Product } from '../data/mock'
import { agoLabel, archiveFor, fcfa, formatDate, marketPath, marketsOfDepartment, releveFor, TYPE_LABEL } from '../data/helpers'
import { Breadcrumb, LinkButton, ListenButton } from '../components/ui'

/** P-09 : dire honnêtement qu'il n'y a pas de prix fiable, sans jamais en inventer. */
export default function NoData({ product, market }: { product: Product; market: Market }) {
  const { commune, department } = marketPath(market)
  const archive = archiveFor(product.id, market.id)
  const neighbours = marketsOfDepartment(department.id)
    .filter((m) => m.id !== market.id)
    .map((m) => ({ m, r: releveFor(product.id, m.id) }))
    .filter((x) => x.r)
    .slice(0, 3)
  const sentence = `Pas de prix vérifié pour le ${product.fr.toLowerCase()} au ${market.fr} pour le moment. Aucun prix n'est estimé.`

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <Breadcrumb
        items={[
          { label: department.fr, to: `/zone/departement/${department.id}?produit=${product.id}` },
          { label: commune.fr, to: `/zone/commune/${commune.id}?produit=${product.id}` },
          { label: market.fr },
        ]}
      />

      <section className="rounded-3xl bg-white p-6 text-center shadow-[0_4px_24px_rgba(18,59,41,0.08)] sm:p-10">
        <span className="mx-auto inline-flex h-16 w-16 items-center justify-center rounded-full bg-ocre-pale text-ocre-ink">
          <EyeOff size={30} aria-hidden="true" />
        </span>
        <h1 className="mt-4 text-3xl font-extrabold text-lumen-deep">Pas de prix vérifié pour le moment</h1>
        <p lang="yo" className="mt-1 text-lg font-bold text-ocre-ink">Kò sí iye owó tó dájú fún báyìí</p>
        <p className="mx-auto mt-3 max-w-lg text-ink-soft">
          Aucun prix récent pour le <strong className="text-ink">{product.fr.toLowerCase()}</strong> au {market.fr}. Nous préférons ne rien afficher plutôt qu'un prix inventé.
        </p>
        <div className="mt-6 flex flex-wrap justify-center gap-3">
          <ListenButton text={sentence} />
          <LinkButton to={`/lieu?produit=${product.id}`} variant="primary"><Search size={18} aria-hidden="true" /> Autre lieu</LinkButton>
        </div>

        {archive && (
          <p className="mx-auto mt-6 flex max-w-lg items-start gap-2 rounded-2xl bg-[#f1f2f1] p-4 text-left text-sm text-[#4f5551]">
            <Clock size={18} className="mt-0.5 shrink-0" aria-hidden="true" />
            <span>
              Dernier relevé connu ({agoLabel(archive.date)}, {formatDate(archive.date)}) : <strong>{fcfa(archive.min)} – {fcfa(archive.max)} F/kg</strong> ({TYPE_LABEL[archive.type].toLowerCase()}). Trop ancien pour négocier.
            </span>
          </p>
        )}
      </section>

      {neighbours.length > 0 && (
        <section>
          <h2 className="mb-3 text-xl font-extrabold text-lumen-deep">Prix dans des marchés voisins</h2>
          <ul className="grid gap-3">
            {neighbours.map(({ m, r }) => (
              <li key={m.id}>
                <Link to={`/prix/${product.id}/${m.id}`} className="group flex items-center justify-between gap-3 rounded-2xl bg-white p-4 shadow-sm transition hover:ring-2 hover:ring-lumen">
                  <span>
                    <strong className="block">{m.fr}</strong>
                    <span className="text-sm text-ink-soft">{TYPE_LABEL[r!.type]} · {agoLabel(r!.date)}</span>
                  </span>
                  <span className="flex items-center gap-2 text-xl font-extrabold text-lumen-deep">
                    {fcfa(r!.min)}–{fcfa(r!.max)} <span className="text-sm font-semibold text-ink-soft">F/kg</span>
                    <ArrowRight size={18} className="text-lumen" aria-hidden="true" />
                  </span>
                </Link>
              </li>
            ))}
          </ul>
        </section>
      )}

      <p className="text-center text-sm">
        Vous connaissez le prix à {market.locality} ?{' '}
        <Link to={`/contact?sujet=${encodeURIComponent(`Prix observé : ${product.fr} – ${market.fr}`)}`} className="inline-flex items-center gap-1 font-bold text-ocre-ink underline">
          <MessageSquarePlus size={16} aria-hidden="true" /> Signalez-le
        </Link>
      </p>
    </div>
  )
}

import { ArrowRight, MapPin } from 'lucide-react'
import { Link } from 'react-router-dom'
import { getMarket, getProduct, marketPath, rangeText, TYPE_HINT, UNIT_LABEL, convert, fcfa } from '../data/helpers'
import type { Releve, Unit } from '../data/mock'
import { useLang } from '../i18n/LangContext'
import { FreshBadge, ListenButton, PriceRange, TypeBadge } from './ui'

/** Carte d'un relevé : le prix d'abord, puis le lieu ; la source reste visible en petit. */
export function PriceCard({ releve, unit = 'kg' }: { releve: Releve; unit?: Unit }) {
  const { t } = useLang()
  const product = getProduct(releve.productId)!
  const market = getMarket(releve.marketId)!
  const { department } = marketPath(market)
  const sentence = `${product.variety}, ${market.fr} : ${rangeText(releve.min, releve.max, unit)} par ${UNIT_LABEL[unit]}, prix ${TYPE_HINT[releve.type].toLowerCase()}.`

  return (
    <article className="flex flex-col rounded-3xl bg-white p-5 shadow-[0_4px_20px_rgba(18,59,41,0.07)] transition-shadow hover:shadow-[0_8px_30px_rgba(18,59,41,0.12)]">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <TypeBadge type={releve.type} />
        <FreshBadge date={releve.date} />
      </div>

      <h3 className="mt-4 text-lg font-extrabold leading-snug text-lumen-deep">
        {product.variety} <span lang="yo" className="block text-sm font-semibold text-ocre-ink">{product.varietyYo}</span>
      </h3>
      <p className="mt-1 flex items-center gap-1.5 text-sm font-semibold text-ink-soft">
        <MapPin size={15} aria-hidden="true" className="shrink-0 text-lumen" />
        {market.fr}, {department.fr}
      </p>

      <div className="mt-4">
        <PriceRange min={releve.min} max={releve.max} unit={unit} />
        {unit === 'kg' && (
          <p className="text-sm text-ink-soft">
            Sac 100 kg : <strong className="text-ink">{fcfa(convert(releve.min, 'sac'))} – {fcfa(convert(releve.max, 'sac'))} F</strong>
          </p>
        )}
      </div>

      <p className="mt-3 truncate text-xs text-ink-soft" title={releve.source}>
        {t('common.source')} : {releve.source}
      </p>

      <div className="mt-auto flex items-center gap-2 border-t border-leaf pt-4">
        <ListenButton text={sentence} iconOnly />
        <Link
          to={`/prix/${releve.productId}/${releve.marketId}?type=${releve.type}`}
          className="inline-flex min-h-12 flex-1 items-center justify-center gap-1.5 rounded-full bg-lumen-dark px-4 font-bold text-white transition-colors hover:bg-lumen"
        >
          {t('action.details')} <ArrowRight size={18} aria-hidden="true" />
        </Link>
      </div>
    </article>
  )
}

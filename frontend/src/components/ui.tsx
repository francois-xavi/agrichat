import { useEffect, useState } from 'react'
import type { ButtonHTMLAttributes, ReactNode } from 'react'
import { Link } from 'react-router-dom'
import { Bean, ChevronRight, Globe, Pause, Share2, Volume2, Wheat } from 'lucide-react'
import { useLang } from '../i18n/LangContext'
import { agoLabel, convert, fcfa, freshness, TYPE_LABEL, UNIT_LABEL, UNIT_SHORT } from '../data/helpers'
import type { PriceType, ProductId, Unit } from '../data/mock'

const cx = (...c: (string | false | undefined | null)[]) => c.filter(Boolean).join(' ')

// ---------- Logo : soleil levant sur trois sillons ----------
export function Logo({ light = false }: { light?: boolean }) {
  return (
    <span className="inline-flex items-center gap-2 font-extrabold text-2xl tracking-tight">
      <img
        src="/apple-touch-icon.png"
        alt=""
        width={34}
        height={34}
        className={cx('h-[34px] w-[34px]', light && 'rounded-lg bg-[#F6E7C8] p-0.5')}
      />
      <span className={light ? 'text-[#F6E7C8]' : 'text-lumen'}>
        Lumen<span className={light ? 'text-ocre' : 'text-ocre-ink'}>Tech</span>
      </span>
    </span>
  )
}

// ---------- Badges ----------
const FRESH_STYLE = {
  recent: 'bg-[#dff3e6] text-[#1d6b41]',
  prudence: 'bg-ocre-pale text-[#8a4d0c]',
  ancien: 'bg-[#e9ebe9] text-[#4f5551]',
}
const FRESH_DOT = { recent: 'bg-fresh', prudence: 'bg-caution', ancien: 'bg-old' }

/** Badge de fraîcheur : couleur + mot, jamais la couleur seule. */
export function FreshBadge({ date, showAgo = true }: { date: string; showAgo?: boolean }) {
  const { t } = useLang()
  const f = freshness(date)
  return (
    <span className={cx('inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-sm font-bold whitespace-nowrap', FRESH_STYLE[f])}>
      <span className={cx('h-2 w-2 rounded-full', FRESH_DOT[f])} aria-hidden="true" />
      {t(`fresh.${f}`)}
      {showAgo && <span className="font-semibold">({agoLabel(date)})</span>}
    </span>
  )
}

export function TypeBadge({ type }: { type: PriceType }) {
  const style = type === 'bord-champ' ? 'bg-ocre-pale text-ocre-ink' : type === 'gros' ? 'bg-leaf text-lumen' : 'bg-[#e6eef8] text-[#28456b]'
  return <span className={cx('inline-block rounded-md px-2 py-0.5 text-sm font-bold uppercase tracking-wide', style)}>{TYPE_LABEL[type]}</span>
}

export function Pill({ children, className }: { children: ReactNode; className?: string }) {
  return <span className={cx('inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-sm font-semibold', className ?? 'bg-leaf text-lumen')}>{children}</span>
}

// ---------- Textes ----------
export function Kicker({ children, icon }: { children: ReactNode; icon?: ReactNode }) {
  return (
    <p className="mb-1 flex items-center gap-1.5 text-sm font-bold uppercase tracking-wider text-ocre-ink">
      {icon}
      {children}
    </p>
  )
}

export function SectionTitle({ kicker, title, subtitle, right }: { kicker?: string; title: string; subtitle?: string; right?: ReactNode }) {
  return (
    <div className="mb-5 flex flex-wrap items-end justify-between gap-3">
      <div>
        {kicker && <Kicker>{kicker}</Kicker>}
        <h2 className="text-2xl font-extrabold text-lumen-deep sm:text-3xl">{title}</h2>
        {subtitle && <p className="mt-1 text-ink-soft">{subtitle}</p>}
      </div>
      {right}
    </div>
  )
}

export function Card({ children, className }: { children: ReactNode; className?: string }) {
  return <div className={cx('rounded-2xl bg-white p-5 shadow-[0_2px_10px_rgba(18,59,41,0.06)] sm:p-6', className)}>{children}</div>
}

// ---------- Boutons ----------
type Variant = 'primary' | 'accent' | 'soft' | 'white' | 'ghost-light'
const VARIANT: Record<Variant, string> = {
  primary: 'bg-lumen-dark text-white hover:bg-lumen',
  accent: 'bg-ocre-soft text-ink hover:bg-ocre',
  soft: 'bg-leaf-soft text-lumen-deep hover:bg-leaf',
  white: 'bg-white text-lumen-deep hover:bg-leaf-soft',
  'ghost-light': 'bg-white/10 text-white hover:bg-white/20',
}
const BTN = 'inline-flex min-h-12 items-center justify-center gap-2 rounded-xl px-5 py-2.5 font-bold transition-colors disabled:cursor-not-allowed disabled:opacity-60'

export function Button({ variant = 'primary', className, ...props }: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: Variant }) {
  return <button type="button" className={cx(BTN, VARIANT[variant], className)} {...props} />
}

export function LinkButton({ to, variant = 'primary', className, children }: { to: string; variant?: Variant; className?: string; children: ReactNode }) {
  return (
    <Link to={to} className={cx(BTN, VARIANT[variant], className)}>
      {children}
    </Link>
  )
}

// ---------- Voix et partage ----------
/** Lit une phrase à voix haute (synthèse vocale du navigateur : audio de test au stade maquette). */
export function ListenButton({ text, className, compact = false, iconOnly = false }: { text: string; className?: string; compact?: boolean; iconOnly?: boolean }) {
  const { t, lang } = useLang()
  const [speaking, setSpeaking] = useState(false)
  const supported = typeof window !== 'undefined' && 'speechSynthesis' in window

  useEffect(() => () => {
    if (supported) window.speechSynthesis.cancel()
  }, [supported])

  const toggle = () => {
    if (!supported) return
    if (speaking) {
      window.speechSynthesis.cancel()
      setSpeaking(false)
      return
    }
    const u = new SpeechSynthesisUtterance(text)
    // Aucune voix yoruba n'existe dans les navigateurs : en attendant les audios enregistrés, lecture en français.
    u.lang = lang === 'yo' ? 'yo-NG' : 'fr-FR'
    const voices = window.speechSynthesis.getVoices()
    if (!voices.some((v) => v.lang.startsWith(u.lang.slice(0, 2)))) u.lang = 'fr-FR'
    u.onend = () => setSpeaking(false)
    u.onerror = () => setSpeaking(false)
    window.speechSynthesis.cancel()
    window.speechSynthesis.speak(u)
    setSpeaking(true)
  }

  return (
    <Button
      variant="accent"
      onClick={toggle}
      disabled={!supported}
      aria-pressed={speaking}
      title={supported ? undefined : 'Lecture vocale indisponible sur cet appareil'}
      aria-label={iconOnly ? (speaking ? t('action.stop') : t('action.listen')) : undefined}
      className={cx(compact && 'min-h-11 px-4 text-sm', iconOnly && 'min-h-12 w-12 rounded-full !px-0', className)}
    >
      {speaking ? <Pause size={20} aria-hidden="true" /> : <Volume2 size={20} aria-hidden="true" />}
      {!iconOnly && (speaking ? t('action.stop') : t('action.listen'))}
    </Button>
  )
}

export function ShareWhatsApp({ text, className }: { text: string; className?: string }) {
  const { t } = useLang()
  const href = `https://wa.me/?text=${encodeURIComponent(text + '\n' + window.location.href)}`
  return (
    <a href={href} target="_blank" rel="noopener noreferrer" className={cx(BTN, VARIANT.primary, className)}>
      <Share2 size={20} aria-hidden="true" />
      {t('action.share')}
    </a>
  )
}

// ---------- Prix ----------
export function PriceRange({
  min,
  max,
  unit = 'kg',
  size = 'md',
  tone = 'green',
}: {
  min: number
  max: number
  unit?: Unit
  size?: 'sm' | 'md' | 'lg' | 'xl'
  tone?: 'green' | 'ocre' | 'grey'
}) {
  const a = fcfa(convert(min, unit))
  const b = fcfa(convert(max, unit))
  const num = { sm: 'text-2xl', md: 'text-3xl', lg: 'text-4xl sm:text-5xl', xl: 'text-5xl sm:text-6xl' }[size]
  const color = { green: 'text-lumen-deep', ocre: 'text-ocre-ink', grey: 'text-old' }[tone]
  return (
    <p className={cx('font-extrabold leading-tight tracking-tight', color)}>
      <span className={num}>{a === b ? a : `${a} – ${b}`}</span>{' '}
      <span className="text-base font-semibold text-ink-soft">FCFA / {UNIT_LABEL[unit]}</span>
    </p>
  )
}

export function Segmented<T extends string>({
  options,
  value,
  onChange,
  label,
  dark = false,
}: {
  options: { value: T; label: ReactNode }[]
  value: T
  onChange: (v: T) => void
  label: string
  dark?: boolean
}) {
  return (
    <div role="radiogroup" aria-label={label} className="inline-flex flex-wrap gap-1 rounded-xl bg-leaf-soft p-1">
      {options.map((o) => (
        <button
          key={o.value}
          type="button"
          role="radio"
          aria-checked={value === o.value}
          onClick={() => onChange(o.value)}
          className={cx(
            'min-h-11 rounded-lg px-3.5 text-sm font-bold transition-colors',
            value === o.value ? (dark ? 'bg-lumen-dark text-white' : 'bg-ocre-soft text-ink') : 'text-ink-soft hover:bg-white',
          )}
        >
          {o.label}
        </button>
      ))}
    </div>
  )
}

export function UnitToggle({ unit, onChange }: { unit: Unit; onChange: (u: Unit) => void }) {
  return (
    <Segmented
      label="Unité de mesure"
      value={unit}
      onChange={onChange}
      dark
      options={(['kg', 'sac', 'bassine'] as Unit[]).map((u) => ({ value: u, label: UNIT_SHORT[u] }))}
    />
  )
}

export function Select({
  label,
  value,
  onChange,
  options,
  icon,
}: {
  label: string
  value: string
  onChange: (v: string) => void
  options: { value: string; label: string; disabled?: boolean }[]
  icon?: ReactNode
}) {
  return (
    <label className="block">
      <span className="mb-1.5 flex items-center gap-1.5 text-sm font-bold uppercase tracking-wide text-ink-soft">
        {icon}
        {label}
      </span>
      <select
        value={value}
        onChange={(e) => onChange(e.target.value)}
        className="min-h-12 w-full rounded-xl border-0 bg-leaf-soft px-4 font-semibold text-ink"
      >
        {options.map((o) => (
          <option key={o.value} value={o.value} disabled={o.disabled}>
            {o.label}
          </option>
        ))}
      </select>
    </label>
  )
}

// ---------- Navigation ----------
export function Breadcrumb({ items }: { items: { label: string; to?: string }[] }) {
  return (
    <nav aria-label="Fil d'Ariane" className="mb-4 text-sm">
      <ol className="flex flex-wrap items-center gap-1 text-ink-soft">
        <li className="flex items-center gap-1">
          <Globe size={15} aria-hidden="true" />
          <Link to="/" className="hover:underline">
            Bénin
          </Link>
        </li>
        {items.map((it, i) => (
          <li key={i} className="flex items-center gap-1">
            <ChevronRight size={14} aria-hidden="true" />
            {it.to && i < items.length - 1 ? (
              <Link to={it.to} className="hover:underline">
                {it.label}
              </Link>
            ) : (
              <span aria-current="page" className="rounded-md bg-leaf px-1.5 font-bold text-lumen-deep">
                {it.label}
              </span>
            )}
          </li>
        ))}
      </ol>
    </nav>
  )
}

export function ProductIcon({ id, size = 22 }: { id: ProductId; size?: number }) {
  const Icon = id === 'mais' ? Wheat : Bean
  return (
    <span className={cx('inline-flex shrink-0 items-center justify-center rounded-xl', id === 'mais' ? 'bg-ocre-pale text-ocre-ink' : 'bg-leaf text-lumen')} style={{ width: size * 2, height: size * 2 }}>
      <Icon size={size} aria-hidden="true" />
    </span>
  )
}

/** Bandeau vert foncé en haut des pages. */
export function PageHero({ kicker, title, yo, children, right }: { kicker?: ReactNode; title: string; yo?: string; children?: ReactNode; right?: ReactNode }) {
  return (
    <section className="relative isolate overflow-hidden rounded-3xl px-6 py-8 text-white sm:px-10 sm:py-10">
      <FieldPhoto focus="hero" className="absolute inset-0 -z-10" />
      <div className="absolute inset-0 -z-10 bg-gradient-to-r from-lumen-deep/95 via-lumen-deep/80 to-lumen-deep/50" aria-hidden="true" />
      <div className="relative flex flex-wrap items-end justify-between gap-6">
        <div className="max-w-2xl">
          {kicker && <p className="mb-3 inline-flex items-center gap-2 rounded-full bg-white/10 px-3 py-1 text-sm font-semibold">{kicker}</p>}
          <h1 className="text-3xl font-extrabold leading-tight sm:text-4xl">{title}</h1>
          {yo && <p lang="yo" className="mt-2 text-xl font-bold text-ocre-soft">{yo}</p>}
          {children && <div className="mt-3 text-lg text-white/90">{children}</div>}
        </div>
        {right}
      </div>
    </section>
  )
}

/**
 * Recadrage de la photo des champs (public/images/hero.jpg) :
 * « mais » montre les plants de maïs, « soja » les feuilles de soja au premier plan, « hero » l'image entière.
 */
const PHOTO_FOCUS = {
  mais: { backgroundSize: '260%', backgroundPosition: '96% 42%' },
  soja: { backgroundSize: '240%', backgroundPosition: '92% 88%' },
  hero: { backgroundSize: 'cover', backgroundPosition: '70% center' },
} as const

export function FieldPhoto({ focus = 'hero', className }: { focus?: keyof typeof PHOTO_FOCUS; className?: string }) {
  return (
    <div
      aria-hidden="true"
      className={cx('bg-lumen-deep bg-no-repeat', className)}
      style={{ backgroundImage: 'url(/images/hero-sm.jpg)', ...PHOTO_FOCUS[focus] }}
    />
  )
}

/** Photo de produit (maïs ou soja), recadrée depuis la photo des champs. */
export function PhotoPlaceholder({ label, productId, className }: { label?: string; productId?: ProductId; className?: string }) {
  return (
    <div className={cx('relative overflow-hidden', className)}>
      <FieldPhoto focus={productId ?? 'hero'} className="absolute inset-0" />
      {label && <span className="absolute bottom-2 left-3 text-sm font-semibold text-white drop-shadow">{label}</span>}
    </div>
  )
}

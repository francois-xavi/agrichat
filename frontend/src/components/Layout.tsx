import { useEffect, useState } from 'react'
import type { FormEvent, ReactNode } from 'react'
import { Link, NavLink, useLocation, useNavigate } from 'react-router-dom'
import { FlaskConical, Menu, Search, ShieldCheck, X } from 'lucide-react'
import { useLang } from '../i18n/LangContext'
import type { Lang } from '../i18n/LangContext'
import type { TranslationKey } from '../i18n/fr'
import { Logo } from './ui'

const NAV: { to: string; key: TranslationKey }[] = [
  { to: '/', key: 'nav.home' },
  { to: '/prix', key: 'nav.prices' },
  { to: '/marches', key: 'nav.markets' },
  { to: '/comparer', key: 'nav.compare' },
  { to: '/tendances', key: 'nav.trends' },
]

function LangSwitch() {
  const { lang, setLang, t } = useLang()
  return (
    <div role="radiogroup" aria-label={t('lang.label')} className="inline-flex rounded-full bg-leaf-soft p-1">
      {(['fr', 'yo'] as Lang[]).map((l) => (
        <button
          key={l}
          type="button"
          role="radio"
          aria-checked={lang === l}
          onClick={() => setLang(l)}
          className={`min-h-10 min-w-11 rounded-full px-3 text-sm font-extrabold ${lang === l ? 'bg-lumen-dark text-white' : 'text-ink-soft hover:bg-white'}`}
        >
          {l === 'fr' ? 'FR' : 'YO'}
        </button>
      ))}
    </div>
  )
}

function HeaderSearch({ onDone }: { onDone?: () => void }) {
  const { t } = useLang()
  const navigate = useNavigate()
  const [q, setQ] = useState('')
  const submit = (e: FormEvent) => {
    e.preventDefault()
    navigate(`/recherche?q=${encodeURIComponent(q.trim())}`)
    setQ('')
    onDone?.()
  }
  return (
    <form role="search" onSubmit={submit} className="relative">
      <label htmlFor="header-search" className="sr-only">
        {t('search.label')}
      </label>
      <Search size={18} className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-ink-soft" aria-hidden="true" />
      <input
        id="header-search"
        type="search"
        value={q}
        onChange={(e) => setQ(e.target.value)}
        placeholder={t('search.placeholder')}
        className="min-h-11 w-full rounded-full border-0 bg-leaf-soft pl-10 pr-4 text-base placeholder:text-ink-soft/80 lg:w-56"
      />
    </form>
  )
}

function Header() {
  const { t } = useLang()
  const { pathname } = useLocation()
  // Le menu mobile se referme tout seul quand on change de page.
  const [openAt, setOpenAt] = useState<string | null>(null)
  const open = openAt === pathname
  const setOpen = (next: boolean | ((o: boolean) => boolean)) =>
    setOpenAt((typeof next === 'function' ? next(open) : next) ? pathname : null)

  const linkClass = ({ isActive }: { isActive: boolean }) =>
    `relative py-2 font-semibold transition-colors hover:text-lumen ${isActive ? 'text-lumen-deep after:absolute after:inset-x-0 after:-bottom-0.5 after:h-0.5 after:rounded after:bg-ocre' : 'text-ink'}`

  return (
    <header className="sticky top-0 z-30 bg-white/95 shadow-[0_1px_0_rgba(18,59,41,0.08)] backdrop-blur">
      <div className="mx-auto flex max-w-7xl items-center gap-4 px-4 py-3 sm:px-6">
        <Link to="/" aria-label="LumenTech, accueil">
          <Logo />
        </Link>
        <nav aria-label="Navigation principale" className="ml-6 hidden flex-1 items-center gap-6 lg:flex">
          {NAV.map((n) => (
            <NavLink key={n.to} to={n.to} end={n.to === '/'} className={linkClass}>
              {t(n.key)}
            </NavLink>
          ))}
        </nav>
        <div className="ml-auto hidden items-center gap-3 md:flex">
          <HeaderSearch />
          <LangSwitch />
        </div>
        <div className="ml-auto flex items-center gap-2 md:ml-0 lg:hidden">
          <div className="md:hidden">
            <LangSwitch />
          </div>
          <button
            type="button"
            onClick={() => setOpen((o) => !o)}
            aria-expanded={open}
            aria-controls="mobile-menu"
            className="inline-flex min-h-12 min-w-12 items-center justify-center rounded-xl bg-leaf-soft text-lumen-deep"
          >
            {open ? <X aria-hidden="true" /> : <Menu aria-hidden="true" />}
            <span className="sr-only">{t('nav.menu')}</span>
          </button>
        </div>
      </div>
      {open && (
        <div id="mobile-menu" className="border-t border-leaf bg-white px-4 pb-5 pt-3 lg:hidden">
          <div className="mb-3 md:hidden">
            <HeaderSearch onDone={() => setOpen(false)} />
          </div>
          <nav aria-label="Navigation mobile" className="grid gap-1 sm:grid-cols-2">
            {NAV.map((n) => (
              <NavLink
                key={n.to}
                to={n.to}
                end={n.to === '/'}
                className={({ isActive }) => `flex min-h-12 items-center rounded-xl px-4 font-bold ${isActive ? 'bg-leaf text-lumen-deep' : 'text-ink hover:bg-leaf-soft'}`}
              >
                {t(n.key)}
              </NavLink>
            ))}
          </nav>
        </div>
      )}
    </header>
  )
}

function DemoBanner() {
  const { t } = useLang()
  return (
    <div role="note" className="bg-ocre-pale px-4 py-1.5 text-center text-xs font-bold text-[#6b4408] sm:text-sm">
      <FlaskConical size={16} className="mr-1.5 inline -translate-y-px" aria-hidden="true" />
      {t('demo.banner')}
    </div>
  )
}

function Footer() {
  const { t, lang, setLang } = useLang()
  const link = 'py-1 text-[#d6e6da] hover:text-white hover:underline'
  return (
    <footer className="bg-lumen-deep text-[#d6e6da]">
      <div className="mx-auto max-w-7xl px-4 py-12 sm:px-6">
        <div className="flex flex-wrap items-start justify-between gap-8">
          <div className="max-w-sm">
            <Logo light />
            <p className="mt-3 font-semibold text-white">{t('tagline')}</p>
            <p className="mt-2 flex items-center gap-2 text-sm text-ocre-soft">
              <ShieldCheck size={16} aria-hidden="true" className="shrink-0" />
              L'outil informe, vous décidez.
            </p>
          </div>
          <nav aria-label="Liens du pied de page" className="grid grid-cols-2 gap-x-10 gap-y-1 sm:grid-cols-3">
            <Link className={link} to="/prix">{t('footer.daily')}</Link>
            <Link className={link} to="/marches">{t('nav.markets')}</Link>
            <Link className={link} to="/comparer">{t('footer.comparator')}</Link>
            <Link className={link} to="/tendances">{t('nav.trends')}</Link>
            <Link className={link} to="/analyses">{t('nav.analyses')}</Link>
            <Link className={link} to="/sources">{t('footer.sources')}</Link>
            <Link className={link} to="/comment-lire">{t('footer.howto')}</Link>
            <Link className={link} to="/a-propos">{t('footer.aboutLink')}</Link>
            <Link className={link} to="/contact">{t('footer.contact')}</Link>
          </nav>
        </div>
        <div className="mt-10 flex flex-wrap items-center justify-between gap-3 border-t border-white/10 pt-6 text-sm">
          <p>
            <button type="button" onClick={() => setLang('fr')} className={lang === 'fr' ? 'font-bold text-ocre-soft underline underline-offset-2' : 'hover:underline'}>
              Français
            </button>{' '}
            •{' '}
            <button type="button" onClick={() => setLang('yo')} className={lang === 'yo' ? 'font-bold text-ocre-soft underline underline-offset-2' : 'hover:underline'}>
              Èdè Yorùbá
            </button>
          </p>
          <p className="text-white/60">{t('footer.partners')}</p>
          <p className="text-white/60">
            {t('footer.copyright')} · <Link to="/confidentialite" className="hover:underline">{t('footer.privacy')}</Link>
          </p>
        </div>
      </div>
    </footer>
  )
}

export function Layout({ children }: { children: ReactNode }) {
  const { pathname } = useLocation()
  useEffect(() => {
    window.scrollTo(0, 0)
  }, [pathname])
  return (
    <div className="flex min-h-screen flex-col">
      <a href="#contenu" className="sr-only focus:not-sr-only focus:absolute focus:left-4 focus:top-4 focus:z-50 focus:rounded-lg focus:bg-white focus:px-4 focus:py-2">
        Aller au contenu
      </a>
      <DemoBanner />
      <Header />
      {/* L'accueil gère sa propre largeur (photo pleine largeur) ; les autres pages restent centrées. */}
      <main id="contenu" className={pathname === '/' ? 'flex-1' : 'mx-auto mb-16 w-full max-w-7xl flex-1 px-4 pt-6 sm:px-6 sm:pt-8'}>
        {children}
      </main>
      <Footer />
    </div>
  )
}

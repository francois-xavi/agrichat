import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import type { ReactNode } from 'react'
import { fr } from './fr'
import type { TranslationKey } from './fr'
import { yo } from './yo'

export type Lang = 'fr' | 'yo'

interface LangValue {
  lang: Lang
  setLang: (l: Lang) => void
  t: (key: TranslationKey) => string
}

const LangContext = createContext<LangValue | null>(null)

function readStoredLang(): Lang {
  try {
    return localStorage.getItem('lumentech-lang') === 'yo' ? 'yo' : 'fr'
  } catch {
    return 'fr'
  }
}

export function LangProvider({ children }: { children: ReactNode }) {
  const [lang, setLangState] = useState<Lang>(readStoredLang)

  const setLang = useCallback((l: Lang) => {
    setLangState(l)
    try {
      localStorage.setItem('lumentech-lang', l)
    } catch {
      // stockage indisponible : la langue reste valable pour la session
    }
  }, [])

  useEffect(() => {
    document.documentElement.lang = lang
  }, [lang])

  const t = useCallback((key: TranslationKey) => (lang === 'yo' ? yo[key] ?? fr[key] : fr[key]), [lang])
  const value = useMemo(() => ({ lang, setLang, t }), [lang, setLang, t])
  return <LangContext.Provider value={value}>{children}</LangContext.Provider>
}

// eslint-disable-next-line react-refresh/only-export-components
export function useLang(): LangValue {
  const ctx = useContext(LangContext)
  if (!ctx) throw new Error('useLang doit être utilisé dans <LangProvider>')
  return ctx
}

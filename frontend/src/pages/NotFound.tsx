import { useEffect, useState } from 'react'
import { Home, RotateCw, Search, WifiOff } from 'lucide-react'
import { Button, Card, LinkButton } from '../components/ui'

/** C-06 : page d'erreur et hors ligne, en deux langues. */
export default function NotFound() {
  const [online, setOnline] = useState(() => navigator.onLine)
  useEffect(() => {
    const up = () => setOnline(true)
    const down = () => setOnline(false)
    window.addEventListener('online', up)
    window.addEventListener('offline', down)
    return () => {
      window.removeEventListener('online', up)
      window.removeEventListener('offline', down)
    }
  }, [])

  return (
    <Card className="mx-auto max-w-2xl text-center">
      <span className="mx-auto inline-flex rounded-2xl bg-leaf-soft p-4 text-lumen">
        {online ? <Search size={40} aria-hidden="true" /> : <WifiOff size={40} aria-hidden="true" />}
      </span>
      <h1 className="mt-4 text-3xl font-extrabold text-lumen-deep">{online ? 'Cette page est introuvable' : 'Pas de connexion internet'}</h1>
      <p lang="yo" className="mt-1 text-lg font-bold text-ocre-ink">{online ? 'A kò rí ojú-ìwé yìí' : 'Kò sí ìsopọ̀ íntánẹ́ẹ̀tì'}</p>
      <p className="mt-3 text-ink-soft">
        {online
          ? "Le lien est peut-être incomplet, ou ce lieu n'existe pas dans le périmètre pilote."
          : 'Vérifiez votre réseau, puis réessayez. Les pages déjà ouvertes restent consultables.'}
      </p>
      <div className="mt-6 flex flex-wrap justify-center gap-3">
        <Button variant="accent" onClick={() => window.location.reload()}><RotateCw size={18} aria-hidden="true" /> Réessayer</Button>
        <LinkButton to="/" variant="soft"><Home size={18} aria-hidden="true" /> Retour à l'accueil</LinkButton>
      </div>
    </Card>
  )
}

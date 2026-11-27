import { Route, Routes, useSearchParams } from 'react-router-dom'
import { Layout } from './components/Layout'
import Home from './pages/Home'
import AllPrices from './pages/AllPrices'
import ChooseLocation from './pages/ChooseLocation'
import Zone from './pages/Zone'
import Markets from './pages/Markets'
import MarketPage from './pages/MarketPage'
import PriceSheet from './pages/PriceSheet'
import Compare from './pages/Compare'
import Trends from './pages/Trends'
import Search from './pages/Search'
import Analyses from './pages/Analyses'
import { About, Contact, HowToRead, Privacy, Sources } from './pages/InfoPages'
import NotFound from './pages/NotFound'

/** Remonte la page de recherche quand la requête change (depuis la barre d'en-tête). */
function SearchRoute() {
  const [params] = useSearchParams()
  return <Search key={params.get('q') ?? ''} />
}

export default function App() {
  return (
    <Layout>
      <Routes>
        {/* Écrans publics (P-01 à P-09) */}
        <Route path="/" element={<Home />} />
        <Route path="/lieu" element={<ChooseLocation />} />
        <Route path="/zone/:level/:id" element={<Zone />} />
        <Route path="/marche/:id" element={<MarketPage />} />
        <Route path="/prix" element={<AllPrices />} />
        <Route path="/prix/:produit/:marche" element={<PriceSheet />} />
        <Route path="/marches" element={<Markets />} />
        <Route path="/comparer" element={<Compare />} />
        <Route path="/tendances" element={<Trends />} />
        <Route path="/recherche" element={<SearchRoute />} />
        {/* Tableau de bord génératif : coque de maquette (D-01 à D-03) */}
        <Route path="/analyses" element={<Analyses />} />
        {/* Confiance et aide (C-01 à C-06) */}
        <Route path="/sources" element={<Sources />} />
        <Route path="/comment-lire" element={<HowToRead />} />
        <Route path="/a-propos" element={<About />} />
        <Route path="/contact" element={<Contact />} />
        <Route path="/confidentialite" element={<Privacy />} />
        <Route path="*" element={<NotFound />} />
      </Routes>
    </Layout>
  )
}

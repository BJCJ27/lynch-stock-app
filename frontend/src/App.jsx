import { useCallback, useEffect, useState } from "react";
import {
  NotFoundError,
  addFavorite,
  getFavorites,
  getSectors,
  getStock,
  removeFavorite,
} from "./api.js";
import SearchBar from "./components/SearchBar.jsx";
import ResultCard from "./components/ResultCard.jsx";
import Favorites from "./components/Favorites.jsx";
import ErrorModal from "./components/ErrorModal.jsx";

const CONNECTION_ERROR = "Couldn't reach the server. Make sure the backend is running.";

export default function App() {
  // Search
  const [query, setQuery] = useState("");
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null); // { title, message } shows the pop-up

  // Favorites
  const [favorites, setFavorites] = useState([]);
  const [sectors, setSectors] = useState([]);
  const [sector, setSector] = useState(""); // "" = all industries
  const [favoritesError, setFavoritesError] = useState(null);

  const loadFavorites = useCallback(async () => {
    try {
      setFavorites(await getFavorites(sector));
      setFavoritesError(null);
    } catch {
      setFavoritesError("Couldn't load favorites. Make sure the backend is running.");
    }
  }, [sector]);

  const loadSectors = useCallback(async () => {
    try {
      const list = await getSectors();
      setSectors(list);
      // If the selected sector has no favorites left, fall back to "All".
      setSector((current) => (current && !list.includes(current) ? "" : current));
    } catch {
      setSectors([]);
    }
  }, []);

  // Load on first render, and reload the list whenever the filter changes.
  useEffect(() => {
    loadSectors();
  }, [loadSectors]);

  useEffect(() => {
    loadFavorites();
  }, [loadFavorites]);

  async function search(ticker) {
    const symbol = ticker.trim().toUpperCase();
    if (!symbol) return;
    setQuery(symbol);
    setLoading(true);
    try {
      setResult(await getStock(symbol));
    } catch (err) {
      setResult(null);
      if (err instanceof NotFoundError) {
        setError({
          title: "Ticker not found",
          message: `"${symbol}" isn't a valid US ticker. Check the symbol and try again.`,
        });
      } else {
        setError({ title: "Connection problem", message: CONNECTION_ERROR });
      }
    } finally {
      setLoading(false);
    }
  }

  async function toggleFavorite(ticker, isFavorite) {
    try {
      if (isFavorite) await removeFavorite(ticker);
      else await addFavorite(ticker);
    } catch {
      setError({ title: "Something went wrong", message: "Couldn't update your favorites. Try again." });
      return;
    }
    setResult((r) => (r && r.ticker === ticker ? { ...r, is_favorite: !isFavorite } : r));
    await loadSectors();
    await loadFavorites();
  }

  return (
    <main>
      <h1>Lynch stock checker</h1>
      <p className="sub">Growth rate, P/E, and PEG, the Peter Lynch way: growth should beat P/E.</p>

      <SearchBar query={query} onQueryChange={setQuery} onSearch={search} loading={loading} />

      {result && (
        <ResultCard
          stock={result}
          onToggleFavorite={() => toggleFavorite(result.ticker, result.is_favorite)}
        />
      )}

      <Favorites
        rows={favorites}
        sectors={sectors}
        sector={sector}
        onSectorChange={setSector}
        onSelect={search}
        onRemove={(ticker) => toggleFavorite(ticker, true)}
        error={favoritesError}
      />

      {error && (
        <ErrorModal title={error.title} message={error.message} onClose={() => setError(null)} />
      )}
    </main>
  );
}

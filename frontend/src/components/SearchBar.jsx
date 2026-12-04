export default function SearchBar({ query, onQueryChange, onSearch, loading }) {
  function handleSubmit(e) {
    e.preventDefault();
    onSearch(query);
  }

  return (
    <form className="search" onSubmit={handleSubmit}>
      <input
        aria-label="Ticker symbol"
        placeholder="AAPL"
        maxLength={10}
        autoComplete="off"
        required
        value={query}
        onChange={(e) => onQueryChange(e.target.value.toUpperCase())}
      />
      <button type="submit" disabled={loading}>
        {loading ? "Loading…" : "Search"}
      </button>
    </form>
  );
}

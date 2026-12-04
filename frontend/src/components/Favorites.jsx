import { fmt } from "../utils.js";

export default function Favorites({ rows, sectors, sector, onSectorChange, onSelect, onRemove, error }) {
  return (
    <section className="card">
      <div className="fav-head">
        <h2>My favorites</h2>
        <select
          aria-label="Filter by industry"
          value={sector}
          onChange={(e) => onSectorChange(e.target.value)}
        >
          <option value="">All industries</option>
          {sectors.map((s) => (
            <option key={s} value={s}>
              {s}
            </option>
          ))}
        </select>
      </div>

      {error ? (
        <p className="empty">{error}</p>
      ) : rows.length === 0 ? (
        <p className="empty">No favorites yet. Search a stock and tap ☆ to save it.</p>
      ) : (
        <table>
          <thead>
            <tr>
              <th>Ticker</th>
              <th>Industry</th>
              <th className="num">Growth</th>
              <th className="num">P/E</th>
              <th className="num">PEG</th>
              <th />
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.ticker} className="clickable" onClick={() => onSelect(r.ticker)}>
                <td>
                  <strong>{r.ticker}</strong>
                </td>
                <td>{r.sector}</td>
                <td className="num">{fmt(r.growth_rate, "%")}</td>
                <td className="num">{fmt(r.pe_ratio)}</td>
                <td className={`num ${r.meets_lynch_target ? "good" : ""}`}>{fmt(r.peg_ratio)}</td>
                <td className="num">
                  <button
                    className="remove"
                    aria-label={`Remove ${r.ticker}`}
                    title="Remove"
                    onClick={(e) => {
                      e.stopPropagation(); // don't also trigger the row's search
                      onRemove(r.ticker);
                    }}
                  >
                    ×
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  );
}

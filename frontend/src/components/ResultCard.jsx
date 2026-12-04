import { fmt, lynchVerdict } from "../utils.js";

export default function ResultCard({ stock, onToggleFavorite }) {
  const verdict = lynchVerdict(stock);
  const starLabel = stock.is_favorite ? "Remove from favorites" : "Add to favorites";
  const meta = [stock.name, stock.sector].filter(Boolean).join(" · ");

  return (
    <section className="card" aria-live="polite">
      <div className="card-head">
        <h2>{stock.ticker}</h2>
        <button className="star" onClick={onToggleFavorite} aria-label={starLabel} title={starLabel}>
          {stock.is_favorite ? "★" : "☆"}
        </button>
      </div>
      <p className="meta">{meta}</p>

      <div className="row">
        <span>Growth rate (1 yr, net income)</span>
        <span>{fmt(stock.growth_rate, "%")}</span>
      </div>
      <div className="row">
        <span>P/E (trailing)</span>
        <span>{fmt(stock.pe_ratio)}</span>
      </div>
      <div className="row">
        <span>PEG (P/E ÷ growth)</span>
        <span>{fmt(stock.peg_ratio)}</span>
      </div>

      <div className={`verdict ${verdict.pass ? "pass" : "fail"}`}>{verdict.text}</div>
    </section>
  );
}

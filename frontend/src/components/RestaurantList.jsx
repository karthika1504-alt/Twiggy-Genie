import React from "react";

export default function RestaurantList({ restaurants, loading, error, onSelect }) {
  if (loading) return <div className="panel-status">Loading restaurants...</div>;
  if (error) return <div className="panel-status error">{error}</div>;
  if (!restaurants.length) return <div className="panel-status">No restaurants match your filters.</div>;

  return (
    <section className="restaurant-list">
      <h2>Restaurants ({restaurants.length})</h2>
      <div className="grid">
        {restaurants.map((r) => (
          <article key={r.id} className={`card ${!r.is_open ? "card-closed" : ""}`}>
            <div className="card-header">
              <div>
                <h3>{r.name}</h3>
                <p className="muted">{r.id} · {r.cuisine} · {r.city}</p>
              </div>
              <span className={`badge ${r.is_open ? "badge-open" : "badge-closed"}`}>
                {r.is_open ? "Open" : "Closed"}
              </span>
            </div>
            <p className="desc">{r.description}</p>
            <div className="meta-row">
              <span>★ {r.rating.toFixed(1)}</span>
              <span>{"₹".repeat(r.price_band)}</span>
              <span>ETA ~{r.eta_minutes} min</span>
              <span>{r.open_hours}</span>
            </div>
            <button className="btn btn-secondary" onClick={() => onSelect(r)}>
              View Safe Menu
            </button>
          </article>
        ))}
      </div>
    </section>
  );
}

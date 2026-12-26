import React from "react";

export default function MenuModal({ menu, loading, error, onClose, onAddDish }) {
  if (!menu && !loading && !error) return null;

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <div>
            <h2>{menu?.restaurant?.name || "Menu"}</h2>
            {menu?.restaurant && (
              <p className="muted">
                {menu.restaurant.id} · {menu.restaurant.cuisine} · {menu.restaurant.city} ·{" "}
                {menu.restaurant.is_open ? "Open" : "Closed (orders disabled)"}
              </p>
            )}
          </div>
          <button className="btn btn-ghost" onClick={onClose}>Close</button>
        </div>

        {loading && <div className="panel-status">Loading menu...</div>}
        {error && <div className="panel-status error">{error}</div>}
        {menu?.security_warning && (
          <div className="banner banner-warn">{menu.security_warning}</div>
        )}
        {menu && menu.filtered_out_count > 0 && (
          <p className="muted small">
            {menu.filtered_out_count} dish(es) hidden based on your diet, allergen, or budget settings.
          </p>
        )}

        <div className="dish-list">
          {(menu?.dishes || []).map((dish) => (
            <div key={dish.id} className="dish-row">
              <div>
                <strong>{dish.name}</strong> <span className="muted">({dish.id})</span>
                <div className="tags">
                  <span className={`tag tag-${dish.veg_type}`}>{dish.veg_type}</span>
                  {dish.jain_friendly && <span className="tag tag-jain">Jain</span>}
                  <span className="tag">Spice {dish.spice_level}/5</span>
                  <span className="tag">★ {dish.rating.toFixed(1)}</span>
                  <span className="tag">ETA ~{dish.eta_minutes}m</span>
                  {dish.allergens?.length > 0 && (
                    <span className="tag tag-allergen">
                      Allergens: {dish.allergens.join(", ")}
                    </span>
                  )}
                </div>
              </div>
              <div className="dish-actions">
                <span className="price">₹{dish.price}</span>
                <button
                  className="btn btn-primary btn-sm"
                  disabled={!menu.restaurant.is_open}
                  onClick={() => onAddDish(dish)}
                >
                  Add
                </button>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

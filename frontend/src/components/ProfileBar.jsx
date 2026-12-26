import React from "react";

const CITIES = ["Bengaluru", "Mumbai", "Delhi", "Hyderabad", "Chennai", "Pune"];
const ALLERGENS = ["dairy", "egg", "gluten", "peanut", "shellfish", "soy", "tree_nut"];

export default function ProfileBar({ profile, onChange, cartCount, onOpenCart }) {
  const toggleAllergen = (allergen) => {
    const exists = profile.allergens.includes(allergen);
    const next = exists
      ? profile.allergens.filter((a) => a !== allergen)
      : [...profile.allergens, allergen];
    onChange({ ...profile, allergens: next });
  };

  return (
    <header className="profile-bar">
      <div className="profile-top">
        <div className="brand">
          <span className="brand-dot" />
          <h1>Twiggy Genie</h1>
          <span className="badge badge-ai">Gemini AI</span>
        </div>
        <button className="btn btn-primary" onClick={onOpenCart}>
          Cart ({cartCount})
        </button>
      </div>

      <div className="profile-controls">
        <label>
          City
          <select
            value={profile.city}
            onChange={(e) => onChange({ ...profile, city: e.target.value })}
          >
            <option value="">All cities</option>
            {CITIES.map((c) => (
              <option key={c} value={c}>{c}</option>
            ))}
          </select>
        </label>

        <label>
          Diet
          <select
            value={profile.diet}
            onChange={(e) => onChange({ ...profile, diet: e.target.value })}
          >
            <option value="nonveg">Any / Non-Veg</option>
            <option value="egg">Eggetarian</option>
            <option value="veg">Vegetarian</option>
            <option value="jain">Jain-Friendly</option>
          </select>
        </label>

        <label>
          Max Budget (₹)
          <input
            type="number"
            min="0"
            placeholder="e.g. 300"
            value={profile.budget}
            onChange={(e) => onChange({ ...profile, budget: e.target.value })}
          />
        </label>

        <label>
          Max ETA (min)
          <input
            type="number"
            min="1"
            placeholder="e.g. 30"
            value={profile.max_eta_minutes}
            onChange={(e) => onChange({ ...profile, max_eta_minutes: e.target.value })}
          />
        </label>

        <label className="address-field">
          Delivery Address
          <input
            type="text"
            placeholder="Enter your delivery address"
            value={profile.delivery_address}
            onChange={(e) => onChange({ ...profile, delivery_address: e.target.value })}
          />
        </label>
      </div>

      <div className="allergen-row">
        <span className="allergen-label">Exclude Allergens:</span>
        {ALLERGENS.map((a) => {
          const active = profile.allergens.includes(a);
          return (
            <button
              key={a}
              type="button"
              className={`chip ${active ? "chip-active" : ""}`}
              onClick={() => toggleAllergen(a)}
            >
              {a.replace("_", " ")}
            </button>
          );
        })}
      </div>
    </header>
  );
}

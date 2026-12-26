const API_BASE = (import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000/api").replace(/\/$/, "");

async function request(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  const text = await res.text();
  let data = null;
  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    data = { detail: text };
  }
  if (!res.ok) {
    throw new Error(data?.detail || data?.error || `Request failed (${res.status})`);
  }
  return data;
}

export const api = {
  getRestaurants(params = {}) {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== "") qs.set(k, String(v));
    });
    return request(`/restaurants?${qs.toString()}`);
  },
  getMenu(restaurantId, params = {}) {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== "") {
        qs.set(k, Array.isArray(v) ? v.join(",") : String(v));
      }
    });
    return request(`/restaurants/${encodeURIComponent(restaurantId)}/menu?${qs.toString()}`);
  },
  getCart(sessionId) {
    return request(`/cart?session_id=${encodeURIComponent(sessionId)}`);
  },
  addToCart({ sessionId, dishId, quantity = 1, diet, allergens = [] }) {
    return request("/cart/items", {
      method: "POST",
      body: JSON.stringify({
        session_id: sessionId,
        dish_id: dishId,
        quantity,
        diet: diet || null,
        allergens,
      }),
    });
  },
  updateCartItem({ sessionId, dishId, quantity }) {
    return request(`/cart/items/${encodeURIComponent(dishId)}`, {
      method: "PATCH",
      body: JSON.stringify({ session_id: sessionId, quantity }),
    });
  },
  clearCart(sessionId) {
    return request(`/cart?session_id=${encodeURIComponent(sessionId)}`, {
      method: "DELETE",
    });
  },
  prepareOrder({ sessionId, deliveryAddress, notes, diet, allergens = [], maxBudget }) {
    return request("/orders/prepare", {
      method: "POST",
      body: JSON.stringify({
        session_id: sessionId,
        delivery_address: deliveryAddress || "",
        notes: notes || null,
        diet: diet || null,
        allergens,
        max_budget: maxBudget || null,
      }),
    });
  },
  confirmOrder({ sessionId, orderId, confirmationToken, highValueAcknowledged = false }) {
    return request(`/orders/${encodeURIComponent(orderId)}/confirm`, {
      method: "POST",
      body: JSON.stringify({
        session_id: sessionId,
        confirmation_token: confirmationToken,
        explicit_confirmation: true,
        high_value_acknowledged: highValueAcknowledged,
      }),
    });
  },
  cancelOrder({ sessionId, orderId }) {
    return request(`/orders/${encodeURIComponent(orderId)}/cancel`, {
      method: "POST",
      body: JSON.stringify({ session_id: sessionId }),
    });
  },
  chat({ sessionId, message, profile, explicitConfirmOrder = false, confirmationToken = null, highValueAcknowledged = false }) {
    return request("/chat", {
      method: "POST",
      body: JSON.stringify({
        session_id: sessionId,
        message,
        profile,
        explicit_confirm_order: explicitConfirmOrder,
        confirmation_token: confirmationToken,
        high_value_acknowledged: highValueAcknowledged,
      }),
    });
  },
  resetChat(sessionId) {
    return request(`/chat/${encodeURIComponent(sessionId)}`, { method: "DELETE" });
  },
};

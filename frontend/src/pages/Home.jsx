import React, { useEffect, useState, useCallback } from "react";
import { api } from "../api/client";
import ProfileBar from "../components/ProfileBar";
import RestaurantList from "../components/RestaurantList";
import MenuModal from "../components/MenuModal";
import CartDrawer from "../components/CartDrawer";
import ChatPanel from "../components/ChatPanel";

const SESSION_ID = (() => {
  const existing = localStorage.getItem("twiggy_session_id");
  if (existing) return existing;
  const created = `sess_${Math.random().toString(36).slice(2, 10)}`;
  localStorage.setItem("twiggy_session_id", created);
  return created;
})();

export default function Home() {
  const [profile, setProfile] = useState({
    city: "Bengaluru",
    diet: "veg",
    allergens: [],
    budget: "",
    max_eta_minutes: "",
    delivery_address: "",
  });
  const [restaurants, setRestaurants] = useState([]);
  const [restLoading, setRestLoading] = useState(false);
  const [restError, setRestError] = useState(null);

  const [menu, setMenu] = useState(null);
  const [menuLoading, setMenuLoading] = useState(false);
  const [menuError, setMenuError] = useState(null);

  const [cart, setCart] = useState({ items: [], item_count: 0, total_amount: 0 });
  const [cartOpen, setCartOpen] = useState(false);
  const [pendingOrder, setPendingOrder] = useState(null);
  const [confirmedOrder, setConfirmedOrder] = useState(null);
  const [actionError, setActionError] = useState(null);

  const [messages, setMessages] = useState([]);
  const [sending, setSending] = useState(false);

  const normalizedProfile = useCallback(() => ({
    city: profile.city || null,
    diet: profile.diet || null,
    allergens: profile.allergens,
    budget: profile.budget ? Number(profile.budget) : null,
    max_eta_minutes: profile.max_eta_minutes ? Number(profile.max_eta_minutes) : null,
    delivery_address: profile.delivery_address || null,
  }), [profile]);

  const loadRestaurants = useCallback(async () => {
    setRestLoading(true);
    setRestError(null);
    try {
      const data = await api.getRestaurants({ city: profile.city || undefined });
      setRestaurants(data.restaurants || []);
    } catch (err) {
      setRestError(err.message);
    } finally {
      setRestLoading(false);
    }
  }, [profile.city]);

  const loadCart = useCallback(async () => {
    try {
      const data = await api.getCart(SESSION_ID);
      setCart(data);
    } catch {
      // Backend might be offline during initial load
    }
  }, []);

  useEffect(() => {
    loadRestaurants();
  }, [loadRestaurants]);

  useEffect(() => {
    loadCart();
  }, [loadCart]);

  const handleSelectRestaurant = async (rest) => {
    setMenuLoading(true);
    setMenuError(null);
    setMenu(null);
    try {
      const data = await api.getMenu(rest.id, {
        diet: profile.diet,
        jain_only: profile.diet === "jain",
        allergens: profile.allergens,
        max_price: profile.budget || undefined,
      });
      setMenu(data);
    } catch (err) {
      setMenuError(err.message);
    } finally {
      setMenuLoading(false);
    }
  };

  const handleAddDish = async (dish) => {
    setActionError(null);
    setConfirmedOrder(null);
    try {
      const updated = await api.addToCart({
        sessionId: SESSION_ID,
        dishId: dish.id,
        quantity: 1,
        diet: profile.diet,
        allergens: profile.allergens,
      });
      setCart(updated);
      setCartOpen(true);
    } catch (err) {
      setActionError(err.message);
      setCartOpen(true);
    }
  };

  const handleUpdateQty = async (dishId, qty) => {
    setActionError(null);
    try {
      const updated = await api.updateCartItem({ sessionId: SESSION_ID, dishId, quantity: qty });
      setCart(updated);
    } catch (err) {
      setActionError(err.message);
    }
  };

  const handleClearCart = async () => {
    setActionError(null);
    try {
      const updated = await api.clearCart(SESSION_ID);
      setCart(updated);
      setPendingOrder(null);
    } catch (err) {
      setActionError(err.message);
    }
  };

  const handlePrepareOrder = async () => {
    setActionError(null);
    try {
      const order = await api.prepareOrder({
        sessionId: SESSION_ID,
        deliveryAddress: profile.delivery_address || `${profile.city || "Default"} address`,
        diet: profile.diet,
        allergens: profile.allergens,
      });
      setPendingOrder(order);
    } catch (err) {
      setActionError(err.message);
    }
  };

  const handleConfirmOrder = async (order, hvAck) => {
    setActionError(null);
    try {
      const confirmed = await api.confirmOrder({
        sessionId: SESSION_ID,
        orderId: order.id,
        confirmationToken: order.confirmation_token,
        highValueAcknowledged: hvAck,
      });
      setPendingOrder(null);
      setConfirmedOrder(confirmed);
      await loadCart();
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          text: `Order ${confirmed.id} confirmed for ₹${confirmed.total_amount}. ETA ~${confirmed.eta_minutes} minutes.`,
        },
      ]);
    } catch (err) {
      setActionError(err.message);
    }
  };

  const handleCancelOrder = async (order) => {
    setActionError(null);
    try {
      await api.cancelOrder({ sessionId: SESSION_ID, orderId: order.id });
      setPendingOrder(null);
    } catch (err) {
      setActionError(err.message);
    }
  };

  const handleSendChat = async (message) => {
    setSending(true);
    setActionError(null);
    setMessages((prev) => [...prev, { role: "user", text: message }]);
    try {
      const resp = await api.chat({
        sessionId: SESSION_ID,
        message,
        profile: normalizedProfile(),
      });
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          text: resp.reply,
          toolCalls: resp.tool_calls,
          recommendations: resp.recommendations,
          pendingOrder: resp.pending_order,
          securityWarnings: resp.security_warnings,
          error: resp.error,
        },
      ]);
      if (resp.cart) setCart(resp.cart);
      if (resp.pending_order) setPendingOrder(resp.pending_order);
      if (resp.confirmed_order) {
        setPendingOrder(null);
        setConfirmedOrder(resp.confirmed_order);
      }
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        { role: "assistant", text: "Unable to reach the backend API.", error: err.message },
      ]);
    } finally {
      setSending(false);
    }
  };

  const handleResetChat = async () => {
    try {
      await api.resetChat(SESSION_ID);
    } catch {
      // Ignore reset errors
    }
    setMessages([]);
    setPendingOrder(null);
  };

  return (
    <div className="app-shell">
      <ProfileBar
        profile={profile}
        onChange={setProfile}
        cartCount={cart.item_count || 0}
        onOpenCart={() => setCartOpen(true)}
      />

      <main className="layout">
        <div className="main-col">
          <RestaurantList
            restaurants={restaurants}
            loading={restLoading}
            error={restError}
            onSelect={handleSelectRestaurant}
          />
        </div>
        <div className="chat-col">
          <ChatPanel
            messages={messages}
            sending={sending}
            onSend={handleSendChat}
            onReset={handleResetChat}
            onAddDish={handleAddDish}
            onConfirmPending={handleConfirmOrder}
            onCancelPending={handleCancelOrder}
          />
        </div>
      </main>

      <MenuModal
        menu={menu}
        loading={menuLoading}
        error={menuError}
        onClose={() => { setMenu(null); setMenuError(null); }}
        onAddDish={handleAddDish}
      />

      <CartDrawer
        open={cartOpen}
        cart={cart}
        pendingOrder={pendingOrder}
        confirmedOrder={confirmedOrder}
        actionError={actionError}
        onClose={() => setCartOpen(false)}
        onUpdateQty={handleUpdateQty}
        onClear={handleClearCart}
        onPrepareOrder={handlePrepareOrder}
        onConfirmOrder={handleConfirmOrder}
        onCancelOrder={handleCancelOrder}
      />
    </div>
  );
}

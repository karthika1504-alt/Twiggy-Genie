import React, { useState } from "react";

export default function CartDrawer({
  open,
  cart,
  pendingOrder,
  confirmedOrder,
  onClose,
  onUpdateQty,
  onClear,
  onPrepareOrder,
  onConfirmOrder,
  onCancelOrder,
  actionError,
}) {
  const [hvAck, setHvAck] = useState(false);
  if (!open) return null;

  return (
    <div className="drawer-backdrop" onClick={onClose}>
      <aside className="drawer" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <h2>Your Cart</h2>
          <button className="btn btn-ghost" onClick={onClose}>Close</button>
        </div>

        {actionError && <div className="banner banner-error">{actionError}</div>}
        {cart?.warnings?.map((w, idx) => (
          <div key={idx} className="banner banner-warn">{w}</div>
        ))}

        {confirmedOrder && (
          <div className="banner banner-ok">
            <strong>Order Confirmed!</strong> {confirmedOrder.id} · ₹{confirmedOrder.total_amount} ·
            ETA ~{confirmedOrder.eta_minutes} min
          </div>
        )}

        {pendingOrder && pendingOrder.status === "pending_confirmation" ? (
          <div className="confirm-box">
            <h3>Confirm Your Order ({pendingOrder.id})</h3>
            <p className="muted">{pendingOrder.restaurant_name} ({pendingOrder.restaurant_id})</p>
            <ul>
              {pendingOrder.items.map((item) => (
                <li key={item.dish_id}>
                  {item.quantity}× {item.name} — ₹{item.subtotal}
                </li>
              ))}
            </ul>
            <p><strong>Total: ₹{pendingOrder.total_amount}</strong></p>
            <p className="muted">ETA: ~{pendingOrder.eta_minutes} min · Deliver to: {pendingOrder.delivery_address}</p>

            {pendingOrder.requires_high_value_confirmation && (
              <label className="hv-check">
                <input
                  type="checkbox"
                  checked={hvAck}
                  onChange={(e) => setHvAck(e.target.checked)}
                />
                I explicitly confirm this high-value order totaling ₹{pendingOrder.total_amount}.
              </label>
            )}

            <div className="btn-row">
              <button
                className="btn btn-primary"
                disabled={pendingOrder.requires_high_value_confirmation && !hvAck}
                onClick={() => onConfirmOrder(pendingOrder, hvAck)}
              >
                Confirm & Place Order
              </button>
              <button className="btn btn-secondary" onClick={() => onCancelOrder(pendingOrder)}>
                Cancel
              </button>
            </div>
          </div>
        ) : (
          <>
            {!cart?.items?.length ? (
              <p className="muted">Your cart is empty. Browse restaurants or ask Twiggy Genie!</p>
            ) : (
              <>
                <p className="muted">
                  From: <strong>{cart.restaurant_name}</strong> ({cart.restaurant_id}) · ETA ~{cart.estimated_eta_minutes} min
                </p>
                <div className="cart-items">
                  {cart.items.map((item) => (
                    <div key={item.dish_id} className="cart-row">
                      <div>
                        <strong>{item.dish_name}</strong>
                        <p className="muted small">₹{item.unit_price} each · {item.dish_id}</p>
                      </div>
                      <div className="qty-controls">
                        <button className="btn btn-sm" onClick={() => onUpdateQty(item.dish_id, item.quantity - 1)}>-</button>
                        <span>{item.quantity}</span>
                        <button className="btn btn-sm" onClick={() => onUpdateQty(item.dish_id, item.quantity + 1)}>+</button>
                      </div>
                    </div>
                  ))}
                </div>
                <div className="cart-footer">
                  <p><strong>Total: ₹{cart.total_amount}</strong></p>
                  <div className="btn-row">
                    <button className="btn btn-primary" onClick={onPrepareOrder}>
                      Review & Confirm Order
                    </button>
                    <button className="btn btn-ghost" onClick={onClear}>Clear</button>
                  </div>
                </div>
              </>
            )}
          </>
        )}
      </aside>
    </div>
  );
}

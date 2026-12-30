# app.py — Voice-Controlled Food Ordering App

import streamlit as st
import threading
import time
import os
from dotenv import load_dotenv

from menu           import MENU, get_all_items, search_items
from voice          import listen_once, microphone_available
from order_processor import process_voice_command
from cart           import Cart, load_orders

load_dotenv()

# ── Page config ────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="🍽️ VoiceFood — Order by Voice",
    page_icon="🍽️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── CSS ────────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;600;700;900&display=swap');

* { font-family: 'Poppins', sans-serif; }
.stApp { background: #0f0f0f; color: #f0f0f0; }
[data-testid="stSidebar"] { background: #141414; border-right: 1px solid #2a2a2a; }

/* Brand */
.brand { font-size: 34px; font-weight: 900;
  background: linear-gradient(135deg, #ff6b35, #f7c948);
  -webkit-background-clip: text; -webkit-text-fill-color: transparent; }
.tagline { color: #666; font-size: 13px; margin-bottom: 16px; }

/* Voice button */
.voice-btn-wrap { text-align: center; padding: 20px 0; }
.mic-pulse {
  display: inline-block; width: 90px; height: 90px;
  background: linear-gradient(135deg, #ff6b35, #f7c948);
  border-radius: 50%; line-height: 90px; font-size: 38px;
  cursor: pointer; box-shadow: 0 0 0 0 rgba(255,107,53,0.5);
  animation: pulse 1.8s infinite; }
@keyframes pulse {
  0%   { box-shadow: 0 0 0 0 rgba(255,107,53,0.5); }
  70%  { box-shadow: 0 0 0 20px rgba(255,107,53,0); }
  100% { box-shadow: 0 0 0 0 rgba(255,107,53,0); }
}
.mic-idle { animation: none !important;
  background: linear-gradient(135deg, #2a2a2a, #3a3a3a) !important; }
.listen-status { font-size: 15px; color: #ff6b35; font-weight: 600;
  margin-top: 10px; min-height: 24px; }

/* Voice transcript bubble */
.transcript { background: #1e1e1e; border-left: 4px solid #ff6b35;
  border-radius: 10px; padding: 12px 16px; margin: 10px 0;
  font-size: 15px; color: #f0f0f0; }
.bot-reply { background: #1e2a1e; border-left: 4px solid #4ade80;
  border-radius: 10px; padding: 12px 16px; margin: 6px 0;
  font-size: 15px; color: #d1fae5; }

/* Menu cards */
.menu-card { background: #1a1a1a; border: 1px solid #2a2a2a;
  border-radius: 14px; padding: 14px; margin: 8px 0;
  transition: border-color .2s, transform .1s; }
.menu-card:hover { border-color: #ff6b35; transform: translateY(-2px); }
.menu-emoji { font-size: 32px; }
.menu-name  { font-weight: 700; font-size: 15px; color: #f0f0f0; margin: 4px 0 2px; }
.menu-desc  { color: #666; font-size: 12px; }
.menu-price { color: #f7c948; font-weight: 700; font-size: 16px; }
.veg-badge  { background: #1a3a1a; color: #4ade80; padding: 2px 8px;
  border-radius: 20px; font-size: 10px; font-weight: 700; }
.nveg-badge { background: #3a1a1a; color: #f87171; padding: 2px 8px;
  border-radius: 20px; font-size: 10px; font-weight: 700; }

/* Cart */
.cart-item { background: #1a1a1a; border: 1px solid #2a2a2a;
  border-radius: 10px; padding: 10px 14px; margin: 6px 0;
  display: flex; justify-content: space-between; align-items: center; }
.cart-total-box { background: linear-gradient(135deg, #1a1a0a, #2a1a0a);
  border: 1px solid #f7c948; border-radius: 14px; padding: 16px 20px; margin-top: 12px; }

/* Order confirmation */
.order-box { background: linear-gradient(135deg, #0a1a0a, #0a2a0a);
  border: 2px solid #4ade80; border-radius: 16px; padding: 24px;
  text-align: center; margin: 16px 0; }
.order-id   { font-size: 28px; font-weight: 900; color: #4ade80; }
.order-eta  { font-size: 15px; color: #86efac; margin-top: 8px; }

/* Category tabs */
.cat-pill { display: inline-block; background: #1a1a1a; color: #888;
  padding: 6px 14px; border-radius: 20px; margin: 3px;
  font-size: 12px; font-weight: 600; cursor: pointer;
  border: 1px solid #2a2a2a; }

/* Buttons */
.stButton > button { background: linear-gradient(135deg, #ff6b35, #f7c948);
  color: #000; border: none; border-radius: 10px;
  font-weight: 700; font-size: 14px; }
.stButton > button:hover { opacity: .88; color: #000; }

.stTextInput > div > div > input { background: #1a1a1a !important;
  color: #f0f0f0 !important; border: 1px solid #2a2a2a !important;
  border-radius: 8px !important; }

.sec-head { color: #ff6b35; font-size: 11px; font-weight: 700;
  text-transform: uppercase; letter-spacing: 1.2px; margin-bottom: 8px; }
hr { border-color: #2a2a2a; }
</style>
""", unsafe_allow_html=True)

# ── Session state ──────────────────────────────────────────────────────────────
def init():
    defs = {
        "cart":           Cart(),
        "listening":      False,
        "transcript":     "",
        "bot_reply":      "",
        "last_intent":    "",
        "confirmed_order": None,
        "voice_history":  [],       # list of {user, bot}
        "openai_key":     os.getenv("OPENAI_API_KEY", ""),
        "customer_name":  "",
        "customer_phone": "",
        "customer_addr":  "",
        "mic_ok":         None,
        "menu_filter":    "All",
        "veg_only":       False,
    }
    for k, v in defs.items():
        if k not in st.session_state:
            st.session_state[k] = v

init()


# ── Voice listener (background thread) ────────────────────────────────────────
def _listen_and_process():
    st.session_state.listening  = True
    st.session_state.transcript = ""
    st.session_state.bot_reply  = ""

    text = listen_once(timeout=7, phrase_limit=10)

    if text:
        st.session_state.transcript = text
        result = process_voice_command(text, st.session_state.openai_key)
        _handle_intent(result)
        st.session_state.voice_history.append({
            "user": text,
            "bot":  result.get("message", ""),
        })
        if len(st.session_state.voice_history) > 20:
            st.session_state.voice_history = st.session_state.voice_history[-20:]
    else:
        st.session_state.bot_reply = "🎤 Couldn't hear anything. Please try again."

    st.session_state.listening = False


def _handle_intent(result: dict):
    intent  = result.get("intent", "unknown")
    items   = result.get("items", [])
    message = result.get("message", "")

    st.session_state.last_intent = intent
    st.session_state.bot_reply   = message

    if intent == "add":
        for item in items:
            st.session_state.cart.add(item, item.get("quantity", 1))

    elif intent == "remove":
        for item in items:
            st.session_state.cart.remove(item, item.get("quantity", 1))

    elif intent == "clear":
        st.session_state.cart.clear()

    elif intent == "checkout":
        if not st.session_state.cart.is_empty():
            customer = {
                "name":    st.session_state.customer_name  or "Guest",
                "phone":   st.session_state.customer_phone or "N/A",
                "address": st.session_state.customer_addr  or "Dine-in",
            }
            order = st.session_state.cart.place_order(customer)
            st.session_state.confirmed_order = order
            st.session_state.bot_reply = (
                f"🎉 Order #{order['order_id']} confirmed! "
                f"Estimated delivery: {order['eta_minutes']} minutes."
            )
        else:
            st.session_state.bot_reply = "Your cart is empty! Add some items first."


def start_listening():
    if not st.session_state.listening:
        t = threading.Thread(target=_listen_and_process, daemon=True)
        t.start()


# ══════════════════════════════════════════════════════════════════════════════
# SIDEBAR
# ══════════════════════════════════════════════════════════════════════════════
with st.sidebar:
    st.markdown('<div class="brand">🍽️ VoiceFood</div>', unsafe_allow_html=True)
    st.markdown('<div class="tagline">Order food using your voice</div>', unsafe_allow_html=True)

    # API key
    st.markdown('<div class="sec-head">🤖 OpenAI Key (for smarter AI)</div>', unsafe_allow_html=True)
    oai = st.text_input("API Key", value=st.session_state.openai_key,
                        type="password", placeholder="sk-... (optional)")
    st.session_state.openai_key = oai.strip()
    if oai and oai != "your_openai_api_key_here":
        st.success("✅ AI mode active")
    else:
        st.info("ℹ️ No key — using rule-based parser")

    st.markdown("---")

    # Customer details
    st.markdown('<div class="sec-head">👤 Your Details</div>', unsafe_allow_html=True)
    st.session_state.customer_name  = st.text_input("Name",    value=st.session_state.customer_name,  placeholder="Your name")
    st.session_state.customer_phone = st.text_input("Phone",   value=st.session_state.customer_phone, placeholder="+91 9876543210")
    st.session_state.customer_addr  = st.text_input("Address", value=st.session_state.customer_addr,  placeholder="Delivery address / Dine-in")

    st.markdown("---")

    # Voice command guide
    st.markdown('<div class="sec-head">🎤 Voice Commands</div>', unsafe_allow_html=True)
    cmds = [
        ("🛒 Add",       '"Add 2 Butter Chicken"'),
        ("➕ Order",     '"Order Garlic Naan"'),
        ("❌ Remove",    '"Remove Mango Lassi"'),
        ("📋 Menu",      '"Show me the menu"'),
        ("🛍️ Cart",      '"What\'s in my cart?"'),
        ("🧹 Clear",     '"Clear my cart"'),
        ("✅ Checkout",  '"Place my order"'),
    ]
    for icon, cmd in cmds:
        st.markdown(f'<div style="font-size:12px;color:#888;padding:3px 0">{icon} {cmd}</div>', unsafe_allow_html=True)

    st.markdown("---")

    # Menu filters
    st.markdown('<div class="sec-head">🔍 Menu Filters</div>', unsafe_allow_html=True)
    cats = ["All"] + list(MENU.keys())
    st.session_state.menu_filter = st.selectbox("Category", cats)
    st.session_state.veg_only    = st.checkbox("🟢 Veg only")

    st.markdown("---")

    # Order history
    st.markdown('<div class="sec-head">📦 Past Orders</div>', unsafe_allow_html=True)
    orders = load_orders()
    if orders:
        for o in reversed(orders[-5:]):
            st.markdown(f"""
<div style="background:#1a1a1a;border:1px solid #2a2a2a;border-radius:8px;
padding:8px 10px;margin:4px 0;font-size:12px;">
  <b style="color:#f7c948">#{o['order_id']}</b>
  <span style="color:#666"> · ₹{o['total']}</span><br>
  <span style="color:#4ade80">{o['status']}</span>
  <span style="color:#555"> · {o['placed_at']}</span>
</div>""", unsafe_allow_html=True)
    else:
        st.caption("No past orders yet.")


# ══════════════════════════════════════════════════════════════════════════════
# MAIN AREA
# ══════════════════════════════════════════════════════════════════════════════
st.markdown('<div class="brand">🍽️ VoiceFood</div>', unsafe_allow_html=True)
st.markdown('<div class="tagline">Just speak — we\'ll take care of the rest</div>', unsafe_allow_html=True)

main_col, cart_col = st.columns([1.6, 1], gap="large")

# ══════════════════════════════════════════════════════════════════════════════
# LEFT — Voice + Menu
# ══════════════════════════════════════════════════════════════════════════════
with main_col:
    tab_voice, tab_menu, tab_history = st.tabs(["🎤 Voice Order", "📋 Full Menu", "💬 Voice History"])

    # ── VOICE TAB ─────────────────────────────────────────────────────────────
    with tab_voice:
        st.markdown("### 🎤 Speak Your Order")

        # Microphone check
        if st.session_state.mic_ok is None:
            st.session_state.mic_ok = microphone_available()

        if not st.session_state.mic_ok:
            st.warning("⚠️ No microphone detected. Use the text input below instead.")

        # Mic button
        is_listening = st.session_state.listening
        btn_label    = "🔴 Listening..." if is_listening else "🎤 Tap to Speak"
        btn_disabled = is_listening

        c1, c2, c3 = st.columns([1, 1.5, 1])
        with c2:
            if st.button(btn_label, use_container_width=True, disabled=btn_disabled):
                start_listening()
                st.rerun()

        if is_listening:
            st.markdown('<div style="text-align:center;color:#ff6b35;font-size:16px;font-weight:600;padding:10px">🔴 Listening... Speak now!</div>', unsafe_allow_html=True)
            time.sleep(0.5)
            st.rerun()

        # Show transcript
        if st.session_state.transcript:
            st.markdown(f'<div class="transcript">🗣️ You said: <b>"{st.session_state.transcript}"</b></div>', unsafe_allow_html=True)

        # Show bot reply
        if st.session_state.bot_reply:
            st.markdown(f'<div class="bot-reply">🤖 {st.session_state.bot_reply}</div>', unsafe_allow_html=True)

        st.markdown("---")

        # Text fallback
        st.markdown("#### ⌨️ Or Type Your Order")
        with st.form("text_order_form", clear_on_submit=True):
            text_input = st.text_input("Type a command", placeholder='e.g. "Add 2 Butter Chicken and 1 Garlic Naan"',
                                       label_visibility="collapsed")
            submitted  = st.form_submit_button("Send ➤", use_container_width=True)

        if submitted and text_input.strip():
            result = process_voice_command(text_input.strip(), st.session_state.openai_key)
            _handle_intent(result)
            st.session_state.transcript = text_input.strip()
            st.session_state.voice_history.append({"user": text_input.strip(), "bot": result.get("message", "")})
            st.rerun()

        st.markdown("---")

        # Quick add buttons
        st.markdown("#### ⚡ Quick Add Popular Items")
        popular = [
            {"id":"M1","name":"Butter Chicken",    "price":320,"emoji":"🍛"},
            {"id":"M4","name":"Chicken Biryani",   "price":350,"emoji":"🍚"},
            {"id":"S1","name":"Paneer Tikka",       "price":180,"emoji":"🧀"},
            {"id":"B2","name":"Garlic Naan",        "price": 60,"emoji":"🫓"},
            {"id":"V1","name":"Mango Lassi",        "price": 90,"emoji":"🥭"},
            {"id":"D1","name":"Gulab Jamun",        "price": 80,"emoji":"🍮"},
        ]
        p_cols = st.columns(3)
        for i, item in enumerate(popular):
            with p_cols[i % 3]:
                if st.button(f"{item['emoji']} {item['name']}\n₹{item['price']}", key=f"q_{item['id']}", use_container_width=True):
                    st.session_state.cart.add(item, 1)
                    st.session_state.bot_reply = f"Added {item['emoji']} {item['name']} to cart!"
                    st.rerun()

    # ── MENU TAB ──────────────────────────────────────────────────────────────
    with tab_menu:
        st.markdown("### 📋 Our Menu")

        search_q = st.text_input("🔍 Search dishes", placeholder="e.g. chicken, biryani, paneer...")

        if search_q:
            results = search_items(search_q)
            st.markdown(f"**{len(results)} results for '{search_q}':**")
            _render_items(results if results else [])
        else:
            filt     = st.session_state.menu_filter
            veg_only = st.session_state.veg_only
            cats     = {filt: MENU[filt]} if filt != "All" else MENU

            for category, dishes in cats.items():
                filtered = [d for d in dishes if not veg_only or d["veg"]]
                if not filtered:
                    continue
                st.markdown(f"#### {category}")
                rows = [filtered[i:i+3] for i in range(0, len(filtered), 3)]
                for row in rows:
                    cols = st.columns(len(row))
                    for col, dish in zip(cols, row):
                        with col:
                            veg_b = '<span class="veg-badge">🟢 VEG</span>' if dish["veg"] else '<span class="nveg-badge">🔴 NON-VEG</span>'
                            st.markdown(f"""
<div class="menu-card">
  <div class="menu-emoji">{dish['emoji']}</div>
  <div class="menu-name">{dish['name']}</div>
  <div class="menu-desc">{dish['desc']}</div>
  <div style="margin-top:6px">{veg_b}</div>
  <div class="menu-price">₹{dish['price']}</div>
</div>""", unsafe_allow_html=True)
                            if st.button(f"+ Add", key=f"add_{dish['id']}", use_container_width=True):
                                st.session_state.cart.add({**dish, "id": dish["id"]}, 1)
                                st.session_state.bot_reply = f"Added {dish['emoji']} {dish['name']}!"
                                st.rerun()

    # ── HISTORY TAB ───────────────────────────────────────────────────────────
    with tab_history:
        st.markdown("### 💬 Voice Command History")
        if not st.session_state.voice_history:
            st.info("No voice commands yet. Tap the mic button to start!")
        else:
            for h in reversed(st.session_state.voice_history):
                st.markdown(f'<div class="transcript">🗣️ <b>"{h["user"]}"</b></div>', unsafe_allow_html=True)
                st.markdown(f'<div class="bot-reply">🤖 {h["bot"]}</div>', unsafe_allow_html=True)

            if st.button("🗑️ Clear History"):
                st.session_state.voice_history = []
                st.rerun()


def _render_items(items: list):
    rows = [items[i:i+3] for i in range(0, len(items), 3)]
    for row in rows:
        cols = st.columns(len(row))
        for col, dish in zip(cols, row):
            with col:
                veg_b = '<span class="veg-badge">🟢 VEG</span>' if dish["veg"] else '<span class="nveg-badge">🔴 NON-VEG</span>'
                st.markdown(f"""
<div class="menu-card">
  <div class="menu-emoji">{dish['emoji']}</div>
  <div class="menu-name">{dish['name']}</div>
  <div class="menu-desc">{dish['desc']}</div>
  <div style="margin-top:6px">{veg_b}</div>
  <div class="menu-price">₹{dish['price']}</div>
</div>""", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# RIGHT — Cart + Checkout
# ══════════════════════════════════════════════════════════════════════════════
with cart_col:

    # Order confirmation banner
    if st.session_state.confirmed_order:
        o = st.session_state.confirmed_order
        st.markdown(f"""
<div class="order-box">
  <div style="font-size:40px">🎉</div>
  <div class="order-id">Order #{o['order_id']}</div>
  <div class="order-eta">⏱️ Arriving in ~{o['eta_minutes']} minutes</div>
  <div style="color:#86efac;margin-top:8px;font-size:14px">{o['status']}</div>
  <div style="color:#555;font-size:12px;margin-top:4px">{o['placed_at']}</div>
  <div style="color:#f7c948;font-weight:700;font-size:20px;margin-top:10px">Total: ₹{o['total']}</div>
</div>""", unsafe_allow_html=True)
        if st.button("🍽️ New Order", use_container_width=True):
            st.session_state.confirmed_order = None
            st.rerun()
    else:
        # Cart
        cart = st.session_state.cart
        item_count = cart.item_count()

        st.markdown(f"### 🛒 Your Cart {'(' + str(item_count) + ' items)' if item_count else '(empty)'}")

        if cart.is_empty():
            st.markdown("""
<div style="text-align:center;padding:40px 0;color:#444">
  <div style="font-size:48px">🛒</div>
  <div style="margin-top:10px;font-size:14px">Cart is empty</div>
  <div style="font-size:12px;color:#333;margin-top:6px">Say "Add Butter Chicken" or tap a dish</div>
</div>""", unsafe_allow_html=True)
        else:
            # Cart items
            for item_id, item in list(cart.items.items()):
                col_a, col_b, col_c = st.columns([2.5, 1, 0.8])
                with col_a:
                    st.markdown(f"**{item['emoji']} {item['name']}**")
                    st.caption(f"₹{item['price']} × {item['qty']}")
                with col_b:
                    # Qty controls
                    q1, q2 = st.columns(2)
                    with q1:
                        if st.button("−", key=f"dec_{item_id}"):
                            cart.remove(item, 1)
                            st.rerun()
                    with q2:
                        if st.button("＋", key=f"inc_{item_id}"):
                            cart.add(item, 1)
                            st.rerun()
                with col_c:
                    st.markdown(f"**₹{item['price'] * item['qty']}**")

                st.markdown('<hr style="margin:4px 0;border-color:#1e1e1e">', unsafe_allow_html=True)

            # Bill summary
            st.markdown(f"""
<div class="cart-total-box">
  <div style="display:flex;justify-content:space-between;color:#aaa;font-size:13px;margin-bottom:4px">
    <span>Subtotal</span><span>₹{cart.subtotal()}</span>
  </div>
  <div style="display:flex;justify-content:space-between;color:#aaa;font-size:13px;margin-bottom:4px">
    <span>GST (5%)</span><span>₹{cart.tax()}</span>
  </div>
  <div style="display:flex;justify-content:space-between;color:#aaa;font-size:13px;margin-bottom:8px">
    <span>Delivery</span><span>₹40</span>
  </div>
  <div style="display:flex;justify-content:space-between;color:#f7c948;font-weight:700;font-size:18px">
    <span>Total</span><span>₹{cart.total()}</span>
  </div>
</div>""", unsafe_allow_html=True)

            st.markdown("")

            # Place order button
            if st.button("✅ Place Order", use_container_width=True):
                customer = {
                    "name":    st.session_state.customer_name  or "Guest",
                    "phone":   st.session_state.customer_phone or "N/A",
                    "address": st.session_state.customer_addr  or "Dine-in",
                }
                order = cart.place_order(customer)
                st.session_state.confirmed_order = order
                st.session_state.bot_reply = f"🎉 Order #{order['order_id']} placed!"
                st.rerun()

            # Clear cart
            if st.button("🗑️ Clear Cart", use_container_width=True):
                cart.clear()
                st.rerun()

# ── Footer ─────────────────────────────────────────────────────────────────────
st.markdown("---")
st.markdown("""
<div style="text-align:center;color:#333;font-size:12px;padding:4px 0">
🍽️ VoiceFood — Just say it, we'll serve it &nbsp;|&nbsp;
Powered by OpenAI + Google Speech Recognition
</div>
""", unsafe_allow_html=True)

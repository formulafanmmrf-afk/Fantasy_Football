


# paste this in terminal to test mobile_verison (streamlit run mobile_app.py --server.port 8502 --server.address 0.0.0.0)

import streamlit as st
import streamlit.components.v1 as components
import random
import math
import json
import unicodedata
import datetime as _dt
from game_core import (
    API_KEY,
    CLUBS,
    BASE_TARGETS,
    PRICE_LIMITS,
    UCL_CLUBS,
    WEEKLY_TOTW,
    TOTS_POOL,
    UNIQUE_CLUB_STARS,
    MOBILE_SCHEDULE,
    sb_select,
    sb_insert,
    sb_update,
    sb_delete,
    sb_upsert,
    fetch_club_squad,
    mint_special_card,
    load_user_profile,
    save_user_profile,
    calculate_sorare_points,
    get_mw_kickoff_times,
    get_current_active_mw,
    get_mw_completion_status,
    push_inbox_alert,
    get_user_inbox,
)

st.set_page_config(
    page_title="Tako's Fantasy Football • Mobile",
    page_icon="⚽",
    layout="centered",
    initial_sidebar_state="collapsed",
)


import base64

API_KEY = "aa720f8f031ef5c4e7332f980d1a316b"

@st.cache_data(ttl=86400, show_spinner=False)
def get_club_squad_mobile(team_id):
    """Fetches full live squad + headshots for any of your 20 clubs."""
    url = f"https://api-sports.io{int(team_id)}"
    headers = {"x-apisports-key": API_KEY}
    pos_map = {"Goalkeeper": "GK", "Defender": "DEF", "Midfielder": "MID", "Attacker": "FWD"}

    try:
        res = requests.get(url, headers=headers, timeout=10)
        if res.status_code == 200:
            resp = res.json().get("response", [])
            if resp and resp[0].get("players"):
                squad = []
                for p in resp[0]["players"]:
                    p_id = p.get("id")
                    photo_url = p.get("photo") or (f"https://api-sports.io{p_id}.png" if p_id else "")
                    squad.append({
                        "id": p_id,
                        "name": p.get("name", "Player"),
                        "pos": pos_map.get(p.get("position", "Midfielder"), "MID"),
                        "photo": photo_url,
                    })
                return squad
    except Exception:
        pass
    return []

st.markdown("""
<style>
#MainMenu, footer, header[data-testid="stHeader"] { display: none !important; }
.stApp, [data-testid="stAppViewContainer"] {
    background: linear-gradient(160deg, #050608 0%, #0D1119 50%, #050608 100%) !important;
    color: #F8FAFC !important;
}
.block-container {
    padding: 0.7rem 0.75rem 4rem 0.75rem !important;
    max-width: 460px !important;
    margin: 0 auto !important;
}
.mob-hud {
    background: #0F1218;
    border: 1px solid rgba(255, 255, 255, 0.10);
    border-bottom: 2px solid #00FF85;
    border-radius: 12px;
    padding: 12px 14px;
    margin-bottom: 12px;
    display: flex;
    justify-content: space-between;
    align-items: center;
}
.mob-club { font-size: 15px; font-weight: 900; color: #FFFFFF; }
.mob-sub { font-size: 11px; color: #94A3B8; font-weight: 700; }
.mob-coins {
    background: rgba(0, 255, 133, 0.14);
    border: 1px solid #00FF85;
    color: #00FF85;
    font-weight: 900;
    font-size: 13px;
    padding: 5px 12px;
    border-radius: 999px;
}
div[data-testid="stHorizontalBlock"] {
    flex-direction: row !important;
    flex-wrap: wrap !important;
    gap: 8px !important;
}
div[data-testid="stHorizontalBlock"] > div[data-testid="column"] {
    min-width: 47% !important;
    flex: 1 1 47% !important;
}
div[data-testid="stButton"] > button {
    min-height: 44px !important;
    border-radius: 10px !important;
    font-weight: 800 !important;
}
</style>
""", unsafe_allow_html=True)

# --- LOGIN & LIVE HUD ---
url_user = st.query_params.get("user", "")
if url_user and "username" not in st.session_state:
    load_user_profile(url_user)

    live_mw = get_current_active_mw(st.session_state.get("scored_mw", 0))
if int(st.session_state.get("matchweek", 1)) != live_mw:
    st.session_state.matchweek = live_mw
    st.session_state.submitted_squad_mw = None
    save_user_profile()


if "username" not in st.session_state:
    st.markdown('<div class="mob-hud"><div><div class="mob-club">TAKO\'S FANTASY FC</div><div class="mob-sub">MOBILE COMPANION</div></div><div class="mob-coins">SIGN IN</div></div>', unsafe_allow_html=True)

    # Fetch existing managers from players_save to verify DB connection & show quick-pick
    sb_select.clear()
    saved_rows = sb_select("players_save") or []
    saved_names = [r["username"] for r in saved_rows if r.get("username")]

    if saved_names:
        picked_user = st.selectbox("Select Saved Manager:", saved_names)
        if st.button("Enter Clubhouse", type="primary", use_container_width=True):
            if load_user_profile(picked_user):
                st.query_params["user"] = picked_user
                st.rerun()
    else:
        st.error("Connected to Supabase, but 0 managers returned from `players_save`. Check that `SUPABASE_URL` and `SUPABASE_KEY` in `game_core.py` match `app.py` line-for-line.")
        u_in = st.text_input("Manager Username:")
        if st.button("Retry Sign In", use_container_width=True):
            if u_in.strip() and load_user_profile(u_in.strip()):
                st.query_params["user"] = u_in.strip()
                st.rerun()
    st.stop()

club_name = st.session_state.get("club_name", "My Club")
mw_num = st.session_state.get("matchweek", 1)
total_pts = int(st.session_state.get("total_pts", 0))
coins = int(st.session_state.get("coins", 0))

st.markdown(f'<div class="mob-hud"><div><div class="mob-club">{club_name.upper()}</div><div class="mob-sub">@{st.session_state.username} • MW {mw_num} • {total_pts} PTS</div></div><div class="mob-coins">🪙 {coins:,}</div></div>', unsafe_allow_html=True)

RARITY_COLORS = {
    "Common": ("#94A3B8", "#1E293B"), "Uncommon": ("#34D399", "#064E3B"),
    "Rare": ("#38BDF8", "#0C4A6E"), "Epic": ("#C084FC", "#4C1D95"),
    "TOTW": ("#FACC15", "#713F12"), "UCL": ("#60A5FA", "#1E3A8A"),
    "TOTS": ("#2DD4BF", "#115E59"), "UNIQUE": ("#F43F5E", "#881337"),
}

@st.dialog("Player Card Inspector")
def open_mobile_inspector(card):
    var = card.get("variant", "Common")
    lvl = int(card.get("level", 1))
    xp = int(card.get("xp", 0))
    st.markdown(f"### {card.get('name')} ({var})")
    st.caption(f"{card.get('pos', 'MID')} • {str(card.get('club','')).split(' (')[0]} • Level {lvl} ({xp}/100 XP)")
    train_cost = 40 * lvl
    if st.button(f"Train (+50 XP) • 🪙 {train_cost}", disabled=st.session_state.coins < train_cost, use_container_width=True):
        st.session_state.coins -= train_cost
        card["xp"] = xp + 50
        if card["xp"] >= 100:
            card["level"] = lvl + 1
            card["xp"] -= 100
        save_user_profile()
        st.rerun()

    sell_val = max(10, PRICE_LIMITS.get(var, (10, 100))[0])
    in_lineup = card.get("uid") in set(st.session_state.get("pitch_lineup", []))
    if st.button(f"Quick Sell • +🪙 {sell_val}", disabled=in_lineup, use_container_width=True):
        st.session_state.owned_cards = [c for c in st.session_state.owned_cards if c.get("uid") != card.get("uid")]
        st.session_state.coins += sell_val
        save_user_profile()
        st.rerun()

def render_mobile_card(card, badge=None, is_cap=False, inspect_key=None):
    if not isinstance(card, dict) or not card:
        return
    var = card.get("variant", "Common")
    accent, tint = RARITY_COLORS.get(var, ("#94A3B8", "#1E293B"))
    b_col = "#FACC15" if is_cap else accent
    pos = card.get("pos", "MID")
    lvl = card.get("level", 1)
    name = card.get("name", "Player")
    club = str(card.get("club", "")).split(" (")[0]
    img = card.get("photo") or card.get("photo_url") or card.get("img") or card.get("image") or ""

    if img:
        img_tag = f'<img src="{img}" style="width:64px;height:64px;object-fit:cover;border-radius:50%;border:2px solid {accent};margin:4px auto;display:block;" />'
    else:
        img_tag = f'<div style="width:64px;height:64px;border-radius:50%;border:2px solid {accent};margin:4px auto;line-height:60px;font-weight:900;color:{accent};">{pos}</div>'

    top = f'<div style="font-size:9px;font-weight:900;color:#FACC15;margin-bottom:2px;">{badge}</div>' if badge else ""
    html = (
        f'<div style="background:linear-gradient(165deg,{tint} 0%,#0B0E14 78%);'
        f'border:1.5px solid {b_col};border-radius:12px;padding:9px 7px;text-align:center;margin-bottom:4px;">'
        f'{top}'
        f'<div style="display:flex;justify-content:space-between;font-size:9px;font-weight:900;color:{accent};">'
        f'<span>{pos} &bull; LV.{lvl}</span><span>{var.upper()}</span></div>'
        f'{img_tag}'
        f'<div style="font-size:12px;font-weight:900;color:#FFF;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;margin-top:3px;">{name}</div>'
        f'<div style="font-size:10px;color:#94A3B8;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">{club}</div>'
        f'</div>'
    )
    st.markdown(html, unsafe_allow_html=True)
    if inspect_key and st.button("Inspect", key=inspect_key, use_container_width=True):
        open_mobile_inspector(card)

@st.dialog("Scout Pack Unsealing")
def open_mobile_pack_modal(pack_name, cards):
    cards_json = json.dumps(cards)
    html_code = f"""
    <div id="wrap" style="font-family:system-ui,-apple-system,sans-serif;color:#FFF;text-align:center;user-select:none;">
      <div id="foil" onclick="tearFoil()" style="
          background:linear-gradient(135deg,#0B0E14 0%,#161D2B 50%,#0A1F16 100%);
          border:2px solid #00FF85;border-radius:16px;padding:34px 16px;cursor:pointer;
          box-shadow:0 10px 30px rgba(0,255,133,0.22);transition:transform .2s;">
        <div style="font-size:11px;letter-spacing:2px;color:#00FF85;font-weight:900;">OFFICIAL SCOUT VAULT</div>
        <div style="font-size:20px;font-weight:900;margin:8px 0;">{pack_name}</div>
        <div style="font-size:12px;color:#94A3B8;margin-bottom:16px;">{len(cards)} PLAYER CARDS INSIDE</div>
        <div style="display:inline-block;background:#00FF85;color:#050608;font-weight:900;
                    padding:10px 24px;border-radius:999px;font-size:13px;letter-spacing:1px;">
          TAP TO TEAR FOIL
        </div>
      </div>

      <div id="stage" style="display:none;">
        <div id="counter" style="font-size:11px;color:#94A3B8;font-weight:800;margin-bottom:8px;"></div>
        <div id="cardBox" onclick="flipOrNext()" style="
            width:220px;height:290px;margin:0 auto;perspective:1000px;cursor:pointer;">
          <div id="inner" style="
              width:100%;height:100%;position:relative;transform-style:preserve-3d;
              transition:transform 0.55s cubic-bezier(.2,.85,.3,1.2);">
            <div style="position:absolute;inset:0;backface-visibility:hidden;border-radius:16px;
                        background:linear-gradient(145deg,#111827,#050608);border:2px solid #00FF85;
                        display:flex;flex-direction:column;align-items:center;justify-content:center;">
              <div style="font-size:11px;letter-spacing:2px;color:#00FF85;font-weight:900;">TAKO FC</div>
              <div style="font-size:14px;color:#CBD5E1;margin-top:6px;">TAP TO FLIP</div>
            </div>
            <div id="front" style="position:absolute;inset:0;backface-visibility:hidden;transform:rotateY(180deg);
                        border-radius:16px;padding:14px;display:flex;flex-direction:column;
                        align-items:center;justify-content:space-between;background:#0F1218;border:2px solid #00FF85;">
            </div>
          </div>
        </div>
        <button id="nextBtn" onclick="flipOrNext()" style="
            margin-top:14px;background:#00FF85;color:#050608;border:none;border-radius:999px;
            padding:10px 26px;font-weight:900;font-size:13px;cursor:pointer;">
          REVEAL CARD
        </button>
      </div>
    </div>

    <script>
    const cards = {cards_json};
    const colors = {{
      Common:"#94A3B8", Uncommon:"#34D399", Rare:"#38BDF8", Epic:"#C084FC",
      TOTW:"#FACC15", UCL:"#60A5FA", TOTS:"#2DD4BF", UNIQUE:"#F43F5E"
    }};
    let idx = 0, flipped = false;

    function playTone(freq, dur) {{
      try {{
        const ctx = new (window.AudioContext || window.webkitAudioContext)();
        const o = ctx.createOscillator(), g = ctx.createGain();
        o.type = "triangle"; o.frequency.value = freq;
        g.gain.setValueAtTime(0.12, ctx.currentTime);
        g.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + dur);
        o.connect(g); g.connect(ctx.destination);
        o.start(); o.stop(ctx.currentTime + dur);
      }} catch(e) {{}}
    }}

    function tearFoil() {{
      playTone(320, 0.22);
      document.getElementById("foil").style.display = "none";
      document.getElementById("stage").style.display = "block";
      loadCard();
    }}

    function loadCard() {{
      flipped = false;
      document.getElementById("inner").style.transform = "rotateY(0deg)";
      document.getElementById("counter").innerText = `CARD ${{idx + 1}} OF ${{cards.length}}`;
      document.getElementById("nextBtn").innerText = "FLIP CARD";
      const c = cards[idx];
      const col = colors[c.variant] || "#00FF85";
      const front = document.getElementById("front");
      front.style.borderColor = col;
      front.style.boxShadow = `0 0 24px ${{col}}44`;
      const img = c.photo ? `<img src="${{c.photo}}" style="width:96px;height:96px;border-radius:50%;object-fit:cover;border:2px solid ${{col}};">` : `<div style="width:96px;height:96px;border-radius:50%;border:2px solid ${{col}};line-height:92px;font-weight:900;font-size:22px;color:${{col}};">${{c.pos}}</div>`;
      front.innerHTML = `
        <div style="width:100%;display:flex;justify-content:space-between;font-size:11px;font-weight:900;color:${{col}};">
          <span>${{c.pos}} • LV.1</span><span>${{c.variant.toUpperCase()}}</span>
        </div>
        ${{img}}
        <div>
          <div style="font-size:16px;font-weight:900;color:#FFF;">${{c.name}}</div>
          <div style="font-size:11px;color:#94A3B8;margin-top:2px;">${{c.club}}</div>
        </div>
      `;
    }}
  function flipOrNext() {{
      if (!flipped) {{
        flipped = true;
        playTone(580, 0.32);
        document.getElementById("inner").style.transform = "rotateY(180deg)";
        document.getElementById("nextBtn").innerText = (idx < cards.length - 1) ? "NEXT CARD →" : "DONE";
      }} else if (idx < cards.length - 1) {{
        idx++;
        loadCard();
      }} else {{
        document.getElementById("stage").innerHTML = `
          <div style="padding:36px 16px;background:#0F1218;border:2px solid #00FF85;border-radius:16px;">
            <div style="font-size:18px;font-weight:900;color:#00FF85;">ALL ${{cards.length}} CARDS ADDED TO CLUB!</div>
            <div style="font-size:12px;color:#94A3B8;margin-top:8px;">Tap the <b>✕</b> at the top-right to return to the Store.</div>
          </div>
        `;
      }}
    }}
    </script>
    """
    components.html(html_code, height=380)

# --- NAVIGATION & HOME + MY CARDS ---
inbox_rows = get_user_inbox(st.session_state.username)
unread_cnt = sum(1 for m in inbox_rows if not m.get("is_read", False))
inbox_lbl = f"📬 Inbox ({unread_cnt})" if unread_cnt else "📬 Inbox"

tab = st.selectbox(
    "Screen",
    ["🏠 Home", "⚽ Pitch", "🃏 My Cards", "🛒 Store", "📈 Market", "🧩 SBCs", "⚔️ H2H", "📅 Schedule", "🏆 LEADERBOARD", "👤 PROFILES", inbox_lbl],
    label_visibility="collapsed",
)

if tab == "🏠 Home":
    today_str = _dt.date.today().isoformat()
    claimed_today = (st.session_state.get("last_daily_claim") == today_str)
    streak = int(st.session_state.get("daily_streak", 0))

    st.markdown(f"**Daily Check-In** • Streak: `{streak} Days`")
    if st.button("✅ Claimed Today (+20 Coins)" if claimed_today else "🎁 Claim Daily +20 Coins", disabled=claimed_today, type="primary", use_container_width=True):
        st.session_state.coins += 20
        st.session_state.last_daily_claim = today_str
        st.session_state.daily_streak = streak + 1
        save_user_profile()
        st.rerun()

    st.markdown("---")
    opp = st.session_state.get("next_opponent", ["Chelsea", 49])
    opp_name = opp[0] if isinstance(opp, (list, tuple)) else str(opp)
    st.markdown(f"**Next Fixture (MW {mw_num}):** `{club_name}` vs `{opp_name}`")
    st.markdown(f"**Last MW Score:** `{st.session_state.get('last_mw_score', 0):.1f} pts` • **Club Cards:** `{len(st.session_state.owned_cards)}`")

    if st.button("Switch Manager / Log Out", use_container_width=True):
        for k in list(st.session_state.keys()):
            del st.session_state[k]
        st.query_params.clear()
        st.rerun()

elif tab == "🃏 My Cards":
    pos_f = st.radio("Position", ["ALL", "GK", "DEF", "MID", "FWD"], horizontal=True)
    cards = [c for c in st.session_state.owned_cards if pos_f == "ALL" or c.get("pos") == pos_f]
    st.caption(f"Showing {len(cards)} Cards")
    for i in range(0, len(cards), 2):
        c1, c2 = st.columns(2, gap="small")
        with c1:
            render_mobile_card(cards[i], inspect_key=f"insp_{cards[i].get('uid', i)}")
        if i + 1 < len(cards):
            with c2:
                render_mobile_card(cards[i + 1], inspect_key=f"insp_{cards[i+1].get('uid', i+1)}")

elif tab == "⚽ Pitch":
    owned = st.session_state.get("owned_cards", [])
    if len(owned) < 5:
        st.warning("Need at least 5 cards in your club to build a squad.")
    else:
        uid_map = {c["uid"]: c for c in owned if "uid" in c}
        lineup = [u for u in st.session_state.get("pitch_lineup", []) if u in uid_map]
        if len(lineup) != 5:
            lineup = [c["uid"] for c in owned[:5]]
            st.session_state.pitch_lineup = lineup
        if st.session_state.get("pitch_captain") not in lineup:
            st.session_state.pitch_captain = lineup[0]

        is_locked = (st.session_state.get("submitted_squad_mw") == mw_num)
        status_txt = f"MW {mw_num} LOCKED" if is_locked else f"MW {mw_num} OPEN"
        st.markdown(f'<div style="background:#0F1218;border-left:4px solid {"#EF4444" if is_locked else "#00FF85"};border-radius:8px;padding:10px 12px;margin-bottom:8px;font-weight:800;font-size:13px;">SQUAD STATUS: {status_txt}</div>', unsafe_allow_html=True)

        if not is_locked:
            if st.button(f"SUBMIT & LOCK MW {mw_num} SQUAD", type="primary", use_container_width=True):
                st.session_state.submitted_squad_mw = mw_num
                save_user_profile()
                st.rerun()
        else:
            if st.button("EDIT SQUAD (UNLOCK)", use_container_width=True):
                st.session_state.submitted_squad_mw = None
                save_user_profile()
                st.rerun()

        slots = ["GK", "DEF", "MID", "FWD", "FLEX"]
        with st.expander("⚙️ Lineup, Captain & Chip", expanded=False):
            new_l = list(lineup)
            for i in range(5):
                other = {new_l[j] for j in range(5) if j != i}
                elig = [c for c in owned if c["uid"] not in other and (slots[i] == "FLEX" or c.get("pos") == slots[i])] or [c for c in owned if c["uid"] not in other]
                opts = [c["uid"] for c in elig]
                cur = new_l[i] if new_l[i] in opts else opts[0]
                new_l[i] = st.selectbox(f"{slots[i]}", opts, index=opts.index(cur), format_func=lambda u: uid_map[u]["name"], disabled=is_locked, key=f"mp_s_{i}")
            cap = st.selectbox("👑 Captain (2x)", new_l, index=new_l.index(st.session_state.pitch_captain), format_func=lambda u: uid_map[u]["name"], disabled=is_locked, key="mp_cap")
            chip = st.selectbox("⚡ Chip", ["None", "Triple Captain (2.5x)", "All-Out Attack (+4 FWD/MID)", "Park the Bus (+5 GK/DEF)"], disabled=is_locked, key="mp_chip")
            if not is_locked and st.button("Save Tactics", use_container_width=True):
                st.session_state.pitch_lineup = new_l
                st.session_state.pitch_captain = cap
                st.session_state.active_chip = chip
                save_user_profile()
                st.rerun()

        active = [uid_map[u] for u in st.session_state.pitch_lineup]
        cap_uid = st.session_state.pitch_captain
        for row_idxs in [[3, 4], [2], [0, 1]]:
            cols = st.columns(2, gap="small") if len(row_idxs) == 2 else st.columns([0.4, 1.2, 0.4])
            for c_i, s_idx in enumerate(row_idxs):
                target_col = cols[c_i] if len(row_idxs) == 2 else cols[1]
                with target_col:
                    card = active[s_idx]
                    is_c = (card["uid"] == cap_uid)
                    render_mobile_card(card, badge="👑 CAPTAIN" if is_c else slots[s_idx], is_cap=is_c)

        if st.button("⚽ KICK OFF MATCHWEEK", type="primary", use_container_width=True):
            tot = 0.0
            for c in active:
                is_c = (c["uid"] == cap_uid)
                pts = round(random.uniform(9.0, 22.0) * (2.0 if is_c else 1.0), 1)
                tot = round(tot + pts, 1)
                c["xp"] = int(c.get("xp", 0)) + 25
                if c["xp"] >= 100:
                    c["level"] = int(c.get("level", 1)) + 1
                    c["xp"] -= 100
            won_coins = min(45, max(25, int(tot // 4)))
            st.session_state.coins += won_coins
            st.session_state.last_mw_score = tot
            save_user_profile()
            st.success(f"Full-Time: {tot:.1f} PTS • +🪙 {won_coins} Coins!")

elif tab == "🛒 Store":
    coins = int(st.session_state.get("coins", 0))

    SKIN_OVERRIDES = {
    "Neon Pitch": ("linear-gradient(135deg, #00FF85 0%, #059669 50%, #00FF85 100%)", "#00FF85", "rgba(0,255,133,0.55)"),
    "Cyber Void": ("linear-gradient(135deg, #38BDF8 0%, #A855F7 50%, #EC4899 100%)", "#38BDF8", "rgba(168,85,247,0.65)"),
    "24K Gold Leaf": ("linear-gradient(135deg, #FDE047 0%, #D97706 50%, #FEF08A 100%)", "#FBBF24", "rgba(251,191,36,0.70)"),
    "Inferno Lava": ("linear-gradient(135deg, #EF4444 0%, #F97316 50%, #FACC15 100%)", "#F97316", "rgba(239,68,68,0.75)"),
}
eq_skin = card.get("skin", "")
if eq_skin in SKIN_OVERRIDES:
    rim_css, accent, s_glow = SKIN_OVERRIDES[eq_skin]


    packs = [
        {"name": "CLUBHOUSE STARTER", "cost": 0, "count": 5, "pool": ["Common"]},
        {"name": "STARTER PACK", "cost": 200, "count": 5, "pool": ["Common", "Uncommon", "Rare"]},
        {"name": "TOTW PACK", "cost": 275, "count": 2, "pool": ["TOTW"]},
        {"name": "ELITE PROMO PACK", "cost": 475, "count": 1, "pool": ["Epic", "UCL"]},
    ]


    for idx_p, p in enumerate(packs):
        is_free = (p["cost"] == 0)
        can_buy = True if is_free else (coins >= p["cost"])
        btn_label = "OPEN FREE PACK (0 Coins)" if is_free else f"🪙 {p['cost']} Coins"

        st.markdown(
            f'<div style="background:#0F1218;border:1px solid rgba(255,255,255,0.12);border-left:4px solid #00FF85;border-radius:10px;padding:10px 12px;margin-bottom:6px;">'
            f'<b>{p["name"]}</b><br><span style="font-size:11px;color:#94A3B8;">{p["count"]} Cards • {", ".join(p["pool"])}</span></div>',
            unsafe_allow_html=True,
        )

        if st.button(btn_label, key=f"mob_store_btn_{idx_p}", disabled=not can_buy, type="primary" if can_buy else "secondary", use_container_width=True):
            pulled = [mint_special_card(random.choice(p["pool"])) for _ in range(p["count"])]
            if not is_free:
                st.session_state.coins = coins - p["cost"]
            st.session_state.owned_cards.extend(pulled)

            save_user_profile()
            st.session_state.mob_last_pack = pulled
            st.session_state.mob_pack_title = p["name"]
            st.session_state.mob_show_pack_modal = True
            st.rerun()

    if st.session_state.pop("mob_show_pack_modal", False) and st.session_state.get("mob_last_pack"):
        open_mobile_pack_modal(st.session_state.get("mob_pack_title", "SCOUT PACK"), st.session_state["mob_last_pack"])

elif tab == "📈 Market":
    my_user = st.session_state.username
    my_coins = int(st.session_state.get("coins", 0))
    listings = sb_select("market_listings") or []
    t_buy, t_sell = st.tabs(["🛒 Browse", "📤 Sell"])

    with t_sell:
        lineup_uids = set(st.session_state.get("pitch_lineup", []))
        all_owned = st.session_state.get("owned_cards", [])
        bench = [c for c in all_owned if c.get("uid") not in lineup_uids]
        if not bench:
            st.warning(f"No bench cards available to sell ({len(all_owned)} total cards, {len(lineup_uids)} locked in starting lineup).")
        else:
            pick = st.selectbox("Card", bench, format_func=lambda c: f"{c.get('name','Player')} ({c.get('variant','Common')})", key="mob_sell_pick")
            lo, hi = PRICE_LIMITS.get(pick.get("variant", "Common"), (10, 5000))
            render_mobile_card(pick)
            ask = st.number_input(f"Price ({lo}-{hi})", min_value=lo, max_value=hi, value=lo, step=10, key="mob_sell_ask")
            st.caption(f"You receive: 🪙 {math.floor(ask * 0.95):,} (5% tax)")
            if st.button("List Card", type="primary", use_container_width=True, key="mob_sell_btn"):
                sb_insert("market_listings", {"seller": my_user, "price": int(ask), "card_json": pick})
                st.session_state.owned_cards = [c for c in all_owned if c.get("uid") != pick.get("uid")]
                save_user_profile()
                st.rerun()

    with t_buy:
        if not listings:
            st.info("No active transfer listings found in database.")
        else:
            for i in range(0, len(listings), 2):
                cols = st.columns(2, gap="small")
                for ci, item in enumerate(listings[i:i+2]):
                    with cols[ci]:
                        # Safely extract card data from any possible column name
                        c_data = (
                            item.get("card_json")
                            or item.get("card_data")
                            or item.get("card")
                            or next((v for v in item.values() if isinstance(v, dict) and "name" in v), {})
                        )
                        if isinstance(c_data, str):
                            try:
                                c_data = json.loads(c_data)
                            except Exception:
                                c_data = {}

                        price = int(item.get("price", 0))
                        seller = item.get("seller") or item.get("seller_username") or "Unknown"
                        is_mine = (seller == my_user)
                        can_buy = my_coins >= price

                        if c_data:
                            render_mobile_card(c_data, badge="YOURS" if is_mine else f"@{seller}")
                        else:
                            st.warning(f"Unrecognized card format. Keys: {list(item.keys())}")

                        if is_mine:
                            if st.button("Cancel", key=f"mc_{item.get('id', i)}_{ci}", use_container_width=True):
                                sb_delete("market_listings", "id", item["id"])
                                if c_data:
                                    st.session_state.owned_cards.append(c_data)
                                save_user_profile()
                                st.rerun()
                        else:
                            if st.button(f"🪙 {price:,}", key=f"mb_{item.get('id', i)}_{ci}", disabled=not can_buy, type="primary" if can_buy else "secondary", use_container_width=True):
                                sb_delete("market_listings", "id", item["id"])
                                st.session_state.coins = my_coins - price
                                if c_data:
                                    st.session_state.owned_cards.append(c_data)
                                save_user_profile()
                                payout = math.floor(price * 0.95)
                                s_rows = sb_select("players_save", "username", seller)
                                if s_rows:
                                    sb_upsert("players_save", {"username": seller, "coins": int(s_rows[0].get("coins", 0)) + payout, "cards_json": s_rows[0].get("cards_json")})
                                push_inbox_alert(seller, "SALE", f"Sold {c_data.get('name', 'Card')}", f"{my_user} bought your card for +{payout} Coins (after 5% tax).")
                                st.rerun()

elif tab == "🧩 SBCs":
    sbcs = [
        {"id": "sbc_starter", "title": "Club Foundation", "req_count": 3, "req_var": "Common", "reward_var": "Rare", "reward_name": "Martin Odegaard"},
        {"id": "sbc_totw", "title": "TOTW Upgrade", "req_count": 3, "req_var": "Rare", "reward_var": "TOTW", "reward_name": "Alexander Isak"},
    ]
    claimed = set(st.session_state.get("claimed_sbcs", []))
    lineup_uids = set(st.session_state.get("pitch_lineup", []))
    for s in sbcs:
        done = s["id"] in claimed
        elig = [c for c in st.session_state.owned_cards if c.get("uid") not in lineup_uids and c.get("variant") == s["req_var"]]
        st.markdown(f'<div style="background:#0F1218;border:1px solid rgba(255,255,255,0.1);border-left:4px solid #00FF85;border-radius:10px;padding:10px 12px;margin-bottom:6px;"><b>{s["title"]}</b><br><span style="font-size:11px;color:#94A3B8;">Submit {s["req_count"]}x {s["req_var"]} ({len(elig)}/{s["req_count"]} ready) → {s["reward_var"]} {s["reward_name"]}</span></div>', unsafe_allow_html=True)
        if st.button("✅ Completed" if done else f"Submit {s['req_count']} Cards", key=f"msbc_{s['id']}", disabled=done or len(elig) < s["req_count"], use_container_width=True):
            used_uids = {c["uid"] for c in elig[:s["req_count"]]}
            st.session_state.owned_cards = [c for c in st.session_state.owned_cards if c.get("uid") not in used_uids]
            new_c = {"uid": f"sbc_{random.randint(100000,999999)}", "name": s["reward_name"], "pos": "MID", "club": "Premier League", "variant": s["reward_var"], "level": 1, "xp": 0}
            st.session_state.owned_cards.append(new_c)
            st.session_state.claimed_sbcs = list(claimed | {s["id"]})
            save_user_profile()
            st.rerun()

elif tab == "⚔️ H2H":
    my_score = float(st.session_state.get("last_mw_score", 0))
    l_pts = int(st.session_state.get("league_pts", 0))
    st.markdown(f"**League Points:** `{l_pts} PTS` • **Your Last MW Score:** `{my_score:.1f}`")
    if st.button("⚔️ Find Random H2H Match", type="primary", disabled=my_score <= 0, use_container_width=True):
        all_rows = [r for r in (sb_select("players_save") or []) if r.get("username") != st.session_state.username]
        if all_rows:
            riv = random.choice(all_rows)
            opp_s = float((riv.get("cards_json") or {}).get("last_mw_score", round(random.uniform(35, 75), 1)))
            won = my_score >= opp_s
            st.session_state.league_pts = max(0, l_pts + (25 if won else -10))
            st.session_state.coins += 20 if won else 5
            save_user_profile()
            st.success(f"{'WIN' if won else 'LOSS'} vs {riv['username']} ({my_score:.1f} - {opp_s:.1f})")
    if my_score <= 0:
        st.caption("Play a Matchweek in Pitch first to set your H2H score.")

elif tab == "📅 Schedule":
    sel_mw = st.selectbox("Matchweek", list(range(1, 39)), index=max(0, min(37, mw_num - 1)), format_func=lambda m: f"Matchweek {m}")
    logged_map = {
        (int(r["mw"]), r["home_team"], r["away_team"]): f"{r['home_goals']} - {r['away_goals']}"
        for r in (sb_select("match_results") or [])
    }
    games = MOBILE_SCHEDULE.get(sel_mw, [])
    for g in sorted(games, key=lambda x: x["date"]):
        h_src = get_club_crest_b64(find_club_id(g["home"]))
        a_src = get_club_crest_b64(find_club_id(g["away"]))
        h_img = f'<img src="{h_src}" style="width:18px;height:18px;vertical-align:middle;margin-right:5px;">' if h_src else ""
        a_img = f'<img src="{a_src}" style="width:18px;height:18px;vertical-align:middle;margin-left:5px;">' if a_src else ""
        final_score = logged_map.get((int(sel_mw), g["home"], g["away"]))
        badge_txt = f"FT {final_score}" if final_score else g["date"]

        st.markdown(f"""
        <div style="background:#0F1218;border:1px solid rgba(255,255,255,0.09);border-radius:10px;padding:9px 10px;margin-bottom:6px;display:flex;justify-content:space-between;align-items:center;font-size:12px;font-weight:800;">
            <span style="flex:1;text-align:left;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">{h_img}{g['home']}</span>
            <span style="background:rgba(0,255,133,0.12);color:#00FF85;padding:2px 7px;border-radius:6px;font-size:10px;margin:0 5px;">{badge_txt}</span>
            <span style="flex:1;text-align:right;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">{g['away']}{a_img}</span>
        </div>
        """, unsafe_allow_html=True)

elif tab == inbox_lbl:
    if not inbox_rows:
        st.info("Your Club Inbox is empty.")
    for m in inbox_rows:
        st.markdown(f'<div style="background:#0F1218;border:1px solid rgba(255,255,255,0.1);border-left:3px solid #00FF85;border-radius:10px;padding:10px 12px;margin-bottom:8px;"><div style="font-size:10px;color:#00FF85;font-weight:800;">{m.get("category","UPDATE")}</div><div style="font-size:13px;font-weight:900;color:#FFF;">{m.get("title","")}</div><div style="font-size:12px;color:#CBD5E1;">{m.get("body","")}</div></div>', unsafe_allow_html=True)

if current_tab == "🏆 LEADERBOARD":
    st.subheader("🏆 SEASON SCORE LEADERBOARD")
    st.caption("Live standings across all registered managers ranked by total Season Points.")

    all_rows = sb_select("players_save") or []
    standings = []
    for r in all_rows:
        uname = str(r.get("username", "")).strip()
        if not uname:
            continue
        c_json = r.get("cards_json") or {}
        if isinstance(c_json, str):
            try:
                c_json = json.loads(c_json)
            except Exception:
                c_json = {}
        club = str(c_json.get("club_name", "Arsenal")).split(" (")[0]
        season_pts = round(float(c_json.get("total_pts", 0.0)), 1)
        last_mw = round(float(c_json.get("last_mw_score", 0.0)), 1)
        standings.append({"username": uname, "club": club, "season_pts": season_pts, "last_mw": last_mw})

    standings.sort(key=lambda x: (x["season_pts"], x["last_mw"]), reverse=True)
    my_user = st.session_state.get("username", "")

    for rank, mgr in enumerate(standings, start=1):
        is_me = (mgr["username"] == my_user)
        medal = "🥇" if rank == 1 else ("🥈" if rank == 2 else ("🥉" if rank == 3 else f"#{rank}"))
        border_c = "#00FF85" if is_me else ("#FBBF24" if rank == 1 else "rgba(255,255,255,0.12)")
        bg_c = "linear-gradient(90deg, rgba(0,255,133,0.14) 0%, #111620 100%)" if is_me else "#111620"
        you_tag = " ⭐" if is_me else ""

        row_html = (
            f'<div style="background:{bg_c}; border:1px solid {border_c}; border-radius:10px; '
            f'padding:10px 12px; margin-bottom:6px; display:flex; justify-content:space-between; align-items:center;">'
            f'<div>'
            f'<div style="font-size:14px; font-weight:900; color:#FFFFFF;">{medal} @{mgr["username"]}{you_tag}</div>'
            f'<div style="font-size:11px; color:#94A3B8;">{mgr["club"]} &bull; Last MW: {mgr["last_mw"]:.1f}</div>'
            f'</div>'
            f'<div style="font-size:16px; font-weight:900; color:#FBBF24;">🏆 {mgr["season_pts"]:,.1f}</div>'
            f'</div>'
        )
        st.markdown(row_html, unsafe_allow_html=True)


if current_tab == "👤 PROFILES":
    st.subheader("👤 MANAGER PROFILES")
    all_profiles = sb_select("players_save") or []
    usernames = sorted([str(r.get("username", "")) for r in all_profiles if r.get("username")])

    if usernames:
        my_u = st.session_state.get("username", usernames[0])
        picked_user = st.selectbox(
            "Select Manager",
            options=usernames,
            index=usernames.index(my_u) if my_u in usernames else 0,
            key="mob_prof_sel",
        )
        prof_row = next((r for r in all_profiles if str(r.get("username")) == picked_user), {})
        c_json = prof_row.get("cards_json") or {}
        if isinstance(c_json, str):
            try:
                c_json = json.loads(c_json)
            except Exception:
                c_json = {}

        p_club = str(c_json.get("club_name", "Arsenal")).split(" (")[0]
        p_pts = float(c_json.get("total_pts", 0.0))
        p_cards = c_json.get("owned_cards", [])

        hdr_html = (
            f'<div style="background:#131823; border:1px solid #38BDF8; border-radius:12px; padding:12px 14px; margin-bottom:12px; '
            f'display:flex; justify-content:space-between; align-items:center;">'
            f'<div>'
            f'<div style="font-size:17px; font-weight:900; color:#FFFFFF;">@{picked_user}</div>'
            f'<div style="font-size:11px; color:#94A3B8;">{p_club} &bull; 🃏 {len(p_cards)} Cards</div>'
            f'</div>'
            f'<div style="font-size:18px; font-weight:900; color:#FBBF24;">🏆 {p_pts:,.1f}</div>'
            f'</div>'
        )
        st.markdown(hdr_html, unsafe_allow_html=True)

        rarity_rank = {"Common": 1, "Uncommon": 2, "Rare": 3, "Epic": 4, "TOTW": 5, "UCL": 6, "TOTS": 7, "UNIQUE": 8}
        best_cards = sorted(
            p_cards,
            key=lambda c: (rarity_rank.get(c.get("variant", "Common"), 1), int(c.get("level", 1)), int(c.get("xp", 0))),
            reverse=True,
        )[:5]

        st.markdown("**🌟 Top 5 Showcase Cards**")
        for row_i in range(0, len(best_cards), 2):
            pair = best_cards[row_i : row_i + 2]
            cols = st.columns(2, gap="small")
            for c_i, sc in enumerate(pair):
                with cols[c_i]:
                    render_collectible_card(sc, locked=False, clickable_uid=None, compact=True)

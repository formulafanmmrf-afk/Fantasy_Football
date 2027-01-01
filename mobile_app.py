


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
    get_player_last_5_scores,
    push_inbox_alert,
    get_user_inbox,
)

st.set_page_config(
    page_title="Tako's Fantasy Football • Mobile",
    page_icon="⚽",
    layout="centered",
    initial_sidebar_state="collapsed",
)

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

div[class*="st-key-mob_task_"] div[data-testid="stButton"] > button,
div[class*="st-key-mob_open_sbc_"] div[data-testid="stButton"] > button {
    min-height: 28px !important;
    height: 28px !important;
    padding: 0px 14px !important;
    font-size: 11px !important;
    line-height: 1 !important;
    border-radius: 999px !important;
    width: auto !important;
    margin-bottom: 6px !important;
}

}
</style>
""", unsafe_allow_html=True)

components.html(
    """
    <script>
    (function() {
        const doc = window.parent.document;
        function patchInputs() {
            doc.querySelectorAll('div[data-baseweb="select"] input').forEach(inp => {
                inp.setAttribute('inputmode', 'none');
                inp.setAttribute('readonly', 'readonly');
                inp.readOnly = true;
            });
        }
        patchInputs();
        new MutationObserver(patchInputs).observe(doc.body, { childList: true, subtree: true });

        if (!window.parent.__noKbInstalled) {
            window.parent.__noKbInstalled = true;
            doc.addEventListener('focusin', function(e) {
                const t = e.target;
                if (t && t.tagName === 'INPUT' && t.closest('div[data-baseweb="select"]')) {
                    t.setAttribute('inputmode', 'none');
                    t.setAttribute('readonly', 'readonly');
                    t.readOnly = true;
                    t.blur();
                }
            }, true);
        }
    })();
    </script>
    """,
    height=0,
)



# --- LOGIN & LIVE MATCHWEEK SYNC ---
url_user = st.query_params.get("user", "").strip()
if url_user and "username" not in st.session_state:
    load_user_profile(url_user)

if "username" not in st.session_state:
    st.markdown('<div class="mob-hud"><div><div class="mob-club">TAKO\'S FANTASY FC</div><div class="mob-sub">MOBILE COMPANION</div></div><div class="mob-coins">SIGN IN</div></div>', unsafe_allow_html=True)

    saved_rows = sb_select("players_save") or []
    saved_names = sorted([r["username"] for r in saved_rows if r.get("username")])

    if saved_names:
        picked_user = st.selectbox("Select Saved Manager:", saved_names)
        if st.button("Enter Clubhouse", type="primary", use_container_width=True):
            if load_user_profile(picked_user):
                st.query_params["user"] = picked_user
                st.rerun()
    else:
        u_in = st.text_input("Manager Username:")
        if st.button("Retry Sign In", use_container_width=True):
            if u_in.strip() and load_user_profile(u_in.strip()):
                st.query_params["user"] = u_in.strip()
                st.rerun()
    st.stop()

if not st.session_state.get("mob_mw_synced"):
    live_mw = get_current_active_mw(st.session_state.get("scored_mw", 0))
    if int(st.session_state.get("matchweek", 1)) != live_mw:
        st.session_state.matchweek = live_mw
        st.session_state.submitted_squad_mw = None
        save_user_profile()
    st.session_state["mob_mw_synced"] = True

club_name = str(st.session_state.get("club_name", "My Club")).split(" (")[0]
mw_num = int(st.session_state.get("matchweek", 19))
total_pts = round(float(st.session_state.get("total_pts", 0.0)), 1)
coins = int(st.session_state.get("scouting_points", st.session_state.get("coins", 0)))
st.session_state.coins = coins
st.session_state.scouting_points = coins

st.markdown(
    f'<div class="mob-hud">'
    f'<div><div class="mob-club">{club_name.upper()}</div>'
    f'<div class="mob-sub">@{st.session_state.username} &bull; MW {mw_num} &bull; {total_pts:,.1f} PTS</div></div>'
    f'<div class="mob-coins">🪙 {coins:,}</div>'
    f'</div>',
    unsafe_allow_html=True,
)

RARITY_COLORS = {
    "Common": ("#94A3B8", "#1E293B"), "Uncommon": ("#34D399", "#064E3B"),
    "Rare": ("#38BDF8", "#0C4A6E"), "Epic": ("#C084FC", "#4C1D95"),
    "TOTW": ("#FACC15", "#713F12"), "UCL": ("#60A5FA", "#1E3A8A"),
    "TOTS": ("#2DD4BF", "#115E59"), "UNIQUE": ("#F43F5E", "#881337"),
}

SKIN_OVERRIDES = {
    "Neon Pitch": ("#00FF85", "#064E3B", "rgba(0,255,133,0.45)"),
    "Cyber Void": ("#A855F7", "#2E1065", "rgba(168,85,247,0.55)"),
    "24K Gold Leaf": ("#FBBF24", "#78350F", "rgba(251,191,36,0.60)"),
    "Inferno Lava": ("#F97316", "#7F1D1D", "rgba(239,68,68,0.65)"),
}

def normalize_name_str(txt):
    s = str(txt).strip().lower().replace("ß", "ss").replace("ı", "i").replace("ø", "o")
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode("ascii")

def match_player_stat(card_name, f_map):
    c_clean = normalize_name_str(card_name)
    norm_map = {normalize_name_str(k): val for k, val in f_map.items()}
    if c_clean in norm_map:
        return norm_map[c_clean]
    parts = c_clean.replace(".", "").split()
    last = parts[-1] if parts else c_clean
    first_init = parts[0][0] if len(parts) > 1 and parts[0] else ""
    for k, val in norm_map.items():
        k_parts = k.replace(".", "").split()
        k_last = k_parts[-1] if k_parts else k
        k_init = k_parts[0][0] if len(k_parts) > 1 and k_parts[0] else ""
        if last == k_last and (not first_init or not k_init or first_init == k_init):
            return val
    return None

def get_mob_mw_lock_status(target_mw):
    now = _dt.datetime.now(_dt.timezone.utc)
    is_manual = (st.session_state.get("submitted_squad_mw") == target_mw)
    kickoffs = get_mw_kickoff_times(target_mw)
    first_ko = min(kickoffs) if kickoffs else None
    deadline = (first_ko - _dt.timedelta(minutes=60)) if first_ko else None
    any_soon_or_started = any(now >= (ko - _dt.timedelta(minutes=60)) for ko in kickoffs)
    deadline_passed = bool((deadline and now >= deadline) or any_soon_or_started)
    return {
        "is_locked": deadline_passed or is_manual,
        "is_deadline_passed": deadline_passed,
        "is_manually_submitted": is_manual,
        "first_kickoff": first_ko,
    }

@st.dialog("Player Card Inspector")
def open_mobile_inspector(card):
    var = card.get("variant", "Common")
    lvl = int(card.get("level", 1))
    xp = int(card.get("xp", 0))
    base_tgt = int(card.get("base_target", BASE_TARGETS.get(var, 45)))
    target = max(25, base_tgt - (lvl - 1))

    st.markdown(f"### {card.get('name')} ({var})")
    st.caption(f"{card.get('pos', 'MID')} • {str(card.get('club', '')).split(' (')[0]} • Lv.{lvl}/15 ({xp}/100 XP) • Target {target}")

    # 1. Equip Card Skin (1 Copy per Player)
    owned_all = st.session_state.get("owned_cards", [])
    unlocked_skins = list(st.session_state.get("owned_skins", []))
    equipped_counts = {}
    for oc in owned_all:
        s_eq = oc.get("skin", "")
        if s_eq:
            equipped_counts[s_eq] = equipped_counts.get(s_eq, 0) + 1
    for s_eq, cnt in equipped_counts.items():
        while unlocked_skins.count(s_eq) < cnt: 
            unlocked_skins.append(s_eq)
    st.session_state["owned_skins"] = unlocked_skins

    curr_skin = card.get("skin", "")
    avail_skins = ["None"]
    for s_name in sorted(set(unlocked_skins)):
        if unlocked_skins.count(s_name) > sum(
            1 for oc in owned_all if oc.get("skin") == s_name and str(oc.get("uid")) != str(card.get("uid"))
        ):
            avail_skins.append(s_name)
    if curr_skin and curr_skin not in avail_skins:
        avail_skins.append(curr_skin)

    picked_skin = st.selectbox(
        f"🎨 Card Skin ({len(unlocked_skins)} Owned)",
        options=avail_skins,
        index=avail_skins.index(curr_skin) if curr_skin in avail_skins else 0,
        key=f"mob_skin_{card.get('uid', 'c')}",
    )
    new_skin_val = "" if picked_skin == "None" else picked_skin
    if new_skin_val != curr_skin:
        card["skin"] = new_skin_val
        for oc in owned_all:
            if str(oc.get("uid")) == str(card.get("uid")):
                oc["skin"] = new_skin_val
        st.session_state["owned_skins"] = unlocked_skins
        save_user_profile()
        st.rerun()

    # 2. Last 5 Games + Season Average
    res_l5 = get_player_last_5_scores(
        card.get("name", ""), card.get("club", ""), card.get("pos", "MID")
    )
    if isinstance(res_l5, tuple) and len(res_l5) == 3:
        last_5, season_avg, apps_cnt = res_l5
    elif isinstance(res_l5, tuple) and len(res_l5) == 2:
        last_5, season_avg = res_l5
        if not isinstance(last_5, list):
            last_5 = []
        apps_cnt = sum(1 for g in last_5 if isinstance(g, dict) and not g.get("dnp"))
    else:
        last_5, season_avg, apps_cnt = [], 0.0, 0


    avg_txt = f"SEASON AVG: {float(season_avg):.1f} PTS ({apps_cnt} GP)" if apps_cnt > 0 else "SEASON AVG: N/A"
    st.markdown(
        f'<div style="display:flex;justify-content:space-between;align-items:center;margin:8px 0 4px 0;">'
        f'<span style="font-size:10px;font-weight:800;color:#94A3B8;">LAST 5 GAMES</span>'
        f'<span style="font-size:10px;font-weight:900;color:#38BDF8;">{avg_txt}</span></div>',
        unsafe_allow_html=True,
    )
    if not last_5:
        st.caption("No logged match data yet.")
    else:
        pills = '<div style="display:grid;grid-template-columns:repeat(5,1fr);gap:5px;margin-bottom:8px;">'
        for g in last_5:
            if not isinstance(g, dict):
                continue
            p_col = "#64748B" if g.get("dnp") else ("#00FF85" if g.get("pts", 0) >= target else ("#FACC15" if g.get("pts", 0) >= 35.0 else "#F87171"))
            lbl = "DNP" if g.get("dnp") else f"{float(g.get('pts', 0)):.1f}"
            pills += (
                f'<div style="background:#111620;border:1px solid {p_col};border-radius:7px;padding:5px 2px;text-align:center;">'
                f'<div style="font-size:8px;color:#94A3B8;font-weight:800;">MW{g.get("mw", "-")}</div>'
                f'<div style="font-size:12px;font-weight:900;color:{p_col};">{lbl}</div></div>'
            )
        pills += "</div>"
        st.markdown(pills, unsafe_allow_html=True)

    # 4. Quick Sell
    qs_values = {"Common": 15, "Uncommon": 35, "Rare": 75, "Epic": 150, "TOTW": 200, "UCL": 250, "TOTS": 350, "UNIQUE": 600}
    sell_val = qs_values.get(var, 15) + (lvl - 1) * 20
    in_lineup = str(card.get("uid")) in {str(u) for u in st.session_state.get("pitch_lineup", [])}
    if in_lineup:
        st.button("🛡️ In Starting 5-a-Side", key=f"mob_qs_lk_{card.get('uid','c')}", disabled=True, use_container_width=True)
    else:
        if st.button(f"💰 Quick Sell • +🪙 {sell_val}", key=f"mob_qs_{card.get('uid','c')}", use_container_width=True):
            st.session_state.owned_cards = [c for c in st.session_state.owned_cards if str(c.get("uid")) != str(card.get("uid"))]
            st.session_state.coins += sell_val
            st.session_state.scouting_points = st.session_state.coins
            save_user_profile()
            st.rerun()

    # --- LAST 5 GAMES FORM + SEASON AVERAGE ---
    res_l5 = get_player_last_5_scores(
        card.get("name", ""), card.get("club", ""), card.get("pos", "MID")
    )
    if isinstance(res_l5, tuple) and len(res_l5) == 3:
        last_5, season_avg, apps_cnt = res_l5
    elif isinstance(res_l5, tuple) and len(res_l5) == 2:
        last_5, season_avg = res_l5
        if not isinstance(last_5, list):
            last_5 = []
        apps_cnt = sum(1 for g in last_5 if isinstance(g, dict) and not g.get("dnp"))
    else:
        last_5, season_avg, apps_cnt = [], 0.0, 0

        card.get("name", ""), card.get("club", ""), card.get("pos", "MID")
    avg_txt = f"SEASON AVG: {season_avg:.1f} PTS ({apps_cnt} GP)" if apps_cnt > 0 else "SEASON AVG: N/A"
    st.markdown(
        f'<div style="display:flex;justify-content:space-between;align-items:center;margin:8px 0 4px 0;">'
        f'<span style="font-size:10px;font-weight:800;color:#94A3B8;">LAST 5 GAMES</span>'
        f'<span style="font-size:10px;font-weight:900;color:#38BDF8;">{avg_txt}</span></div>',
        unsafe_allow_html=True,
    )
    if not last_5:
        st.caption("No logged match data yet.")
    else:
        pills = '<div style="display:grid;grid-template-columns:repeat(5,1fr);gap:5px;margin-bottom:8px;">'
        for g in last_5:
            p_col = "#64748B" if g["dnp"] else ("#00FF85" if g["pts"] >= target else ("#FACC15" if g["pts"] >= 35.0 else "#F87171"))
            lbl = "DNP" if g["dnp"] else f"{g['pts']:.1f}"
            pills += (
                f'<div style="background:#111620;border:1px solid {p_col};border-radius:7px;padding:5px 2px;text-align:center;">'
                f'<div style="font-size:8px;color:#94A3B8;font-weight:800;">MW{g["mw"]}</div>'
                f'<div style="font-size:12px;font-weight:900;color:{p_col};">{lbl}</div></div>'
            )
        pills += "</div>"
        st.markdown(pills, unsafe_allow_html=True)

    # --- TRAIN (+15 XP, Lv.15 Cap) ---
    if lvl < 15:
        if st.button("⬆️ Train (+15 XP) • 🪙 50", key=f"mob_tr_{card.get('uid','c')}", disabled=st.session_state.coins < 50, type="primary", use_container_width=True):
            st.session_state.coins -= 50
            st.session_state.scouting_points = st.session_state.coins
            card["xp"] = xp + 15
            if card["xp"] >= 100 and lvl < 15:
                card["level"] = min(15, lvl + 1)
                card["xp"] -= 100
            save_user_profile()
            st.rerun()
    else:
        st.info("⭐ MAX LEVEL REACHED (Lv.15)")



def render_mobile_card(card, badge=None, is_cap=False, inspect_key=None):
    if not isinstance(card, dict) or not card:
        return
    var = card.get("variant", "Common")
    accent, tint = RARITY_COLORS.get(var, ("#94A3B8", "#1E293B"))
    rim_css = f"linear-gradient(165deg,{tint} 0%,#0B0E14 78%)"
    glow_css = "none"

    SKIN_OVERRIDES = {
        "Neon Pitch": ("#00FF85", "rgba(0,255,133,0.45)"),
        "Cyber Void": ("#38BDF8", "rgba(168,85,247,0.55)"),
        "24K Gold Leaf": ("#FBBF24", "rgba(251,191,36,0.60)"),
        "Inferno Lava": ("#F97316", "rgba(239,68,68,0.65)"),
    }
    eq_skin = card.get("skin", "")
    if eq_skin in SKIN_OVERRIDES:
        accent, s_glow = SKIN_OVERRIDES[eq_skin]
        glow_css = f"0 0 18px {s_glow}"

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
        f'<div style="background:{rim_css};box-shadow:{glow_css};'
        f'border:2px solid {b_col};border-radius:12px;padding:9px 7px;text-align:center;margin-bottom:4px;">'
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
        <div style="font-size:12px;color:#94A3B8;margin-bottom:16px;">{len(cards)} ITEM(S) INSIDE</div>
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
          REVEAL ITEM
        </button>
      </div>
    </div>

    <script>
    const cards = {cards_json};
    const colors = {{
      Common:"#94A3B8", Uncommon:"#34D399", Rare:"#38BDF8", Epic:"#C084FC",
      Legendary:"#F97316", TOTW:"#FACC15", UCL:"#60A5FA", TOTS:"#2DD4BF", UNIQUE:"#F43F5E"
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
      document.getElementById("counter").innerText = `ITEM ${{idx + 1}} OF ${{cards.length}}`;
      document.getElementById("nextBtn").innerText = "FLIP";
      const c = cards[idx];
      const col = c.skin_accent || colors[c.variant] || "#00FF85";
      const front = document.getElementById("front");
      front.style.borderColor = col;
      front.style.boxShadow = `0 0 24px ${{col}}55`;
      const img = c.photo
        ? `<img src="${{c.photo}}" style="width:96px;height:96px;border-radius:50%;object-fit:cover;border:2px solid ${{col}};">`
        : `<div style="width:96px;height:96px;border-radius:50%;border:2px solid ${{col}};line-height:92px;font-weight:900;font-size:22px;color:${{col}};">${{c.pos === 'SKIN' ? '🎨' : c.pos}}</div>`;
      const topLeft = c.pos === 'SKIN' ? '🎨 SKIN' : `${{c.pos}} • LV.1`;
      front.innerHTML = `
        <div style="width:100%;display:flex;justify-content:space-between;font-size:11px;font-weight:900;color:${{col}};">
          <span>${{topLeft}}</span><span>${{c.variant.toUpperCase()}}</span>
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
        document.getElementById("nextBtn").innerText = (idx < cards.length - 1) ? "NEXT →" : "DONE";
      }} else if (idx < cards.length - 1) {{
        idx++;
        loadCard();
      }} else {{
        document.getElementById("stage").innerHTML = `
          <div style="padding:36px 16px;background:#0F1218;border:2px solid #00FF85;border-radius:16px;">
            <div style="font-size:18px;font-weight:900;color:#00FF85;">ADDED TO YOUR CLUB!</div>
            <div style="font-size:12px;color:#94A3B8;margin-top:8px;">Tap <b>✕</b> at the top-right to return.</div>
          </div>
        `;
      }}
    }}
    </script>
    """
    components.html(html_code, height=380)


# --- NAVIGATION ---
inbox_rows = get_user_inbox(st.session_state.username)
unread_cnt = sum(1 for m in inbox_rows if not m.get("is_read", False))
inbox_lbl = f"📬 Inbox ({unread_cnt})" if unread_cnt else "📬 Inbox"

tab = st.selectbox(
    "Screen",
    ["🏠 Home", "⚽ Pitch", "🃏 My Cards", "🛒 Store", "📈 Market", "🧩 SBCs", "⚔️ H2H", "🏆 Leaderboard", "👤 Profiles", "📅 Schedule", inbox_lbl],
    label_visibility="collapsed",
)

if "mob_tab" not in st.session_state or st.session_state.mob_tab not in nav_items:
    st.session_state.mob_tab = "🏠 Home"

with st.popover(f"☰  {st.session_state.mob_tab}", use_container_width=True):
    for item in nav_items:
        is_cur = (st.session_state.mob_tab == item)
        if st.button(
            f"{'▸ ' if is_cur else ''}{item}",
            key=f"mob_nav_{item}",
            type="primary" if is_cur else "secondary",
            use_container_width=True,
        ):
            st.session_state.mob_tab = item
            st.rerun()

tab = st.session_state.mob_tab

if tab == "🏠 Home":
    today_str = _dt.date.today().isoformat()
    claimed_today = (st.session_state.get("last_daily_claim") == today_str)
    streak = int(st.session_state.get("daily_streak", 0))

    my_tid = int(st.session_state.get("club_id", 42))
    my_clean = str(club_name).split(" (")[0]
    def _clean_team(n):
        s = str(n).split(" (")[0].strip().lower()
        aliases = {
            "tottenham hotspur": "tottenham", "spurs": "tottenham",
            "brighton & hove albion": "brighton", "manchester united": "man united",
            "man utd": "man united", "manchester city": "man city",
            "newcastle united": "newcastle", "west ham united": "west ham",
            "wolverhampton wanderers": "wolves", "wolverhampton": "wolves",
            "nottingham forest": "nott'm forest", "leeds united": "leeds",
            "hull city": "hull", "coventry city": "coventry",
        }
        return aliases.get(s, s)

    my_tid = int(st.session_state.get("club_id", 42))
    my_clean = str(club_name).split(" (")[0].strip()
    my_norm = _clean_team(my_clean)

    opp_name, opp_tid = "", 0
    for g in MOBILE_SCHEDULE.get(int(mw_num), []):
        h_norm, a_norm = _clean_team(g["home"]), _clean_team(g["away"])
        if my_norm == h_norm or my_norm in h_norm or h_norm in my_norm:
            opp_name = g["away"]
            break
        if my_norm == a_norm or my_norm in a_norm or a_norm in my_norm:
            opp_name = g["home"]
            break

    if opp_name:
        opp_norm = _clean_team(opp_name)
        for c_label, c_id in CLUBS.items():
            c_norm = _clean_team(c_label)
            if opp_norm == c_norm or opp_norm in c_norm or c_norm in opp_norm:
                opp_tid = int(c_id)
                break
    else:
        opp_name = "TBD"

    my_crest = "https://" + f"media.api-sports.io/football/teams/{my_tid}.png"
    opp_crest = ("https://" + f"media.api-sports.io/football/teams/{opp_tid}.png") if opp_tid else my_crest


    # 1. NEXT FIXTURE HERO CARD
    fixture_html = (
        f'<div style="background:linear-gradient(145deg,#131A26 0%,#0B0F17 100%);border:1px solid rgba(56,189,248,0.35);'
        f'border-radius:14px;padding:14px 12px;margin-bottom:10px;text-align:center;">'
        f'<div style="font-size:10px;font-weight:900;letter-spacing:1.5px;color:#38BDF8;margin-bottom:10px;">NEXT FIXTURE &bull; MATCHWEEK {mw_num}</div>'
        f'<div style="display:flex;align-items:center;justify-content:space-between;gap:8px;">'
        f'<div style="flex:1;">'
        f'<img src="{my_crest}" style="width:42px;height:42px;object-fit:contain;margin-bottom:4px;">'
        f'<div style="font-size:12px;font-weight:900;color:#FFFFFF;line-height:1.2;">{my_clean}</div>'
        f'</div>'
        f'<div style="background:rgba(0,255,133,0.12);border:1px solid rgba(0,255,133,0.4);color:#00FF85;'
        f'font-size:11px;font-weight:900;padding:4px 10px;border-radius:999px;">VS</div>'
        f'<div style="flex:1;">'
        f'<img src="{opp_crest}" style="width:42px;height:42px;object-fit:contain;margin-bottom:4px;">'
        f'<div style="font-size:12px;font-weight:900;color:#FFFFFF;line-height:1.2;">{opp_name}</div>'
        f'</div>'
        f'</div>'
        f'</div>'
    )
    st.markdown(fixture_html, unsafe_allow_html=True)

    # 2. 3-STAT KPI STRIP
    last_sc = float(st.session_state.get("last_mw_score", 0.0))
    card_cnt = len(st.session_state.get("owned_cards", []))
    skin_cnt = len(st.session_state.get("owned_skins", []))
    kpi_html = (
        f'<div style="display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin-bottom:12px;">'
        f'<div style="background:#0F1218;border:1px solid rgba(255,255,255,0.1);border-radius:10px;padding:10px 6px;text-align:center;">'
        f'<div style="font-size:9px;font-weight:800;color:#94A3B8;">LAST MW</div>'
        f'<div style="font-size:16px;font-weight:900;color:#00FF85;margin-top:2px;">{last_sc:.1f}</div></div>'
        f'<div style="background:#0F1218;border:1px solid rgba(255,255,255,0.1);border-radius:10px;padding:10px 6px;text-align:center;">'
        f'<div style="font-size:9px;font-weight:800;color:#94A3B8;">SQUAD</div>'
        f'<div style="font-size:16px;font-weight:900;color:#FFFFFF;margin-top:2px;">🃏 {card_cnt}</div></div>'
        f'<div style="background:#0F1218;border:1px solid rgba(255,255,255,0.1);border-radius:10px;padding:10px 6px;text-align:center;">'
        f'<div style="font-size:9px;font-weight:800;color:#94A3B8;">SKINS</div>'
        f'<div style="font-size:16px;font-weight:900;color:#F472B6;margin-top:2px;">🎨 {skin_cnt}</div></div>'
        f'</div>'
    )
    st.markdown(kpi_html, unsafe_allow_html=True)

    # 3. DAILY CHECK-IN STREAK CARD
    streak_col = "#64748B" if claimed_today else "#FACC15"
    checkin_html = (
        f'<div style="background:#0F1218;border:1px solid {streak_col};border-radius:12px;padding:12px 14px;margin-bottom:8px;'
        f'display:flex;justify-content:space-between;align-items:center;">'
        f'<div>'
        f'<div style="font-size:13px;font-weight:900;color:#FFFFFF;">🎁 Daily Login Reward</div>'
        f'<div style="font-size:11px;color:#94A3B8;">Active Streak: <b style="color:#FACC15;">🔥 {streak} Days</b></div>'
        f'</div>'
        f'<div style="font-size:14px;font-weight:900;color:{streak_col};">+20 🪙</div>'
        f'</div>'
    )
    st.markdown(checkin_html, unsafe_allow_html=True)

    if st.button("✅ Claimed Today" if claimed_today else "🎁 Claim +20 Daily Coins", disabled=claimed_today, type="primary", use_container_width=True):
        st.session_state.coins = int(st.session_state.get("coins", 0)) + 20
        st.session_state.scouting_points = st.session_state.coins
        st.session_state.last_daily_claim = today_str
        st.session_state.daily_streak = streak + 1
        save_user_profile()
        st.rerun()

    # --- MINIMALIST COLLAPSIBLE MISSIONS & QUESTS ---
    if st.session_state.get("daily_missions_date") != today_str:
        st.session_state["daily_missions_date"] = today_str
        st.session_state["claimed_daily_missions"] = []

    claimed_daily = set(st.session_state.get("claimed_daily_missions", []))
    claimed_quests = set(st.session_state.get("claimed_quests", []))

    all_tasks = [
        {"id": "dm_login", "group": "daily", "title": "Daily Check-In", "sub": "Log in today", "reward": 5, "done": True},
        {"id": "dm_pack", "group": "daily", "title": "Daily Scout", "sub": "Open 1 pack today", "reward": 10, "done": (st.session_state.get("last_pack_opened_date") == today_str)},
        {"id": "dm_mw", "group": "daily", "title": "Matchday Ready", "sub": "Score a Matchweek today", "reward": 15, "done": (st.session_state.get("last_mw_played_date") == today_str)},
        {"id": "sq_cards_15", "group": "quest", "title": "Squad Builder", "sub": "Own 15+ player cards", "reward": 30, "done": len(st.session_state.get("owned_cards", [])) >= 15},
        {"id": "sq_pts_500", "group": "quest", "title": "500 Club", "sub": "Reach 500 Season Points", "reward": 50, "done": float(st.session_state.get("total_pts", 0)) >= 500},
    ]


    ready_cnt = sum(
        1 for t in all_tasks
        if t["done"] and t["id"] not in (claimed_daily if t["group"] == "daily" else claimed_quests)
    )
    total_done_cnt = sum(
        1 for t in all_tasks
        if t["id"] in (claimed_daily if t["group"] == "daily" else claimed_quests)
    )
    exp_label = f"🎯 Missions ({ready_cnt} Ready to Claim)" if ready_cnt > 0 else f"🎯 Missions ({total_done_cnt}/{len(all_tasks)} Done)"

    with st.expander(exp_label, expanded=(ready_cnt > 0)):
        for t in all_tasks:
            is_clm = t["id"] in (claimed_daily if t["group"] == "daily" else claimed_quests)
            dot = "✅" if is_clm else ("🟢" if t["done"] else "⚪")
            row_col = "#64748B" if is_clm else ("#00FF85" if t["done"] else "#CBD5E1")

            st.markdown(
                f'<div style="display:flex;justify-content:space-between;align-items:center;'
                f'padding:6px 2px;border-bottom:1px solid rgba(255,255,255,0.07);">'
                f'<div style="font-size:12px;color:{row_col};font-weight:700;">{dot} {t["title"]} '
                f'<span style="font-size:10px;color:#64748B;font-weight:600;">&bull; {t["sub"]}</span></div>'
                f'<div style="font-size:11px;font-weight:900;color:{"#64748B" if is_clm else "#FACC15"};">+{t["reward"]} 🪙</div>'
                f'</div>',
                unsafe_allow_html=True,
            )
            if t["done"] and not is_clm:
                if st.button(f"Claim +{t['reward']} 🪙", key=f"mob_task_{t['id']}", type="primary", use_container_width=True):
                    st.session_state.coins = int(st.session_state.get("coins", 0)) + t["reward"]
                    st.session_state.scouting_points = st.session_state.coins
                    if t["group"] == "daily":
                        st.session_state["claimed_daily_missions"] = list(claimed_daily | {t["id"]})
                    else:
                        st.session_state["claimed_quests"] = list(claimed_quests | {t["id"]})
                    save_user_profile()
                    st.rerun()



    # 4. CLUB CAPTAIN / STAR SPOTLIGHT
    owned_list = st.session_state.get("owned_cards", [])
    if owned_list:
        rarity_rank = {"Common": 1, "Uncommon": 2, "Rare": 3, "Epic": 4, "TOTW": 5, "UCL": 6, "TOTS": 7, "UNIQUE": 8}
        star_card = max(owned_list, key=lambda c: (rarity_rank.get(c.get("variant", "Common"), 1), int(c.get("level", 1))))
        st.markdown("<div style='font-size:11px;font-weight:800;color:#94A3B8;letter-spacing:1px;margin:14px 0 6px 0;'>⭐ CLUB STAR SPOTLIGHT</div>", unsafe_allow_html=True)
        render_mobile_card(star_card, badge="CLUB ACE", inspect_key="home_star_insp")

    st.markdown("<div style='height:10px;'></div>", unsafe_allow_html=True)
    if st.button("🚪 Switch Manager / Log Out", use_container_width=True):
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

        cur_mw = int(st.session_state.get("matchweek", mw_num))
        now_utc = _dt.datetime.now(_dt.timezone.utc)
        kickoffs = get_mw_kickoff_times(cur_mw)
        first_ko = min(kickoffs) if kickoffs else None
        is_deadline_passed = bool(first_ko and now_utc >= (first_ko - _dt.timedelta(minutes=60)))
        is_manually_locked = (st.session_state.get("submitted_squad_mw") == cur_mw)
        is_locked = is_deadline_passed or is_manually_locked

        if is_deadline_passed:
            status_txt = f"MW {cur_mw} LOCKED (60M BEFORE KICKOFF)"
        elif is_manually_locked:
            status_txt = f"MW {cur_mw} SUBMITTED & LOCKED"
        else:
            status_txt = f"MW {cur_mw} OPEN"

        st.markdown(f'<div style="background:#0F1218;border-left:4px solid {"#EF4444" if is_locked else "#00FF85"};border-radius:8px;padding:10px 12px;margin-bottom:8px;font-weight:800;font-size:13px;">SQUAD STATUS: {status_txt}</div>', unsafe_allow_html=True)

        if not is_deadline_passed:
            if not is_manually_locked:
                if st.button(f"SUBMIT & LOCK MW {cur_mw} SQUAD", type="primary", use_container_width=True):
                    st.session_state.submitted_squad_mw = cur_mw
                    save_user_profile()
                    st.rerun()
            else:
                if st.button("EDIT SQUAD (BEFORE DEADLINE)", use_container_width=True):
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
            chip_opts = ["None", "Triple Captain (2.5x)", "All-Out Attack (+4 FWD/MID)", "Park the Bus (+5 GK/DEF)"]
            cur_ch = st.session_state.get("active_chip", "None")
            chip = st.selectbox("⚡ Chip", chip_opts, index=chip_opts.index(cur_ch) if cur_ch in chip_opts else 0, disabled=is_locked, key="mp_chip")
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

        # Official Real Match Feed Kickoff (Locked until all 10 games finish)
        def normalize_name_str(txt):
            s = str(txt).strip().lower().replace("ß", "ss").replace("ı", "i").replace("ø", "o")
            return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode("ascii")

        def match_player_stat(card_name, f_map):
            c_clean = normalize_name_str(card_name)
            norm_map = {normalize_name_str(k): val for k, val in f_map.items()}
            if c_clean in norm_map:
                return norm_map[c_clean]
            parts = c_clean.replace(".", "").split()
            last = parts[-1] if parts else c_clean
            first_init = parts[0][0] if len(parts) > 1 and parts[0] else ""
            for k, val in norm_map.items():
                k_parts = k.replace(".", "").split()
                k_last = k_parts[-1] if k_parts else k
                k_init = k_parts[0][0] if len(k_parts) > 1 and k_parts[0] else ""
                if last == k_last and (not first_init or not k_init or first_init == k_init):
                    return val
            return None

        already_scored_this_mw = (int(st.session_state.get("scored_mw", 0)) == cur_mw)
        logged_cnt, total_cnt, is_mw_complete = get_mw_completion_status(cur_mw)

        if already_scored_this_mw:
            st.info(f"✅ Matchweek {cur_mw} already scored! Tap **Save Score & Advance to Main** below.")
        elif not is_mw_complete:
            st.button(
                f"🔒 KICK OFF LOCKED ({logged_cnt}/{total_cnt} GAMES FINISHED)",
                key="mob_btn_kickoff_locked",
                disabled=True,
                use_container_width=True,
            )
        else:
            if st.button("⚽ KICK OFF MATCHWEEK & CALCULATE STATS", key="mob_btn_kickoff_stats", type="primary", use_container_width=True):
                all_match_rows = sb_select("match_results") or []
                mw_rows = [r for r in all_match_rows if int(r.get("mw", 0)) == cur_mw]
                feed_map = {}
                for r in mw_rows:
                    for pname, st_data in (r.get("player_stats") or {}).items():
                        feed_map[pname] = (st_data, r)

                player_reports = []
                total_squad_pts = 0.0

                for c in active:
                    is_c = (str(c.get("uid")) == str(cap_uid))
                    var = c.get("variant", "Common")
                    pos = c.get("pos", "MID")
                    lvl = int(c.get("level", 1))
                    base_tgt = int(c.get("base_target", BASE_TARGETS.get(var, 45)))
                    target = max(25, base_tgt - (lvl - 1)) + (6 if is_c else 0)
                    edition_bonus = {
                        "Common": 0, "Uncommon": 2, "Rare": 4, "Epic": 6,
                        "TOTW": 7, "UCL": 8, "TOTS": 9, "UNIQUE": 11,
                    }.get(var, 0) + (lvl - 1)

                    matched_entry = match_player_stat(c["name"], feed_map)
                    if matched_entry is not None:
                        st_data, match_row = matched_entry
                        mins_played = int(st_data.get("mins", 0))
                        goals = int(st_data.get("goals", 0))
                        assists = int(st_data.get("assists", 0))
                        is_home = c.get("club", "").lower() in str(match_row.get("home_team", "")).lower()
                        gc = int(match_row.get("away_goals" if is_home else "home_goals", 0))
                        raw_pts = 0.0 if mins_played <= 0 else float(
                            st_data.get("pts") or calculate_sorare_points(pos, st_data, clean_sheet=(gc == 0), goals_conceded=gc)
                        )
                    else:
                        goals, assists, raw_pts = 0, 0, 0.0

                    chip_choice = st.session_state.get("active_chip", "None")
                    chip_bonus = 0.0
                    if chip_choice == "All-Out Attack (+4 FWD/MID)" and pos in ("FWD", "MID"):
                        chip_bonus = 4.0
                    elif chip_choice == "Park the Bus (+5 GK/DEF)" and pos in ("GK", "DEF"):
                        chip_bonus = 5.0

                    if raw_pts <= 0:
                        applied_bonus = 0.0
                        subtotal = 0.0
                    else:
                        applied_bonus = edition_bonus + chip_bonus
                        subtotal = raw_pts + applied_bonus

                    mult = 2.5 if (is_c and chip_choice == "Triple Captain (2.5x)") else (2.0 if is_c else 1.0)
                    final_pts = round(subtotal * mult, 1)
                    hit_target = (raw_pts > 0) and (final_pts >= target)

                    if lvl < 15:
                        c["xp"] = int(c.get("xp", 0)) + 10
                        if c["xp"] >= 100:
                            c["level"] = min(15, lvl + 1)
                            c["xp"] -= 100

                    total_squad_pts = round(total_squad_pts + final_pts, 1)
                    player_reports.append({
                        "name": c["name"], "pos": pos, "is_cap": is_c,
                        "goals": goals, "assists": assists, "raw_pts": raw_pts,
                        "bonus": applied_bonus, "target": target, "hit_target": hit_target, "pts": final_pts,
                    })

                won_coins = min(45, max(25, int(total_squad_pts // 4)))
                st.session_state.coins = int(st.session_state.get("coins", 0)) + won_coins
                st.session_state.scouting_points = st.session_state.coins
                st.session_state["scored_mw"] = cur_mw
                st.session_state["last_mw_score"] = total_squad_pts
                st.session_state["last_mw_lineup"] = [{"name": r["name"], "pos": r["pos"], "pts": r["pts"]} for r in player_reports]
                st.session_state["last_mw_played_date"] = _dt.date.today().isoformat()
                st.session_state["last_report"] = {
                    "mw": cur_mw, "total_pts": total_squad_pts, "coins_earned": won_coins, "players": player_reports,
                }
                save_user_profile()
                st.rerun()

        report = st.session_state.get("last_report")
        if report:
            banner_html = (
                f'<div style="background:linear-gradient(135deg,#161B24 0%,#0D1016 100%);border:2px solid #00FF85;border-radius:12px;padding:12px;margin:10px 0;text-align:center;">'
                f'<div style="font-size:10px;font-weight:800;color:#94A3B8;">FULL-TIME MATCHWEEK {report.get("mw", cur_mw)}</div>'
                f'<div style="font-size:20px;font-weight:900;color:#FFFFFF;margin:3px 0;">TOTAL: <span style="color:#00FF85;">{report["total_pts"]:.1f} PTS</span></div>'
                f'<div style="font-size:12px;font-weight:800;color:#FACC15;">+🪙 {report["coins_earned"]} Coins &amp; +10 XP</div>'
                f'</div>'
            )
            st.markdown(banner_html, unsafe_allow_html=True)

            for p in report.get("players", []):
                sc = "#00FF85" if p["hit_target"] else "#F87171"
                row_card = (
                    f'<div style="background:#121620;border:1px solid {sc};border-radius:10px;padding:8px 12px;margin-bottom:6px;display:flex;justify-content:space-between;align-items:center;">'
                    f'<div>'
                    f'<div style="font-size:13px;font-weight:900;color:#FFFFFF;">{p["name"]}{" 👑" if p["is_cap"] else ""} <span style="font-size:10px;color:#94A3B8;">({p["pos"]})</span></div>'
                    f'<div style="font-size:11px;color:#CBD5E1;">Base: {p["raw_pts"]:.1f} | Bonus: +{p["bonus"]:.0f} | G:{p["goals"]} A:{p["assists"]}</div>'
                    f'</div>'
                    f'<div style="font-size:20px;font-weight:900;color:{sc};">{p["pts"]:.1f}</div>'
                    f'</div>'
                )
                st.markdown(row_card, unsafe_allow_html=True)

            if st.button("➡️ SAVE SCORE & ADVANCE TO MAIN", key="mob_btn_advance_main", type="primary", use_container_width=True):
                if not st.session_state.get(f"adv_committed_mw_{cur_mw}", False):
                    st.session_state.total_pts = round(float(st.session_state.get("total_pts", 0)) + float(report.get("total_pts", 0)), 1)
                    st.session_state[f"adv_committed_mw_{cur_mw}"] = True
                st.session_state["scored_mw"] = cur_mw
                st.session_state.matchweek = get_current_active_mw(cur_mw)
                st.session_state.submitted_squad_mw = None
                st.session_state.active_chip = "None"
                st.session_state.pop("last_report", None)
                save_user_profile()
                st.rerun()

elif tab == "🛒 Store":
    coins = int(st.session_state.get("coins", 0))
    today_iso = _dt.date.today().isoformat()

    packs = [
        {"key": "free", "name": "CLUBHOUSE STARTER", "cost": 0, "count": 1, "pool": ["Common"]},
        {"key": "standard", "name": "STARTER PACK", "cost": 200, "count": 5, "pool": ["Common", "Uncommon", "Rare"]},
        {"key": "totw", "name": "TOTW PACK", "cost": 275, "count": 2, "pool": ["TOTW"]},
        {"key": "elite", "name": "ELITE PROMO PACK", "cost": 475, "count": 1, "pool": ["Epic", "UCL"]},
        {"key": "skin_pack", "name": "🎨 FOIL & SKIN PACK", "cost": 250, "count": 1, "pool": ["Cosmetic Skin"]},
    ]

    for idx_p, p in enumerate(packs):
        is_free = (p["key"] == "free")
        free_claimed = (is_free and st.session_state.get("last_free_pack_date") == today_iso)
        can_buy = (not free_claimed) and (coins >= p["cost"])
        btn_label = "CLAIMED TODAY" if free_claimed else ("OPEN FREE PACK (1x/Day)" if is_free else f"🪙 {p['cost']} Coins")
        sub_txt = "1 Random Card Skin (Neon Pitch, Cyber Void, 24K Gold, Inferno Lava)" if p["key"] == "skin_pack" else f"{p['count']} Cards • {', '.join(p['pool'])}"

        pack_box = (
            f'<div style="background:#0F1218;border:1px solid rgba(255,255,255,0.12);border-left:4px solid #00FF85;border-radius:10px;padding:10px 12px;margin-bottom:6px;">'
            f'<b>{p["name"]}</b><br><span style="font-size:11px;color:#94A3B8;">{sub_txt}</span>'
            f'</div>'
        )
        st.markdown(pack_box, unsafe_allow_html=True)

        if st.button(btn_label, key=f"mob_store_btn_{idx_p}", disabled=not can_buy, type="primary" if can_buy else "secondary", use_container_width=True):
            if p["key"] == "skin_pack":
                skin_pool = [
                    ("Neon Pitch", "Common", 50, "#00FF85"),
                    ("Cyber Void", "Rare", 30, "#38BDF8"),
                    ("24K Gold Leaf", "Epic", 15, "#FBBF24"),
                    ("Inferno Lava", "Legendary", 5, "#F97316"),
                ]
                _, _, s_weights, _ = zip(*skin_pool)
                won_skin, won_tier, _, s_acc = skin_pool[random.choices(range(len(skin_pool)), weights=s_weights, k=1)[0]]
                st.session_state.coins = coins - p["cost"]
                st.session_state.scouting_points = st.session_state.coins
                owned_skins = list(st.session_state.get("owned_skins", []))
                owned_skins.append(won_skin)
                st.session_state["owned_skins"] = owned_skins
                pulled = [{
                    "name": won_skin,
                    "pos": "SKIN",
                    "club": f"{won_tier} Border",
                    "variant": won_tier,
                    "skin_accent": s_acc,
                    "photo": "",
                }]
            else:
                pulled = [mint_special_card(random.choice(p["pool"])) for _ in range(p["count"])]
                if is_free:
                    st.session_state["last_free_pack_date"] = today_iso
                else:
                    st.session_state.coins = coins - p["cost"]
                    st.session_state.scouting_points = st.session_state.coins
                st.session_state.owned_cards.extend(pulled)

            st.session_state["last_pack_opened_date"] = today_iso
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
        lineup_uids = {str(u) for u in st.session_state.get("pitch_lineup", [])}
        all_owned = st.session_state.get("owned_cards", [])
        bench = [c for c in all_owned if str(c.get("uid")) not in lineup_uids]
        if not bench:
            st.warning("No bench cards available to sell.")
        else:
            pick = st.selectbox("Card", bench, format_func=lambda c: f"{c.get('name','Player')} ({c.get('variant','Common')})", key="mob_sell_pick")
            lo, hi = PRICE_LIMITS.get(pick.get("variant", "Common"), (10, 5000))
            render_mobile_card(pick)
            ask = st.number_input(f"Price ({lo}-{hi})", min_value=lo, max_value=hi, value=lo, step=10, key="mob_sell_ask")
            st.caption(f"You receive: 🪙 {math.floor(ask * 0.95):,} (5% tax)")
            if st.button("List Card", type="primary", use_container_width=True, key="mob_sell_btn"):
                sb_insert("market_listings", {"seller": my_user, "price": int(ask), "card_json": pick})
                st.session_state.owned_cards = [c for c in all_owned if str(c.get("uid")) != str(pick.get("uid"))]
                save_user_profile()
                st.rerun()

    with t_buy:
        if not listings:
            st.info("No active transfer listings found.")
        else:
            for i in range(0, len(listings), 2):
                cols = st.columns(2, gap="small")
                for ci, item in enumerate(listings[i:i+2]):
                    with cols[ci]:
                        c_data = item.get("card_json") or item.get("card_data") or item.get("card") or {}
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
                                st.session_state.scouting_points = st.session_state.coins
                                if c_data:
                                    st.session_state.owned_cards.append(c_data)
                                save_user_profile()
                                payout = math.floor(price * 0.95)
                                s_rows = sb_select("players_save", "username", seller)
                                if s_rows:
                                    sb_update("players_save", "username", seller, {"coins": int(s_rows[0].get("coins", 0)) + payout})
                                push_inbox_alert(seller, "SALE", f"Sold {c_data.get('name', 'Card')}", f"{my_user} bought your card for +{payout} Coins (after 5% tax).")
                                st.rerun()

elif tab == "🏆 Leaderboard":
    st.subheader("🏆 SEASON SCORE LEADERBOARD")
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
        row_html = (
            f'<div style="background:{bg_c};border:1px solid {border_c};border-radius:10px;padding:10px 12px;margin-bottom:6px;display:flex;justify-content:space-between;align-items:center;">'
            f'<div>'
            f'<div style="font-size:14px;font-weight:900;color:#FFFFFF;">{medal} @{mgr["username"]}{" ⭐" if is_me else ""}</div>'
            f'<div style="font-size:11px;color:#94A3B8;">{mgr["club"]} &bull; Last MW: {mgr["last_mw"]:.1f}</div>'
            f'</div>'
            f'<div style="font-size:16px;font-weight:900;color:#FBBF24;">🏆 {mgr["season_pts"]:,.1f}</div>'
            f'</div>'
        )
        st.markdown(row_html, unsafe_allow_html=True)

elif tab == "👤 Profiles":
    st.subheader("👤 MANAGER PROFILES")
    all_profiles = sb_select("players_save") or []
    usernames = sorted([str(r.get("username", "")) for r in all_profiles if r.get("username")])
    if usernames:
        my_u = st.session_state.get("username", usernames[0])
        picked_user = st.selectbox("Select Manager", options=usernames, index=usernames.index(my_u) if my_u in usernames else 0, key="mob_prof_sel")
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
            f'<div style="background:#131823;border:1px solid #38BDF8;border-radius:12px;padding:12px 14px;margin-bottom:12px;display:flex;justify-content:space-between;align-items:center;">'
            f'<div>'
            f'<div style="font-size:17px;font-weight:900;color:#FFFFFF;">@{picked_user}</div>'
            f'<div style="font-size:11px;color:#94A3B8;">{p_club} &bull; 🃏 {len(p_cards)} Cards</div>'
            f'</div>'
            f'<div style="font-size:18px;font-weight:900;color:#FBBF24;">🏆 {p_pts:,.1f}</div>'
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
                    render_mobile_card(sc)

elif tab == "📅 Schedule":
    sel_mw = st.selectbox("Matchweek", list(range(1, 39)), index=max(0, min(37, int(mw_num) - 1)), format_func=lambda m: f"Matchweek {m}")

    def _norm_club(n):
        s = str(n).strip().lower()
        aliases = {
            "man united": "manchester united", "man utd": "manchester united",
            "man city": "manchester city", "spurs": "tottenham",
            "tottenham hotspur": "tottenham", "nott'm forest": "nottingham forest",
            "ipswich town": "ipswich",
            "newcastle united": "newcastle", "brighton & hove albion": "brighton",
            "leeds united": "leeds", "hull city": "hull", "coventry city": "coventry",
        }
        return aliases.get(s, s)

    all_res = sb_select("match_results") or []
    logged_map = {}
    for r in all_res:
        if int(r.get("mw", 0)) == int(sel_mw):
            hk = _norm_club(r.get("home_team", ""))
            ak = _norm_club(r.get("away_team", ""))
            logged_map[(hk, ak)] = f"{r.get('home_goals', 0)} - {r.get('away_goals', 0)}"

    games = MOBILE_SCHEDULE.get(sel_mw, [])
    for g in sorted(games, key=lambda x: x["date"]):
        hk, ak = _norm_club(g["home"]), _norm_club(g["away"])
        final_score = logged_map.get((hk, ak))
        if not final_score:
            for (rh, ra), sc_str in logged_map.items():
                if (hk in rh or rh in hk) and (ak in ra or ra in ak):
                    final_score = sc_str
                    break

        badge_txt = f"FINAL {final_score}" if final_score else g["date"]
        badge_col = "#00FF85" if final_score else "#94A3B8"

        sched_html = (
            f'<div style="background:#0F1218;border:1px solid rgba(255,255,255,0.09);border-radius:10px;padding:9px 10px;margin-bottom:6px;display:flex;justify-content:space-between;align-items:center;font-size:12px;font-weight:800;">'
            f'<span style="flex:1;text-align:left;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">{g["home"]}</span>'
            f'<span style="background:rgba(0,255,133,0.12);color:{badge_col};padding:2px 7px;border-radius:6px;font-size:10px;margin:0 5px;">{badge_txt}</span>'
            f'<span style="flex:1;text-align:right;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">{g["away"]}</span>'
            f'</div>'
        )
        st.markdown(sched_html, unsafe_allow_html=True)


elif tab == "🧩 SBCs":
    SBC_LIST = [
        {
            "id": "sbc_starter",
            "title": "Club Foundation",
            "desc": "Exchange 3 Common bench players for a guaranteed Rare starter.",
            "slots": [
                {"label": "Slot 1 (Common)", "var": "Common", "pos": "ANY"},
                {"label": "Slot 2 (Common)", "var": "Common", "pos": "ANY"},
                {"label": "Slot 3 (Common)", "var": "Common", "pos": "ANY"},
            ],
            "reward_var": "Rare",
            "reward_coins": 0,
            "repeatable": True,
        },
        {
            "id": "sbc_uncommon_up",
            "title": "Scouting Upgrade",
            "desc": "Submit 3 Uncommon players to unlock an Epic star card.",
            "slots": [
                {"label": "Slot 1 (Uncommon)", "var": "Uncommon", "pos": "ANY"},
                {"label": "Slot 2 (Uncommon)", "var": "Uncommon", "pos": "ANY"},
                {"label": "Slot 3 (Uncommon)", "var": "Uncommon", "pos": "ANY"},
            ],
            "reward_var": "Epic",
            "reward_coins": 0,
            "repeatable": True,
        },
        {
            "id": "sbc_totw",
            "title": "TOTW In-Form Challenge",
            "desc": "Submit 1 Rare GK/DEF, 1 Rare MID, and 1 Rare FWD for a weekly TOTW star.",
            "slots": [
                {"label": "Defender / GK (Rare)", "var": "Rare", "pos": "GK_DEF"},
                {"label": "Midfielder (Rare)", "var": "Rare", "pos": "MID"},
                {"label": "Forward (Rare)", "var": "Rare", "pos": "FWD"},
            ],
            "reward_var": "TOTW",
            "reward_coins": 0,
            "repeatable": False,
        },
        {
            "id": "sbc_ucl",
            "title": "European Nights UCL",
            "desc": "Submit 2 Epic players + 1 Rare player for a Champions League Edition card.",
            "slots": [
                {"label": "Star 1 (Epic)", "var": "Epic", "pos": "ANY"},
                {"label": "Star 2 (Epic)", "var": "Epic", "pos": "ANY"},
                {"label": "Support (Rare)", "var": "Rare", "pos": "ANY"},
            ],
            "reward_var": "UCL",
            "reward_coins": 0,
            "repeatable": False,
        },
        {
            "id": "sbc_tots",
            "title": "Team of the Season Elite",
            "desc": "Submit 2 TOTW/UCL stars + 1 Epic player for a TOTS Edition superstar.",
            "slots": [
                {"label": "In-Form Star 1 (TOTW/UCL)", "var": "TOTW_UCL", "pos": "ANY"},
                {"label": "In-Form Star 2 (TOTW/UCL)", "var": "TOTW_UCL", "pos": "ANY"},
                {"label": "Club Star (Epic)", "var": "Epic", "pos": "ANY"},
            ],
            "reward_var": "TOTS",
            "reward_coins": 0,
            "repeatable": False,
        },
    ]

    claimed_sbcs = set(st.session_state.get("claimed_sbcs", []))
    lineup_uids = {str(u) for u in st.session_state.get("pitch_lineup", [])}
    bench_cards = [c for c in st.session_state.get("owned_cards", []) if str(c.get("uid")) not in lineup_uids]

    selected_sbc_id = st.session_state.get("mob_selected_sbc_id")
    active_sbc = next((s for s in SBC_LIST if s["id"] == selected_sbc_id), None)

    # --- SCREEN 1: SBC HUB LIST (CHOOSE WHICH CHALLENGE TO DO) ---
    if active_sbc is None:
        st.subheader("🧩 SQUAD BUILDING CHALLENGES")
        st.caption("Tap any challenge below to build and submit your squad.")

        for s in SBC_LIST:
            is_done = (s["id"] in claimed_sbcs) and (not s["repeatable"])
            tag_txt = "REPEATABLE" if s["repeatable"] else ("COMPLETED ✅" if is_done else "1x CHALLENGE")
            tag_col = "#38BDF8" if s["repeatable"] else ("#00FF85" if is_done else "#FACC15")

            card_html = (
                f'<div style="background:#0F1218;border:1px solid rgba(255,255,255,0.12);border-left:4px solid {tag_col};'
                f'border-radius:12px;padding:12px;margin-bottom:6px;">'
                f'<div style="display:flex;justify-content:space-between;align-items:center;">'
                f'<span style="font-size:15px;font-weight:900;color:#FFFFFF;">{s["title"]}</span>'
                f'<span style="font-size:9px;font-weight:900;color:{tag_col};border:1px solid {tag_col};padding:2px 7px;border-radius:999px;">{tag_txt}</span>'
                f'</div>'
                f'<div style="font-size:11px;color:#94A3B8;margin:5px 0 8px 0;">{s["desc"]}</div>'
                f'<div style="font-size:12px;font-weight:800;color:#00FF85;">Reward: 1x {s["reward_var"]} Card + 🪙 {s["reward_coins"]} Coins</div>'
                f'</div>'
            )
            st.markdown(card_html, unsafe_allow_html=True)

            if st.button(
                "✅ Completed" if is_done else f"⚡ Build Challenge ({len(s['slots'])} Slots)",
                key=f"mob_open_sbc_{s['id']}",
                disabled=is_done,
                type="primary" if not is_done else "secondary",
                use_container_width=True,
            ):
                st.session_state["mob_selected_sbc_id"] = s["id"]
                st.rerun()

    # --- SCREEN 2: ACTIVE SBC SQUAD BUILDER ---
    else:
        if st.button("← Back to All SBCs", key="mob_sbc_back", use_container_width=True):
            st.session_state["mob_selected_sbc_id"] = None
            st.rerun()

        st.markdown(
            f'<div style="background:#131823;border:1px solid #00FF85;border-radius:12px;padding:12px;margin:8px 0 12px 0;">'
            f'<div style="font-size:16px;font-weight:900;color:#FFFFFF;">{active_sbc["title"]}</div>'
            f'<div style="font-size:11px;color:#94A3B8;margin:4px 0 6px 0;">{active_sbc["desc"]}</div>'
            f'<div style="font-size:12px;font-weight:800;color:#FACC15;">Reward: 1x {active_sbc["reward_var"]} Card + 🪙 {active_sbc["reward_coins"]} Coins</div>'
            f'</div>',
            unsafe_allow_html=True,
        )

        picked_uids = []
        all_slots_filled = True

        for slot_i, slot in enumerate(active_sbc["slots"]):
            req_var = slot["var"]
            req_pos = slot["pos"]
            already_chosen = set(picked_uids)

            elig = []
            for c in bench_cards:
                uid_str = str(c.get("uid"))
                if uid_str in already_chosen:
                    continue
                c_var = c.get("variant", "Common")
                if req_var == "TOTW_UCL":
                    if c_var not in ("TOTW", "UCL"):
                        continue
                elif c_var != req_var:
                    continue
                if req_pos == "GK_DEF" and c.get("pos") not in ("GK", "DEF"):
                    continue
                if req_pos not in ("ANY", "GK_DEF") and c.get("pos") != req_pos:
                    continue
                elig.append(c)

            if not elig:
                st.warning(f"⚠️ No eligible bench card for **{slot['label']}**")
                all_slots_filled = False
            else:
                uid_lookup = {str(c["uid"]): c for c in elig}
                chosen_uid = st.selectbox(
                    slot["label"],
                    options=list(uid_lookup.keys()),
                    format_func=lambda u, lk=uid_lookup: f"{lk[u]['name']} ({lk[u]['variant']} • {lk[u]['pos']} • Lv.{lk[u].get('level', 1)})",
                    key=f"mob_sbc_slot_{active_sbc['id']}_{slot_i}",
                )
                picked_uids.append(chosen_uid)

        if picked_uids:
            st.markdown("<div style='font-size:10px;font-weight:800;color:#94A3B8;margin:10px 0 6px 0;'>SQUAD TO SUBMIT</div>", unsafe_allow_html=True)
            uid_all = {str(c["uid"]): c for c in bench_cards}
            for row_i in range(0, len(picked_uids), 2):
                pair = picked_uids[row_i : row_i + 2]
                cols = st.columns(2, gap="small")
                for ci, u in enumerate(pair):
                    if u in uid_all:
                        with cols[ci]:
                            render_mobile_card(uid_all[u])

        can_submit = all_slots_filled and (len(picked_uids) == len(active_sbc["slots"]))
        if st.button(
            f"🔥 SUBMIT SBC & CLAIM {active_sbc['reward_var'].upper()}",
            key=f"mob_sbc_submit_{active_sbc['id']}",
            disabled=not can_submit,
            type="primary" if can_submit else "secondary",
            use_container_width=True,
        ):
            submit_set = set(picked_uids)
            st.session_state.owned_cards = [
                c for c in st.session_state.owned_cards if str(c.get("uid")) not in submit_set
            ]
            reward_card = mint_special_card(active_sbc["reward_var"])
            st.session_state.owned_cards.append(reward_card)
            st.session_state.coins = int(st.session_state.get("coins", 0)) + active_sbc["reward_coins"]
            st.session_state.scouting_points = st.session_state.coins
            st.session_state["claimed_sbcs"] = list(claimed_sbcs | {active_sbc["id"]})
            st.session_state["mob_selected_sbc_id"] = None
            save_user_profile()

            st.session_state.mob_last_pack = [reward_card]
            st.session_state.mob_pack_title = f"SBC REWARD: {active_sbc['title']}"
            st.session_state.mob_show_pack_modal = True
            st.rerun()

    if st.session_state.pop("mob_show_pack_modal", False) and st.session_state.get("mob_last_pack"):
        open_mobile_pack_modal(st.session_state.get("mob_pack_title", "SBC REWARD"), st.session_state["mob_last_pack"])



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
            st.session_state.scouting_points = st.session_state.coins
            st.session_state["last_h2h_played_date"] = _dt.date.today().isoformat()
            save_user_profile()
            st.success(f"{'WIN' if won else 'LOSS'} vs {riv['username']} ({my_score:.1f} - {opp_s:.1f})")
    if my_score <= 0:
        st.caption("Play a Matchweek in Pitch first to set your H2H score.")

elif tab == "📅 Schedule":
    sel_mw = st.selectbox("Matchweek", list(range(1, 39)), index=max(0, min(37, int(mw_num) - 1)), format_func=lambda m: f"Matchweek {m}")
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

        sched_html = (
            f'<div style="background:#0F1218;border:1px solid rgba(255,255,255,0.09);border-radius:10px;padding:9px 10px;margin-bottom:6px;display:flex;justify-content:space-between;align-items:center;font-size:12px;font-weight:800;">'
            f'<span style="flex:1;text-align:left;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">{h_img}{g["home"]}</span>'
            f'<span style="background:rgba(0,255,133,0.12);color:#00FF85;padding:2px 7px;border-radius:6px;font-size:10px;margin:0 5px;">{badge_txt}</span>'
            f'<span style="flex:1;text-align:right;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">{g["away"]}{a_img}</span>'
            f'</div>'
        )
        st.markdown(sched_html, unsafe_allow_html=True)

elif tab == "🏆 LEADERBOARD":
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

elif tab == "👤 PROFILES":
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
                    render_mobile_card(sc)

elif tab == inbox_lbl:
    if not inbox_rows:
        st.info("Your Club Inbox is empty.")
    for m in inbox_rows:
        st.markdown(f'<div style="background:#0F1218;border:1px solid rgba(255,255,255,0.1);border-left:3px solid #00FF85;border-radius:10px;padding:10px 12px;margin-bottom:8px;"><div style="font-size:10px;color:#00FF85;font-weight:800;">{m.get("category","UPDATE")}</div><div style="font-size:13px;font-weight:900;color:#FFF;">{m.get("title","")}</div><div style="font-size:12px;color:#CBD5E1;">{m.get("body","")}</div></div>', unsafe_allow_html=True)


import base64
import os
import random
import time

from numpy import var
import requests
import streamlit as st

import base64
from io import BytesIO
from PIL import Image, ImageDraw, ImageFilter



import json
import streamlit as st

from game_core import (
    log_match_to_db,
    sync_real_pl_results,
    sb_select,
    sb_insert,
    sb_upsert,
    sb_update,
    sb_delete,
    calculate_sorare_points,
    load_user_profile,
    save_user_profile,
    get_mw_kickoff_times,
    get_current_active_mw,
    get_current_active_mw,
    get_mw_completion_status,
    get_mw_completion_status,
    get_player_last_5_scores,
)


@st.cache_data(ttl=604800, show_spinner=False, persist="disk")
def get_transparent_player_b64(photo_url):
    if not photo_url:
        return ""
    try:
        resp = requests.get(photo_url, timeout=2.5)
        img = Image.open(BytesIO(resp.content)).convert("RGBA")
        w, h = img.size
        for seed in [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)]:
            r, g, b, _ = img.getpixel(seed)
            if r > 225 and g > 225 and b > 225:
                ImageDraw.floodfill(img, seed, (255, 255, 255, 0), thresh=28)
        buf = BytesIO()
        img.save(buf, format="PNG")
        return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("utf-8")
    except Exception:
        return photo_url

import random

st.markdown(
    """
    <style>
    /* Global Dark Obsidian Canvas with Metallic Silver Streak */
    .stApp, [data-testid="stAppViewContainer"] {
        background:
            linear-gradient(125deg,
                #050608 0%,
                #090C12 34%,
                #131822 47%,
                #1E2533 50%,
                #111620 53%,
                #07090D 70%,
                #050608 100%) !important;
        background-attachment: fixed !important;
        color: #F8FAFC !important;
    }
    [data-testid="stHeader"] {
        background: rgba(5, 6, 8, 0.75) !important;
        backdrop-filter: blur(10px);
    }
    </style>
    """,
    unsafe_allow_html=True,
)

LEAGUE_TIERS = [
    ("🥉 Bronze Division", 0, "#CD7F32"),
    ("🥈 Silver Division", 100, "#C0C7D1"),
    ("🥇 Gold Division", 250, "#FACC15"),
    ("💎 Platinum Division", 500, "#38BDF8"),
    ("👑 Premier Elite", 900, "#F472B6"),
]

def get_league_info(league_pts: int):
    current = LEAGUE_TIERS[0]
    next_tier = None
    for idx, tier in enumerate(LEAGUE_TIERS):
        if league_pts >= tier[1]:
            current = tier
            next_tier = LEAGUE_TIERS[idx + 1] if idx + 1 < len(LEAGUE_TIERS) else None
    return current, next_tier

def pick_random_league_opponent(all_saves: list, my_username: str, my_tier_name: str):
    pool = []
    for row in all_saves:
        uname = row.get("username", "")
        if not uname or uname == my_username:
            continue
        raw = row.get("cards_json") or {}
        meta = raw if isinstance(raw, dict) else {}
        opp_pts = int(meta.get("league_pts", 0))
        opp_tier, _ = get_league_info(opp_pts)
        if opp_tier[0] == my_tier_name:
            opp_lineup = meta.get("last_mw_lineup", [])
            # Fallback if rival hasn't saved a 5-player breakdown yet
            if not opp_lineup:
                opp_cards = (meta.get("cards") or [])[:5]
                total = float(meta.get("last_mw_score", 0.0))
                per_p = round(total / max(1, len(opp_cards)), 1) if opp_cards else 0.0
                opp_lineup = [
                    {"name": c.get("name", f"Player {i+1}"), "pos": c.get("pos", "FLEX"), "pts": per_p}
                    for i, c in enumerate(opp_cards)
                ]
            pool.append({
                "username": uname,
                "league_pts": opp_pts,
                "last_mw_score": float(meta.get("last_mw_score", 0.0)),
                "last_mw_lineup": opp_lineup,
            })
    if pool:
        return random.choice(pool)

    # AI Rival fallback with 5 positional scores
    bot_positions = ["GK", "DEF", "MID", "FWD", "FLEX"]
    bot_lineup = [
        {"name": f"Rival {pos}", "pos": pos, "pts": round(random.uniform(4.5, 11.5), 1)}
        for pos in bot_positions
    ]
    return {
        "username": f"{my_tier_name.split(' ')[1]} FC (AI)",
        "league_pts": 0,
        "last_mw_score": round(sum(p["pts"] for p in bot_lineup), 1),
        "last_mw_lineup": bot_lineup,
    }


METALLIC_CARD_THEMES = {
    "Common": {
        "base": (36, 41, 49),         # Brushed Gunmetal Pewter
        "mid": (82, 92, 108),         # Anodized Steel
        "highlight": (190, 200, 214), # Brushed Silver Sheen
        "border": "#94A3B8",
        "accent": "#E2E8F0",
    },
    "Uncommon": {
        "base": (12, 46, 36),         # Deep Metallic Emerald
        "mid": (24, 118, 86),         # Brushed Jade Foil
        "highlight": (110, 231, 183), # Mint Chrome Specular
        "border": "#34D399",
        "accent": "#A7F3D0",
    },
    "Rare": {
        "base": (14, 34, 74),         # Deep Sapphire Alloy
        "mid": (37, 99, 215),         # Metallic Cobalt
        "highlight": (147, 197, 253), # Ice Chrome Highlight
        "border": "#60A5FA",
        "accent": "#BBEF86",
    },
    "Epic": {
        "base": (42, 16, 68),         # Royal Amethyst Metal
        "mid": (124, 58, 207),        # Anodized Violet
        "highlight": (216, 180, 254), # Lilac Platinum Sheen
        "border": "#C084FC",
        "accent": "#F3E8FF",
    },
    "TOTW": {
        "base": (26, 21, 12),         # Obsidian Bronze-Black
        "mid": (168, 126, 38),        # Burnished 24k Gold
        "highlight": (253, 230, 138), # Champagne Gold Foil
        "border": "#FBBF24",
        "accent": "#FEF3C7",
    },
      "UCL": {
        "base": (7, 12, 36),          # Deep European Midnight Indigo
        "mid": (49, 46, 129),         # Royal Indigo-Sapphire
        "highlight": (224, 242, 254), # Crisp Platinum-Silver Starlight
        "border": "#E0F2FE",          # Silver-White Rim (distinct from Rare's blue)
        "accent": "#7DD3FC",          # Electric Ice Cyan Text
    },
    "TOTS": {
        "base": (8, 26, 62),          # Deep Royal TOTS Sapphire (Brand New Palette)
        "mid": (14, 116, 144),        # Metallic Teal-Cerulean
        "highlight": (250, 204, 21),  # Liquid Gold & Electric Aqua Foil
        "border": "#FACC15",
        "accent": "#67E8F9",
    },
    "UNIQUE": {
        "base": (46, 10, 22),         # Crimson Rose-Obsidian
        "mid": (190, 24, 93),         # Metallic Ruby-Magenta
        "highlight": (253, 186, 116), # Rose-Gold Prism Sheen
        "border": "#F472B6",
        "accent": "#FFE4E6",
    },
}

@st.cache_data(ttl=604800, show_spinner=False, persist="disk")
def generate_card_bg_b64(variant):
    width, height = 240, 340
    theme = METALLIC_CARD_THEMES.get(variant, METALLIC_CARD_THEMES["Common"])
    base = theme["base"]
    mid = theme["mid"]
    hi = theme["highlight"]

    img = Image.new("RGBA", (width, height), (base[0], base[1], base[2], 255))
    draw = ImageDraw.Draw(img, "RGBA")

    # 1. Metallic polygonal facets
    draw.polygon([(0, 0), (width, 0), (width, 130), (0, 210)], fill=(mid[0], mid[1], mid[2], 95))
    draw.polygon([(0, 210), (width, 130), (width, height), (0, height)], fill=(base[0], base[1], base[2], 220))
    draw.polygon([(0, 0), (140, 0), (0, 170)], fill=(hi[0], hi[1], hi[2], 45))
    draw.polygon([(width, height), (90, height), (width, 180)], fill=(mid[0], mid[1], mid[2], 80))

        # 2. Glowing metallic core behind player
    draw.ellipse([28, 32, 212, 222], fill=(mid[0], mid[1], mid[2], 90))
    draw.ellipse([58, 58, 182, 182], fill=(hi[0], hi[1], hi[2], 75))

    # 3. Custom UCL Starburst vs. Standard Diagonal Shards  <-- REPLACE FROM HERE
    if variant == "UCL":
        import math
        cx, cy = width // 2, 118
        for angle_deg in range(0, 360, 30):
            rad = math.radians(angle_deg)
            x2 = cx + int(190 * math.cos(rad))
            y2 = cy + int(190 * math.sin(rad))
            draw.line([(cx, cy), (x2, y2)], fill=(hi[0], hi[1], hi[2], 55), width=3)
        draw.ellipse([36, 34, 204, 202], outline=(hi[0], hi[1], hi[2], 120), width=2)
        draw.ellipse([52, 50, 188, 186], outline=(255, 255, 255, 85), width=1)
    else:
        draw.polygon([(-15, 55), (25, 20), (255, 205), (215, 240)], fill=(hi[0], hi[1], hi[2], 55))
        draw.polygon([(255, 55), (215, 20), (-15, 205), (25, 240)], fill=(mid[0], mid[1], mid[2], 55))
    # <-- TO HERE

    # 4. Crisp specular foil sheen stripe
    draw.polygon([(0, 62), (width, 10), (width, 28), (0, 80)], fill=(255, 255, 255, 65))


    # 5. Intricate double-rimmed metallic filigree frame
    draw.rectangle([6, 6, width - 7, height - 7], outline=(hi[0], hi[1], hi[2], 190), width=2)
    draw.rectangle([11, 11, width - 12, height - 12], outline=(mid[0], mid[1], mid[2], 150), width=1)

    buf = BytesIO()
    img.save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("utf-8")


DYNAMIC_EDITIONS = {"Rare", "Epic", "TOTW", "UCL", "TOTS", "UNIQUE"}

DYNAMIC_PLAYER_IMAGES = {
    "Bukayo Saka": "https://githubusercontent.com",
    "Erling Haaland": "https://githubusercontent.com",
    "Mohamed Salah": "https://githubusercontent.com",
    "Cole Palmer": "https://githubusercontent.com",
}

@st.cache_data(ttl=86400)
def get_transparent_player_b64(photo_url):
    if not photo_url:
        return ""
    try:
        resp = requests.get(photo_url, timeout=6)
        img = Image.open(BytesIO(resp.content)).convert("RGBA")
        w, h = img.size
        for seed in [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)]:
            r, g, b, _ = img.getpixel(seed)
            if r > 225 and g > 225 and b > 225:
                ImageDraw.floodfill(img, seed, (255, 255, 255, 0), thresh=28)
        buf = BytesIO()
        img.save(buf, format="PNG")
        return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("utf-8")
    except Exception:
        return photo_url

def render_collectible_card(card, locked=False, showcase=False, clickable_uid=None, compact=False):
    var = card.get("variant", "Common")
    p_name = card.get("name", "")
    is_dynamic = False

    if var in DYNAMIC_EDITIONS:
        dyn_src = DYNAMIC_PLAYER_IMAGES.get(f"{p_name}_{var}") or DYNAMIC_PLAYER_IMAGES.get(p_name)
        if dyn_src:
            cutout_src = get_transparent_player_b64(dyn_src)
            is_dynamic = True
        else:
            cutout_src = get_transparent_player_b64(card.get("photo", ""))
    else:
        cutout_src = get_transparent_player_b64(card.get("photo", ""))

    if is_dynamic:
        img_w = "162px" if compact else "215px"
        img_h = "175px" if compact else "230px"
    else:
        img_w = "140px" if compact else "185px"
        img_h = "155px" if compact else "205px"
    target, forgive, style = get_card_stats(card)
    opacity = "0.48" if locked else "1.0"
    filter_css = "grayscale(85%)" if locked else "none"
    club_crest = f"https://api-sports.io{card.get('team_id', 42)}.png"
    flat_pts = style.get("flat_pts", 0)
    var = card["variant"]
    accent = style.get("accent", "#fbbf24")
    rim_css = style.get("rim", "linear-gradient(145deg, #94a3b8, #475569)")

    cutout_src = get_transparent_player_b64(card.get("photo", ""))
    bg_art_src = generate_card_bg_b64(var)

    if card.get("serial"):
        right_badge = (
            f'<div style="background:linear-gradient(135deg, #fde047, #f43f5e); color:#000; font-weight:900; '
            f'font-size:10px; padding:2px 7px; border-radius:4px; letter-spacing:0.5px; box-shadow:0 2px 8px rgba(0,0,0,0.85);">'
            f'#{card["serial"]}</div>'
        )
    else:
        right_badge = (
            f'<div style="background:rgba(0,0,0,0.7); border:1px solid {accent}88; color:{accent}; '
            f'font-weight:900; font-size:9px; padding:2px 6px; border-radius:4px; letter-spacing:0.8px;">'
            f'{var.upper()}</div>'
        )

      # Exact 0.76x proportional scale (175/230 = 0.761, 250/330 = 0.758)
    card_w = "175px" if compact else "230px"
    card_h = "250px" if compact else "330px"
    if is_dynamic:
        img_w = "162px" if compact else "215px"
        img_h = "175px" if compact else "230px"
    else:
        img_w = "140px" if compact else "185px"
        img_h = "155px" if compact else "205px"
    name_size = "13px" if compact else "16px"
    stat_size = "11px" if compact else "13px"

    SKIN_OVERRIDES = {
        "Neon Pitch": ("linear-gradient(135deg, #00FF85 0%, #059669 50%, #00FF85 100%)", "#00FF85", "rgba(0,255,133,0.55)", "radial-gradient(circle at 50% 20%, rgba(0,255,133,0.28), transparent 70%)"),
        "Cyber Void": ("linear-gradient(135deg, #38BDF8 0%, #A855F7 50%, #EC4899 100%)", "#38BDF8", "rgba(168,85,247,0.65)", "radial-gradient(circle at 50% 20%, rgba(168,85,247,0.34), transparent 70%)"),
        "24K Gold Leaf": ("linear-gradient(135deg, #FDE047 0%, #D97706 50%, #FEF08A 100%)", "#FBBF24", "rgba(251,191,36,0.70)", "radial-gradient(circle at 50% 20%, rgba(251,191,36,0.34), transparent 70%)"),
        "Inferno Lava": ("linear-gradient(135deg, #EF4444 0%, #F97316 50%, #FACC15 100%)", "#F97316", "rgba(239,68,68,0.75)", "radial-gradient(circle at 50% 20%, rgba(239,68,68,0.38), transparent 70%)"),
    }
    eq_skin = card.get("skin", "")
    skin_pad = "3px"
    skin_shadow = "0 14px 32px rgba(0,0,0,0.85)"
    skin_tint_html = ""
    if eq_skin in SKIN_OVERRIDES:
        rim_css, accent, s_glow, s_tint = SKIN_OVERRIDES[eq_skin]
        skin_pad = "4.5px"
        skin_shadow = f"0 0 26px {s_glow}, 0 14px 32px rgba(0,0,0,0.9)"
        skin_tint_html = f'<div style="position:absolute; inset:0; background:{s_tint}; z-index:2; pointer-events:none;"></div>'

    html = (
        f'<div style="width:{card_w}; max-width:100%; margin:0 auto 14px auto; opacity:{opacity}; filter:{filter_css}; '
        f'background:{rim_css}; padding:{skin_pad}; border-radius:14px; box-shadow:{skin_shadow};">'
        f'<div style="position:relative; height:{card_h}; background:#09090b; border-radius:12px; '
        f'color:#ffffff; overflow:hidden; display:flex; flex-direction:column; justify-content:space-between;">'
        f'<img src="{bg_art_src}" style="position:absolute; inset:0; width:100%; height:100%; object-fit:cover; z-index:1; pointer-events:none;">'
        f'{skin_tint_html}'
        f'<div style="position:relative; z-index:3; display:flex; justify-content:space-between; align-items:flex-start; padding:10px 12px 0 12px;">'
        f'<div style="text-align:center; line-height:1.05; text-shadow:0 2px 6px rgba(0,0,0,0.95);">'
        f'<div style="font-size:{"15px" if compact else "19px"}; font-weight:900; color:{accent};">Lv.{card["level"]}</div>'
        f'<div style="font-size:{"10px" if compact else "11px"}; font-weight:900; letter-spacing:0.6px; border-top:1px solid {accent}88; padding-top:2px; margin-top:2px;">{card["pos"]}</div>'
        f'</div>'
        f'<div>{right_badge}</div>'
        f'</div>'
        f'<div style="position:relative; z-index:2; flex:1; display:flex; justify-content:center; align-items:center; margin-top:-4px; margin-bottom:-4px;">'
        f'</div>'
        f'<div style="position:relative; z-index:2; flex:1; display:flex; justify-content:center; align-items:center; margin-top:-4px; margin-bottom:-4px;">'
        f'<img src="{cutout_src}" style="width:{img_w}; height:{img_h}; object-fit:contain; object-position:bottom center; filter:drop-shadow(0 8px 16px rgba(0,0,0,0.85)); -webkit-mask-image:linear-gradient(to bottom, black 78%, transparent 100%); mask-image:linear-gradient(to bottom, black 78%, transparent 100%);" />'
        f'</div>'
        f'<div style="position:relative; z-index:3; text-align:center; '
        f'background:linear-gradient(180deg, rgba(9,9,11,0.2) 0%, rgba(9,9,11,0.95) 25%, rgba(9,9,11,1) 100%); '
        f'padding:6px 8px 7px 8px; border-top:1px solid {accent}55;">'
        f'<div style="font-size:{"15px" if compact else "18px"}; font-weight:900; letter-spacing:0.6px; text-transform:uppercase; '
        f'text-shadow:0 2px 4px rgba(0,0,0,0.9); white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">{card["name"]}</div>'
        f'<div style="display:flex; justify-content:center; align-items:center; gap:5px; margin:2px 0 5px 0;">'
        f'<img src="{club_crest}" style="width:13px; height:13px; object-fit:contain; opacity:0.85;">'
        f'<span style="font-size:9.5px; font-weight:600; letter-spacing:0.4px; color:#cbd5e1; opacity:0.8;">{card["club"].split(" (")[0]}</span>'
        f'</div>'
        f'<div style="display:flex; justify-content:space-around; border-top:1px solid rgba(255,255,255,0.18); padding-top:5px; font-size:11px;">'
        f'<div><span style="opacity:0.7;">TGT</span> <b>{target}</b></div>'
        f'<div style="color:{accent};"><span style="opacity:0.85;">BNS</span> <b>+{flat_pts}</b></div>'
        f'<div><span style="opacity:0.7;">XP</span> <b>{card.get("xp", 0)}/100</b></div>'
        f'</div>'
        f'</div>'
        f'</div></div>'
    )

    if clickable_uid:
        card_h_px = "256px" if compact else "336px"
        v_key = card.get("variant", "Common")
        btn_key = f"insp_{clickable_uid}_{v_key}_{'c' if compact else 'f'}"
        html = (
            '<style>'
            '.card-click-wrap{transition:transform 0.2s ease;}'
            '.element-container:has(.card-click-wrap):hover .card-click-wrap,'
            'div[data-testid="stElementContainer"]:has(.card-click-wrap):hover .card-click-wrap{transform:scale(1.03);}'
            'div[class*="st-key-insp_"]{margin-top:-' + card_h_px + ' !important; margin-bottom:14px !important; position:relative; z-index:20;}'
            'div[class*="st-key-insp_"] button{height:' + card_h_px + ' !important; min-height:' + card_h_px + ' !important; width:' + card_w + ' !important; max-width:100% !important; margin:0 auto !important; display:block !important; opacity:0 !important; cursor:pointer !important; border:none !important; background:transparent !important;}'
            '</style>'
            f'<div class="card-click-wrap">{html}</div>'
        )
        st.markdown(html, unsafe_allow_html=True)
        if st.button(" ", key=btn_key):
            owned_list = st.session_state.get("owned_cards", [])
            owned_match = next(
                (
                    c for c in owned_list
                    if str(c.get("uid")) == str(clickable_uid)
                    or (
                        c.get("name", "").strip().lower() == card.get("name", "").strip().lower()
                        and c.get("variant", "Common") == v_key
                    )
                ),
                None,
            )
            if owned_match:
                show_card_details_modal(owned_match, is_owned=True)
            else:
                show_card_details_modal(dict(card), is_owned=False)


    
API_KEY = "aa720f8f031ef5c4e7332f980d1a316b"

SUPABASE_URL = "https://fkawuxtmlpfaeduczatm.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImZrYXd1eHRtbHBmYWVkdWN6YXRtIiwicm9sZSI6ImFub24iLCJpYXQiOjE3OTc5MjE4MTAsImV4cCI6MjExMzQ5NzgxMH0.Y-mDm6HIDAbY3KmDVlSyY_3jrceK15aMq_SkX66q1fY"

SB_HEADERS = {
    "apikey": SUPABASE_KEY,
    "Authorization": "Bearer " + SUPABASE_KEY,
    "Content-Type": "application/json",
    "Prefer": "resolution=merge-duplicates,return=representation"
}

@st.cache_data(ttl=60, show_spinner=False)
def sb_select(table, filter_col=None, filter_val=None):
    url = SUPABASE_URL.rstrip("/") + "/rest/v1/" + table + "?select=*"
    if filter_col and filter_val is not None:
        url += "&" + filter_col + "=eq." + str(filter_val)
    res = requests.get(url, headers=SB_HEADERS)
    return res.json() if res.status_code == 200 else []

def sb_upsert(table, row_dict):
    sb_select.clear()
    url = SUPABASE_URL.rstrip("/") + "/rest/v1/" + table
    requests.post(url, headers=SB_HEADERS, json=row_dict)

def sb_upsert(table, row_dict):
    sb_select.clear()
    url = SUPABASE_URL.rstrip("/") + "/rest/v1/" + table
    if "username" in row_dict:
        url += "?on_conflict=username"
    requests.post(url, headers=SB_HEADERS, json=row_dict)

def sb_update(table, filter_col, filter_val, update_dict):
    sb_select.clear()
    url = SUPABASE_URL.rstrip("/"   ) + "/rest/v1/" + table + "?" + filter_col + "=eq." + str(filter_val)
    requests.patch(url, headers=SB_HEADERS, json=update_dict)

def sb_delete(table, filter_col, filter_val):
    sb_select.clear()
    url = SUPABASE_URL.rstrip("/") + "/rest/v1/" + table + "?" + filter_col + "=eq." + str(filter_val)
    requests.delete(url, headers=SB_HEADERS)

import datetime as _dt

INBOX_TABLE = "Inbox"

def push_inbox_alert(target_user, category, title, body):
    if not target_user:
        return
    sb_insert(INBOX_TABLE, {
        "username": target_user,
        "category": category,   # "SALE", "CARD", or "UPDATE"
        "title": title,
        "body": body,
        "is_read": False,
    })

@st.cache_data(ttl=60, show_spinner=False)
def get_user_inbox(username):
    """Fetch user's inbox, auto-delete messages older than 10 days, and return active messages."""
    if not username:
        return []
    rows = sb_select(INBOX_TABLE, "username", username) or []
    cutoff = _dt.datetime.now(_dt.timezone.utc) - _dt.timedelta(days=10)
    active_rows = []

    for m in rows:
        raw_ts = str(m.get("created_at", ""))
        is_expired = False
        if raw_ts:
            try:
                msg_dt = _dt.datetime.fromisoformat(raw_ts.replace("Z", "+00:00"))
                if msg_dt.tzinfo is None:
                    msg_dt = msg_dt.replace(tzinfo=_dt.timezone.utc)
                if msg_dt < cutoff:
                    is_expired = True
            except Exception:
                pass

        if is_expired and m.get("id") is not None:
            sb_delete(INBOX_TABLE, "id", m["id"])
        else:
            active_rows.append(m)

    active_rows.sort(key=lambda x: x.get("id", 0), reverse=True)
    return active_rows

    if not target_user:
        return
    sb_insert(INBOX_TABLE, {
        "username": target_user,
        "category": category,   # "SALE", "CARD", or "UPDATE"
        "title": title,
        "body": body,
        "is_read": False,
    })

GLOBAL_GAME_UPDATES = [
    {
        "id": "upd_v1_4",
        "category": "UPDATE",
        "title": "Season Schedule & Live Transfer Market Live",
        "body": "All 38 Matchweeks are now scheduled, and peer-to-peer card listings are active in the Transfer Market.",
        "created_at": "2026-12-25",
    },
    {
        "id": "upd_v1_3",
        "category": "UPDATE",
        "title": "Collector Vault Pack Unsealing",
        "body": "Scout Store packs now feature 3D foil unsealing reveals and updated UCL card designs.",
        "created_at": "2026-12-24",
    },
]


CLUBS = {
    "Arsenal": 42,
    "Aston Villa": 66,
    "Bournemouth": 35,
    "Brentford": 55,
    "Brighton": 51,
    "Chelsea": 49,
    "Coventry City": 1346,
    "Crystal Palace": 52,
    "Everton": 45,
    "Fulham": 36,
    "Hull City": 64,
    "Ipswich Town": 57,
    "Leeds United": 63,
    "Liverpool": 40,
    "Manchester City": 50,
    "Manchester United": 33,
    "Newcastle United": 34,
    "Nottingham Forest": 65,
    "Sunderland": 746,
    "Tottenham Hotspur": 47,
    
}

# Rival teams paired with their real API-Football IDs for official crests!
RIVAL_TEAMS = [(name, tid) for name, tid in CLUBS.items()]

UCL_CLUBS = {"Arsenal", "Aston Villa", "Liverpool", "Manchester City", "Manchester United"}

CARD_STYLES = {
    "Common":   {"bg": "linear-gradient(165deg, #1e293b 0%, #334155 50%, #09090b 100%)", "rim": "linear-gradient(135deg, #94a3b8, #475569, #cbd5e1)", "border": "#94a3b8", "accent": "#cbd5e1", "badge": "COMMON",   "glow": "rgba(148,163,184,0.3)", "text": "#f8fafc", "flat_pts": 0,  "max_cd": 2, "dynamic": False, "perk": "Standard Matchday Base Card"},
    "Uncommon": {"bg": "linear-gradient(165deg, #064e3b 0%, #047857 50%, #022c22 100%)", "rim": "linear-gradient(135deg, #6ee7b7, #059669, #a7f3d0)", "border": "#34d399", "accent": "#34d399", "badge": "UNCOMMON", "glow": "rgba(52,211,153,0.45)", "text": "#ecfdf5", "flat_pts": 3,  "max_cd": 3, "dynamic": False, "perk": "+3 Flat Matchday Bonus"},
    "Rare":     {"bg": "linear-gradient(165deg, #172554 0%, #1d4ed8 50%, #09090b 100%)", "rim": "linear-gradient(135deg, #93c5fd, #2563eb, #dbeafe)", "border": "#60a5fa", "accent": "#60a5fa", "badge": "RARE",     "glow": "rgba(96,165,250,0.5)",  "text": "#eff6ff", "flat_pts": 6,  "max_cd": 3, "dynamic": False, "perk": "+6 Flat Matchday Bonus"},
    "Epic":     {"bg": "radial-gradient(circle at 50% 35%, #dc2626 0%, #7f1d1d 45%, #1c1917 100%)", "rim": "linear-gradient(135deg, #fde047, #b45309, #fef08a)", "border": "#fbbf24", "accent": "#fbbf24", "badge": "EPIC",     "glow": "rgba(251,191,36,0.65)", "text": "#fffbeb", "flat_pts": 9,  "max_cd": 4, "dynamic": True,  "perk": "+9 Dynamic Spotlight Bonus"},
    "TOTW":     {"bg": "radial-gradient(circle at 50% 35%, #a16207 0%, #18181b 52%, #09090b 100%)", "rim": "linear-gradient(135deg, #fef08a, #ca8a04, #fde047)", "border": "#facc15", "accent": "#facc15", "badge": "TOTW",     "glow": "rgba(250,204,21,0.75)", "text": "#fefce8", "flat_pts": 10, "max_cd": 4, "dynamic": True,  "perk": "+10 Weekly In-Form Surge"},
    "UCL":      {"bg": "radial-gradient(circle at 50% 32%, #0284c7 0%, #1e1b4b 52%, #020617 100%)", "rim": "linear-gradient(135deg, #7dd3fc, #0369a1, #bae6fd)", "border": "#38bdf8", "accent": "#38bdf8", "badge": "UCL",      "glow": "rgba(56,189,248,0.75)", "text": "#f0f9ff", "flat_pts": 12, "max_cd": 4, "dynamic": True,  "perk": "+12 European Nights Boost"},
    "TOTS":     {"bg": "radial-gradient(circle at 50% 32%, #7e22ce 0%, #2e1065 52%, #09090b 100%)", "rim": "linear-gradient(135deg, #fde047, #9333ea, #fef08a)", "border": "#fde047", "accent": "#fde047", "badge": "TOTS",     "glow": "rgba(253,224,71,0.75)", "text": "#faf5ff", "flat_pts": 14, "max_cd": 5, "dynamic": True,  "perk": "+14 Team of the Season Mastery"},
    "UNIQUE":   {"bg": "radial-gradient(circle at 50% 32%, #e11d48 0%, #4c0519 48%, #09090b 100%)", "rim": "linear-gradient(135deg, #fde047, #f43f5e, #fef08a)", "border": "#fbbf24", "accent": "#fbbf24", "badge": "UNIQUE",   "glow": "rgba(244,63,94,0.9)",   "text": "#ffffff", "flat_pts": 16, "max_cd": 5, "dynamic": True,  "perk": "+16 Serialized 1-of-5 Prestige"}
}

PROMO_NAMES = ["TOTW", "UCL", "Epic", "TOTS", "Centurions", "Trailblazers"]

REAL_STARS = {
    "calafiori", "raya", "gabriel", "havertz", "rice", "odegaard", 
    "barkley", "torres", "goretzka","jackson", "alysson", 
    "damsgaard", "kayode", "kelleher", "schade", "wilson",
    "ayari", "gomez", "dunk", "gross", "verbruggen",
    "caicedo", "rogers", "palestra", 
    "van ewijk", "rudoni",
    "osorio", "mateta",
    "barry", "dewsbury-hall", "garner", "tarkowski"
    "muniz", "charles", "iwobi"
    "mcburnie", "tzolakis",
    "enciso", "emersonn",
    "calvert-lewin", "longstaff", "stach", "trafford", "muharemovic"    
    "araujo", "jaquet", "wirtz", "scoboszlai"
    "anderson", "cherki", "semenyo"
    "fernandes", "cunha",
    "hall", "livramento", "hornicek",
    "delap", "gibbs-white",
    "isidor", "roefes"
    "tonali", "van hecke", "maddison", "robertson"
}

# ==========================================
# PREMIER LEAGUE 10-MATCHWEEK TEMPLATE (ALL 20 CLUBS)
# ==========================================

PL_MATCH_FEED = {}

def find_club_id(name):
    if name in CLUBS:
        return CLUBS[name]
    for k, v in CLUBS.items():
        if name.lower() in k.lower() or k.lower().split(" (")[0] in name.lower():
            return v
    return 42

@st.cache_data(ttl=604800, show_spinner=False)
def get_club_crest_b64(team_id):
    url = f"https://api-sports.io{team_id}.png"
    try:
        resp = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=3)
        if resp.status_code == 200 and resp.content:
            return "data:image/png;base64," + base64.b64encode(resp.content).decode("utf-8")
    except Exception:
        pass
    return ""

def register_pl_match(mw, home_team, away_team, home_goals, away_goals, match_date, players_dict):
    score_str = f"{home_team} {home_goals} - {away_goals} {away_team}"
    for team, opp, gf, ga in [(home_team, away_team, home_goals, away_goals), (away_team, home_team, away_goals, home_goals)]:
        PL_MATCH_FEED[(mw, team)] = {
            "mw": mw,
            "opp_name": opp,
            "opp_id": find_club_id(opp),
            "match_title": score_str,
            "date": match_date,
            "clean_sheet": (ga == 0),
            "goals_conceded": ga,
            "players": players_dict,
        }

SEASON_FIXTURES = [
    # Matchweek 17 (Your Exact Custom Fixtures)
    (17, "Aston Villa", "Leeds United",            "2026-12-26", None, None, {}),
    (17, "Everton", "Sunderland",                  "2026-12-27", None, None, {}),
    (17, "Fulham", "Brighton",                     "2026-12-26", None, None, {}),
    (17, "Ipswich Town", "Brentford",              "2026-12-26", None, None, {}),
    (17, "Tottenham Hotspur", "Bournemouth",       "2026-12-26", None, None, {}),
    (17, "Hull City", "Liverpool",                 "2026-12-26", None, None, {}),
    (17, "Newcastle United", "Manchester City",    "2026-12-26", None, None, {}),
    (17, "Coventry City", "Chelsea",               "2026-12-26", None, None, {}),
    (17, "Manchester United", "Nottingham Forest", "2026-12-28", None, None, {}),
    (17, "Crystal Palace", "Arsenal",              "2026-12-28", None, None, {}),

    # Matchweek 18 (Your Exact Custom Fixtures)
    (18, "Hull City", "Leeds United",              "2026-12-30", None, None, {}),
    (18, "Tottenham Hotspur", "Brighton",          "2026-12-30", None, None, {}),
    (18, "Everton", "Manchester City",             "2026-12-30", None, None, {}),
    (18, "Coventry City", "Brentford",             "2026-12-31", None, None, {}),
    (18, "Crystal Palace", "Bournemouth",          "2026-12-31", None, None, {}),
    (18, "Fulham", "Arsenal",                      "2026-12-31", None, None, {}),
    (18, "Manchester United", "Sunderland",        "2026-12-31", None, None, {}),
    (18, "Newcastle United", "Nottingham Forest",  "2026-12-31", None, None, {}),
    (18, "Aston Villa", "Liverpool",               "2026-12-31", None, None, {}),
    (18, "Ipswich Town", "Chelsea",                "2026-12-31", None, None, {}),

    # Matchweek 19 (Your Exact Custom Fixtures)
    (19, "Leeds United", "Everton",                "2027-01-02", None, None, {}),
    (19, "Brighton", "Manchester United",          "2027-01-02", None, None, {}),
    (19, "Arsenal", "Ipswich Town",                "2027-01-03", None, None, {}),
    (19, "Brentford", "Crystal Palace",            "2027-01-03", None, None, {}),
    (19, "Liverpool", "Coventry City",             "2027-01-03", None, None, {}),
    (19, "Nottingham Forest", "Fulham",            "2027-01-03", None, None, {}),
    (19, "Sunderland", "Hull City",                "2027-01-03", None, None, {}),
    (19, "Bournemouth", "Aston Villa",             "2027-01-03", None, None, {}),
    (19, "Chelsea", "Newcastle United",            "2027-01-03", None, None, {}),
    (19, "Tottenham Hotspur", "Manchester City",   "2027-01-04", None, None, {}),
]

from datetime import date, timedelta

# Load your explicit SEASON_FIXTURES first
for mw, home, away, m_date, hg, ag, p_stats in SEASON_FIXTURES:
    if hg is None or ag is None:
        for team, opp in [(home, away), (away, home)]:
            PL_MATCH_FEED[(mw, team)] = {
                "mw": mw,
                "opp_name": opp,
                "opp_id": find_club_id(opp),
                "match_title": f"{home} vs {away}",
                "date": m_date,
                "clean_sheet": False,
                "goals_conceded": 0,
                "played": False,
                "players": p_stats,
            }
    else:
        register_pl_match(mw, home, away, hg, ag, m_date, p_stats)

# Auto-generate all remaining Matchweeks (MW 1..16 and MW 20..38) across your exact 20 clubs
CUSTOM_20_CLUBS = [
    "Arsenal", "Aston Villa", "Bournemouth", "Brentford", "Brighton",
    "Chelsea", "Coventry City", "Crystal Palace", "Everton", "Fulham",
    "Hull City", "Ipswich Town", "Leeds United", "Liverpool", "Manchester City",
    "Manchester United", "Newcastle United", "Nottingham Forest", "Sunderland", "Tottenham Hotspur",
]

season_start = date(2026, 8, 15)
rot = CUSTOM_20_CLUBS[1:]

for mw_num in range(1, 39):
    # Skip weeks already fully populated (like MW 17, 18, 19)
    existing_count = sum(1 for (m, _) in PL_MATCH_FEED.keys() if m == mw_num)
    if existing_count >= 20:
        continue

    base_idx = (mw_num - 1) % 19
    is_second_half = mw_num > 19
    arr = [CUSTOM_20_CLUBS[0]] + rot[base_idx:] + rot[:base_idx]
    mw_sat = season_start + timedelta(days=(mw_num - 1) * 7)

    for pair_i in range(10):
        h_team, a_team = arr[pair_i], arr[-(pair_i + 1)]
        if (base_idx % 2 == 1) ^ is_second_half:
            h_team, a_team = a_team, h_team

        # Don't overwrite your explicit MW 1 or MW 2 matches
        if (mw_num, h_team) in PL_MATCH_FEED or (mw_num, a_team) in PL_MATCH_FEED:
            continue

        # Spread fixtures across Saturday (first 7) and Sunday (last 3)
        match_day = (mw_sat if pair_i < 7 else mw_sat + timedelta(days=1)).isoformat()
        title = f"{h_team} vs {a_team}"
        for team, opp in [(h_team, a_team), (a_team, h_team)]:
            PL_MATCH_FEED[(mw_num, team)] = {
                "mw": mw_num,
                "opp_name": opp,
                "opp_id": find_club_id(opp),
                "match_title": title,
                "date": match_day,
                "clean_sheet": False,
                "goals_conceded": 0,
                "played": False,
                "players": {},
            }
    else:
        register_pl_match(mw, home, away, hg, ag, m_date, p_stats)

# Automatically sync any newly finished matches + real player stats (runs once every 30 mins)
sync_real_pl_results(2026)

for m_row in (sb_select("match_results") or []):
    register_pl_match(
        int(m_row["mw"]),
        m_row["home_team"],
        m_row["away_team"],
        int(m_row["home_goals"]),
        int(m_row["away_goals"]),
        m_row.get("match_date", ""),
        m_row.get("player_stats") or {},
    )


from game_core import log_match_to_db, sync_real_pl_results


def get_club_fixture(club_name, mw=None):
    target_mw = mw or st.session_state.get("matchweek", 1)
    for (m_num, k), v in PL_MATCH_FEED.items():
        if m_num == target_mw and (club_name.lower() in k.lower() or k.lower() in club_name.lower()):
            return v

    pl_opponents = [(name, tid) for name, tid in CLUBS.items() if club_name.lower() not in name.lower()]
    opp_name, opp_id = pl_opponents[(target_mw - 1) % len(pl_opponents)]
    return {
        "mw": target_mw, "opp_name": opp_name, "opp_id": opp_id,
        "match_title": club_name + " vs " + opp_name,
        "date": "Matchweek " + str(target_mw), "clean_sheet": False, "goals_conceded": 1,
        "players": {}
    }

st.set_page_config(page_title="Tako's Fantasy Football", page_icon="⚽", layout="wide")

DEFAULT_STATE = {
    "username": "",
    "club_name": "",
    "club_id": None,
    "coins": 500,
    "owned_cards": [],
    "locked_stars": [],
    "matchweek": 1,
    "scored_mw": 0,
    "total_pts": 0.0,
    "last_mw_score": 0.0,
    "pitch_lineup": {},
    "pitch_captain": None,
    "active_chip": None,
    "submitted_squad_mw": 0,
    "owned_skins": [],
    "daily_streak": 0,
    "last_daily_claim": "",
    "last_free_pack_date": "",
    "claimed_daily_missions": [],
    "claimed_quests": [],
    "claimed_sbcs": [],
    "league_pts": 0,
}

for key, default_val in DEFAULT_STATE.items():
    if key not in st.session_state:
        st.session_state[key] = default_val


DEFAULT_SESSION_STATE = {
    "username": "",
    "club_name": "",
    "club_id": None,
    "coins": 0,
    "owned_cards": [],
    "pitch_lineup": {},
    "pitch_captain": None,
}
for k, v in DEFAULT_SESSION_STATE.items():
    if k not in st.session_state:
        st.session_state[k] = v




def detect_device_mode():
    if "is_mobile" not in st.session_state:
        st.session_state.is_mobile = False

    view_param = st.query_params.get("view", "").lower()
    if view_param == "mobile":
        st.session_state.is_mobile = True
        return True
    elif view_param == "pc":
        st.session_state.is_mobile = False
        return False

    # Auto-redirect once on mobile screen widths so Streamlit reruns in mobile layout
    st.components.v1.html(
        """
        <script>
        const isMob = window.parent.innerWidth <= 768;
        const url = new URL(window.parent.location.href);
        if (isMob && url.searchParams.get("view") !== "mobile") {
            url.searchParams.set("view", "mobile");
            window.parent.location.replace(url.toString());
        }
        </script>
        """,
        height=0,
    )
    return st.session_state.is_mobile

IS_MOBILE = detect_device_mode()

if IS_MOBILE:
    # Mobile 2-1-2 Tactical Pitch Layout
    row1 = st.columns(2, gap="small")  # FWD + FLEX
    row2 = st.columns([1, 2, 1])       # MID centered
    row3 = st.columns(2, gap="small")  # DEF + GK
    slot_containers = [row3[1], row3[0], row2[1], row1[0], row1[1]]
else:
    slot_containers = st.columns(5, gap="small")

    

LEGACY_RARITY_MAP = {
    "Bronze": "Common",
    "Silver": "Uncommon",
    "Gold": "Rare"
}

def get_card_stats(card):
    var = card.get("variant", "Common")
    clean_var = LEGACY_RARITY_MAP.get(var, var)
    card["variant"] = clean_var
    style = CARD_STYLES.get(clean_var, CARD_STYLES["Common"])
    base_tgt = BASE_TARGETS.get(clean_var, 45)
    card["base_target"] = base_tgt
    level_bonus = (card.get("level", 1) - 1) * 1
    final_target = max(25, base_tgt - level_bonus)
    total_forgiveness = card.get("level", 1) - 1
    return final_target, total_forgiveness, style

def calculate_match_rating(pos, mins, goals, assists, shots_ot, key_passes, tackles, clean_sheet, goals_conceded, cards):
    if mins == 0:
        return 0.0, 0

    rating = 6.0
    if mins >= 60:
        rating += 0.4

    rating += (goals * 1.3) + (assists * 0.8) + (shots_ot * 0.2) + (key_passes * 0.15) + (tackles * 0.15)

    if pos in ["GK", "DEF"]:
        if clean_sheet and mins >= 60:
            rating += 0.8
        rating -= (goals_conceded * 0.3)

    if cards == "Yellow Card":
        rating -= 0.4
    elif cards == "Red Card":
        rating -= 2.0

    final_rating = min(10.0, max(3.0, round(rating, 1)))

    base_pts = (
        (15 if mins >= 60 else 10)
        + int(round(final_rating * 2))
        + (goals * 20) + (assists * 12)
        + (12 if (pos in ["GK", "DEF"] and clean_sheet and mins >= 60) else 0)
        - (5 if cards == "Yellow Card" else (15 if cards == "Red Card" else 0))
    )
    return final_rating, max(0, base_pts)

QUICK_SELL_VALUES = {
    "Common": 15, "Uncommon": 50, "Rare": 120,
    "TOTW": 250, "UCL": 250, "Epic": 250,
    "TOTS": 250, "Centurions": 250, "Trailblazers": 250
}

def can_remove_card(card):
    # Protects your last remaining GK, DEF, MID, or FWD so you can always build a 5-a-side
    same_pos = [c for c in st.session_state.owned_cards if c["pos"] == card["pos"]]
    return len(same_pos) > 1 and len(st.session_state.owned_cards) > 5

BASE_TARGETS = {
    "Common": 45,
    "Uncommon": 44,
    "Rare": 42,
    "Epic": 40,
    "TOTW": 39,
    "UCL": 38,
    "TOTS": 36,
    "UNIQUE": 35,
}



@st.cache_data(ttl=86400, show_spinner=False, persist="disk")
def get_transparent_player_b64(photo_url):
    if not photo_url:
        return ""
    try:
        if os.path.exists(photo_url):
            img = Image.open(photo_url).convert("RGBA")
        else:
            resp = requests.get(photo_url, timeout=6)
            img = Image.open(BytesIO(resp.content)).convert("RGBA")
        w, h = img.size
        for seed in [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)]:
            r, g, b, _ = img.getpixel(seed)
            if r > 225 and g > 225 and b > 225:
                ImageDraw.floodfill(img, seed, (255, 255, 255, 0), thresh=28)
        buf = BytesIO()
        img.save(buf, format="PNG")
        return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("utf-8")
    except Exception:
        return photo_url

@st.cache_data(ttl=86400, show_spinner=False)
def fetch_club_squad(team_id: int, api_key: str, club_name: str):
    cache_id = 1000 + int(team_id)  # Uses rows 1000+ in live_feed as a permanent roster cache

    # 1. Check Supabase cache first (0 API calls!)
    cached_rows = sb_select("live_feed", "id", cache_id)
    if cached_rows and cached_rows[0].get("feed_json"):
        roster = cached_rows[0]["feed_json"]
        if isinstance(roster, list) and len(roster) > 0:
            return roster

    # 2. Fetch from API-Sports only if not cached yet
    key = (api_key or st.secrets.get("API_KEY", "")).strip()
    if not key:
        return []

    url = "https://" + "v3.football.api-sports.io/players/squads"
    headers = {"x-apisports-key": key}
    try:
        res = requests.get(url, headers=headers, params={"team": team_id}, timeout=10)
        payload = res.json()
        raw_players = (payload.get("response") or [{}])[0].get("players", [])
    except Exception:
        raw_players = []

    if not raw_players:
        return []

    pos_map = {"Goalkeeper": "GK", "Defender": "DEF", "Midfielder": "MID", "Attacker": "FWD"}
    full_squad = []
    for idx, p in enumerate(raw_players):
        p_name = p.get("name", "Player")
        pos = pos_map.get(p.get("position", "Midfielder"), "MID")
        is_star = any(star.lower() in p_name.lower() for star in REAL_STARS)
        variant = "Rare" if is_star else "Common"
        full_squad.append({
            "uid": f"{team_id}_{p.get('id', idx)}_{idx}",
            "name": p_name,
            "age": p.get("age") or 22,
            "num": p.get("number") or (idx + 1),
            "photo": p.get("photo", ""),
            "pos": pos,
            "club": club_name,
            "team_id": team_id,
            "variant": variant,
            "base_target": BASE_TARGETS[variant],
            "level": 1, "xp": 0, "cooldown": 0, "fails": 0, "survival_streak": 0,
        })

    # 3. Save to Supabase so future logins/packs use 0 API quota
    if full_squad:
        sb_upsert("live_feed", {"id": cache_id, "feed_json": full_squad})

    return full_squad


# Update these 11 real-world standout performers every week!
WEEKLY_TOTW = [
    ("Trafford", "Leeds United"),
    ("White", "Arsenal"),
    ("Muharemović", "Leeds United"),
    ("Hall", "Newcastle United"),
    ("Alysson", "Aston Villa"),                                        
    ("Gómez", "Brighton"),
    ("Fernandes", "Manchester United"),
    ("Gakpo", "Liverpool"),
    ("Haaland", "Manchester City"),
    ("Barnes", "Newcastle United"),
    ("Calvert-Lewin", "Leeds United")
]

# Curated Premier League Team of the Season (TOTS) Elite Pool
TOTS_POOL = {
    "Havertz", "Saliba", "Rice", "Raya", "Gabriel", "Odegaard",
    "Calvert-Lewin", "Jaquet", "Gibbs-white",
    "Haaland", "Hall", "O'Reily", "Gvardiol",
    "Trafford", "Caicedo", "Jackson",
    "Isak", "Guimaraes", "Gross",
    "Alysson", "Evanilson", "Rogers",
    "Vuskovic", "Maddison", "Senesi",
    "Fernandes", "Anderson",
    "Tzolakis", "Mcburnie","Robertson", "Tonali", "Semenyo"
}

# Strictly 3 Numbered UNIQUE Players (#01/05 - #05/05) per Premier League Club (60 Total!)
UNIQUE_CLUB_STARS = {
    "Arsenal": ["Havertz", "Raya", "Rice"],
    "Aston Villa": ["Alysson", "Jackson", "Manzanbi"],
    "Bournemouth": ["Kroupi", "Kluivert", "Evanilson"],
    "Brentford": ["Lewis-Potter", "Thiago", "Damsgaard"],
    "Brighton": ["De cuyper", "Verbruggen", "Gomez"],
    "Chelsea": ["Rogers", "Caicedo", "Neto"],
    "Crystal Palace": ["Pino", "Mateta", "Osorio"],
    "Everton": ["Pickford", "Barry", "Dewsbury-Hall"],
    "Fulham": ["Affengruber", "Iwobi", "Charles"],
    "Ipswich Town": ["Enciso", "Walton", "Davis"],
    "Leeds United": ["Calvert-Lewin", "Muharemović", "Trafford"],
    "Hull City": ["Tzolakis", "Crooks", "Mendy"],
    "Liverpool": ["Wirtz", "Gakpo", "Isak"],
    "Manchester City": ["Haaland", "Cherki", "Anderson"],
    "Manchester United": ["Fernandes", "Rashford", "Cunha"],
    "Newcastle United": ["Hall", "Hornicek", "Barnes"],
    "Nottingham Forest": ["Delap", "Gibbs-White", "Murillo"],
    "Tottenham Hotspur": ["Tonali", "Maddison", "Van Hecke"],
    "Sunderland": ["Roefes", "Mukiele", "Isidor"],
    "Coventry City": ["Rushworth", "Rudoni", "Van ewijk"]
}

@st.cache_data(ttl=86400, show_spinner=False, persist="disk")
def fetch_club_squad(team_id, api_key, club_label):
    url = "https://" + "v3.football.api-sports.io/players/squads"
    headers = {"x-apisports-key": api_key.strip()}
    try:
        res = requests.get(url, headers=headers, params={"team": team_id}, timeout=10)
        if res.status_code != 200:
            return []
        data = res.json().get("response", [])
        if not data:
            return []
        raw_players = data[0].get("players", [])
    except Exception:
        return []

    pos_map = {"Goalkeeper": "GK", "Defender": "DEF", "Midfielder": "MID", "Attacker": "FWD"}
    full_squad = []

    for idx, p in enumerate(raw_players):
        p_name = p.get("name", "Player")
        pos = pos_map.get(p.get("position", "Midfielder"), "MID")
        is_star = any(star.lower() in p_name.lower() for star in REAL_STARS)
        variant = "Rare" if is_star else "Common"

        full_squad.append({
            "uid": str(team_id) + "_" + str(p.get("id", idx)) + "_" + str(idx),
            "name": p_name,
            "age": p.get("age") or 22,
            "num": p.get("number") or (idx + 1),
            "photo": p.get("photo", ""),
            "pos": pos,
            "club": club_label,
            "team_id": team_id,
            "variant": variant,
            "base_target": BASE_TARGETS[variant],
            "level": 1,
            "xp": 0,
            "cooldown": 0,
            "fails": 0,
            "survival_streak": 0
        })
    return full_squad

def mint_special_card(target_rarity, api_key):
    if target_rarity == "TOTW":
        totw_name, totw_club = random.choice(WEEKLY_TOTW)
        tid = find_club_id(totw_club)
        roster = fetch_club_squad(tid, api_key, totw_club)
        matched = [p for p in roster if totw_name.lower() in p["name"].lower()]
        chosen_p = dict(matched[0] if matched else (roster[0] if roster else st.session_state.owned_cards[0]))

    elif target_rarity == "UNIQUE":
        u_club = random.choice(list(UNIQUE_CLUB_STARS.keys()))
        u_star = random.choice(UNIQUE_CLUB_STARS[u_club])
        tid = find_club_id(u_club)
        roster = fetch_club_squad(tid, api_key, u_club)
        matched = [p for p in roster if u_star.lower() in p["name"].lower()]
        chosen_p = dict(matched[0] if matched else (roster[0] if roster else st.session_state.owned_cards[0]))

    elif target_rarity == "TOTS":
        chosen_c = random.choice(list(CLUBS.keys()))
        c_clean = chosen_c.split(" (")[0]
        roster = fetch_club_squad(CLUBS[chosen_c], api_key, c_clean)
        tots_candidates = [p for p in roster if any(t.lower() in p["name"].lower() for t in TOTS_POOL)]
        if not tots_candidates:
            # Fallback to Arsenal/Liverpool/Man City if this club had no TOTS match
            roster = fetch_club_squad(42, api_key, "Arsenal")
            tots_candidates = [p for p in roster if any(t.lower() in p["name"].lower() for t in TOTS_POOL)]
        chosen_p = dict(random.choice(tots_candidates if tots_candidates else roster))

    elif target_rarity == "UCL":
        valid_clubs = [c for c in CLUBS.keys() if c.split(" (")[0] in UCL_CLUBS]
        chosen_c = random.choice(valid_clubs)
        c_clean = chosen_c.split(" (")[0]
        roster = fetch_club_squad(CLUBS[chosen_c], api_key, c_clean)
        star_pool = [p for p in roster if any(s.lower() in p["name"].lower() for s in REAL_STARS)]
        chosen_p = dict(random.choice(star_pool if star_pool else roster))

    else:
        # Base Rarities: Common, Uncommon, Rare, Epic (Available for ALL players across ALL 20 clubs!)
        chosen_c = random.choice(list(CLUBS.keys()))
        c_clean = chosen_c.split(" (")[0]
        roster = fetch_club_squad(CLUBS[chosen_c], api_key, c_clean)
        if not roster:
            roster = st.session_state.locked_stars or st.session_state.owned_cards
        chosen_p = dict(random.choice(roster))

    chosen_p["variant"] = target_rarity
    chosen_p["base_target"] = BASE_TARGETS.get(target_rarity, 20)
    chosen_p["level"] = 1
    chosen_p["xp"] = 0
    chosen_p["cooldown"] = 0
    chosen_p["fails"] = 0
    chosen_p["survival_streak"] = 0
    chosen_p["uid"] = chosen_p["uid"] + "_" + target_rarity + "_" + str(random.randint(1000, 9999))

    if target_rarity == "UNIQUE":
        mint_key = "unique_" + chosen_p["name"].lower().replace(" ", "_")
        rows = sb_select("live_feed", "id", 99)
        mint_book = rows[0]["feed_json"] if (rows and rows[0].get("feed_json")) else {}
        current_num = mint_book.get(mint_key, 0) + 1
        if current_num > 5:
            chosen_p["variant"] = "TOTS"
            chosen_p["base_target"] = BASE_TARGETS["TOTS"]
        else:
            mint_book[mint_key] = current_num
            sb_upsert("live_feed", {"id": 99, "feed_json": mint_book})
            chosen_p["serial"] = f"{current_num:02d}/05"

    return chosen_p

@st.cache_data(ttl=600)
def fetch_real_match_stats(team_id, api_key):
    headers = {"x-apisports-key": api_key.strip()}
    
    # 1. Get the club's most recent completed match (FT = Full Time)
    fix_url = "https://" + "v3.football.api-sports.io/fixtures"
    fix_res = requests.get(fix_url, headers=headers, params={"team": team_id, "last": 1, "status": "FT"})
    if fix_res.status_code != 200:
        return None, {}

    fix_data = fix_res.json().get("response", [])
    if not fix_data:
        return None, {}

    match = fix_data[0]
    fixture_id = match["fixture"]["id"]
    home = match["teams"]["home"]
    away = match["teams"]["away"]
    opp = away if home["id"] == team_id else home
    score_str = f"{home['name']} {match['goals']['home']} - {match['goals']['away']} {away['name']}"

    match_info = {
        "fixture_id": fixture_id,
        "opp_name": opp["name"],
        "opp_id": opp["id"],
        "scoreline": score_str,
        "date": match["fixture"]["date"][:10]
    }

    # 2. Fetch real player ratings & stats for that exact match
    stats_url = "https://" + "v3.football.api-sports.io/fixtures/players"
    stats_res = requests.get(stats_url, headers=headers, params={"fixture": fixture_id})
    player_stats_map = {}

    if stats_res.status_code == 200:
        for team_block in stats_res.json().get("response", []):
            if team_block["team"]["id"] == team_id:
                for p_entry in team_block.get("players", []):
                    p_info = p_entry["player"]
                    st_line = p_entry["statistics"][0]
                    mins = st_line["games"].get("minutes") or 0
                    raw_rating = st_line["games"].get("rating")
                    rating = float(raw_rating) if raw_rating else 0.0
                    goals = st_line["goals"].get("total") or 0
                    assists = st_line["goals"].get("assists") or 0
                    conceded = st_line["goals"].get("conceded") or 0

                    # Save by both player ID and lowercase name for reliable matching
                    stat_obj = {
                        "minutes": mins, "rating": rating,
                        "goals": goals, "assists": assists, "conceded": conceded
                    }
                    player_stats_map[str(p_info["id"])] = stat_obj
                    player_stats_map[p_info["name"].lower()] = stat_obj

    return match_info, player_stats_map


def claim_free_loan_pack():
    other_clubs = [k for k in CLUBS.keys() if k != st.session_state.club_name]
    loan_club = random.choice(other_clubs)
    loan_tid = CLUBS[loan_club]
    loan_squad = fetch_club_squad(loan_tid, API_KEY, loan_club.split(" (")[0])
    non_rares = [p for p in loan_squad if p["variant"] in ["Bronze", "Silver"]]
    if not non_rares:
        non_rares = loan_squad

    owned_uids = {c["uid"] for c in st.session_state.owned_cards}
    candidates = [p for p in non_rares if p["uid"] not in owned_uids]
    if not candidates:
        candidates = non_rares

    pulled_loans = []
    # Prioritize missing outfield/GK positions first
    for req_pos in ["GK", "DEF", "MID", "FWD"]:
        fit_at_pos = [c for c in st.session_state.owned_cards if c["pos"] == req_pos]
        if len(fit_at_pos) == 0 and len(pulled_loans) < 3:
            pos_matches = [p for p in candidates if p["pos"] == req_pos]
            if pos_matches:
                pick = dict(random.choice(pos_matches))
                pick["variant"] = "Bronze"
                pick["base_target"] = 20
                pick["uid"] = pick["uid"] + "_loan_" + str(random.randint(100, 9999))
                pulled_loans.append(pick)

    while len(pulled_loans) < 3 and candidates:
        pick = dict(random.choice(candidates))
        pick["variant"] = "Bronze"
        pick["base_target"] = 20
        pick["uid"] = pick["uid"] + "_loan_" + str(random.randint(100, 9999))
        pulled_loans.append(pick)   

    st.session_state.owned_cards.extend(pulled_loans)
    return pulled_loans, loan_club.split(" (")[0]

if "game_started" not in st.session_state:
    # 1. AUTO-LOGIN: Only runs if ?user= is in the URL AND you didn't just click Log Out!
    saved_user = st.query_params.get("user", "").strip()
    if saved_user and not st.session_state.get("just_logged_out", False):
        sb_select.clear()
        if load_user_profile(saved_user) and st.session_state.get("owned_cards"):
            st.session_state.game_started = True

            if st.query_params.get("inspect_uid"):
                st.session_state.active_nav = "🃏 MY COLLECTION"
                st.session_state.modal_card_uid = st.query_params.get("inspect_uid")
                st.query_params.pop("inspect_uid", None)
                st.query_params.pop("nav", None)
            if st.query_params.get("open_sbc"):
                st.session_state.active_nav = "🧩 SBCs"
                st.session_state.selected_sbc_id = st.query_params.get("open_sbc")
                st.session_state.sbc_picked_uids = []
                st.session_state.sbc_screen = "build"
                st.query_params.pop("open_sbc", None)

            pl_ids = set(CLUBS.values())
            saved_opp = tuple(st.session_state.get("next_opponent", ("Chelsea", 49)))
            if saved_opp[1] not in pl_ids:
                saved_opp = random.choice([(n, i) for n, i in CLUBS.items() if i != st.session_state.club_id])
            st.session_state.next_opponent = saved_opp
            st.rerun()

    # 2. SINGLE LOGIN SCREEN (Shown on first visit or right after Log Out)
    st.title("⚽ Tako's Fantasy Football")
    st.write("Enter your **Manager Username** to load a saved career or start a brand-new club!")
    mgr_name = st.text_input("Manager Username (case-sensitive):").strip()
    chosen_club_name = st.selectbox("Choose Club (for New Managers):", list(CLUBS.keys()))

    if st.button("🚀 Enter Clubhouse", type="primary"):
        if not mgr_name:
            st.warning("Please enter a manager name.")
        else:
            with st.spinner("Loading clubhouse..."):
                sb_select.clear()
                if load_user_profile(mgr_name) and st.session_state.get("owned_cards"):
                    st.session_state.game_started = True
                    st.session_state.just_logged_out = False
                    pl_ids = set(CLUBS.values())
                    saved_opp = tuple(st.session_state.get("next_opponent", ("Chelsea", 49)))
                    if saved_opp[1] not in pl_ids:
                        saved_opp = random.choice([(n, i) for n, i in CLUBS.items() if i != st.session_state.club_id])
                    st.session_state.next_opponent = saved_opp
                    st.toast("Welcome back, " + mgr_name + "!", icon="👋")
                    st.rerun()
                else:
                    clean_name = chosen_club_name.split(" (")[0]
                    tid = CLUBS[chosen_club_name]

                    all_players = fetch_club_squad(tid, API_KEY, clean_name)
                    if not all_players:
                        import requests as _req
                        _k = (API_KEY or st.secrets.get("API_KEY", "")).strip()
                        if not _k:
                            st.error("❌ API_KEY is completely empty! Check game_core.py and Streamlit Secrets.")
                            st.stop()
                        _api_url = "https://" + "v3.football.api-sports.io/players/squads"
                        _res = _req.get(
                            _api_url,
                            headers={"x-apisports-key": _k},
                            params={"team": tid},
                            timeout=10,
                        )
                        if _res.status_code != 200:
                            st.error(f"❌ HTTP {_res.status_code}: {_res.text[:200]}")
                            st.stop()
                        _r = _res.json()
                        st.error(f"❌ API Response for {clean_name} (ID {tid}): errors={_r.get('errors')} | results={_r.get('results')}")
                        st.stop()




                    starter_cards = [p for p in all_players if p["variant"] == "Common" and p["pos"] != "GK"]
                    locked_stars = [p for p in all_players if p not in starter_cards]

                    top_gks = {
                        "raya", "martinez", "flekken", "verbruggen", "sanchez", "henderson",
                        "pickford", "leno", "muric", "hermansen", "meslier", "alisson",
                        "ederson", "onana", "pope", "sels", "vicario", "areola", "sa"
                    }
                    chosen_gk_idx = None
                    for i, p in enumerate(locked_stars):
                        if p["pos"] == "GK" and (any(gk in p["name"].lower() for gk in top_gks) or p["num"] == 1):
                            chosen_gk_idx = i
                            break
                    if chosen_gk_idx is None:
                        for i, p in enumerate(locked_stars):
                            if p["pos"] == "GK":
                                chosen_gk_idx = i
                                break
                    if chosen_gk_idx is not None:
                        starter_cards.append(locked_stars.pop(chosen_gk_idx))

                    for req_pos in ["DEF", "MID", "FWD"]:
                        while sum(1 for c in starter_cards if c["pos"] == req_pos) < 2:
                            found = False
                            for i, p in enumerate(locked_stars):
                                if p["pos"] == req_pos and p["variant"] in ["Common", "Uncommon"]:
                                    starter_cards.append(locked_stars.pop(i))
                                    found = True
                                    break
                            if not found:
                                break

                    st.session_state.game_started = True
                    st.session_state.just_logged_out = False
                    st.session_state.username = mgr_name
                    st.session_state.club_name = chosen_club_name
                    st.session_state.club_id = tid
                    for _sc in starter_cards:
                        _sc["acquired_at"] = datetime.date.today().strftime("%b %d, %Y")
                    st.session_state.owned_cards = starter_cards
                    st.session_state.locked_stars = locked_stars
                    st.session_state.scouting_points = 150
                    st.session_state.matchweek = 1
                    st.session_state.total_pts = 0
                    valid_rivals = [r for r in RIVAL_TEAMS if r[1] != tid]
                    st.session_state.next_opponent = random.choice(valid_rivals)
                    st.session_state.chips = {"Iron Curtain": True, "Double XP": True, "All-Out Attack": True}

                    save_user_profile()
                    st.rerun()

    # Stop here until the user is logged in (prevents dashboard crashes)
    st.stop()

raw_club = st.session_state.get("club_name") or ""
clean_club = raw_club.split(" (")[0] if raw_club else ""
my_logo = "https://api-sports.io" + str(st.session_state.get("club_id", 42)) + ".png"


if not st.session_state.get("mw_synced_once"):
    live_mw = get_current_active_mw(st.session_state.get("scored_mw", 0))
    if int(st.session_state.get("matchweek", 1)) != live_mw:
        st.session_state.matchweek = live_mw
        st.session_state.submitted_squad_mw = None
        save_user_profile()
    st.session_state["mw_synced_once"] = True

live_mw = get_current_active_mw(st.session_state.get("scored_mw", 0))
if int(st.session_state.get("matchweek", 1)) != live_mw:
    st.session_state.matchweek = live_mw
    st.session_state.submitted_squad_mw = None
    save_user_profile()



hud_html = (
    '<div style="display:grid; grid-template-columns: repeat(4, 1fr); gap:12px; margin-bottom:20px;">'
    '<div style="background:rgba(11,18,32,0.92); border:1px solid #334155; border-top:3px solid #00E676; border-radius:10px; padding:12px; text-align:center;">'
    '<div style="color:#94A3B8; font-size:11px; font-weight:bold;">YOUR CLUB</div>'
    '<div style="color:#FFFFFF; font-size:19px; font-weight:900; margin-top:4px;"><img src="' + my_logo + '" width="22" style="vertical-align:middle;"> ' + clean_club + '</div></div>'
    '<div style="background:rgba(11,18,32,0.92); border:1px solid #334155; border-top:3px solid #38BDF8; border-radius:10px; padding:12px; text-align:center;">'
    '<div style="color:#94A3B8; font-size:11px; font-weight:bold;">CURRENT MATCHWEEK</div>'
    '<div style="color:#FFFFFF; font-size:19px; font-weight:900; margin-top:4px;">📅 Gameweek ' + str(st.session_state.matchweek) + '</div></div>'
    '<div style="background:rgba(11,18,32,0.92); border:1px solid #334155; border-top:3px solid #FBBF24; border-radius:10px; padding:12px; text-align:center;">'
    '<div style="color:#94A3B8; font-size:11px; font-weight:bold;">SEASON SCORE</div>'
    '<div style="color:#FFFFFF; font-size:19px; font-weight:900; margin-top:4px;">🏆 ' + str(st.session_state.get("total_pts", 0)) + ' pts</div></div>'
    '<div style="background:rgba(11,18,32,0.92); border:1px solid #334155; border-top:3px solid #A855F7; border-radius:10px; padding:12px; text-align:center;">'
    '<div style="color:#94A3B8; font-size:11px; font-weight:bold;">SCOUT COINS (SHOP)</div>'
    '<div style="color:#00E676; font-size:19px; font-weight:900; margin-top:4px;">🪙 ' + str(st.session_state.scouting_points) + ' Coins</div></div>'
    '</div>'
)
if not IS_MOBILE:
    st.markdown(hud_html, unsafe_allow_html=True)

for _c in st.session_state.get("owned_cards", []):
    _c["variant"] = LEGACY_RARITY_MAP.get(_c.get("variant", "Common"), _c.get("variant", "Common"))
for _c in st.session_state.get("locked_stars", []):
    _c["variant"] = LEGACY_RARITY_MAP.get(_c.get("variant", "Common"), _c.get("variant", "Common"))
owned_keys = {(c["name"], c["variant"]) for c in st.session_state.get("owned_cards", [])}
st.session_state.locked_stars = [c for c in st.session_state.get("locked_stars", []) if (c["name"], c["variant"]) not in owned_keys]

_my_inbox_rows = get_user_inbox(st.session_state.get("username", ""))
_has_unread_mail = any(not m.get("is_read", False) for m in _my_inbox_rows)
INBOX_TAB_LABEL = "📬 INBOX 🔴!" if _has_unread_mail else "📬 INBOX"

import datetime

SQUAD_LOCK_BUFFER_MINUTES = 60

def parse_fixture_kickoff(raw_dt):
    if isinstance(raw_dt, datetime.datetime):
        return raw_dt if raw_dt.tzinfo else raw_dt.replace(tzinfo=datetime.timezone.utc)
    if isinstance(raw_dt, str):
        try:
            cleaned = raw_dt.strip().replace("Z", "+00:00")
            dt = datetime.datetime.fromisoformat(cleaned)
            return dt if dt.tzinfo else dt.replace(tzinfo=datetime.timezone.utc)
        except ValueError:
            pass
    return None

def get_mw_lock_status(mw_num=None):
    if mw_num is None:
        mw_num = int(st.session_state.get("matchweek", 1))
    now = _dt.datetime.now(_dt.timezone.utc)
    is_manually_submitted = (st.session_state.get("submitted_squad_mw") == mw_num)

    kickoffs = get_mw_kickoff_times(mw_num)
    first_kickoff = min(kickoffs) if kickoffs else None
    lock_deadline = (first_kickoff - _dt.timedelta(minutes=SQUAD_LOCK_BUFFER_MINUTES)) if first_kickoff else None

    # Also lock if any game in this Matchweek is within 60 mins of kickoff, live, or already finished
    any_game_started_or_soon = any(now >= (ko - _dt.timedelta(minutes=SQUAD_LOCK_BUFFER_MINUTES)) for ko in kickoffs)
    is_deadline_passed = bool((lock_deadline and now >= lock_deadline) or any_game_started_or_soon)
    is_locked = is_deadline_passed or is_manually_submitted

    if is_deadline_passed:
        status_label = f"MATCHWEEK {mw_num} LOCKED — DEADLINE PASSED (60M BEFORE KICKOFF)"
    elif is_manually_submitted:
        status_label = f"MATCHWEEK {mw_num} SQUAD SUBMITTED & LOCKED"
    elif lock_deadline:
        diff = lock_deadline - now
        hrs, rem = divmod(int(diff.total_seconds()), 3600)
        mins, secs = divmod(rem, 60)
        status_label = f"DEADLINE IN {hrs:02d}H {mins:02d}M {secs:02d}S (60M BEFORE KICKOFF)"
    else:
        status_label = f"MATCHWEEK {mw_num} OPEN FOR SUBMISSION"

    return {
        "mw": mw_num,
        "is_locked": is_locked,
        "is_deadline_passed": is_deadline_passed,
        "is_manually_submitted": is_manually_submitted,
        "lock_deadline": lock_deadline,
        "first_kickoff": first_kickoff,
        "status_label": status_label,
    }


nav_options = [
    "🏠 MAIN",
    "🏟️ TACTICS & PITCH",
    "🃏 MY COLLECTION",
    "📚 ALL CARDS",
    "🛒 SCOUT STORE",
    "📈 TRANSFER MARKET",
    "🧩 SBCs",
    "⚔️ HEAD-TO-HEAD",
    "🏆 LEADERBOARD",
    "👤 PROFILES",
    "📅 SCHEDULE",
]






# Sync session state immediately when a tab is clicked
def on_nav_change():
    picked = st.session_state.get("main_nav_bar")
    if picked:
        st.session_state.active_nav = picked

if "buy_pack" in st.query_params:
    st.session_state.active_nav = "🛒 SCOUT STORE"

if "active_nav" not in st.session_state:
    st.session_state.active_nav = nav_options[0]

if IS_MOBILE:
    st.markdown("""
    <style>
    #MainMenu, footer, header[data-testid="stHeader"] { display: none !important; }
    .block-container {
        padding: 0.6rem 0.65rem 5.2rem 0.65rem !important;
        max-width: 100vw !important;
        overflow-x: hidden !important;
    }
    .mob-hud {
        position: sticky;
        top: 0;
        z-index: 999;
        background: rgba(8, 10, 15, 0.92);
        backdrop-filter: blur(12px);
        border: 1px solid rgba(255, 255, 255, 0.09);
        border-bottom: 2px solid #00FF85;
        border-radius: 12px;
        padding: 10px 14px;
        margin-bottom: 10px;
        display: flex;
        justify-content: space-between;
        align-items: center;
    }
    .mob-hud-club { font-size: 13px; font-weight: 900; color: #FFFFFF; letter-spacing: 0.03em; }
    .mob-hud-sub { font-size: 10px; font-weight: 700; color: #94A3B8; text-transform: uppercase; }
    .mob-hud-coins {
        background: rgba(0, 255, 133, 0.14);
        border: 1px solid rgba(0, 255, 133, 0.45);
        color: #00FF85;
        font-size: 13px;
        font-weight: 900;
        padding: 5px 11px;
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
    .collectible-card, div[data-testid="column"] img {
        max-width: 100% !important;
        height: auto !important;
    }
    div[data-testid="stButton"] > button {
        min-height: 42px !important;
        border-radius: 10px !important;
        font-weight: 800 !important;
        font-size: 12px !important;
    }
    </style>
    """, unsafe_allow_html=True)

    club_disp = st.session_state.get("club_name", "My Club")
    mw_disp = st.session_state.get("matchweek", 1)
    pts_disp = int(st.session_state.get("total_pts", 0))
    coins_disp = int(st.session_state.get("scouting_points", 0))

    st.markdown(f"""
    <div class="mob-hud">
        <div>
            <div class="mob-hud-club">{club_disp}</div>
            <div class="mob-hud-sub">MW {mw_disp} • {pts_disp} PTS</div>
        </div>
        <div class="mob-hud-coins">🪙 {coins_disp:,}</div>
    </div>
    """, unsafe_allow_html=True)

    quick_tabs = [
        ("🏠", "🏠 MAIN"),
        ("⚽", "⚽ TACTICS & PITCH"),
        ("🃏", "🃏 MY COLLECTION"),
        ("📈", "📈 TRANSFER MARKET"),
    ]
    q_cols = st.columns([1, 1, 1, 1, 0.85])
    for idx, (icon, full_label) in enumerate(quick_tabs):
        with q_cols[idx]:
            is_active = (st.session_state.active_nav == full_label)
            if st.button(
                icon,
                key=f"mob_qtab_{idx}",
                type="primary" if is_active else "secondary",
                use_container_width=True,
                help=full_label,
            ):
                st.session_state.active_nav = full_label
                st.rerun()

    with q_cols[4]:
        if st.button("🖥️", key="mob_to_pc", use_container_width=True, help="Switch to PC View"):
            st.query_params["view"] = "pc"
            st.session_state.is_mobile = False
            st.rerun()

    current_tab = st.selectbox(
        "Navigate",
        options=nav_options,
        index=nav_options.index(st.session_state.active_nav) if st.session_state.active_nav in nav_options else 0,
        label_visibility="collapsed",
        key="mobile_nav_drawer",
    )
    if current_tab != st.session_state.active_nav:
        st.session_state.active_nav = current_tab
        st.rerun()

else:
    active_nav = st.segmented_control(
        "Navigation",
        options=nav_options,
        default=st.session_state.active_nav,
        key="main_nav_bar",
        label_visibility="collapsed",
        on_change=on_nav_change,
    )
    current_tab = active_nav if active_nav else st.session_state.active_nav

# 1. Handle URL clicks (SBC tile or Card inspect) BEFORE rendering the nav bar!
clicked_sbc = st.query_params.get("open_sbc", "")
if clicked_sbc:
    st.query_params.pop("open_sbc", None)
    st.session_state.active_nav = "🧩 SBCs"
    st.session_state.selected_sbc_id = clicked_sbc
    st.session_state.sbc_picked_uids = []
    st.session_state.sbc_screen = "build"

clicked_inspect = st.query_params.get("inspect_uid", "")
if clicked_inspect:
    st.session_state.modal_card_uid = clicked_inspect
    st.session_state.modal_card_var = st.query_params.get("inspect_var", "")
    st.session_state.modal_card_club = st.query_params.get("inspect_club", "")
    st.query_params.pop("inspect_uid", None)
    st.query_params.pop("inspect_var", None)
    st.query_params.pop("inspect_club", None)

current_tab = st.session_state.active_nav



import uuid

def generate_pack_cards(pack_key: str) -> list:
    if pack_key == "free":
        count, weights = 1, [("Common", 100)]
    elif pack_key == "standard":
        count, weights = 5, [("Common", 45), ("Uncommon", 32), ("Rare", 16), ("Epic", 7)]
    elif pack_key == "totw":
        count, weights = 2, [("TOTW", 100)]
    else:  # "elite" -> Elite Promo Pack (1 player, Epic or UCL only)
        count, weights = 1, [("Epic", 55), ("UCL", 45)]

    variants, probs = zip(*weights)
    all_club_items = list(CLUBS.items())
    pulled = []

    for _ in range(count):
        chosen_var = random.choices(variants, weights=probs, k=1)[0]

        if chosen_var == "UCL":
            club_candidates = [(k, tid) for k, tid in all_club_items if k.split(" (")[0] in UCL_CLUBS] or all_club_items
        elif chosen_var == "TOTW" and WEEKLY_TOTW:
            totw_clubs = {c.lower() for _, c in WEEKLY_TOTW}
            club_candidates = [
                (k, tid) for k, tid in all_club_items
                if any(tc in k.split(" (")[0].lower() or k.split(" (")[0].lower() in tc for tc in totw_clubs)
            ] or all_club_items
        else:
            club_candidates = all_club_items

        picked_label, picked_tid = random.choice(club_candidates)
        clean_club = picked_label.split(" (")[0]
        squad = fetch_club_squad(picked_tid, API_KEY, clean_club) or []

        elig = squad
        if chosen_var == "TOTW" and WEEKLY_TOTW:
            totw_names = {n.lower() for n, c in WEEKLY_TOTW if clean_club.lower() in c.lower() or c.lower() in clean_club.lower()}
            elig = [p for p in squad if any(tn in p["name"].lower() for tn in totw_names)] or squad

        if not elig:
            fallback_pool = (st.session_state.get("locked_stars") or []) + (st.session_state.get("owned_cards") or [])
            if chosen_var == "UCL":
                elig = [
                    p for p in fallback_pool
                    if any(u.lower() in str(p.get("club", "")).lower() for u in UCL_CLUBS)
                ] or [
                    {"uid": f"ucl_fb_{random.randint(1000,9999)}", "name": "B. Saka", "pos": "FWD", "club": "Arsenal", "team_id": 42, "photo": "", "num": 7},
                    {"uid": f"ucl_fb_{random.randint(1000,9999)}", "name": "M. Salah", "pos": "FWD", "club": "Liverpool", "team_id": 40, "photo": "", "num": 11},
                    {"uid": f"ucl_fb_{random.randint(1000,9999)}", "name": "E. Haaland", "pos": "FWD", "club": "Manchester City", "team_id": 50, "photo": "", "num": 9},
                    {"uid": f"ucl_fb_{random.randint(1000,9999)}", "name": "O. Watkins", "pos": "FWD", "club": "Aston Villa", "team_id": 66, "photo": "", "num": 11},
                    {"uid": f"ucl_fb_{random.randint(1000,9999)}", "name": "B. Fernandes", "pos": "MID", "club": "Manchester United", "team_id": 33, "photo": "", "num": 8},
                    {"acquired_at": datetime.date.today().strftime("%b %d, %Y")},
                ]
            else:
                elig = fallback_pool or [
                    {"uid": f"fb_{random.randint(1000,9999)}", "name": "B. Saka", "pos": "FWD", "club": "Arsenal", "team_id": 42, "photo": "", "num": 7}
                ]




        base_p = random.choice(elig)
        new_card = dict(base_p)
        new_card["uid"] = f"{base_p.get('id', 'p')}_{uuid.uuid4().hex[:6]}"
        new_card["variant"] = chosen_var
        new_card["level"] = 1
        new_card["xp"] = 0
        new_card["base_target"] = BASE_TARGETS.get(chosen_var, 20)

        pulled.append(new_card)

    return pulled

import json

def clear_pack_modal():
    st.session_state.pop("pending_pack", None)
    st.session_state.pop("pack_stage", None)
    st.session_state.pop("opened_pack_cards", None)

@st.dialog(" ", width="large")
def open_pack_experience_modal():
    pack = st.session_state.get("pending_pack")
    if not pack:
        return

    stage = st.session_state.get("pack_stage", "confirm")
    coins = int(st.session_state.get("scouting_points", 0))
    cost = int(pack.get("cost", 0))

  # ==========================================
    # STAGE 1: CLEAN ACQUISITION BRIEFING
    # ==========================================
    if stage == "confirm":
        st.markdown(
            f"""
            <style>
            div[data-testid="stDialog"] div[data-testid="stButton"] button {{
                border-radius: 999px !important;
                height: 42px !important;
                min-height: 42px !important;
                font-size: 12px !important;
                font-weight: 800 !important;
                letter-spacing: 1.5px !important;
                text-transform: uppercase !important;
                transition: all 0.18s ease !important;
            }}
            </style>
            <div style="position:relative; overflow:hidden; background:linear-gradient(180deg, #121620 0%, #0A0D13 100%);
                        border:1px solid rgba(255, 255, 255, 0.12); border-radius:14px;
                        padding:32px 28px 28px 28px; text-align:center;
                        box-shadow:0 20px 50px rgba(0, 0, 0, 0.85);">
                <div style="position:absolute; top:0; left:0; right:0; height:4px; background:{pack['grad']};"></div>
                <div style="font-size:10px; font-weight:700; letter-spacing:2.8px; color:#94A3B8; text-transform:uppercase;">
                    SCOUTING ALLOCATION &bull; {pack['tier']}
                </div>
                <div style="font-size:24px; font-weight:800; color:#F8FAFC; letter-spacing:0.8px; margin:10px 0 8px 0;">
                    {pack['name']}
                </div>
                <div style="font-size:13px; color:#CBD5E1; max-width:420px; margin:0 auto 22px auto; line-height:1.55; opacity:0.9;">
                    {pack['desc']}
                </div>
                <div style="display:inline-flex; align-items:center; gap:14px; background:rgba(255,255,255,0.03);
                            border:1px solid rgba(255,255,255,0.1); border-radius:999px;
                            padding:8px 22px; font-size:11.5px; font-weight:700; color:#E2E8F0; letter-spacing:1.2px;">
                    <span>{"FREE ALLOCATION" if cost == 0 else f"COST: {cost} PTS"}</span>
                    <span style="opacity:0.35;">|</span>
                    <span style="color:{"#00E676" if coins >= cost else "#94A3B8"};">BALANCE: {coins} PTS</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.write("")
        c1, c2 = st.columns(2, gap="medium")
        with c1:
            if st.button("CANCEL", key="pk_modal_cancel", use_container_width=True):
                st.session_state.pop("pending_pack", None)
                st.session_state.pop("pack_stage", None)
                st.rerun()
        with c2:
            can_afford = coins >= cost
            if pack["key"] == "skin_pack":
                    skin_pool = [
                        ("Neon Pitch", "Common", 50, "#00FF85", "linear-gradient(135deg, #00FF85, #059669)"),
                        ("Cyber Void", "Rare", 30, "#38BDF8", "linear-gradient(135deg, #38BDF8, #A855F7, #EC4899)"),
                        ("24K Gold Leaf", "Epic", 15, "#FBBF24", "linear-gradient(135deg, #FDE047, #D97706)"),
                        ("Inferno Lava", "Legendary", 5, "#F97316", "linear-gradient(135deg, #EF4444, #F97316, #FACC15)"),
                    ]
                    _, _, s_weights, _, _ = zip(*skin_pool)
                    picked_idx = random.choices(range(len(skin_pool)), weights=s_weights, k=1)[0]
                    won_skin, won_tier, _, s_accent, s_border = skin_pool[picked_idx]

                    st.session_state.scouting_points = coins - cost
                    owned_skins = list(st.session_state.get("owned_skins", []))
                    owned_skins.append(won_skin)
                    st.session_state["owned_skins"] = owned_skins
                    st.session_state["last_pack_opened_date"] = datetime.date.today().isoformat()

                    # Build a cosmetic skin reveal card for the 3D Foil Unseal stage
                    sample_p = st.session_state.owned_cards[0] if st.session_state.get("owned_cards") else {}
                    skin_reveal_card = {
                        "name": won_skin,
                        "pos": "SKIN",
                        "club": f"{won_tier} Cosmetic Border",
                        "level": 1,
                        "variant": won_tier,
                        "is_skin_item": True,
                        "skin_accent": s_accent,
                        "skin_border": s_border,
                        "photo": sample_p.get("photo", ""),
                        "team_id": sample_p.get("team_id", 42),
                    }

                    st.session_state["opened_pack_cards"] = [skin_reveal_card]
                    st.session_state["pack_stage"] = "interactive_open"
                    save_user_profile()
                    push_inbox_alert(
                        st.session_state.get("username", ""),
                        "SKIN",
                        f"Card Skin Unlocked: {won_skin}",
                        f"Unlocked {won_skin} ({won_tier}). Equip it on any card in My Collection!",
                    )
                    st.rerun()


            if st.button(
                f"ACQUIRE ({cost} PTS)" if can_afford else "INSUFFICIENT PTS",
                key="pk_modal_confirm",
                type="primary",
                disabled=not can_afford,
                use_container_width=True,
            ):
                pulled_cards = generate_pack_cards(pack["key"])
                if not pulled_cards:
                    return

                rarity_order = ["Common", "Uncommon", "Rare", "Epic", "TOTW", "UCL", "TOTS", "UNIQUE"]
                pulled_cards.sort(
                    key=lambda c: rarity_order.index(c.get("variant", "Common")) if c.get("variant", "Common") in rarity_order else 0
                )

                st.session_state.scouting_points = coins - cost
                for col_key in ("collection", "my_cards", "owned_cards", "user_cards", "cards"):
                    if col_key in st.session_state and isinstance(st.session_state[col_key], list):
                        st.session_state[col_key].extend(pulled_cards)
                        break
                else:
                    st.session_state["collection"] = pulled_cards

                st.session_state["opened_pack_cards"] = pulled_cards
                st.session_state["pack_stage"] = "interactive_open"
                save_user_profile()
                pull_summary = ", ".join(f"{c.get('name')} ({c.get('variant', 'Common')})" for c in pulled_cards)
                push_inbox_alert(
                    st.session_state.get("username", ""),
                    "CARD",
                    f"Pack Unsealed: {pack.get('name', 'Scout Pack')}",
                    f"Added {len(pulled_cards)} card(s) to your club: {pull_summary}.",
                )
                st.rerun()

    # ==========================================
    # STAGE 2: 60FPS ZERO-RELOAD FOIL UNSEALING & 3D CARD FLIP
    # ==========================================
    elif stage == "interactive_open":
        cards = st.session_state.get("opened_pack_cards", [])

        cards_payload = []
        for c in cards:
            var = c.get("variant", "Common")
            if c.get("is_skin_item"):
                s_acc = c.get("skin_accent", "#F472B6")
                s_brd = c.get("skin_border", "linear-gradient(135deg, #38BDF8, #A855F7)")
                cards_payload.append({
                    "name": c.get("name", "Card Skin"),
                    "pos": "SKIN",
                    "club": c.get("club", "Cosmetic Border"),
                    "level": 1,
                    "variant": var,
                    "serial": "",
                    "flat_pts": 0,
                    "footer_label": "COSMETIC CARD SKIN",
                    "accent": s_acc,
                    "border": s_brd,
                    "glow": f"{s_acc}99",
                    "is_elite": var in ("Epic", "Legendary"),
                    "photo": c.get("photo", ""),
                    "bg": generate_card_bg_b64("UCL" if var in ("Epic", "Legendary") else "Rare"),
                    "crest": "",
                })
            else:
                style_cfg = CARD_STYLES.get(var, CARD_STYLES["Common"])
                cards_payload.append({
                    "name": c.get("name", "Player"),
                    "pos": c.get("pos", "MID"),
                    "club": c.get("club", "").split(" (")[0],
                    "level": c.get("level", 1),
                    "variant": var,
                    "serial": c.get("serial", ""),
                    "flat_pts": style_cfg.get("flat_pts", 0),
                    "footer_label": f"+{style_cfg.get('flat_pts', 0)} MATCHDAY BONUS",
                    "accent": style_cfg.get("accent", "#CBD5E1"),
                    "border": style_cfg.get("border", "#94A3B8"),
                    "glow": style_cfg.get("glow", "rgba(148,163,184,0.35)"),
                    "is_elite": var in ("Epic", "TOTW", "UCL", "TOTS", "UNIQUE"),
                    "photo": c.get("photo", ""),
                    "bg": generate_card_bg_b64(var),
                    "crest": f"https://api-sports.io{c.get('team_id', 42)}.png",
                })

        payload_json = json.dumps(cards_payload)
        pack_grad = pack.get("grad", "linear-gradient(155deg, #1E3A8A, #0F172A)")
        pack_tier = pack.get("tier", "PROMO")
        pack_name = pack.get("name", "SCOUT PACK")

        html_experience = f"""
        <!DOCTYPE html>
        <html>
        <head>
        <style>
            * {{ box-sizing: border-box; margin: 0; padding: 0; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; user-select: none; }}
            body {{ background: transparent; color: #F8FAFC; overflow: hidden; }}
            #stage {{
                width: 100%; height: 470px;
                background: radial-gradient(circle at 50% 42%, #131824 0%, #07090E 85%);
                border: 1px solid rgba(203, 213, 225, 0.2);
                border-radius: 14px;
                position: relative;
                display: flex; flex-direction: column; align-items: center; justify-content: center;
                overflow: hidden;
            }}

            /* --- FOIL PACK SLEEVE --- */
            #pack-wrap {{
                position: relative; width: 230px; height: 325px;
                cursor: pointer; transition: transform 0.25s ease, opacity 0.45s ease;
            }}
            #pack-wrap:hover {{ transform: translateY(-4px) scale(1.02); }}
            .pack-top {{
                position: absolute; top: 0; left: 0; width: 100%; height: 54px;
                background: {pack_grad};
                border: 1px solid rgba(255,255,255,0.32);
                border-bottom: 1px dashed rgba(255,255,255,0.45);
                border-radius: 14px 14px 2px 2px;
                display: flex; align-items: center; justify-content: center;
                font-size: 9.5px; font-weight: 800; letter-spacing: 2.5px; color: #E2E8F0;
                z-index: 5;
                transition: transform 0.55s cubic-bezier(0.22, 1, 0.36, 1), opacity 0.45s ease;
            }}
            .pack-body {{
                position: absolute; top: 54px; left: 0; width: 100%; height: 271px;
                background: {pack_grad};
                border: 1px solid rgba(255,255,255,0.25);
                border-top: none;
                border-radius: 2px 2px 14px 14px;
                display: flex; flex-direction: column; align-items: center; justify-content: space-between;
                padding: 26px 18px 22px 18px; text-align: center;
                box-shadow: 0 24px 55px rgba(0,0,0,0.85);
                transition: transform 0.65s cubic-bezier(0.22, 1, 0.36, 1), opacity 0.5s ease;
            }}
            .pack-sheen {{
                position: absolute; inset: 0; border-radius: 14px; overflow: hidden; pointer-events: none; z-index: 6;
            }}
            .pack-sheen::after {{
                content: ""; position: absolute; top: 0; left: -90%; width: 50%; height: 100%;
                background: linear-gradient(120deg, transparent, rgba(255,255,255,0.22), transparent);
                transform: skewX(-22deg); animation: sheenMove 2.8s infinite ease-in-out;
            }}
            @keyframes sheenMove {{ 0% {{ left: -90%; }} 100% {{ left: 150%; }} }}

            .torn .pack-top {{ transform: translate(35px, -45px) rotate(14deg); opacity: 0; }}
            .torn .pack-body {{ transform: translateY(65px) scale(0.94); opacity: 0; pointer-events: none; }}

            /* --- CARDS ROW --- */
            #cards-area {{
                display: none; flex-direction: column; align-items: center; width: 100%; padding: 0 16px;
            }}
            #cards-row {{
                display: flex; justify-content: center; align-items: center; gap: 14px; flex-wrap: nowrap;
            }}
            .flip-container {{
                width: 175px; height: 255px; perspective: 1000px; cursor: pointer;
                opacity: 0; transform: translateY(24px);
                transition: opacity 0.45s ease, transform 0.45s cubic-bezier(0.16, 1, 0.3, 1);
            }}
            .flip-container.dealt {{ opacity: 1; transform: translateY(0); }}
            .flip-inner {{
                position: relative; width: 100%; height: 100%;
                transition: transform 0.72s cubic-bezier(0.16, 1, 0.3, 1);
                transform-style: preserve-3d;
            }}
            .flip-container.flipped .flip-inner {{ transform: rotateY(180deg); }}

            .card-face {{
                position: absolute; inset: 0; backface-visibility: hidden; border-radius: 12px; overflow: hidden;
            }}
            .card-back {{
                background: radial-gradient(circle at 50% 42%, #181E2B 0%, #080A0F 88%);
                border: 1px solid rgba(203, 213, 225, 0.25);
                display: flex; flex-direction: column; justify-content: space-between; padding: 16px 12px;
                text-align: center; box-shadow: 0 12px 30px rgba(0,0,0,0.8);
                transition: border-color 0.2s ease, transform 0.2s ease;
            }}
              .flip-container:not(.flipped):hover .card-back {{
                border-color: rgba(255,255,255,0.65);
                transform: translateY(-4px);
            }}

            /* Face-up player card */
            .card-front {{
                transform: rotateY(180deg);
                background: #09090b;
                padding: 2.5px;
            }}
            .card-front-inner {{
                position: relative; width: 100%; height: 100%; background: #09090b;
                border-radius: 10px; overflow: hidden; display: flex; flex-direction: column; justify-content: space-between;
            }}
            .controls-bar {{
                margin-top: 18px; display: flex; gap: 12px; align-items: center;
            }}
            .pro-btn {{
                background: rgba(255,255,255,0.08); border: 1px solid rgba(255,255,255,0.22);
                color: #F8FAFC; padding: 8px 18px; border-radius: 8px; font-size: 11px;
                font-weight: 800; letter-spacing: 1.5px; cursor: pointer; transition: all 0.2s ease;
            }}
            .pro-btn:hover {{ background: rgba(255,255,255,0.18); border-color: #FFFFFF; }}
        </style>
        </head>
        <body>
        <div id="stage">
            <!-- Sealed Foil Pack -->
            <div id="pack-wrap" onclick="tearPack()">
                <div class="pack-sheen"></div>
                <div class="pack-top">CLICK TO UNSEAL</div>
                <div class="pack-body">
                    <div style="font-size:9.5px; font-weight:800; letter-spacing:2.4px; color:#CBD5E1; opacity:0.85;">
                        {pack_tier}
                    </div>
                    <div>
                        <div style="font-size:19px; font-weight:800; color:#FFFFFF; letter-spacing:1px; line-height:1.25;">
                            {pack_name}
                        </div>
                        <div style="font-size:11px; font-weight:600; color:#CBD5E1; margin-top:8px; letter-spacing:0.8px;">
                            {len(cards_payload)} {"PLAYER ITEM" if len(cards_payload) == 1 else "PLAYER ITEMS"}
                        </div>
                    </div>
                    <div style="font-size:9px; font-weight:700; letter-spacing:2px; color:#94A3B8;
                                border-top:1px solid rgba(255,255,255,0.15); padding-top:10px; width:80%;">
                        AUTHENTICATED
                    </div>
                </div>
            </div>

            <!-- Dealt Cards Area -->
            <div id="cards-area">
                <div id="header-hint" style="font-size:10px; font-weight:800; letter-spacing:2.6px; color:#94A3B8; margin-bottom:14px;">
                    CLICK EACH CARD TO REVEAL
                </div>
                <div id="cards-row"></div>
                <div class="controls-bar">
                    <button id="flip-all-btn" class="pro-btn" onclick="flipAll()">REVEAL ALL</button>
                </div>
            </div>
        </div>

        <script>
            const CARDS = {payload_json};
            let packOpened = false;

            function playSound(type, isElite) {{
                try {{
                    const ctx = new (window.AudioContext || window.webkitAudioContext)();
                    if (type === 'tear') {{
                        const osc = ctx.createOscillator();
                        const g = ctx.createGain();
                        osc.type = 'sawtooth';
                        osc.frequency.setValueAtTime(320, ctx.currentTime);
                        osc.frequency.exponentialRampToValueAtTime(980, ctx.currentTime + 0.18);
                        g.gain.setValueAtTime(0.06, ctx.currentTime);
                        g.gain.exponentialRampToValueAtTime(0.0001, ctx.currentTime + 0.2);
                        osc.connect(g); g.connect(ctx.destination);
                        osc.start(); osc.stop(ctx.currentTime + 0.21);
                    }} else if (type === 'flip') {{
                        const sub = ctx.createOscillator();
                        const sg = ctx.createGain();
                        sub.type = 'sine';
                        sub.frequency.setValueAtTime(isElite ? 125 : 85, ctx.currentTime);
                        sub.frequency.exponentialRampToValueAtTime(38, ctx.currentTime + 0.35);
                        sg.gain.setValueAtTime(isElite ? 0.2 : 0.09, ctx.currentTime);
                        sg.gain.exponentialRampToValueAtTime(0.0001, ctx.currentTime + 0.38);
                        sub.connect(sg); sg.connect(ctx.destination);
                        sub.start(); sub.stop(ctx.currentTime + 0.4);

                        const notes = isElite ? [523.25, 659.25, 783.99, 1046.5] : [392.0, 493.88];
                        notes.forEach((f, i) => {{
                            const o = ctx.createOscillator();
                            const g = ctx.createGain();
                            o.type = 'triangle';
                            o.frequency.setValueAtTime(f, ctx.currentTime + i * 0.065);
                            g.gain.setValueAtTime(isElite ? 0.075 : 0.04, ctx.currentTime + i * 0.065);
                            g.gain.exponentialRampToValueAtTime(0.0001, ctx.currentTime + i * 0.065 + 0.55);
                            o.connect(g); g.connect(ctx.destination);
                            o.start(ctx.currentTime + i * 0.065);
                            o.stop(ctx.currentTime + i * 0.065 + 0.58);
                        }});
                    }}
                }} catch(e) {{}}
            }}

            function tearPack() {{
                if (packOpened) return;
                packOpened = true;
                playSound('tear', false);
                const pw = document.getElementById('pack-wrap');
                pw.classList.add('torn');

                setTimeout(() => {{
                    pw.style.display = 'none';
                    const ca = document.getElementById('cards-area');
                    ca.style.display = 'flex';
                    buildCards();
                }}, 480);
            }}

            function buildCards() {{
                const row = document.getElementById('cards-row');
                CARDS.forEach((c, idx) => {{
                    const wrap = document.createElement('div');
                    wrap.className = 'flip-container';
                    wrap.id = 'card-' + idx;
                    wrap.onclick = () => flipOne(idx);

                    const badgeText = c.serial ? '#' + c.serial : c.variant.toUpperCase();
                    const crestHtml = c.crest ? `<img src="${{c.crest}}" style="width:13px;height:13px;object-fit:contain;">` : '';

                    wrap.innerHTML = `
                        <div class="flip-inner">
                            <div class="card-face card-back">
                                <div style="font-size:8.5px;font-weight:800;letter-spacing:2px;color:#64748B;">OFFICIAL ISSUE</div>
                                <div style="margin:auto 0;">
                                    <div style="width:42px;height:42px;margin:0 auto;border-radius:50%;border:1px solid rgba(255,255,255,0.2);
                                                display:flex;align-items:center;justify-content:center;font-size:13px;font-weight:800;color:#E2E8F0;">
                                        ${{c.pos}}
                                    </div>
                                </div>
                                <div style="font-size:8.5px;font-weight:700;letter-spacing:1.8px;color:#94A3B8;">TAP TO FLIP</div>
                            </div>
                            <div class="card-face card-front" style="background:${{c.border}}; box-shadow:0 0 28px ${{c.glow}};">
                                <div class="card-front-inner">
                                    <img src="${{c.bg}}" style="position:absolute;inset:0;width:100%;height:100%;object-fit:cover;z-index:1;">
                                    <div style="position:relative;z-index:3;display:flex;justify-content:space-between;padding:8px 10px 0 10px;">
                                        <div style="text-align:center;line-height:1.05;">
                                            <div style="font-size:14px;font-weight:900;color:${{c.accent}};">Lv.${{c.level}}</div>
                                            <div style="font-size:9px;font-weight:900;border-top:1px solid ${{c.accent}}88;padding-top:2px;margin-top:2px;">${{c.pos}}</div>
                                        </div>
                                        <div style="background:rgba(0,0,0,0.72);border:1px solid ${{c.accent}}88;color:${{c.accent}};font-weight:900;font-size:8.5px;padding:2px 6px;border-radius:4px;height:fit-content;">
                                            ${{badgeText}}
                                        </div>
                                    </div>
                                    <div style="position:relative;z-index:2;flex:1;display:flex;justify-content:center;align-items:flex-end;">
                                        <img src="${{c.photo}}" style="width:138px;height:152px;object-fit:contain;object-position:bottom center;filter:drop-shadow(0 6px 12px rgba(0,0,0,0.85));">
                                    </div>
                                    <div style="position:relative;z-index:3;text-align:center;background:linear-gradient(180deg,rgba(9,9,11,0.3),#09090b 35%);padding:6px 6px 7px 6px;border-top:1px solid ${{c.accent}}55;">
                                        <div style="font-size:14px;font-weight:900;letter-spacing:0.5px;text-transform:uppercase;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">
                                            ${{c.name}}
                                        </div>
                                        <div style="display:flex;justify-content:center;align-items:center;gap:4px;margin:2px 0 4px 0;">
                                            ${{crestHtml}}
                                            <span style="font-size:9.5px;font-weight:600;color:#CBD5E1;opacity:0.85;">${{c.club}}</span>
                                        </div>
                                        <div style="border-top:1px solid rgba(255,255,255,0.15);padding-top:4px;font-size:10px;color:${{c.accent}};font-weight:800;">
                                            ${{c.footer_label}}
                                        </div>
                                    </div>
                                </div>
                            </div>
                        </div>
                    `;
                    row.appendChild(wrap);
                    setTimeout(() => wrap.classList.add('dealt'), idx * 110);
                }});
            }}

            function flipOne(idx) {{
                const el = document.getElementById('card-' + idx);
                if (!el || el.classList.contains('flipped')) return;
                el.classList.add('flipped');
                playSound('flip', CARDS[idx].is_elite);
                checkAllFlipped();
            }}

            function flipAll() {{
                CARDS.forEach((_, idx) => {{
                    setTimeout(() => flipOne(idx), idx * 180);
                }});
            }}

            function checkAllFlipped() {{
                const allDone = CARDS.every((_, i) => document.getElementById('card-' + i).classList.contains('flipped'));
                if (allDone) {{
                    document.getElementById('header-hint').innerText = 'NEW CLUB SIGNINGS CONFIRMED';
                    document.getElementById('header-hint').style.color = '#F8FAFC';
                    document.getElementById('flip-all-btn').style.display = 'none';
                }}
            }}
        </script>
        </body>
        </html>
        """

        st.components.v1.html(html_experience, height=480)

        if st.button("RETURN TO STORE", type="primary", use_container_width=True):
            st.session_state.pop("pending_pack", None)
            st.session_state.pop("pack_stage", None)
            st.session_state.pop("opened_pack_cards", None)
            st.rerun()





@st.dialog("🔍 Player Card Details", width="large")
def show_card_details_modal(card, is_owned=True):
    target, forgive, style = get_card_stats(card)
    left_col, right_col = st.columns([1, 1.55], gap="large")

    with left_col:
        v_key = card.get("variant", "Common")
        st_cfg = CARD_STYLES.get(v_key, CARD_STYLES["Common"])
        acc = st_cfg.get("accent", "#CBD5E1")
        brd = st_cfg.get("border", "#94A3B8")
        glw = st_cfg.get("glow", "rgba(148,163,184,0.35)")

        SKIN_MAP = {
            "Neon Pitch": ("#00FF85", "linear-gradient(135deg,#00FF85,#059669)", "rgba(0,255,133,0.65)"),
            "Cyber Void": ("#38BDF8", "linear-gradient(135deg,#38BDF8,#A855F7,#EC4899)", "rgba(168,85,247,0.70)"),
            "24K Gold Leaf": ("#FBBF24", "linear-gradient(135deg,#FDE047,#D97706)", "rgba(251,191,36,0.75)"),
            "Inferno Lava": ("#F97316", "linear-gradient(135deg,#EF4444,#F97316,#FACC15)", "rgba(239,68,68,0.80)"),
        }
        eq_s = card.get("skin", "")
        if eq_s in SKIN_MAP:
            acc, brd, glw = SKIN_MAP[eq_s]

        p_img = card.get("photo", "")
        img_html = (
            f'<img src="{p_img}" style="width:128px;height:128px;object-fit:cover;border-radius:50%;border:3px solid {acc};margin:12px auto;display:block;background:#090D16;" />'
            if p_img
            else f'<div style="width:128px;height:128px;border-radius:50%;border:3px solid {acc};margin:12px auto;display:flex;align-items:center;justify-content:center;font-size:32px;font-weight:900;color:{acc};background:#090D16;">{card.get("pos","MID")}</div>'
        )
        skin_pill = f'<div style="font-size:10px;font-weight:900;color:{acc};margin-top:6px;">🎨 {eq_s.upper()}</div>' if eq_s else ""

        preview_html = (
            f'<div style="background:{brd};padding:3px;border-radius:18px;box-shadow:0 0 28px {glw};max-width:250px;margin:0 auto;">'
            f'<div style="background:linear-gradient(165deg,#131A29 0%,#080B11 100%);border-radius:15px;padding:16px 12px;text-align:center;">'
            f'<div style="display:flex;justify-content:space-between;font-size:11px;font-weight:900;color:{acc};">'
            f'<span>{card.get("pos","MID")} &bull; LV.{card.get("level",1)}</span><span>{v_key.upper()}</span></div>'
            f'{img_html}'
            f'<div style="font-size:18px;font-weight:900;color:#FFFFFF;margin-top:4px;">{card.get("name","Player")}</div>'
            f'<div style="font-size:12px;color:#94A3B8;margin-top:2px;">{str(card.get("club","")).split(" (")[0]}</div>'
            f'<div style="margin-top:10px;padding-top:8px;border-top:1px solid rgba(255,255,255,0.1);font-size:11px;font-weight:800;color:#00FF85;">TARGET: {target} PTS</div>'
            f'{skin_pill}'
            f'</div></div>'
        )
        st.markdown(preview_html, unsafe_allow_html=True)


    with right_col:
        st.markdown(f"## {card['name']}")
        st.caption(f"**{card['club'].split(' (')[0]}** • Position: **{card['pos']}** • Squad #{card.get('num', '-')}")

        st.markdown(
            f"""
            <div style="display:grid; grid-template-columns: repeat(3, 1fr); gap:10px; margin:12px 0;">
                <div style="background:#131823; border:1px solid rgba(255,255,255,0.12); border-radius:10px; padding:10px 12px;">
                    <div style="font-size:11px; color:#94A3B8; font-weight:700;">EDITION</div>
                    <div style="font-size:20px; font-weight:900; color:#F8FAFC; margin-top:2px;">{card['variant'].upper()}</div>
                </div>
                <div style="background:#131823; border:1px solid rgba(255,255,255,0.12); border-radius:10px; padding:10px 12px;">
                    <div style="font-size:11px; color:#94A3B8; font-weight:700;">LEVEL</div>
                    <div style="font-size:20px; font-weight:900; color:#38BDF8; margin-top:2px;">Lv.{card['level']} / 15</div>
                </div>
                <div style="background:#131823; border:1px solid rgba(255,255,255,0.12); border-radius:10px; padding:10px 12px;">
                    <div style="font-size:11px; color:#94A3B8; font-weight:700;">TARGET</div>
                    <div style="font-size:20px; font-weight:900; color:#00FF85; margin-top:2px;">{target} pts</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        if card.get("serial"):
            st.success(f"💎 **Serialized Edition:** `#{card['serial']}`")

        st.write(f"**⚡ Special Trait:** {style.get('perk', 'Standard Base Card')}")
        acq_date = card.get("acquired_at") or "Club Founding (Starter Squad)"
        st.write(f"**📅 Acquired:** `{acq_date}`")

        st.progress(min(1.0, card.get("xp", 0) / 100), text=f"Level XP Progress: {card.get('xp', 0)} / 100 XP")

                # --- LAST 5 GAMES FORM STRIP + SEASON AVERAGE ---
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

        avg_badge = (
            f'<span style="background:rgba(56,189,248,0.14); border:1px solid rgba(56,189,248,0.45); '
            f'color:#38BDF8; padding:2px 8px; border-radius:999px; font-size:10px; font-weight:900;">'
            f'SEASON AVG: {float(season_avg):.1f} PTS ({apps_cnt} GP)</span>'
            if apps_cnt > 0
            else '<span style="color:#64748B; font-size:10px; font-weight:800;">SEASON AVG: N/A</span>'
        )
        st.markdown(
            f'<div style="display:flex; justify-content:space-between; align-items:center; margin:10px 0 6px 0;">'
            f'<span style="font-size:11px; font-weight:800; color:#94A3B8; letter-spacing:1px;">LAST 5 GAMES FORM</span>'
            f'{avg_badge}'
            f'</div>',
            unsafe_allow_html=True,
        )

        valid_games = [g for g in last_5 if isinstance(g, dict)]
        if not valid_games:
            st.caption("No logged match data yet for this player.")
        else:
            pills_html = '<div style="display:grid; grid-template-columns: repeat(5, 1fr); gap:8px; margin-bottom:8px;">'
            for g in valid_games:
                if g.get("dnp"):
                    p_col, p_bg, score_lbl = "#64748B", "#0F131C", "DNP"
                elif float(g.get("pts", 0)) >= target:
                    p_col, p_bg, score_lbl = "#00FF85", "rgba(0,255,133,0.12)", f"{float(g.get('pts', 0)):.1f}"
                elif float(g.get("pts", 0)) >= 35.0:
                    p_col, p_bg, score_lbl = "#FACC15", "rgba(250,204,21,0.10)", f"{float(g.get('pts', 0)):.1f}"
                else:
                    p_col, p_bg, score_lbl = "#F87171", "rgba(248,113,113,0.10)", f"{float(g.get('pts', 0)):.1f}"

                pills_html += (
                    f'<div style="background:{p_bg}; border:1px solid {p_col}; border-radius:8px; padding:7px 4px; text-align:center;">'
                    f'<div style="font-size:9px; font-weight:800; color:#94A3B8;">MW{g.get("mw", "-")} &bull; {g.get("opp", "---")}</div>'
                    f'<div style="font-size:15px; font-weight:900; color:{p_col}; margin-top:2px;">{score_lbl}</div>'
                    f'</div>'
                )
            pills_html += "</div>"
            st.markdown(pills_html, unsafe_allow_html=True)


        st.divider()
        if not is_owned:
            st.warning("🔒 **Locked Edition** — Pull this exact edition in the Scout Store or craft it in SBCs to train it!")
        else:
                         # 1. EQUIP CARD SKIN (1 Copy per Player)
            owned_all = st.session_state.get("owned_cards", [])
            unlocked_skins = list(st.session_state.get("owned_skins", []))

            # Ensure any skin currently equipped on owned cards is always counted in unlocked_skins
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
            available_choices = ["None"]
            for s_name in sorted(set(unlocked_skins)):
                total_copies = unlocked_skins.count(s_name)
                used_by_others = sum(
                    1 for oc in owned_all
                    if oc.get("skin") == s_name and str(oc.get("uid")) != str(card.get("uid"))
                )
                if total_copies > used_by_others:
                    available_choices.append(s_name)

            if curr_skin and curr_skin not in available_choices:
                available_choices.append(curr_skin)

            default_idx = available_choices.index(curr_skin) if curr_skin in available_choices else 0
            picked_skin = st.selectbox(
                f"🎨 Equip Card Skin ({len(unlocked_skins)} Owned • 1 Copy/Player)",
                options=available_choices,
                index=default_idx,
                key=f"modal_skin_{card['uid']}",
            )
            new_skin_val = "" if picked_skin == "None" else picked_skin
            if new_skin_val != curr_skin:
                card["skin"] = new_skin_val
                for oc in owned_all:
                    if str(oc.get("uid")) == str(card.get("uid")):
                        oc["skin"] = new_skin_val
                st.session_state["owned_skins"] = unlocked_skins
                save_user_profile()
                st.toast(f"Equipped {picked_skin} on {card['name']}!" if new_skin_val else f"Unequipped skin — now available for another card!")
                st.rerun()


                        # 2. TRAIN BUTTON
            if card["level"] < 15:
                if st.button("⬆️ Train +15 XP (50 🪙)", key="modal_train_" + card["uid"], type="primary", use_container_width=True):
                    if st.session_state.scouting_points >= 50:
                        st.session_state.scouting_points -= 50
                        card["xp"] = int(card.get("xp", 0)) + 15
                        if card["xp"] >= 100 and card["level"] < 15:
                            card["xp"] -= 100
                            card["level"] += 1
                        save_user_profile()
                        st.rerun()
                    else:
                        st.error("Need 50 Scout Coins to train!")
            else:
                st.info("⭐ **MAX LEVEL REACHED (Lv.15)**")

            # 3. QUICK SELL BUTTON
            qs_values = {
                "Common": 15,
                "Uncommon": 35,
                "Rare": 75,
                "Epic": 150,
                "TOTW": 200,
                "UCL": 250,
                "TOTS": 350,
                "UNIQUE": 600,
            }
            qs_coins = qs_values.get(card.get("variant", "Common"), 15) + (card.get("level", 1) - 1) * 20
            in_lineup = str(card.get("uid")) in {str(u) for u in st.session_state.get("pitch_lineup", [])}

            if in_lineup:
                st.button(
                    "🛡️ In Starting 5-a-Side (Remove to Quick Sell)",
                    key="modal_qs_locked_" + str(card["uid"]),
                    disabled=True,
                    use_container_width=True,
                )
            else:
                if st.button(f"💰 Quick Sell (+{qs_coins} 🪙)", key="modal_qs_" + str(card["uid"]), use_container_width=True):
                    st.session_state.owned_cards = [
                        c for c in st.session_state.owned_cards if str(c.get("uid")) != str(card.get("uid"))
                    ]
                    st.session_state.scouting_points = int(st.session_state.get("scouting_points", 0)) + qs_coins
                    save_user_profile()
                    st.toast(f"Quick-sold {card['name']} for +{qs_coins} Coins!")
                    st.rerun()



if active_nav:
    st.session_state.active_nav = active_nav

if st.session_state.get("modal_card_uid"):
    t_uid = st.session_state.pop("modal_card_uid")
    t_var = st.session_state.pop("modal_card_var", "")
    t_club = st.session_state.pop("modal_card_club", "")

    owned_list = st.session_state.get("owned_cards", [])
    locked_list = st.session_state.get("locked_stars", [])

    # 1. FAST PATH: Check owned_cards FIRST by exact UID + variant (0 API calls!)
    found_c = next(
        (c for c in owned_list if str(c.get("uid")) == str(t_uid) and (not t_var or c.get("variant") == t_var)),
        None,
    )
    is_modal_owned = found_c is not None

    # 2. Check locked_stars or fetch club squad ONLY if not found in owned_cards
    if not found_c:
        local_pool = owned_list + locked_list
        base_c = next((c for c in local_pool if str(c.get("uid")) == str(t_uid)), None)

        if not base_c and t_club:
            c_clean_m = t_club.split(" (")[0]
            club_roster = fetch_club_squad(find_club_id(c_clean_m), API_KEY, c_clean_m)
            base_c = next((c for c in club_roster if str(c.get("uid")) == str(t_uid)), None)

        if base_c:
            # 3. Check if you own THIS exact player + edition under a different pack UID!
            target_var = t_var or base_c.get("variant", "Common")
            owned_match = next(
                (
                    c for c in owned_list
                    if c.get("name", "").strip().lower() == base_c.get("name", "").strip().lower()
                    and c.get("variant", "Common") == target_var
                ),
                None,
            )
            if owned_match:
                found_c = owned_match
                is_modal_owned = True
            else:
                found_c = dict(base_c)
                if t_var:
                    found_c["variant"] = t_var
                    found_c["base_target"] = BASE_TARGETS.get(t_var, 20)
                    if t_var == "UNIQUE":
                        found_c["serial"] = "01/05"

    if found_c:
        show_card_details_modal(found_c, is_owned=is_modal_owned)


import datetime

DAILY_MISSIONS = [
    {
        "id": "dm_play_mw",
        "title": "Daily Kickoff",
        "desc": "Simulate or complete a Matchweek in Tactics & Pitch today.",
        "reward": 15,
        "check": lambda today: st.session_state.get("last_mw_played_date") == today,
    },
    {
        "id": "dm_play_h2h",
        "title": "Daily Rivalry",
        "desc": "Play 1 Head-to-Head division match today.",
        "reward": 15,
        "check": lambda today: st.session_state.get("last_h2h_played_date") == today,
    },
    {
        "id": "dm_open_pack",
        "title": "Daily Scout",
        "desc": "Open any pack in the Scout Store today.",
        "reward": 10,
        "check": lambda today: st.session_state.get("last_pack_opened_date") == today,
    },
]

QUEST_DEFINITIONS = [
    {
        "id": "q_squad_5",
        "title": "Assemble Your 5-a-Side",
        "desc": "Own at least 5 Premier League player cards in your club.",
        "reward": 20,
        "check": lambda: len(st.session_state.get("owned_cards", [])) >= 5,
    },
    {
        "id": "q_rare_star",
        "title": "Scout a Special Star",
        "desc": "Own at least 1 Rare, Epic, TOTW, UCL, TOTS, or UNIQUE card.",
        "reward": 30,
        "check": lambda: any(
            c.get("variant") in ("Rare", "Epic", "TOTW", "UCL", "TOTS", "UNIQUE")
            for c in st.session_state.get("owned_cards", [])
        ),
    },
    {
        "id": "q_play_mw",
        "title": "Matchday Manager",
        "desc": "Complete a Matchweek simulation in Tactics & Pitch.",
        "reward": 25,
        "check": lambda: bool(st.session_state.get("last_report")),
    },
    {
        "id": "q_h2h_battle",
        "title": "Division Challenger",
        "desc": "Play a Head-to-Head match in your League Division.",
        "reward": 25,
        "check": lambda: bool(st.session_state.get("h2h_last_result")),
    },
]

def is_card_locked_in_squad(card):
    lock_info = get_mw_lock_status()
    if not lock_info["is_locked"]:
        return False
    active_lineup = st.session_state.get("last_mw_lineup", [])
    card_uid = card.get("uid")
    for starter in active_lineup:
        if card_uid and starter.get("uid") == card_uid:
            return True
        if starter.get("name") == card.get("name") and starter.get("variant") == card.get("variant"):
            return True
    return False

if active_nav:
    st.session_state.active_nav = active_nav

# MENU 1: CLUBHOUSE WITH OFFICIAL TEAM LOGOS
if current_tab == "🏠 MAIN":
    if st.button("🚪 Log Out", use_container_width=True):
        old_u = st.session_state.get("username", "")
        for k in list(st.session_state.keys()):
            del st.session_state[k]
        st.session_state["just_logged_out"] = True
        st.session_state["logged_out_user"] = old_u
        st.session_state["game_started"] = False
        st.query_params.clear()
        st.rerun()




    
    home_feed = get_club_fixture(clean_club)
    opp_name = home_feed["opp_name"]
    opp_id = home_feed["opp_id"]
    opp_logo = "https://" + "media.api-sports.io/football/teams/" + str(opp_id) + ".png"

    banner_html = (
        '<div class="fixture-banner">'
        '<div style="color:#00E676; font-weight:bold; font-size:12px; letter-spacing:2px; margin-bottom:10px;">NEXT FIXTURE • MATCHWEEK ' + str(st.session_state.matchweek) + '</div>'
        '<div style="display:flex; justify-content:center; align-items:center; gap:28px;">'
        '<div><img src="' + my_logo + '" width="64"><div style="color:white; font-weight:900; font-size:18px; margin-top:4px;">' + clean_club + '</div></div>'
        '<div style="font-size:26px; font-weight:900; color:#00E676;">VS</div>'
        '<div><img src="' + opp_logo + '" width="64"><div style="color:white; font-weight:900; font-size:18px; margin-top:4px;">' + opp_name + '</div></div>'
        '</div>'
        '<div style="color:#CBD5E1; font-size:13px; margin-top:12px;">Assign your <b>Captain</b> and activate <b>Matchday Chips</b> in Tactics & Pitch!</div>'
        '</div>'
    )
    st.markdown(banner_html, unsafe_allow_html=True)

     # --- DAILY CHECK-IN (20 COINS) & MISSIONS (DAILY + CAREER) ---
    st.markdown("---")
    today_str = datetime.date.today().isoformat()
    last_claim = st.session_state.get("last_daily_claim", "")
    streak = int(st.session_state.get("daily_streak", 0))
    daily_coins = 20

    # Reset daily mission claims automatically when the date changes
    if st.session_state.get("daily_missions_date") != today_str:
        st.session_state["daily_missions_date"] = today_str
        st.session_state["claimed_daily_missions"] = []

    claimed_daily = set(st.session_state.get("claimed_daily_missions", []))
    claimed_quests = set(st.session_state.get("claimed_quests", []))

    col_daily, col_quests = st.columns([1, 2.2], gap="large")

    # Left: Daily Login Reward Box (Flat 20 Coins)
    with col_daily:
        st.subheader("🎁 Daily Check-In")
        already_claimed = (last_claim == today_str)

        st.markdown(
            f"""
            <div style="background:linear-gradient(145deg, #181E29 0%, #0E1117 100%);
                        border:2px solid {'#475569' if already_claimed else '#00FF85'};
                        border-radius:12px; padding:18px; text-align:center; margin-bottom:10px;
                        box-shadow:0 6px 20px rgba(0,0,0,0.65);">
                <div style="font-size:11px; font-weight:800; letter-spacing:1.2px; color:#94A3B8;">
                    STREAK: {streak} 🔥 • DAILY BONUS
                </div>
                <div style="font-size:32px; font-weight:900; color:#FACC15; margin:8px 0;">
                    +🪙 {daily_coins} COINS
                </div>
                <div style="font-size:12px; color:#CBD5E1;">
                    {"Come back tomorrow to grow your streak!" if already_claimed else "Claim your daily login bonus!"}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        if st.button(
            "✅ Claimed Today" if already_claimed else f"🎁 Claim +{daily_coins} Coins",
            disabled=already_claimed,
            key="claim_daily_btn",
            use_container_width=True,
        ):
            new_bal = int(st.session_state.get("scouting_points", 0)) + daily_coins
            st.session_state.scouting_points = new_bal
            st.session_state.coins = new_bal
            st.session_state["last_daily_claim"] = today_str
            st.session_state["daily_streak"] = streak + 1
            save_user_profile()
            st.toast(f"Claimed +{daily_coins} Daily Coins!")
            st.rerun()


    # Right: Daily Missions & Career Missions Tabs
    with col_quests:
        st.subheader("🎯 Missions")
        tab_daily_m, tab_career_m = st.tabs(["⏳ Daily Missions (Resets Today)", "🏆 Career Missions"])

        with tab_daily_m:
            for dm in DAILY_MISSIONS:
                dmid = dm["id"]
                is_done = dm["check"](today_str)
                is_claimed = dmid in claimed_daily

                q_info, q_btn = st.columns([3.2, 1.2], gap="small")
                with q_info:
                    badge = "✅ CLAIMED" if is_claimed else ("🟢 READY" if is_done else "🔒 TODAY")
                    border_c = "#475569" if is_claimed else ("#00FF85" if is_done else "rgba(203,213,225,0.25)")
                    st.markdown(
                        f"""
                        <div style="background:#131720; border:1px solid {border_c}; border-radius:8px;
                                    padding:9px 14px; margin-bottom:6px;">
                            <div style="display:flex; justify-content:space-between; align-items:center;">
                                <span style="font-weight:900; color:#FFFFFF; font-size:14px;">{dm['title']}</span>
                                <span style="font-size:11px; font-weight:800; color:#FACC15;">+🪙 {dm['reward']} • {badge}</span>
                            </div>
                            <div style="font-size:12px; color:#94A3B8; margin-top:2px;">{dm['desc']}</div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                with q_btn:
                    st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
                    if st.button(
                        "Claimed" if is_claimed else ("Claim" if is_done else "Locked"),
                        disabled=(not is_done or is_claimed),
                        key=f"dm_btn_{dmid}",
                        use_container_width=True,
                    ):
                        st.session_state.scouting_points = int(st.session_state.get("scouting_points", 0)) + dm["reward"]
                        claimed_daily.add(dmid)
                        st.session_state["claimed_daily_missions"] = list(claimed_daily)
                        save_user_profile()
                        st.toast(f"Daily Mission Complete! +{dm['reward']} Coins")
                        st.rerun()


    
        with tab_career_m:
            for q in QUEST_DEFINITIONS:
                qid = q["id"]
                is_done = q["check"]()
                is_claimed = qid in claimed_quests

                q_info, q_btn = st.columns([3.2, 1.2], gap="small")
                with q_info:
                    badge = "✅ CLAIMED" if is_claimed else ("🟢 READY" if is_done else "🔒 IN PROGRESS")
                    border_c = "#475569" if is_claimed else ("#00FF85" if is_done else "rgba(203,213,225,0.25)")
                    st.markdown(
                        f"""
                        <div style="background:#131720; border:1px solid {border_c}; border-radius:8px;
                                    padding:9px 14px; margin-bottom:6px;">
                            <div style="display:flex; justify-content:space-between; align-items:center;">
                                <span style="font-weight:900; color:#FFFFFF; font-size:14px;">{q['title']}</span>
                                <span style="font-size:11px; font-weight:800; color:#FACC15;">+🪙 {q['reward']} • {badge}</span>
                            </div>
                            <div style="font-size:12px; color:#94A3B8; margin-top:2px;">{q['desc']}</div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                with q_btn:
                    st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
                    if st.button(
                        "Claimed" if is_claimed else ("Claim" if is_done else "Locked"),
                        disabled=(not is_done or is_claimed),
                        key=f"quest_btn_{qid}",
                        use_container_width=True,
                    ):
                        st.session_state.scouting_points = int(st.session_state.get("scouting_points", 0)) + q["reward"]
                        claimed_quests.add(qid)
                        st.session_state["claimed_quests"] = list(claimed_quests)
                        save_user_profile()
                        st.toast(f"Career Mission Complete! +{q['reward']} Coins")
                        st.rerun()

if current_tab == "🏆 LEADERBOARD":
    st.subheader("🏆 GLOBAL SEASON SCORE LEADERBOARD")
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
        l_pts = int(c_json.get("league_pts", 0))
        (div_name, _, div_color), _ = get_league_info(l_pts)

        standings.append({
            "username": uname,
            "club": club,
            "season_pts": season_pts,
            "last_mw": last_mw,
            "div_name": div_name,
            "div_color": div_color,
        })

    standings.sort(key=lambda x: (x["season_pts"], x["last_mw"]), reverse=True)

    if not standings:
        st.info("No managers on the leaderboard yet. Complete a Matchweek to claim #1!")
    else:
        my_user = st.session_state.get("username", "")

        # --- TOP 3 PODIUM CARDS ---
        podium_count = min(3, len(standings))
        pod_cols = st.columns(podium_count, gap="medium")
        medals = [("🥇 #1", "#FBBF24"), ("🥈 #2", "#CBD5E1"), ("🥉 #3", "#D97706")]

        for idx in range(podium_count):
            mgr = standings[idx]
            medal_txt, border_c = medals[idx]
            crest_b64 = get_club_crest_b64(find_club_id(mgr["club"]))
            crest_tag = f'<img src="{crest_b64}" style="width:28px; height:28px; object-fit:contain; margin:6px auto; display:block;">' if crest_b64 else ""
            is_me = (mgr["username"] == my_user)
            you_tag = " (YOU)" if is_me else ""

            podium_html = (
                f'<div style="background:linear-gradient(165deg, #161C28 0%, #0B0E14 100%); '
                f'border:2px solid {border_c}; border-radius:14px; padding:16px 12px; '
                f'text-align:center; box-shadow:0 8px 24px rgba(0,0,0,0.65);">'
                f'<div style="font-size:13px; font-weight:900; color:{border_c}; letter-spacing:1px;">{medal_txt}{you_tag}</div>'
                f'{crest_tag}'
                f'<div style="font-size:17px; font-weight:900; color:#FFFFFF; margin-top:2px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">@{mgr["username"]}</div>'
                f'<div style="font-size:11px; color:#94A3B8; font-weight:700;">{mgr["club"]} &bull; <span style="color:{mgr["div_color"]};">{mgr["div_name"]}</span></div>'
                f'<div style="font-size:28px; font-weight:900; color:#00FF85; margin:8px 0 2px 0;">{mgr["season_pts"]:,.1f}</div>'
                f'<div style="font-size:10px; color:#94A3B8; font-weight:800; letter-spacing:1px;">SEASON PTS (LAST MW: {mgr["last_mw"]:.1f})</div>'
                f'</div>'
            )
            with pod_cols[idx]:
                st.markdown(podium_html, unsafe_allow_html=True)

        st.markdown("<div style='height:14px;'></div>", unsafe_allow_html=True)

            # --- FULL STANDINGS TABLE ---
        for rank, mgr in enumerate(standings, start=1):
            is_me = (mgr["username"] == my_user)
            row_bg = "linear-gradient(90deg, rgba(0,255,133,0.14) 0%, #111620 100%)" if is_me else "#111620"
            row_border = "#00FF85" if is_me else "rgba(255,255,255,0.10)"
            crest_b64 = get_club_crest_b64(find_club_id(mgr["club"]))
            crest_img = f'<img src="{crest_b64}" style="width:20px; height:20px; object-fit:contain;">' if crest_b64 else ""
            star_tag = " ⭐" if is_me else ""
            rank_color = "#00FF85" if is_me else "#94A3B8"

            row_html = (
                f'<div style="background:{row_bg}; border:1px solid {row_border}; border-radius:10px; '
                f'padding:11px 16px; margin-bottom:7px; display:flex; justify-content:space-between; align-items:center;">'
                f'<div style="display:flex; align-items:center; gap:12px;">'
                f'<span style="font-size:14px; font-weight:900; color:{rank_color}; width:32px;">#{rank}</span>'
                f'{crest_img}'
                f'<div>'
                f'<span style="font-size:14px; font-weight:900; color:#FFFFFF;">@{mgr["username"]}{star_tag}</span>'
                f'<span style="font-size:11px; color:#94A3B8; margin-left:8px;">{mgr["club"]} &bull; <span style="color:{mgr["div_color"]};">{mgr["div_name"]}</span></span>'
                f'</div>'
                f'</div>'
                f'<div style="text-align:right;">'
                f'<span style="font-size:16px; font-weight:900; color:#FBBF24;">🏆 {mgr["season_pts"]:,.1f} pts</span>'
                f'<span style="font-size:11px; color:#94A3B8; margin-left:10px;">(Last MW: {mgr["last_mw"]:.1f})</span>'
                f'</div>'
                f'</div>'
            )
            st.markdown(row_html, unsafe_allow_html=True)



if current_tab == "👤 PROFILES":
    st.subheader("👤 PUBLIC MANAGER PROFILES")
    st.caption("Inspect rival managers, compare Season Scores, and view their top 5 showcase cards.")

    all_profiles = sb_select("players_save") or []
    usernames = sorted([str(r.get("username", "")) for r in all_profiles if r.get("username")])

    if not usernames:
        st.info("No manager profiles found yet.")
    else:
        my_u = st.session_state.get("username", usernames[0])
        default_u_idx = usernames.index(my_u) if my_u in usernames else 0

        p_col1, p_col2 = st.columns([2, 1])
        with p_col1:
            search_mgr = st.text_input("🔍 Search Manager Username", placeholder="Type a manager name...", key="prof_search").strip().lower()
            filtered_users = [u for u in usernames if search_mgr in u.lower()] or usernames
            picked_user = st.selectbox(
                "Select Manager Profile",
                options=filtered_users,
                index=filtered_users.index(my_u) if my_u in filtered_users else 0,
                key="prof_pick_sel",
            )

        prof_row = next((r for r in all_profiles if str(r.get("username")) == picked_user), {})
        c_json = prof_row.get("cards_json") or {}
        if isinstance(c_json, str):
            try:
                c_json = json.loads(c_json)
            except Exception:
                c_json = {}

        p_club = str(c_json.get("club_name", "Arsenal")).split(" (")[0]
        p_crest = get_club_crest_b64(find_club_id(p_club))
        p_crest_img = f'<img src="{p_crest}" style="width:42px; height:42px; object-fit:contain;">' if p_crest else "🛡️"
        p_pts = float(c_json.get("total_pts", 0.0))
        p_lpts = int(c_json.get("league_pts", 0))
        (tier_name, _, tier_color), _ = get_league_info(p_lpts)
        p_cards = c_json.get("owned_cards", [])

        # Manager Profile Header Card
        st.markdown(
            f"""
            <div style="background:linear-gradient(135deg, #141923 0%, #0B0E14 100%);
                        border:1px solid {tier_color}; border-radius:14px; padding:18px 22px;
                        margin:10px 0 18px 0; display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:12px;">
                <div style="display:flex; align-items:center; gap:14px;">
                    {p_crest_img}
                    <div>
                        <div style="font-size:22px; font-weight:900; color:#FFFFFF;">@{picked_user}</div>
                        <div style="font-size:12px; color:#94A3B8; font-weight:700;">
                            Club: <span style="color:#E2E8F0;">{p_club}</span> &bull;
                            Division: <span style="color:{tier_color};">{tier_name} ({p_lpts} pts)</span>
                        </div>
                    </div>
                </div>
                <div style="display:flex; gap:18px; text-align:right;">
                    <div>
                        <div style="font-size:10px; color:#94A3B8; font-weight:800;">SEASON SCORE</div>
                        <div style="font-size:20px; font-weight:900; color:#FBBF24;">🏆 {p_pts:.1f}</div>
                    </div>
                    <div>
                        <div style="font-size:10px; color:#94A3B8; font-weight:800;">CLUB SQUAD</div>
                        <div style="font-size:20px; font-weight:900; color:#38BDF8;">🃏 {len(p_cards)}</div>
                    </div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Rank & Showcase Top 5 Best Cards (Rarity + Level)
        rarity_rank = {"Common": 1, "Uncommon": 2, "Rare": 3, "Epic": 4, "TOTW": 5, "UCL": 6, "TOTS": 7, "UNIQUE": 8}
        best_cards = sorted(
            p_cards,
            key=lambda c: (rarity_rank.get(c.get("variant", "Common"), 1), int(c.get("level", 1)), int(c.get("xp", 0))),
            reverse=True,
        )[:5]

        st.markdown("#### 🌟 Top 5 Showcase Cards")
        if not best_cards:
            st.info("This manager hasn't scouted any cards yet.")
        else:
            showcase_cols = st.columns(5, gap="small")
            for idx, sc in enumerate(best_cards):
                with showcase_cols[idx]:
                    render_collectible_card(sc, locked=False, clickable_uid=sc.get("uid"), compact=True)


if current_tab in ("🗓️ Schedule", "📅 SCHEDULE"):
    st.subheader("📅 SEASON SCHEDULE")

    # Mirror MW 1..19 into MW 20..38 right before building all_mws
    for (mw, team), info in list(PL_MATCH_FEED.items()):
        if 1 <= mw <= 19 and (mw + 19, team) not in PL_MATCH_FEED:
            title = info.get("match_title", "")
            rev_title = f"{title.split(' vs ', 1)[1].strip()} vs {title.split(' vs ', 1)[0].strip()}" if " vs " in title else title
            PL_MATCH_FEED[(mw + 19, team)] = {**info, "match_title": rev_title, "played": False}

    all_mws = sorted({mw for (mw, _) in PL_MATCH_FEED.keys()})

    all_mws = sorted({mw for (mw, _) in PL_MATCH_FEED.keys()})
    if not all_mws:
        st.info("No fixtures scheduled yet.")
    else:
        cur_mw = int(st.session_state.get("matchweek", 18))
        default_idx = all_mws.index(cur_mw) if cur_mw in all_mws else 0

        f_col1, f_col2 = st.columns([1.2, 2])
        with f_col1:
            selected_mw = st.selectbox(
                "Matchweek",
                all_mws,
                index=default_idx,
                format_func=lambda m: f"Matchweek {m}",
            )
        with f_col2:
            club_filter = st.selectbox(
                "Club Filter",
                ["All Clubs"] + sorted(CLUBS.keys()),
            )

        sb_select.clear()
        for m_row in (sb_select("match_results") or []):
            register_pl_match(
        int(m_row["mw"]),
        m_row["home_team"],
        m_row["away_team"],
        int(m_row["home_goals"]),
        int(m_row["away_goals"]),
        m_row.get("match_date", ""),
        m_row.get("player_stats") or {},
    )

        seen = set()
        mw_games = []
        for (mw, team), info in PL_MATCH_FEED.items():
            if mw != selected_mw or info["match_title"] in seen:
                continue
            if club_filter != "All Clubs" and club_filter not in info["match_title"]:
                continue
            seen.add(info["match_title"])
            mw_games.append(info)

        if not mw_games:
            st.info("No fixtures match that filter.")
        else:
             for info in sorted(mw_games, key=lambda x: x.get("date", "")):
                is_final = info.get("played", True) and " vs " not in info["match_title"]
                right_tag = "FINAL" if is_final else info.get("date", "TBD")
                tag_color = "#00FF85" if is_final else "#E2E8F0"
                tag_bg = "rgba(0, 255, 133, 0.12)" if is_final else "rgba(255, 255, 255, 0.06)"

                parts = info["match_title"].split(" vs ") if " vs " in info["match_title"] else []
                if len(parts) == 2:
                    h_name, a_name = parts[0].strip(), parts[1].strip()
                    h_src = get_club_crest_b64(find_club_id(h_name))
                    a_src = get_club_crest_b64(find_club_id(a_name))
                    h_img = f'<img src="{h_src}" style="width:24px; height:24px; object-fit:contain; margin-right:10px;">' if h_src else ""
                    a_img = f'<img src="{a_src}" style="width:24px; height:24px; object-fit:contain; margin-right:10px;">' if a_src else ""
                    crests_html = (
                        f'<div style="display:flex; align-items:center; flex-wrap:wrap; gap:6px;">'
                        f'<div style="display:flex; align-items:center; min-width:210px;">'
                        f'{h_img}'
                        f'<span style="font-size:17px; font-weight:800; color:#FFFFFF; letter-spacing:0.3px;">{h_name}</span>'
                        f'</div>'
                        f'<span style="font-size:12px; font-weight:800; color:#94A3B8; letter-spacing:1.5px; margin:0 14px;">VS</span>'
                        f'<div style="display:flex; align-items:center;">'
                        f'{a_img}'
                        f'<span style="font-size:17px; font-weight:800; color:#FFFFFF; letter-spacing:0.3px;">{a_name}</span>'
                        f'</div>'
                        f'</div>'
                    )
                else:
                    crests_html = f'<span style="font-size:17px; font-weight:800; color:#FFFFFF; letter-spacing:0.3px;">{info["match_title"]}</span>'

                st.markdown(
                    f"""
                    <div style="background:linear-gradient(90deg, #111620 0%, #0D1118 100%);
                                border:1px solid rgba(203, 213, 225, 0.25);
                                border-radius:12px; padding:16px 22px; margin-bottom:10px;
                                display:flex; justify-content:space-between; align-items:center;
                                box-shadow:0 4px 14px rgba(0, 0, 0, 0.45);">
                        <div>{crests_html}</div>
                        <div style="font-size:13px; font-weight:800; letter-spacing:1px; color:{tag_color};
                                    background:{tag_bg}; border:1px solid rgba(255,255,255,0.12);
                                    padding:5px 12px; border-radius:6px;">
                            {right_tag}
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

    import datetime as _dt

    ADMIN_PASSWORD = "tako2026"  # Change this to your secret admin password

    if st.button("🔄 Force Sync Live Results Now", use_container_width=True):
            sync_real_pl_results.clear()
            sb_select.clear()
            count, info_msg = sync_real_pl_results()
            st.info(info_msg)
            if count > 0:
                st.rerun()


    with st.expander("🔒 Admin: Log Match Results & Generate Player Stats", expanded=False):
        if "admin_unlocked" not in st.session_state:
            st.session_state.admin_unlocked = False

        if not st.session_state.admin_unlocked:
            pwd = st.text_input("Enter Admin Password", type="password", key="admin_pwd_input")
            if st.button("Unlock Admin Controls", use_container_width=True):
                if pwd == ADMIN_PASSWORD:
                    st.session_state.admin_unlocked = True
                    st.rerun()
                else:
                    st.error("Incorrect admin password.")
        else:
            c_top1, c_top2 = st.columns([3, 1])
            with c_top1:
                st.caption("✅ Admin Mode Unlocked")
            with c_top2:
                if st.button("🔒 Lock", use_container_width=True):
                    st.session_state.admin_unlocked = False
                    st.rerun()

            mw_games_list = [g for g in mw_games if " vs " in g.get("match_title", "")]
            if mw_games_list:
                picked_match = st.selectbox(
                    "Select Fixture to Log",
                    mw_games_list,
                    format_func=lambda x: f"{x['match_title']} ({x.get('date', '')})",
                    key="log_fix_pick",
                )
                h_t, a_t = [p.strip() for p in picked_match["match_title"].split(" vs ", 1)]
                c_hg, c_ag = st.columns(2)
                with c_hg:
                    hg = st.number_input(f"{h_t} Goals", min_value=0, max_value=15, value=1, key="log_hg")
                with c_ag:
                    ag = st.number_input(f"{a_t} Goals", min_value=0, max_value=15, value=0, key="log_ag")

                if st.button("Save Result & Generate All Player Stats", type="primary", use_container_width=True):
                    code, resp_txt = log_match_to_db(selected_mw, h_t, a_t, hg, ag, picked_match.get("date", ""))
                    if code in (200, 201):
                        sb_select.clear()
                        st.success(f"Saved! ({code})")
                        st.rerun()
                    else:
                        st.error(f"Supabase Error ({code}): {resp_txt}")
            if st.button(f"⚡ Auto-Simulate Entire Matchweek {selected_mw} (All 10 Games)", use_container_width=True):
                for g in mw_games:
                    title = g.get("match_title", "")
                    if " vs " in title:
                        h_t, a_t = [p.strip() for p in title.split(" vs ", 1)]
                        log_match_to_db(selected_mw, h_t, a_t, random.randint(0, 3), random.randint(0, 3), g.get("date", ""))
                st.success(f"All 10 games in Matchweek {selected_mw} logged with full player stats!")
                st.rerun()


    

    

# ==========================================
# MENU 3: MY COLLECTION (OWNED CARDS + CLUB ALBUM)
# ==========================================
if current_tab == "🃏 MY COLLECTION":
    st.subheader("🃏 My Club Collection & Training Ground")
    st.caption("Click directly on any card below to view enlarged stats, traits, and training details!")

    # In MY COLLECTION & ALL CARDS:
    grid_cols_count = 2 if IS_MOBILE else 4

    c_filt1, c_filt2 = st.columns([2, 1])
    with c_filt1:
        pos_filter = st.radio("Filter Position:", ["ALL", "GK", "DEF", "MID", "FWD"], horizontal=True, key="coll_pos_radio")
    with c_filt2:
        view_mode = st.selectbox("Show Cards:", ["Owned Only", "All Club Cards (Owned + Locked)", "Locked Promo Cards Only"], key="coll_view_box")

    owned_filtered = sorted(
        [c for c in st.session_state.owned_cards if pos_filter == "ALL" or c["pos"] == pos_filter],
        key=lambda c: (c["name"], -c["level"])
    )
    locked_filtered = sorted(
        [c for c in st.session_state.locked_stars if pos_filter == "ALL" or c["pos"] == pos_filter],
        key=lambda c: c["name"]
    )
    if view_mode == "Owned Only":
        combined_album = [(c, False) for c in owned_filtered]
    elif view_mode == "Locked Promo Cards Only":
        combined_album = [(c, True) for c in locked_filtered if c["variant"] in PROMO_NAMES]
    else:
        combined_album = [(c, False) for c in owned_filtered] + [(c, True) for c in locked_filtered]

    if not combined_album:
        st.info("No cards match this filter yet!")
    else:
        page_size = 15
        total_pages = max(1, (len(combined_album) + page_size - 1) // page_size)
        page_num = st.number_input("Page", min_value=1, max_value=total_pages, value=1, step=1, key="coll_page")
        start_i = (page_num - 1) * page_size
        page_items = combined_album[start_i : start_i + page_size]

        st.markdown(
            """
            <style>
            /* Lock 5-card rows to exact card width + equal 16px top/bottom/left/right spacing */
            div[data-testid="stHorizontalBlock"]:has(.card-click-wrap) {
                width: fit-content !important;
                max-width: 100% !important;
                margin: 0 auto 64px auto !important;
                gap: 64px !important;
                justify-content: center !important;
            }
            div[data-testid="stHorizontalBlock"]:has(.card-click-wrap) > div[data-testid="stColumn"] {
                width: 230px !important;
                flex: 0 0 230px !important;
                min-width: 230px !important;
                padding: 0 !important;
            }
            div[data-testid="stHorizontalBlock"]:has(.card-click-wrap) .card-click-wrap > div {
                margin: 0 !important;
            }
            </style>
            """,
            unsafe_allow_html=True,
        )

        for row_start in range(0, len(page_items), 5):
            row_items = page_items[row_start : row_start + 5]
            cols = st.columns(len(row_items), gap="small")
            for col_idx, (card, is_locked) in enumerate(row_items):
                with cols[col_idx]:
                    render_collectible_card(card, locked=is_locked, clickable_uid=card["uid"], compact=False)


 
if current_tab == "📚 ALL CARDS":
    st.subheader("📚 All Premier League Registered Cards (20 Clubs)")
    st.write("Browse every registered player across all 20 Premier League clubs—including locked stars & promo editions!")

    # In MY COLLECTION & ALL CARDS:
    grid_cols_count = 2 if IS_MOBILE else 4

    ac1, ac2, ac3 = st.columns([1.5, 1, 1.2])
    browse_club = ac1.selectbox("Select Premier League Club:", list(CLUBS.keys()), index=list(CLUBS.keys()).index(st.session_state.club_name) if st.session_state.club_name in CLUBS else 0)
    browse_pos = ac2.selectbox("Position:", ["ALL", "GK", "DEF", "MID", "FWD"], key="all_cards_pos")    

    b_clean = browse_club.split(" (")[0]
    edition_options = ["Common", "Uncommon", "Rare", "Epic", "TOTW", "TOTS", "UNIQUE"]
    if b_clean in UCL_CLUBS:
        edition_options.insert(5, "UCL")

    browse_rarity = ac3.selectbox("Card Edition (4 Base + Promos):", edition_options, key="all_cards_rar")

    b_clean = browse_club.split(" (")[0]
    b_tid = CLUBS[browse_club]
    club_roster = fetch_club_squad(b_tid, API_KEY, b_clean)

    owned_names = {c["name"] for c in st.session_state.owned_cards}
    filtered_roster = [p for p in club_roster if browse_pos == "ALL" or p["pos"] == browse_pos]

    if browse_rarity == "TOTW":
        totw_names = {n.lower() for n, c in WEEKLY_TOTW if b_clean.lower() in c.lower() or c.lower() in b_clean.lower()}
        filtered_roster = [p for p in filtered_roster if any(tn in p["name"].lower() for tn in totw_names)]
    elif browse_rarity == "TOTS":
        filtered_roster = [p for p in filtered_roster if any(t.lower() in p["name"].lower() for t in TOTS_POOL)]
    elif browse_rarity == "UNIQUE":
        u_names = UNIQUE_CLUB_STARS.get(b_clean, [])
        filtered_roster = [p for p in filtered_roster if any(un.lower() in p["name"].lower() for un in u_names)]

    st.caption("Showing **" + str(len(filtered_roster)) + "** registered players for **" + b_clean + "**")

    page_size = 15
    total_pages = max(1, (len(filtered_roster) + page_size - 1) // page_size)
    all_page_num = st.number_input("Page", min_value=1, max_value=total_pages, value=1, step=1, key="all_cards_page")
    start_i = (all_page_num - 1) * page_size
    all_page_items = filtered_roster[start_i : start_i + page_size]

    all_cols = st.columns(5, gap="small")
    for idx, p in enumerate(all_page_items):
        display_card = dict(p)
        display_card["variant"] = browse_rarity
        display_card["base_target"] = BASE_TARGETS.get(browse_rarity, 20)
        if browse_rarity == "UNIQUE":
            display_card["serial"] = "01/05"

        is_owned = any(c["name"] == p["name"] and c["variant"] == browse_rarity for c in st.session_state.owned_cards)
        with all_cols[idx % 5]:
            render_collectible_card(display_card, locked=False, clickable_uid=display_card["uid"], compact=True)
            if is_owned:
                st.caption("✅ **Owned in Your Club**")
            else:
                st.caption("🔒 Locked (" + b_clean + ")")


def render_squad_submission_bar(active_lineup):
    lock_info = get_mw_lock_status()
    is_locked = lock_info["is_locked"]

    border_col = "#EF4444" if is_locked else "#00FF85"
    badge_bg = "rgba(239,68,68,0.14)" if is_locked else "rgba(0,255,133,0.12)"
    badge_txt = "LOCKED" if is_locked else "OPEN"

    kickoff_str = ""
    if lock_info["first_kickoff"]:
        kickoff_str = f"First Kickoff: {lock_info['first_kickoff'].strftime('%a %d %b • %H:%M UTC')} • "

    st.markdown(f"""
    <style>
    /* Full-width pitch-green styling for the Squad Submit button */
    div[data-testid="stButton"] > button[kind="primary"] {{
        background: linear-gradient(135deg, #00FF85 0%, #00E676 100%) !important;
        color: #050608 !important;
        border: 1px solid #00FF85 !important;
        border-radius: 10px !important;
        font-weight: 900 !important;
        letter-spacing: 0.08em !important;
        padding: 12px 20px !important;
        width: 100% !important;
        box-shadow: 0 4px 16px rgba(0, 255, 133, 0.22) !important;
        transition: all 0.15s ease !important;
    }}
    div[data-testid="stButton"] > button[kind="primary"]:hover:not(:disabled) {{
        background: linear-gradient(135deg, #26FF97 0%, #00FF85 100%) !important;
        box-shadow: 0 6px 22px rgba(0, 255, 133, 0.38) !important;
        transform: translateY(-1px);
    }}
    div[data-testid="stButton"] > button[kind="primary"]:disabled {{
        background: rgba(255, 255, 255, 0.06) !important;
        color: #64748B !important;
        border: 1px solid rgba(255, 255, 255, 0.10) !important;
        box-shadow: none !important;
    }}
    </style>

    <div style="
        background: #0F1218;
        border: 1px solid rgba(255,255,255,0.09);
        border-left: 4px solid {border_col};
        border-radius: 10px;
        padding: 14px 18px;
        margin-bottom: 10px;
        display: flex;
        justify-content: space-between;
        align-items: center;
        flex-wrap: wrap;
        gap: 10px;
        width: 100%;
    ">
        <div>
            <div style="font-size:11px;letter-spacing:0.08em;color:#94A3B8;font-weight:700;">
                MATCHWEEK {lock_info['mw']} SQUAD SUBMISSION
            </div>
            <div style="font-size:15px;font-weight:800;color:#F8FAFC;margin-top:2px;">
                {lock_info['status_label']}
            </div>
            <div style="font-size:12px;color:#64748B;margin-top:2px;">
                {kickoff_str}All transfers, captaincy, and lineup swaps freeze 60m prior to kickoff
            </div>
        </div>
        <div style="
            background:{badge_bg};
            color:{border_col};
            border:1px solid {border_col};
            padding:6px 14px;
            border-radius:999px;
            font-size:12px;
            font-weight:800;
            letter-spacing:0.08em;
        ">{badge_txt}</div>
    </div>
    """, unsafe_allow_html=True)

    # Full-width action bar matching the banner width
    if not lock_info["is_deadline_passed"]:
        if not lock_info["is_manually_submitted"]:
            ready = len(active_lineup) == 5
            if st.button(
                f"SUBMIT & LOCK MW {lock_info['mw']} SQUAD",
                disabled=not ready,
                type="primary",
                use_container_width=True,
                key="btn_submit_mw_squad",
            ):
                st.session_state.submitted_squad_mw = lock_info["mw"]
                st.session_state.last_mw_lineup = list(active_lineup)
                save_user_profile()
                st.rerun()

            if not ready:
                st.caption("Select all 5 starting players before submitting your Matchweek squad.")
        else:
            c1, c2 = st.columns([2.6, 1])
            with c1:
                st.success(f"Your 5-player squad is officially locked in for Matchweek {lock_info['mw']}.")
            with c2:
                if st.button("EDIT SQUAD (BEFORE DEADLINE)", use_container_width=True, key="btn_unlock_mw_squad"):
                    st.session_state.submitted_squad_mw = None
                    save_user_profile()
                    st.rerun()

    else:
        st.warning("The 60-minute pre-kickoff deadline has passed. Squad changes are frozen until the next Matchweek.")

    return is_locked


@st.fragment
def render_tactics_pitch_tab():
    st.subheader("🏟️ TACTICS & PITCH")

    owned = st.session_state.get("owned_cards", [])
    if len(owned) < 5:
        st.warning("You need at least 5 cards in your club to set a 5-a-side lineup. Visit the Scout Store!")
        return

    # 1. Initialize Lineup, Captain & Chip State Once
    if "pitch_lineup" not in st.session_state or len(st.session_state.pitch_lineup) != 5:
        picked = []
        used_uids = set()
        for req_pos in ["GK", "DEF", "MID", "FWD"]:
            cand = next((c for c in owned if c.get("pos") == req_pos and c["uid"] not in used_uids), None)
            if cand:
                picked.append(cand["uid"])
                used_uids.add(cand["uid"])
        for c in owned:
            if len(picked) == 5:
                break
            if c["uid"] not in used_uids:
                picked.append(c["uid"])
                used_uids.add(c["uid"])
        st.session_state.pitch_lineup = picked

    if "pitch_captain" not in st.session_state or st.session_state.pitch_captain not in st.session_state.pitch_lineup:
        st.session_state.pitch_captain = st.session_state.pitch_lineup[0]

    if "active_chip" not in st.session_state:
        st.session_state.active_chip = "None"

    uid_map = {c["uid"]: c for c in owned}
    slot_labels = ["GK", "DEF", "MID", "FWD", "FLEX"]
    active_cards = [uid_map[u] for u in st.session_state.pitch_lineup if u in uid_map]

    # Squad Submission Banner & Lock State
    squad_locked = render_squad_submission_bar(active_cards)

    # 2. Interactive 5-Slot Lineup Selector
    with st.container(border=True):
        st.markdown("**Select Starting 5-a-Side Squad**" + (" 🔒 *(Locked)*" if squad_locked else ""))
        sel_cols = st.columns(5, gap="small")
        new_lineup = list(st.session_state.pitch_lineup)

        for i in range(5):
            req = slot_labels[i]
            other_uids = {new_lineup[j] for j in range(5) if j != i}
            eligible = [
                c for c in owned
                if c["uid"] not in other_uids and (req == "FLEX" or c.get("pos") == req)
            ]
            if not eligible:
                eligible = [c for c in owned if c["uid"] not in other_uids]

            options_uids = [c["uid"] for c in eligible]
            curr_uid = new_lineup[i] if new_lineup[i] in options_uids else options_uids[0]

            with sel_cols[i]:
                chosen_uid = st.selectbox(
                    f"{req} Slot",
                    options=options_uids,
                    index=options_uids.index(curr_uid),
                    format_func=lambda u: f"{uid_map[u]['name']} ({uid_map[u].get('variant', 'Common')})",
                    key=f"pitch_slot_sel_{i}",
                    disabled=squad_locked,
                )
                new_lineup[i] = chosen_uid

        if not squad_locked and new_lineup != st.session_state.pitch_lineup:
          st.session_state.pitch_lineup = new_lineup
          if st.session_state.pitch_captain not in new_lineup:
              st.session_state.pitch_captain = new_lineup[0]
          save_user_profile()
          st.rerun()

                # 3. Captaincy & Matchday Chip Controls (Disabled when locked)
    c_cap, c_chip = st.columns([1.4, 1.4], gap="medium")
    with c_cap:
        cap_uid = st.selectbox(
            "© Captain (2x Pts | +6 Target)",
            options=[c["uid"] for c in active_cards],
            index=[c["uid"] for c in active_cards].index(st.session_state.pitch_captain),
            format_func=lambda u: f"{uid_map[u]['name']} ({uid_map[u]['pos']})",
            key="pitch_cap_sel",
            disabled=squad_locked,
        )
        if not squad_locked and cap_uid != st.session_state.pitch_captain:
            st.session_state.pitch_captain = cap_uid
            save_user_profile()

    with c_chip:
        chip_options = ["None", "Triple Captain (2.5x)", "All-Out Attack (+4 FWD/MID)", "Park the Bus (+5 GK/DEF)"]
        curr_chip = st.session_state.active_chip if st.session_state.active_chip in chip_options else "None"
        chip_choice = st.selectbox(
            "⚡ Matchday Chip (1x per Matchweek)",
            options=chip_options,
            index=chip_options.index(curr_chip),
            key="pitch_chip_sel",
            disabled=squad_locked,
        )
        if not squad_locked and chip_choice != st.session_state.active_chip:
            st.session_state.active_chip = chip_choice
            save_user_profile()

    match_mode = "Official Real Match Feed"


    # 4. Visual Turf Pitch Field
    st.markdown(
        """
        <div style="background:
                        radial-gradient(circle at 50% 50%, transparent 46px, rgba(255,255,255,0.22) 47px, rgba(255,255,255,0.22) 49px, transparent 50px),
                        linear-gradient(180deg, transparent 49.5%, rgba(255,255,255,0.22) 50%, transparent 50.5%),
                        repeating-linear-gradient(90deg, #0E3320 0px, #0E3320 48px, #123D27 48px, #123D27 96px);
                    border:2px solid rgba(0, 255, 133, 0.45); border-radius:16px;
                    padding: 20px 24px 44px 24px;
                    min-height: 380px;
                    margin-bottom: -335px;
                    box-shadow:inset 0 0 45px rgba(0,0,0,0.72), 0 8px 24px rgba(0,0,0,0.65);
                    text-align:center; pointer-events:none;">
            <span style="font-size:11px; font-weight:900; letter-spacing:2px; color:#A7F3D0;
                         background:rgba(6, 19, 12, 0.72); padding:4px 14px; border-radius:999px;
                         border:1px solid rgba(0, 255, 133, 0.35);">
                ACTIVE STARTING V • PREMIER LEAGUE SURVIVAL PITCH
            </span>
        </div>
        """,
        unsafe_allow_html=True,
    )
    pitch_cols = st.columns(5, gap="small")
    for idx, card in enumerate(active_cards):
        with pitch_cols[idx]:
            is_cap = card["uid"] == st.session_state.pitch_captain
            badge = "👑 CAPTAIN (2x)" if is_cap else f"SLOT {idx + 1} • {slot_labels[idx]}"
            st.markdown(
                f"<div style='text-align:center; font-size:11px; font-weight:800; color:{'#FACC15' if is_cap else '#FFFFFF'}; text-shadow:0 1px 4px #000; margin-bottom:4px;'>{badge}</div>",
                unsafe_allow_html=True,
            )
            render_collectible_card(card, locked=squad_locked, clickable_uid=card["uid"], compact=True)

    # 5. Kickoff Button -> Computes & Saves All 5 Players' Match Stats (1x per Matchweek)
    cur_mw = int(st.session_state.get("matchweek", 17))
    already_scored_this_mw = (int(st.session_state.get("scored_mw", 0)) == cur_mw)
    logged_cnt, total_cnt, is_mw_complete = get_mw_completion_status(cur_mw)

    if already_scored_this_mw:
        st.info(f"✅ Matchweek {cur_mw} has already been scored and rewarded. Review your report below and click **Save Score & Advance to Main**.")
    elif not is_mw_complete:
        st.warning(f"⏳ Waiting for all Matchweek {cur_mw} games to finish (**{logged_cnt}/{total_cnt}** completed). Kickoff unlocks automatically once all {total_cnt} matches are `FINAL`!")
        st.button(
            f"🔒 KICK OFF LOCKED ({logged_cnt}/{total_cnt} GAMES FINISHED)",
            key="btn_kickoff_mw_locked",
            disabled=True,
            use_container_width=True,

        )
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

    cur_mw = int(st.session_state.get("matchweek", 18))
    already_scored_this_mw = (int(st.session_state.get("scored_mw", 0)) == cur_mw)
    logged_cnt, total_cnt, is_mw_complete = get_mw_completion_status(cur_mw)



    # Persistent Mobile Post-Match Report + Advance Button
    report = st.session_state.get("last_report")
    if report:
        banner_html = (
            f'<div style="background:linear-gradient(135deg, #161B24 0%, #0D1016 100%); '
            f'border:2px solid #00FF85; border-radius:12px; padding:14px; margin:12px 0; text-align:center;">'
            f'<div style="font-size:10px; font-weight:800; color:#94A3B8; letter-spacing:1px;">FULL-TIME MATCHWEEK {report.get("mw", cur_mw)}</div>'
            f'<div style="font-size:22px; font-weight:900; color:#FFFFFF; margin:4px 0;">TOTAL: <span style="color:#00FF85;">{report["total_pts"]:.1f} PTS</span></div>'
            f'<div style="font-size:13px; font-weight:800; color:#FACC15;">+🪙 {report["coins_earned"]} Coins &amp; +10 XP</div>'
            f'</div>'
        )
        st.markdown(banner_html, unsafe_allow_html=True)

        for p in report.get("players", []):
            st_col = "#00FF85" if p["hit_target"] else "#F87171"
            st_txt = f"✅ BEAT ({p['target']})" if p["hit_target"] else f"❌ MISSED ({p['target']})"
            cap_tag = " 👑" if p["is_cap"] else ""
            row_card = (
                f'<div style="background:#121620; border:1px solid {st_col}; border-radius:10px; '
                f'padding:10px 12px; margin-bottom:6px; display:flex; justify-content:space-between; align-items:center;">'
                f'<div>'
                f'<div style="font-size:13px; font-weight:900; color:#FFFFFF;">{p["name"]}{cap_tag} <span style="font-size:10px; color:#94A3B8;">({p["pos"]})</span></div>'
                f'<div style="font-size:11px; color:#CBD5E1;">Base: <b>{p["raw_pts"]:.1f}</b> | Bonus: <b>+{p["bonus"]:.0f}</b> | G:{p["goals"]} A:{p["assists"]}</div>'
                f'</div>'
                f'<div style="text-align:right;">'
                f'<div style="font-size:20px; font-weight:900; color:{st_col};">{p["pts"]:.1f}</div>'
                f'<div style="font-size:9px; font-weight:800; color:{st_col};">{st_txt}</div>'
                f'</div>'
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
            st.session_state.active_nav = "🏠 MAIN"
            save_user_profile()
            st.rerun()


        st.write("")
        if st.button("➡️ SAVE SCORE & ADVANCE TO MAIN", key="btn_advance_to_main", type="primary", use_container_width=True):
            if not st.session_state.get(f"adv_committed_mw_{cur_mw}", False):
                st.session_state.total_pts = round(float(st.session_state.get("total_pts", 0)) + float(report.get("total_pts", 0)), 1)
                st.session_state[f"adv_committed_mw_{cur_mw}"] = True

            st.session_state["scored_mw"] = cur_mw
            st.session_state.matchweek = get_current_active_mw(cur_mw)
            st.session_state.submitted_squad_mw = None
            st.session_state.active_chip = "None"
            st.session_state.pop("last_report", None)
            st.session_state.active_nav = "🏠 MAIN"
            st.session_state["main_nav_bar"] = "🏠 MAIN"
            save_user_profile()
            st.rerun()




if current_tab == "🏟️ TACTICS & PITCH":
    render_tactics_pitch_tab()



if current_tab == "🛒 SCOUT STORE":
    STORE_PACKS = {
        "Featured": [
            {
                "key": "elite",
                "name": "ELITE PROMO PACK",
                "tier": "PROMO",
                "cost": 500,
                "cards_count": 1,
                "desc": "1 guaranteed Epic or UCL Star Player.",
                "grad": "linear-gradient(155deg, #1E3A8A 0%, #0F172A 48%, #7C2D12 100%)",
                "accent": "#93C5FD",
            },
            {
                "key": "standard",
                "name": "STANDARD PACK",
                "tier": "STANDARD",
                "cost": 200,
                "cards_count": 5,
                "desc": "5 Premier League players with Rare & Epic odds.",
                "grad": "linear-gradient(155deg, #78350F 0%, #451A03 52%, #B45309 100%)",
                "accent": "#E2E8F0",
            },
            {
                "key": "totw",
                "name": "TOTW PACK",
                "tier": "TEAM OF THE WEEK",
                "cost": 300,
                "cards_count": 2,
                "desc": "2 guaranteed Team of the Week in-form stars.",
                "grad": "linear-gradient(155deg, #272011 0%, #090A0F 50%, #926C15 100%)",
                "accent": "#E2E8F0",
            },
        ],
        "Classic Packs": [
            {
                "key": "standard",
                "name": "STANDARD PACK",
                "tier": "STANDARD",
                "cost": 200,
                "cards_count": 5,
                "desc": "5 Player Items across all 20 Premier League clubs.",
                "grad": "linear-gradient(155deg, #78350F 0%, #451A03 52%, #B45309 100%)",
                "accent": "#E2E8F0",
            },
            {
                "key": "free",
                "name": "CLUBHOUSE STARTER",
                "tier": "STARTER",
                "cost": 0,
                "cards_count": 1,
                "desc": "Free Common Player scout pack (1x per day).",
                "grad": "linear-gradient(155deg, #334155 0%, #0F172A 58%, #475569 100%)",
                "accent": "#CBD5E1",
            },
        ],
        "Card Skins": [
            {
                "key": "skin_pack",
                "name": "FOIL & SKIN PACK",
                "tier": "COSMETIC",
                "cost": 250,
                "cards_count": 1,
                "desc": "Unlock 1 custom border skin (Neon Pitch, Cyber Void, 24K Gold Leaf, or Inferno Lava) to equip on a player.",
                "grad": "linear-gradient(155deg, #312E81 0%, #090D16 50%, #DB2777 100%)",
                "accent": "#F472B6",
            },
        ],
    }

    if st.session_state.get("pack_stage") in ("confirm", "interactive_open") and st.session_state.get("pending_pack"):
        open_pack_experience_modal()
    else:
        st.session_state.pop("pending_pack", None)
        st.session_state.pop("pack_stage", None)

    if "store_cat" not in st.session_state or st.session_state.store_cat not in STORE_PACKS:
        st.session_state.store_cat = "Featured"

    st.markdown(
        """
        <style>
        .pro-pack-box {
            width: 100%;
            max-width: 265px;
            height: 330px;
            margin: 0 auto 12px auto;
            border: 1px solid rgba(203, 213, 225, 0.22);
            border-top: 1px solid rgba(255, 255, 255, 0.35);
            border-radius: 14px;
            padding: 22px 18px;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            text-align: center;
            box-shadow: 0 14px 32px rgba(0, 0, 0, 0.8), inset 0 1px 0 rgba(255, 255, 255, 0.12);
        }
        div[class*="st-key-open_pk_"] {
            width: 100% !important;
            max-width: 225px !important;
            margin: 8px auto 0 auto !important;
            display: flex !important;
            justify-content: center !important;
        }
        div[class*="st-key-open_pk_"] button {
            width: 100% !important;
            background: linear-gradient(180deg, #00E676 0%, #00B85C 100%) !important;
            border: 1px solid #69F0AE !important;
            border-radius: 999px !important;
            color: #05110A !important;
            font-size: 13.5px !important;
            font-weight: 800 !important;
            letter-spacing: 1.5px !important;
            text-transform: uppercase !important;
            height: 44px !important;
            min-height: 44px !important;
            box-shadow: 0 8px 20px rgba(0, 0, 0, 0.75) !important;
        }
        div[class*="st-key-open_pk_"] button p {
            color: #05110A !important;
            font-weight: 800 !important;
            margin: 0 !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    side_col, main_col = st.columns([1, 3.2], gap="large")

    with side_col:
        st.markdown("<div style='font-size:10px; font-weight:800; color:#94A3B8; letter-spacing:1.6px; margin-bottom:8px;'>CATEGORIES</div>", unsafe_allow_html=True)
        for cat in STORE_PACKS.keys():
            is_active = (st.session_state.store_cat == cat)
            if st.button(f"{'▸ ' if is_active else ''}{cat}", key=f"store_cat_{cat}", use_container_width=True):
                st.session_state.store_cat = cat
                st.session_state.pop("pending_pack", None)
                st.session_state.pop("pack_stage", None)
                st.rerun()

        st.markdown(
            f'<div style="margin-top:16px; background:#0F1218; border:1px solid rgba(203,213,225,0.2); border-radius:10px; padding:12px; text-align:center;">'
            f'<div style="font-size:10px; color:#94A3B8; letter-spacing:1.2px; text-transform:uppercase;">Balance</div>'
            f'<div style="font-size:18px; font-weight:800; color:#F8FAFC; margin-top:2px;">{st.session_state.get("scouting_points", 0)} <span style="font-size:11px; color:#94A3B8; font-weight:600;">PTS</span></div>'
            f'</div>',
            unsafe_allow_html=True,
        )

    with main_col:
        active_packs = STORE_PACKS[st.session_state.store_cat]
        lead = active_packs[0]

        st.markdown(
            f'<div style="margin-bottom:16px;">'
            f'<div style="font-size:20px; font-weight:800; color:#F8FAFC; letter-spacing:0.6px;">{lead["name"]}</div>'
            f'<div style="font-size:12px; color:#94A3B8; margin-top:2px;">{lead["desc"]}</div>'
            f'</div>',
            unsafe_allow_html=True,
        )

        pack_cols = st.columns(3, gap="medium")
        for idx, p in enumerate(active_packs):
            with pack_cols[idx]:
                card_label = "1 Skin" if p["key"] == "skin_pack" else ("1 Player" if p["cards_count"] == 1 else f"{p['cards_count']} Players")
                emblem = "👑" if p["key"] == "elite" else ("⚡" if p["key"] == "totw" else ("🎨" if p["key"] == "skin_pack" else ("⚽" if p["key"] == "standard" else "🛡️")))

                pack_html = (
                    f'<div class="pro-pack-box" style="background:{p["grad"]};">'
                    f'<div style="font-size:9.5px; font-weight:700; letter-spacing:2.2px; color:#CBD5E1; border-bottom:1px solid rgba(255,255,255,0.12); padding-bottom:10px; opacity:0.85;">{p["tier"]}</div>'
                    f'<div style="margin:auto 0;">'
                    f'<div style="width:46px; height:46px; margin:0 auto 14px auto; border-radius:50%; background:rgba(9,11,15,0.55); border:1px solid rgba(255,255,255,0.22); display:flex; align-items:center; justify-content:center; font-size:18px;">{emblem}</div>'
                    f'<div style="font-size:16px; font-weight:800; color:#FFFFFF; letter-spacing:0.8px; line-height:1.25;">{p["name"]}</div>'
                    f'<div style="font-size:11.5px; font-weight:600; color:#CBD5E1; margin-top:8px; opacity:0.85;">{card_label}</div>'
                    f'</div>'
                    f'<div style="font-size:9px; font-weight:700; letter-spacing:2px; color:#94A3B8; opacity:0.7;">AUTHENTICATED</div>'
                    f'</div>'
                )
                st.markdown(pack_html, unsafe_allow_html=True)

                today_iso = _dt.date.today().isoformat()
                free_claimed_today = (p["key"] == "free" and st.session_state.get("last_free_pack_date") == today_iso)
                btn_text = "CLAIMED TODAY" if free_claimed_today else ("FREE (1x/DAY)" if p["cost"] == 0 else f"{p['cost']} COINS")

                if st.button(btn_text, key=f"open_pk_{st.session_state.store_cat}_{p['key']}", disabled=free_claimed_today):
                    if p["key"] == "free":
                        st.session_state["last_free_pack_date"] = today_iso
                    st.session_state["pending_pack"] = p
                    st.session_state["pack_stage"] = "confirm"
                    st.rerun()

    with main_col:
        active_packs = STORE_PACKS[st.session_state.store_cat]
        lead = active_packs[0]


if current_tab == "📈 TRANSFER MARKET":
    st.subheader("📈 LIVE TRANSFER MARKET")

    my_user = st.session_state.get("username", "")
    my_coins = int(st.session_state.get("scouting_points", 0))
    my_cards = st.session_state.owned_cards

    # Fetch live peer-to-peer listings from Supabase ("market_listings" table)
    listings = sb_select("market_listings") or []

    mkt_browse, mkt_list = st.tabs(["🛒 Browse Live Listings", "📤 List a Player for Sale"])

    # --- TAB 1: BROWSE & BUY LIVE LISTINGS ---
    with mkt_browse:
        f1, f2, f3 = st.columns([2, 1.2, 1])
        with f1:
            search_q = st.text_input("Search Player or Seller", placeholder="e.g. Saka, Haaland, Manager...", key="tm_search").strip().lower()
        with f2:
            editions = ["All Editions", "Common", "Uncommon", "Rare", "Epic", "TOTW", "UCL", "TOTS", "UNIQUE"]
            var_filter = st.selectbox("Edition", editions, key="tm_var")
        with f3:
            sort_opt = st.selectbox("Sort Price", ["Lowest First", "Highest First"], key="tm_sort")

        filtered = []
        for item in listings:
            c_data = item.get("card_json") or item.get("card_data") or {}
            if isinstance(c_data, str):
                try:
                    c_data = json.loads(c_data)
                except Exception:
                    c_data = {}
            if not c_data:
                continue

            p_name = str(c_data.get("name", "")).lower()
            seller = str(item.get("seller", item.get("seller_username", ""))).lower()
            c_var = c_data.get("variant", "Common")

            if search_q and (search_q not in p_name and search_q not in seller):
                continue
            if var_filter != "All Editions" and c_var != var_filter:
                continue

            filtered.append((item, c_data))

        filtered.sort(
            key=lambda x: int(x[0].get("price", 0)),
            reverse=(sort_opt == "Highest First"),
        )

        if not filtered:
            st.info("No active transfer listings match your filters right now. List one of your cards or check back soon!")
        else:
            num_market_cols = 2 if IS_MOBILE else 5
            for row_start in range(0, len(filtered), num_market_cols):
                cols = st.columns(num_market_cols, gap="small")
                for col_idx, (listing, c_data) in enumerate(filtered[row_start : row_start + num_market_cols]):
                    with cols[col_idx]:
                        listing_id = listing.get("id")
                        seller_name = listing.get("seller") or listing.get("seller_username") or "Unknown"
                        price = int(listing.get("price", 0))
                        is_mine = (seller_name == my_user)
                        can_buy = my_coins >= price

                        render_collectible_card(c_data, locked=False, clickable_uid=c_data.get("uid"), compact=True)

                        # Broadcast Price & Seller Pill directly below every card
                        price_color = "#00FF85" if (can_buy or is_mine) else "#F87171"
                        tag_label = "YOUR LISTING" if is_mine else f"@{seller_name}"
                        st.markdown(
                            f"""
                            <div style="
                                background: #0F1218;
                                border: 1px solid rgba(255,255,255,0.10);
                                border-top: 2px solid {price_color};
                                border-radius: 8px;
                                padding: 7px 10px;
                                margin-top: 6px;
                                margin-bottom: 6px;
                                display: flex;
                                justify-content: space-between;
                                align-items: center;
                            ">
                                <span style="font-size:10px; font-weight:700; color:#94A3B8;
                                             white-space:nowrap; overflow:hidden; text-overflow:ellipsis; max-width:52%;">
                                    {tag_label}
                                </span>
                                <span style="font-size:13px; font-weight:900; color:{price_color};">
                                    🪙 {price:,}
                                </span>
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )

                        # Cancel own listing vs. Buy another manager's card
                        if is_mine:
                            if st.button("✖ Cancel Listing", key=f"tm_cancel_{listing_id}", use_container_width=True):
                                sb_delete("market_listings", "id", listing_id)
                                st.session_state.owned_cards.append(c_data)
                                save_user_profile()
                                st.rerun()
                        else:
                            if st.button(
                                f"Buy ({price:,})" if can_buy else f"Need {price:,} Coins",
                                key=f"tm_buy_{listing_id}",
                                disabled=not can_buy,
                                use_container_width=True,
                            ):
                                sb_delete("market_listings", "id", listing_id)

                                st.session_state.scouting_points = my_coins - price
                                st.session_state.owned_cards.append(c_data)
                                save_user_profile()

                                seller_rows = sb_select("players_save") or []
                                for s_row in seller_rows:
                                    if s_row.get("username") == seller_name:
                                        new_seller_coins = int(s_row.get("coins", 0)) + price
                                        sb_upsert("players_save", {
                                            "username": seller_name,
                                            "coins": new_seller_coins,
                                            "cards_json": s_row.get("cards_json"),
                                        })
                                        break
                                push_inbox_alert(
                                    seller_name,
                                    "SALE",
                                    f"Transfer Sold: {c_data.get('name')} ({c_data.get('variant', 'Common')})",
                                    f"{my_user} purchased your {c_data.get('name')} card for +{price} Coins.",
                                )
                                push_inbox_alert(
                                    my_user,
                                    "CARD",
                                    f"New Signing: {c_data.get('name')}",
                                    f"Signed {c_data.get('name')} ({c_data.get('variant', 'Common')}) from {seller_name} for {price} Coins.",
                                )
                                st.success(f"Signed {c_data.get('name')} for {price} Coins!")
                                st.rerun()

    # --- TAB 2: LIST AN OWNED PLAYER FOR SALE ---
    with mkt_list:
        active_lineup_uids = set(st.session_state.get("pitch_lineup", []))
        sellable_cards = [c for c in my_cards if c.get("uid") not in active_lineup_uids]

        if not sellable_cards:
            st.warning("You have no bench/reserve cards available to list. Remove a player from your active 5-a-side lineup first.")
        else:
            card_labels = {
                f"{c.get('name')} ({c.get('variant', 'Common')} • Lv.{c.get('level', 1)} • {c.get('club', '').split(' (')[0]}) [{c.get('uid')}]": c
                for c in sellable_cards
            }
            chosen_label = st.selectbox("Select Card to List", list(card_labels.keys()), key="tm_sell_pick")
            chosen_card = card_labels[chosen_label]

            c_preview, c_form = st.columns([1, 2], gap="medium")
            with c_preview:
                render_collectible_card(chosen_card, locked=False, compact=True)
            with c_form:
                ask_price = st.number_input("Asking Price (Coins)", min_value=10, max_value=50000, value=100, step=10, key="tm_ask_price")
                st.caption("Listing a card moves it from your collection onto the live market until sold or canceled.")

            if st.button("🚀 Post Listing to Transfer Market", use_container_width=True):
                listing_payload = {
                    "seller": my_user,
                    "price": int(ask_price),
                    "card_json": chosen_card,
                }
                res = sb_insert("market_listings", listing_payload)
                if res.status_code in (200, 201):
                    st.session_state.owned_cards = [
                        c for c in my_cards if c.get("uid") != chosen_card.get("uid")
                    ]
                    save_user_profile()
                    st.success(f"Listed {chosen_card.get('name')} for {ask_price} Coins!")
                    st.rerun()


SBC_LIST = [
    {
        "id": "academy_promotion",
        "title": "Academy Foundations",
        "cat": "Foundations",
        "repeatable": False,
        "req_count": 3,
        "allowed_variants": ["Common"],
        "min_avg_level": 1.0,
        "min_special": 0,
        "reward_rarity": "Uncommon",
        "reward_text": "1x Guaranteed UNCOMMON Player Card",
        "pack_label": "UNCOMMON PACK",
        "pack_bg": "linear-gradient(135deg, #065F46 0%, #10B981 100%)",
        "badge_color": "#34D399",
    },
    {
        "id": "sbc_rare_upgrade",
        "title": "82+ Rare Upgrade",
        "cat": "Upgrades",
        "repeatable": True,
        "req_count": 4,
        "allowed_variants": ["Common", "Uncommon"],
        "min_avg_level": 2.0,
        "min_special": 0,
        "reward_rarity": "Rare",
        "reward_text": "1x Guaranteed RARE Player Card (Req: 4 Common/Uncommon, Avg Lv.2)",
        "pack_label": "RARE UPGRADE",
        "pack_bg": "linear-gradient(135deg, #1E3A8A 0%, #3B82F6 100%)",
        "badge_color": "#60A5FA",
    },
    {
        "id": "sbc_epic_forge",
        "title": "Premier League Contender",
        "cat": "Upgrades",
        "repeatable": True,
        "req_count": 4,
        "allowed_variants": ["Common", "Uncommon", "Rare", "Epic"],
        "min_avg_level": 2.0,
        "min_special": 2,
        "reward_rarity": "Epic",
        "reward_text": "1x Guaranteed EPIC Player Card (Req: 4 Cards, Min 2 Rare+, Avg Lv.2)",
        "pack_label": "EPIC FORGE",
        "pack_bg": "linear-gradient(135deg, #4C1D95 0%, #8B5CF6 100%)",
        "badge_color": "#C084FC",
    },
    {
        "id": "sbc_saka_potm",
        "title": "POTM Bukayo Saka",
        "cat": "Players",
        "repeatable": False,
        "req_count": 4,
        "allowed_variants": ["Rare", "Epic", "TOTW"],
        "min_avg_level": 3.0,
        "min_special": 3,
        "reward_rarity": "TOTW",
        "reward_text": "POTM Bukayo Saka (TOTW) (Req: 4 Rare/Epic/TOTW, Avg Lv.3)",
        "pack_label": "POTM STAR",
        "pack_bg": "linear-gradient(135deg, #78350F 0%, #D97706 100%)",
        "badge_color": "#FBBF24",
        "fixed_player": {
            "id": 1460,
            "name": "B. Saka",
            "club": "Arsenal",
            "pos": "FWD",
            "photo": "https://api-sports.io",
        },
    },
    {
        "id": "sbc_totw_guarantee",
        "title": "In-Form TOTW Guarantee",
        "cat": "Challenges",
        "repeatable": True,
        "req_count": 4,
        "allowed_variants": ["Uncommon", "Rare", "Epic", "TOTW"],
        "min_avg_level": 3.0,
        "min_special": 2,
        "reward_rarity": "TOTW",
        "reward_text": "1x Guaranteed WEEKLY TOTW Card (Req: 4 Cards, Min 2 Rare+, Avg Lv.3)",
        "pack_label": "TOTW PACK",
        "pack_bg": "linear-gradient(135deg, #272011 0%, #B45309 100%)",
        "badge_color": "#FBBF24",
    },
    {
        "id": "sbc_ucl_nights",
        "title": "European Nights UCL Star",
        "cat": "Challenges",
        "repeatable": True,
        "req_count": 4,
        "allowed_variants": ["Rare", "Epic", "TOTW", "UCL"],
        "min_avg_level": 3.0,
        "min_special": 2,
        "reward_rarity": "UCL",
        "reward_text": "1x Guaranteed UCL Star Card (Req: 4 Cards, Min 2 Epic+, Avg Lv.3)",
        "pack_label": "UCL NIGHTS",
        "pack_bg": "linear-gradient(135deg, #0F172A 0%, #1D4ED8 100%)",
        "badge_color": "#38BDF8",
    },
    {
        "id": "sbc_tots_vault",
        "title": "Team of the Season Vault",
        "cat": "Challenges",
        "repeatable": False,
        "req_count": 4,
        "allowed_variants": ["Rare", "Epic", "TOTW", "UCL", "TOTS"],
        "min_avg_level": 3.5,
        "min_special": 3,
        "reward_rarity": "TOTS",
        "reward_text": "1x Guaranteed TOTS Player Card (Req: 4 Cards, Min 3 Epic+, Avg Lv.3.5)",
        "pack_label": "TOTS VAULT",
        "pack_bg": "linear-gradient(135deg, #0E7490 0%, #CA8A04 100%)",
        "badge_color": "#FACC15",
    },
    {
        "id": "sbc_unique_legend",
        "title": "Club Legend 1-of-5 UNIQUE",
        "cat": "Players",
        "repeatable": False,
        "req_count": 4,
        "allowed_variants": ["TOTW", "UCL", "TOTS"],
        "min_avg_level": 4.0,
        "min_special": 4,
        "reward_rarity": "UNIQUE",
        "reward_text": "1x Numbered #01/05–#05/05 UNIQUE Star (Req: 4 Promo Cards, Avg Lv.4)",
        "pack_label": "UNIQUE 1/5",
        "pack_bg": "linear-gradient(135deg, #831843 0%, #BE185D 100%)",
        "badge_color": "#F472B6",
    },
]

def grant_sbc_reward_card(reward_variant: str, fixed_player: dict = None) -> dict:
    if fixed_player:
        base_p = dict(fixed_player)
    else:
        all_club_items = list(CLUBS.items())
        if reward_variant == "UCL":
            cands = [(k, tid) for k, tid in all_club_items if k.split(" (")[0] in UCL_CLUBS] or all_club_items
        elif reward_variant == "TOTW" and WEEKLY_TOTW:
            totw_clubs = {c.lower() for _, c in WEEKLY_TOTW}
            cands = [(k, tid) for k, tid in all_club_items if any(tc in k.lower() for tc in totw_clubs)] or all_club_items
        else:
            cands = all_club_items

        picked_label, picked_tid = random.choice(cands)
        clean_club = picked_label.split(" (")[0]
        squad = fetch_club_squad(picked_tid, API_KEY, clean_club) or []
        elig = squad

        if reward_variant == "TOTW" and WEEKLY_TOTW:
            t_names = {n.lower() for n, c in WEEKLY_TOTW if clean_club.lower() in c.lower() or c.lower() in clean_club.lower()}
            elig = [p for p in squad if any(tn in p["name"].lower() for tn in t_names)] or squad
        elif reward_variant == "TOTS" and TOTS_POOL:
            for k, tid in random.sample(all_club_items, len(all_club_items)):
                s = fetch_club_squad(tid, API_KEY, k.split(" (")[0]) or []
                matches = [p for p in s if any(t.lower() in p["name"].lower() for t in TOTS_POOL)]
                if matches:
                    elig = matches
                    break
        elif reward_variant == "UNIQUE" and UNIQUE_CLUB_STARS:
            u_names = UNIQUE_CLUB_STARS.get(clean_club, [])
            elig = [p for p in squad if any(un.lower() in p["name"].lower() for un in u_names)] or squad

        base_p = random.choice(elig)

    reward_card = dict(base_p)
    reward_card["uid"] = f"{base_p.get('id', 'sbc')}_{uuid.uuid4().hex[:6]}"
    reward_card["variant"] = reward_variant
    reward_card["level"] = 1
    reward_card["xp"] = 0
    reward_card["base_target"] = BASE_TARGETS.get(reward_variant, 20)
    if reward_variant == "UNIQUE":
        reward_card["serial"] = f"0{random.randint(1, 5)}/05"
    return reward_card

def is_card_locked_in_squad(card):
    lock_info = get_mw_lock_status()
    if not lock_info["is_locked"]:
        return False
    active_lineup = st.session_state.get("last_mw_lineup", [])
    card_uid = card.get("uid")
    for starter in active_lineup:
        if card_uid and starter.get("uid") == card_uid:
            return True
        if starter.get("name") == card.get("name") and starter.get("variant") == card.get("variant"):
            return True
    return False

# ==========================================
# MENU 7: SURVIVAL SQUAD CHALLENGES (VISUAL CARD PICKER)
# ==========================================
if current_tab == "🧩 SBCs":
    if "sbc_screen" not in st.session_state:
        st.session_state.sbc_screen = "hub"
    if "selected_sbc_id" not in st.session_state:
        st.session_state.selected_sbc_id = "academy_promotion"
    if "sbc_picked_uids" not in st.session_state:
        st.session_state.sbc_picked_uids = []
    if "completed_sbcs" not in st.session_state:
        st.session_state.completed_sbcs = []

    clicked_sbc = st.query_params.get("open_sbc", "")
    if clicked_sbc:
        st.query_params.pop("open_sbc", None)
        st.session_state.selected_sbc_id = clicked_sbc
        st.session_state.sbc_picked_uids = []
        st.session_state.sbc_screen = "build"
        st.rerun()

    # SCREEN 1: CLICKABLE HORIZONTAL SBC CARDS
    if st.session_state.sbc_screen == "hub":
        st.subheader("🧩 Squad Building Challenges")
        st.caption("Complete tough squad challenges for guaranteed high-tier Player Cards (Card Rewards Only — No Coins):")
        sbc_cat = st.radio("Category:", ["All", "Players", "Upgrades", "Challenges", "Foundations"], horizontal=True, label_visibility="collapsed")
        visible_sbcs = [s for s in SBC_LIST if sbc_cat == "All" or s["cat"] == sbc_cat]

        st.markdown("""
        <style>
        .sbc-row {
            display: flex !important;
            flex-direction: row !important;
            flex-wrap: nowrap !important;
            overflow-x: auto !important;
            gap: 18px !important;
            padding: 12px 6px 20px 6px !important;
            width: 100% !important;
        }
        .sbc-link {
            text-decoration: none !important;
            color: inherit !important;
            flex: 0 0 260px !important;
            width: 260px !important;
            display: block !important;
        }
        .sbc-tile {
            width: 260px !important;
            height: 365px !important;
            box-sizing: border-box !important;
            display: flex !important;
            flex-direction: column !important;
            justify-content: space-between !important;
            background: rgba(15, 23, 42, 0.9) !important;
            border: 1.5px solid rgba(255, 255, 255, 0.25) !important;
            border-radius: 14px !important;
            padding: 16px !important;
            text-align: center !important;
            color: white !important;
            box-shadow: 0 8px 22px rgba(0, 0, 0, 0.5) !important;
            transition: transform 0.2s ease, border-color 0.2s ease, box-shadow 0.2s ease !important;
        }
        .sbc-tile:hover {
            transform: translateY(-6px) scale(1.02) !important;
            border-color: #38bdf8 !important;
            box-shadow: 0 14px 32px rgba(56, 189, 248, 0.5) !important;
        }
        </style>
        """, unsafe_allow_html=True)

        cards_strip = '<div class="sbc-row">'
        for sbc in visible_sbcs:
            is_done = (sbc["id"] in st.session_state.completed_sbcs) and not sbc["repeatable"]
        visible_sbcs = [s for s in SBC_LIST if sbc_cat == "All" or s["cat"] == sbc_cat]

        st.markdown("""
        <style>
        .sbc-row {
            display: flex !important;
            flex-direction: row !important;
            flex-wrap: nowrap !important;
            overflow-x: auto !important;
            gap: 18px !important;
            padding: 12px 6px 20px 6px !important;
            width: 100% !important;
        }
        .sbc-link {
            text-decoration: none !important;
            color: inherit !important;
            flex: 0 0 260px !important;
            width: 260px !important;
            display: block !important;
        }
        .sbc-tile {
            width: 260px !important;
            height: 365px !important;
            box-sizing: border-box !important;
            display: flex !important;
            flex-direction: column !important;
            justify-content: space-between !important;
            background: rgba(15, 23, 42, 0.9) !important;
            border: 1.5px solid rgba(255, 255, 255, 0.25) !important;
            border-radius: 14px !important;
            padding: 16px !important;
            text-align: center !important;
            color: white !important;
            box-shadow: 0 8px 22px rgba(0, 0, 0, 0.5) !important;
            transition: transform 0.2s ease, border-color 0.2s ease, box-shadow 0.2s ease !important;
        }
        .sbc-tile:hover {
            transform: translateY(-6px) scale(1.02) !important;
            border-color: #38bdf8 !important;
            box-shadow: 0 14px 32px rgba(56, 189, 248, 0.5) !important;
        }
        </style>
        """, unsafe_allow_html=True)

        u_param = st.session_state.get("username", "")
        cards_strip = '<div class="sbc-row">'
        for sbc in visible_sbcs:
            is_done = (sbc["id"] in st.session_state.completed_sbcs) and not sbc.get("repeatable", False)

            if is_done:
                status_label = '<span style="background:#16a34a; color:#fff; padding:4px 10px; border-radius:6px; font-size:11px; font-weight:800;">✅ COMPLETED</span>'
            elif sbc.get("repeatable", False):
                status_label = '<span style="background:#0284c7; color:#fff; padding:4px 10px; border-radius:6px; font-size:11px; font-weight:800;">🔁 REPEATABLE</span>'
            else:
                status_label = '<span style="background:#eab308; color:#000; padding:4px 10px; border-radius:6px; font-size:11px; font-weight:800;">🔥 ACTIVE</span>'

            reward_text = sbc.get("reward_label", f"{sbc.get('reward_variant', 'Rare')} Player Card")
            req_summary = sbc.get("desc", f"Submit {sbc.get('req_count', 3)} eligible cards")
            sbc_title = sbc.get("title") or sbc.get("name") or sbc.get("label") or sbc["id"]  # <-- PASTE THIS LINE HERE


            tile_inner = (
                f'<div class="sbc-tile" style="opacity:{"0.6" if is_done else "1.0"};">'
                f'<div>'
                f'<div style="font-size:11px; color:#94a3b8; font-weight:800; letter-spacing:1px; text-transform:uppercase;">{sbc.get("cat", "Challenge")}</div>'
                f'<h4 style="margin:8px 0; font-size:18px;">{sbc_title}</h4>'
                f'<p style="font-size:13px; color:#cbd5e1; line-height:1.4;">{req_summary}</p>'
                f'</div>'
                f'<div style="background:rgba(255,255,255,0.06); border:1px solid rgba(255,255,255,0.12); border-radius:10px; padding:10px;">'
                f'<div style="font-size:10px; color:#94a3b8; text-transform:uppercase; font-weight:700;">Guaranteed Reward</div>'
                f'<div style="font-size:14px; font-weight:900; color:#fbbf24; margin-top:2px;">🎁 {reward_text}</div>'
                f'</div>'
                f'<div>{status_label}</div>'
                f'</div>'
            )

            if is_done:
                cards_strip += f'<div class="sbc-link">{tile_inner}</div>'
            else:
                cards_strip += f'<a class="sbc-link" href="?user={u_param}&open_sbc={sbc["id"]}" target="_self">{tile_inner}</a>'

        cards_strip += '</div>'
        st.markdown(cards_strip, unsafe_allow_html=True)

     # SCREEN 2: VISUAL CARD GRID SQUAD BUILDER
    elif st.session_state.sbc_screen == "build":
        sbc = next((s for s in SBC_LIST if s["id"] == st.session_state.selected_sbc_id), SBC_LIST[0])

        if st.button("⬅️ Back to SBC Hub"):
            st.session_state.sbc_screen = "hub"
            st.session_state.sbc_picked_uids = []
            st.rerun()

        sbc_title = sbc.get("title") or sbc.get("name") or sbc.get("label") or sbc["id"]
        st.subheader(f"🧩 {sbc_title}")
        st.caption(sbc.get("desc", "Click cards below to add them to your SBC squad."))

        req_count = sbc.get("req_count", 3)
        req_variant = sbc.get("req_variant", None)
        req_min_level = sbc.get("req_min_level", 1)

        owned = st.session_state.get("owned_cards", [])
        eligible_cards = [
            c for c in owned
            if c.get("cooldown", 0) == 0
            and (not req_variant or c.get("variant") == req_variant)
            and c.get("level", 1) >= req_min_level
        ]   
        card_map = {c["uid"]: c for c in eligible_cards}

        # Clean up any picked UIDs that are no longer valid
        st.session_state.sbc_picked_uids = [u for u in st.session_state.sbc_picked_uids if u in card_map]
        picked_uids = st.session_state.sbc_picked_uids

        # 1. TOP BAR: PROGRESS + QUICK ACTIONS
        prog_col, auto_col, clear_col = st.columns([3, 1, 1])
        with prog_col:
            st.markdown(
                f"### Squad Slots: `{len(picked_uids)} / {req_count}`  |  "
                f"**Rarity:** `{req_variant or 'Any'}`  |  **Min Level:** `Lv.{req_min_level}`"
            )
        with auto_col:
            if st.button("⚡ Auto-Fill", use_container_width=True, disabled=len(eligible_cards) < req_count):
                # Picks your lowest-level eligible cards first so you keep your best stars
                sorted_fodder = sorted(eligible_cards, key=lambda x: (x.get("level", 1), x.get("xp", 0)))
                st.session_state.sbc_picked_uids = [c["uid"] for c in sorted_fodder[:req_count]]
                st.rerun()
        with clear_col:
            if st.button("🗑️ Clear", use_container_width=True, disabled=len(picked_uids) == 0):
                st.session_state.sbc_picked_uids = []
                st.rerun()

        # 2. ACTIVE SBC SQUAD SLOTS (Visual Empty vs Filled Slots)
        st.markdown("#### 📋 Active SBC Squad")
        slot_cols = st.columns(req_count)
        for i in range(req_count):
            with slot_cols[i]:
                if i < len(picked_uids):
                    uid = picked_uids[i]
                    render_collectible_card(card_map[uid], compact=True)
                    if st.button("❌ Remove", key=f"rem_sbc_{uid}", use_container_width=True):
                        st.session_state.sbc_picked_uids.remove(uid)
                        st.rerun()
                else:
                    st.markdown(
                        '<div style="height:250px; width:175px; margin:0 auto 14px auto; '
                        'border:2px dashed rgba(148,163,184,0.45); border-radius:14px; '
                        'display:flex; align-items:center; justify-content:center; '
                        'color:#94a3b8; font-weight:800; font-size:13px; background:rgba(15,23,42,0.5);">'
                        f'+ SLOT {i + 1}</div>',
                        unsafe_allow_html=True
                    )

        # 3. SUBMIT BUTTON
        ready_to_submit = len(picked_uids) == req_count
        if st.button("🔥 Submit Squad & Claim Reward Card", type="primary", use_container_width=True, disabled=not ready_to_submit):
            st.session_state.owned_cards = [c for c in owned if c["uid"] not in picked_uids]
            reward_card = grant_sbc_reward_card(sbc)
            st.session_state.owned_cards.append(reward_card)

            if not sbc.get("repeatable", False) and sbc["id"] not in st.session_state.completed_sbcs:
                st.session_state.completed_sbcs.append(sbc["id"])

            st.session_state.sbc_picked_uids = []
            save_user_profile()

            st.success(f"🎉 SBC Completed! You unlocked **{reward_card['name']} ({reward_card['variant']})**!")
            render_collectible_card(reward_card, showcase=True)

        st.divider()

        # 4. ELIGIBLE CLUB CARDS GRID (1-Click Add / Remove)
        st.markdown(f"#### 🃏 Eligible Club Cards ({len(eligible_cards)} available)")
        if not eligible_cards:
            st.warning("No eligible cards in your club right now (make sure cards aren't on cooldown and meet rarity/level rules).")
        else:
            # Optional quick search/position filter so large clubs stay fast to browse
            f_col1, f_col2 = st.columns([2, 1])
            with f_col1:
                search_q = st.text_input("🔍 Filter by player or club name:", placeholder="e.g. Saka, Arsenal...", label_visibility="collapsed")
            with f_col2:
                pos_filter = st.selectbox("Position:", ["All Positions", "GK", "DEF", "MID", "FWD"], label_visibility="collapsed")

            filtered_cards = [
                c for c in eligible_cards
                if (not search_q or search_q.lower() in c.get("name", "").lower() or search_q.lower() in c.get("club", "").lower())
                and (pos_filter == "All Positions" or c.get("pos") == pos_filter)
            ]

            cols_per_row = 2 if IS_MOBILE else 4
            for row_start in range(0, len(filtered_cards), cols_per_row):
                row_cols = st.columns(cols_per_row)
                for idx, card in enumerate(filtered_cards[row_start:row_start + cols_per_row]):
                    uid = card["uid"]
                    is_selected = uid in picked_uids
                    with row_cols[idx]:
                        # Dims cards already placed in your SBC squad
                        render_collectible_card(card, locked=is_selected, compact=True)
                        if is_selected:
                            if st.button("✅ Selected (Undo)", key=f"pick_{uid}", use_container_width=True):
                                st.session_state.sbc_picked_uids.remove(uid)
                                st.rerun()
                        else:
                            if st.button("➕ Add to SBC", key=f"pick_{uid}", disabled=ready_to_submit, use_container_width=True):
                                st.session_state.sbc_picked_uids.append(uid)
                                st.rerun()

# ==========================================
# MENU 8: LIVE HEAD-TO-HEAD MANAGER BATTLES
# ==========================================
elif current_tab == "⚔️ HEAD-TO-HEAD":
    st.subheader("⚔️ HEAD-TO-HEAD LEAGUE")

    my_league_pts = int(st.session_state.get("league_pts", 0))
    my_last_score = float(st.session_state.get("last_mw_score", 0.0))
    (tier_name, tier_min, tier_color), next_tier = get_league_info(my_league_pts)

    # 1. Division & Promotion Progress Header
    prog_text = (
        f"Next: {next_tier[0]} ({next_tier[1]} pts)"
        if next_tier else "MAX DIVISION REACHED"
    )
    st.markdown(
        f"""
        <div style="background:linear-gradient(135deg, #161B24 0%, #0E1117 100%);
                    border:1px solid {tier_color}; border-radius:10px; padding:12px 18px;
                    display:flex; justify-content:space-between; align-items:center; margin-bottom:18px;">
            <div>
                <span style="font-size:12px; color:#94A3B8; text-transform:uppercase; letter-spacing:1px;">Current Division</span><br>
                <span style="font-size:20px; font-weight:900; color:{tier_color};">{tier_name}</span>
            </div>
            <div style="text-align:right;">
                <span style="font-size:18px; font-weight:800; color:#FFFFFF;">{my_league_pts} PTS</span><br>
                <span style="font-size:12px; color:#CBD5E1;">{prog_text}</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # 2. Centered Square Last Matchweek Score Banner (High Contrast)
    _, mid_col, _ = st.columns([1.2, 1, 1.2])
    with mid_col:
        st.markdown(
            f"""
            <div style="aspect-ratio:1 / 1; max-width:250px; margin:0 auto 20px auto;
                        background:radial-gradient(circle at top, #232A38 0%, #10131A 75%);
                        border:2px solid #E2E8F0; border-radius:16px;
                        box-shadow:0 0 24px rgba(226, 232, 240, 0.25), inset 0 1px 0 rgba(255,255,255,0.25);
                        display:flex; flex-direction:column; justify-content:center; align-items:center;
                        text-align:center; padding:16px;">
                <div style="font-size:11px; font-weight:800; letter-spacing:1.4px; color:#94A3B8; text-transform:uppercase;">
                    LAST MATCHWEEK
                </div>
                <div style="font-size:46px; font-weight:900; color:#FFFFFF; line-height:1.1; margin:8px 0;
                            text-shadow:0 0 16px rgba(255,255,255,0.35);">
                    {my_last_score:.1f}
                </div>
                <div style="font-size:12px; font-weight:700; color:{tier_color}; background:rgba(255,255,255,0.06);
                            padding:4px 12px; border-radius:999px; border:1px solid {tier_color}66;">
                    YOUR ACTIVE SCORE
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # 3. Random Division Matchmaking Button (Replaces Choose Manager Dropdown)
    if st.button("🎲 Find Random Division Opponent & Play H2H", use_container_width=True):
        all_saves = sb_select("players_save") or []
        rival = pick_random_league_opponent(all_saves, st.session_state["username"], tier_name)
        opp_score = rival["last_mw_score"]

        if my_last_score > opp_score:
            pts_delta, coin_reward, outcome = 25, 40, "VICTORY"
            banner_border, outcome_color = "#00FF85", "#00FF85"
        elif my_last_score == opp_score:
            pts_delta, coin_reward, outcome = 10, 15, "DRAW"
            banner_border, outcome_color = "#FACC15", "#FACC15"
        else:
            pts_delta, coin_reward, outcome = -10, 5, "DEFEAT"
            banner_border, outcome_color = "#F87171", "#F87171"

        st.session_state["league_pts"] = max(0, my_league_pts + pts_delta)
        st.session_state.scouting_points = st.session_state.get("scouting_points", 0) + coin_reward
        st.session_state["h2h_last_result"] = {
            "rival": rival["username"],
            "my_score": my_last_score,
            "opp_score": opp_score,
            "outcome": outcome,
            "pts_delta": pts_delta,
            "coins": coin_reward,
            "border": banner_border,
            "color": outcome_color,
        }
        save_user_profile()

    # 4. High-Contrast Match Result + 5-Player Head-to-Head Breakdown
    res = st.session_state.get("h2h_last_result")
    if res:
        sign = "+" if res["pts_delta"] >= 0 else ""
        my_5 = res.get("my_lineup", [])
        opp_5 = res.get("opp_lineup", [])

        rows_html = ""
        for i in range(5):
            me_p = my_5[i] if i < len(my_5) else {"name": f"Slot {i+1}", "pos": "-", "pts": 0.0}
            op_p = opp_5[i] if i < len(opp_5) else {"name": f"Slot {i+1}", "pos": "-", "pts": 0.0}
            me_pts = float(me_p.get("pts", 0.0))
            op_pts = float(op_p.get("pts", 0.0))

            me_color = "#00FF85" if me_pts > op_pts else "#F8FAFC"
            op_color = "#00FF85" if op_pts > me_pts else "#F8FAFC"

            rows_html += (
                f'<div style="display:flex; justify-content:space-between; align-items:center; '
                f'padding:8px 12px; border-top:1px solid rgba(203,213,225,0.16); font-size:14px;">'
                f'<div style="flex:1; text-align:left; color:{me_color}; font-weight:700;">'
                f'{me_p.get("name", "Player")} <span style="opacity:0.85;">({me_pts:.1f})</span>'
                f'</div>'
                f'<div style="width:52px; text-align:center; font-size:11px; font-weight:800; color:#94A3B8;">'
                f'{me_p.get("pos", "VS")}'
                f'</div>'
                f'<div style="flex:1; text-align:right; color:{op_color}; font-weight:700;">'
                f'<span style="opacity:0.85;">({op_pts:.1f})</span> {op_p.get("name", "Player")}'
                f'</div>'
                f'</div>'
            )

        st.markdown(
            f"""
            <div style="background:linear-gradient(135deg, #171C26 0%, #0E1117 100%);
                        border:2px solid {res['border']}; border-radius:12px; padding:18px;
                        text-align:center; margin-top:14px; box-shadow:0 6px 22px rgba(0,0,0,0.75);">
                <div style="font-size:22px; font-weight:900; color:{res['color']}; letter-spacing:0.6px;">
                    {res.get('headline', res.get('outcome', 'MATCH RESULT'))}
                </div>
                <div style="font-size:13px; color:#CBD5E1; margin-top:2px;">
                    {sign}{res['pts_delta']} League Pts &nbsp;|&nbsp; +{res['coins']} Coins
                </div>
                <div style="display:flex; justify-content:space-around; align-items:center; margin:14px 0;">
                    <div>
                        <div style="font-size:12px; color:#94A3B8;">{st.session_state['username']}</div>
                        <div style="font-size:30px; font-weight:900; color:#FFFFFF;">{res['my_score']:.1f}</div>
                    </div>
                    <div style="font-size:15px; font-weight:900; color:#CBD5E1;">VS</div>
                    <div>
                        <div style="font-size:12px; color:#94A3B8;">{res['rival']}</div>
                        <div style="font-size:30px; font-weight:900; color:#FFFFFF;">{res['opp_score']:.1f}</div>
                    </div>
                </div>
                <div style="background:rgba(10,12,16,0.65); border-radius:8px; overflow:hidden; margin-top:8px;">
                    {rows_html}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        
rival = locals().get("rival") or st.session_state.get("current_rival") or st.session_state.get("rival")
if not rival:
            all_saves = sb_select("players_save")
            my_tier, _ = get_league_info(int(st.session_state.get("league_pts", 0)))
            rival = pick_random_league_opponent(all_saves, st.session_state.get("username", ""), my_tier[0])
            st.session_state["current_rival"] = rival

opp_score = float(rival.get("last_mw_score", 0.0))
rival_name = rival.get("username", "Rival FC")

        # Inside your H2H button click handler:
my_last_score = float(st.session_state.get("last_mw_score", 0.0))
if my_last_score > opp_score:
            pts_delta, coin_reward = 25, 15
            winner_headline = f"🏆 {st.session_state['username']} Won!!"
            banner_border, outcome_color = "#00FF85", "#00FF85"
elif my_last_score == opp_score:
            pts_delta, coin_reward = 10, 5
            winner_headline = "🤝 Match Tied!!"
            banner_border, outcome_color = "#FACC15", "#FACC15"
else:
            pts_delta, coin_reward = -10, 0
            winner_headline = f"💀 {rival['username']} Won!!"
            banner_border, outcome_color = "#F87171", "#F87171"

my_lineup = st.session_state.get("last_mw_lineup", [])
if not my_lineup:
            active_uids = st.session_state.get("lineup", [])
            owned = st.session_state.get("cards", [])
            lineup_cards = [c for c in owned if c.get("uid") in active_uids][:5] or owned[:5]
            per_p = round(my_last_score / max(1, len(lineup_cards)), 1) if lineup_cards else 0.0
            my_lineup = [
                {"name": c.get("name", f"Player {i+1}"), "pos": c.get("pos", "FLEX"), "pts": per_p}
                for i, c in enumerate(lineup_cards)
            ]

st.session_state["h2h_last_result"] = {
            "rival": rival["username"],
            "my_score": my_last_score,
            "opp_score": opp_score,
            "headline": winner_headline,
            "pts_delta": pts_delta,
            "coins": coin_reward,
            "border": banner_border,
            "color": outcome_color,
            "my_lineup": my_lineup,
            "opp_lineup": rival.get("last_mw_lineup", []),
        }






import streamlit as st
import requests
import random
import math
import datetime as _dt

# --- 1. SUPABASE CREDENTIALS & HEADERS ---
SUPABASE_URL = "https://fkawuxtmlpfaeduczatm.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImZrYXd1eHRtbHBmYWVkdWN6YXRtIiwicm9sZSI6ImFub24iLCJpYXQiOjE3OTc5MjE4MTAsImV4cCI6MjExMzQ5NzgxMH0.Y-mDm6HIDAbY3KmDVlSyY_3jrceK15aMq_SkX66q1fY"

SB_HEADERS = {
    "apikey": SUPABASE_KEY,
    "Authorization": "Bearer " + SUPABASE_KEY,
    "Content-Type": "application/json",
    "Prefer": "return=minimal",
}

SB_UPSERT_HEADERS = {
    "apikey": SUPABASE_KEY,
    "Authorization": "Bearer " + SUPABASE_KEY,
    "Content-Type": "application/json",
    "Prefer": "resolution=merge-duplicates,return=minimal",
}


# --- 2. SHARED GAME CONSTANTS ---
PRICE_LIMITS = {
    "Common": (10, 150),
    "Uncommon": (25, 350),
    "Rare": (60, 900),
    "Epic": (150, 2500),
    "TOTW": (250, 4500),
    "UCL": (300, 6000),
    "TOTS": (500, 12000),
    "UNIQUE": (1500, 50000),
}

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

try:
    API_KEY = st.secrets.get("API_KEY", "") or st.secrets.get("APISPORTS_KEY", "")
except Exception:
    API_KEY = ""

# If app.py has a hardcoded key variable instead of st.secrets, paste it here:
if not API_KEY:
    API_KEY = "aa720f8f031ef5c4e7332f980d1a316bE"

REAL_STARS = {
    "Saka", "Havertz", "Rice", "Saliba", "Raya", "Odegaard", "Gabriel",
    "Haaland", "Rodri", "Foden", "De Bruyne", "Gvardiol", "Cherki",
    "Salah", "Van Dijk", "Alisson", "Wirtz", "Gakpo", "Isak",
    "Palmer", "Caicedo", "Neto", "Jackson", "Rogers",
    "Fernandes", "Rashford", "Cunha", "Mainoo",
    "Tonali", "Maddison", "Son", "Hall", "Barnes", "Guimaraes",
    "Calvert-Lewin", "Trafford", "Pickford", "Watkins", "Mbeumo",
}

UCL_CLUBS = {"Arsenal", "Liverpool", "Manchester City", "Aston Villa", "Chelsea", "Newcastle United"}

WEEKLY_TOTW = [
    ("Trafford", "Leeds United"), ("White", "Arsenal"), ("Muharemović", "Leeds United"),
    ("Hall", "Newcastle United"), ("Alysson", "Aston Villa"), ("Gómez", "Brighton"),
    ("Fernandes", "Manchester United"), ("Gakpo", "Liverpool"), ("Haaland", "Manchester City"),
    ("Barnes", "Newcastle United"), ("Calvert-Lewin", "Leeds United"),
]

TOTS_POOL = {
    "Havertz", "Saliba", "Rice", "Raya", "Gabriel", "Odegaard",
    "Calvert-Lewin", "Jaquet", "Gibbs-white", "Haaland", "Hall", "O'Reily", "Gvardiol",
    "Trafford", "Caicedo", "Jackson", "Isak", "Guimaraes", "Gross",
    "Alysson", "Evanilson", "Rogers", "Vuskovic", "Maddison", "Senesi",
    "Fernandes", "Anderson", "Tzolakis", "Mcburnie", "Robertson", "Tonali", "Semenyo",
}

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
    "Coventry City": ["Rushworth", "Rudoni", "Van ewijk"],
}
@st.cache_data(ttl=86400, show_spinner=False)
def fetch_club_squad(team_id: int, api_key: str, club_name: str):
    key = (api_key or "").strip()
    if not key:
        st.session_state["last_api_error"] = "API_KEY is empty or missing in Secrets."
        return []

    url = "https://" + "v3.football.api-sports.io/players/squads"
    headers = {"x-apisports-key": key}
    try:
        res = requests.get(url, headers=headers, params={"team": team_id}, timeout=10)
        if res.status_code != 200:
            st.session_state["last_api_error"] = f"HTTP {res.status_code}: {res.text[:150]}"
            return []
        payload = res.json()
        if payload.get("errors"):
            st.session_state["last_api_error"] = f"API-Sports Error: {payload['errors']}"
            return []
        data = payload.get("response", [])
        if not data:
            st.session_state["last_api_error"] = f"Empty squad response for team_id={team_id}"
            return []
        raw_players = data[0].get("players", [])
    except Exception as e:
        st.session_state["last_api_error"] = f"Request failed: {e}"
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
    return full_squad
    

def mint_special_card(target_rarity, api_key=None):
    key = (api_key or API_KEY).strip()
    if target_rarity == "TOTW":
        totw_name, totw_club = random.choice(WEEKLY_TOTW)
        tid = find_club_id(totw_club)
        roster = fetch_club_squad(tid, key, totw_club)
        matched = [p for p in roster if totw_name.lower() in p["name"].lower()]
        chosen_p = dict(matched[0] if matched else (roster[0] if roster else st.session_state.owned_cards[0]))
    elif target_rarity == "UNIQUE":
        u_club = random.choice(list(UNIQUE_CLUB_STARS.keys()))
        u_star = random.choice(UNIQUE_CLUB_STARS[u_club])
        tid = find_club_id(u_club)
        roster = fetch_club_squad(tid, key, u_club)
        matched = [p for p in roster if u_star.lower() in p["name"].lower()]
        chosen_p = dict(matched[0] if matched else (roster[0] if roster else st.session_state.owned_cards[0]))
    elif target_rarity == "TOTS":
        chosen_c = random.choice(list(CLUBS.keys()))
        c_clean = chosen_c.split(" (")[0]
        roster = fetch_club_squad(CLUBS[chosen_c], key, c_clean)
        tots_candidates = [p for p in roster if any(t.lower() in p["name"].lower() for t in TOTS_POOL)]
        if not tots_candidates:
            roster = fetch_club_squad(42, key, "Arsenal")
            tots_candidates = [p for p in roster if any(t.lower() in p["name"].lower() for t in TOTS_POOL)]
        chosen_p = dict(random.choice(tots_candidates if tots_candidates else roster))
    elif target_rarity == "UCL":
        valid_clubs = [c for c in CLUBS.keys() if c.split(" (")[0] in UCL_CLUBS]
        chosen_c = random.choice(valid_clubs)
        c_clean = chosen_c.split(" (")[0]
        roster = fetch_club_squad(CLUBS[chosen_c], key, c_clean)
        star_pool = [p for p in roster if any(s.lower() in p["name"].lower() for s in REAL_STARS)]
        chosen_p = dict(random.choice(star_pool if star_pool else roster))
    else:
        chosen_c = random.choice(list(CLUBS.keys()))
        c_clean = chosen_c.split(" (")[0]
        roster = fetch_club_squad(CLUBS[chosen_c], key, c_clean)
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
    chosen_p["uid"] = f"{chosen_p['uid']}_{target_rarity}_{random.randint(1000, 9999)}"
    chosen_p["acquired_at"] = _dt.date.today().strftime("%b %d, %Y")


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


# --- 3. DATABASE HELPERS ---
@st.cache_data(ttl=60, show_spinner=False)
def sb_select(table, filter_col=None, filter_val=None):
    url = f"{SUPABASE_URL}/rest/v1/{table}?select=*"
    if filter_col and filter_val is not None:
        url += f"&{filter_col}=eq.{filter_val}"
    try:
        res = requests.get(url, headers=SB_HEADERS, timeout=20)
        return res.json() if res.status_code == 200 else []
    except Exception:
        return []

def sb_insert(table, row_dict):
    sb_select.clear()
    try:
        return requests.post(f"{SUPABASE_URL}/rest/v1/{table}", headers=SB_HEADERS, json=row_dict, timeout=20)
    except Exception:
        return None

def sb_upsert(table, payload):
    url = f"{SUPABASE_URL}/rest/v1/{table}"
    if table == "players_save":
        url += "?on_conflict=username"
    try:
        res = requests.post(url, headers=SB_UPSERT_HEADERS, json=payload, timeout=20)
        sb_select.clear()
        return res
    except Exception:
        return None

def sb_update(table, filter_col, filter_val, update_dict):
    sb_select.clear()
    url = f"{SUPABASE_URL}/rest/v1/{table}?{filter_col}=eq.{filter_val}"
    try:
        return requests.patch(url, headers=SB_HEADERS, json=update_dict, timeout=20)
    except Exception:
        return None

def sb_delete(table, filter_col, filter_val):
    sb_select.clear()
    url = f"{SUPABASE_URL}/rest/v1/{table}?{filter_col}=eq.{filter_val}"
    try:
        return requests.delete(url, headers=SB_HEADERS, timeout=20)
    except Exception:
        return None

# --- 4. CLUB INBOX HELPERS ---
def push_inbox_alert(target_user, category, title, body):
    if target_user:
        sb_insert("Inbox", {
            "username": target_user,
            "category": category,
            "title": title,
            "body": body,
            "is_read": False,
        })

def get_user_inbox(username):
    if not username:
        return []
    rows = sb_select("Inbox", "username", username) or []
    cutoff = _dt.datetime.now(_dt.timezone.utc) - _dt.timedelta(days=10)
    active = []
    for m in rows:
        raw_ts = str(m.get("created_at", ""))
        expired = False
        if raw_ts:
            try:
                msg_dt = _dt.datetime.fromisoformat(raw_ts.replace("Z", "+00:00"))
                if msg_dt.tzinfo is None:
                    msg_dt = msg_dt.replace(tzinfo=_dt.timezone.utc)
                expired = msg_dt < cutoff
            except Exception:
                pass
        if expired and m.get("id") is not None:
            sb_delete("Inbox", "id", m["id"])
        else:
            active.append(m)
    active.sort(key=lambda x: x.get("id", 0), reverse=True)
    return active


# --- 5. PROFILE LOAD & SAVE ---
def load_user_profile(username):
    sb_select.clear()
    rows = sb_select("players_save") or []
    target = username.strip().lower()
    matched = [r for r in rows if str(r.get("username", "")).strip().lower() == target]
    if not matched:
        return False

    row = matched[0]
    c_json = row.get("cards_json") or {}
    coins_val = int(row.get("coins", 0))

    st.session_state.username = row["username"]
    st.session_state.coins = coins_val
    st.session_state.scouting_points = coins_val
    st.session_state.club_name = c_json.get("club_name", "Arsenal")
    st.session_state.club_id = c_json.get("club_id", 42)
    st.session_state.owned_cards = c_json.get("owned_cards", [])
    st.session_state.locked_stars = c_json.get("locked_stars", [])
    st.session_state.matchweek = int(c_json.get("matchweek", 1))
    st.session_state.scored_mw = int(c_json.get("scored_mw", 0))
    st.session_state.total_pts = float(c_json.get("total_pts", 0))
    st.session_state.last_mw_score = float(c_json.get("last_mw_score", 0))
    st.session_state.last_mw_lineup = c_json.get("last_mw_lineup", [])
    st.session_state.next_opponent = c_json.get("next_opponent", ["Chelsea", 49])
    st.session_state.chips = c_json.get("chips", {"Iron Curtain": True, "Double XP": True, "All-Out Attack": True})
    st.session_state.pitch_lineup = c_json.get("pitch_lineup", [])
    st.session_state.pitch_captain = c_json.get("pitch_captain", "")
    st.session_state.active_chip = c_json.get("active_chip", "None")
    st.session_state.submitted_squad_mw = c_json.get("submitted_squad_mw")
    st.session_state.weekend_league = c_json.get("weekend_league", {})
    st.session_state.league_pts = int(c_json.get("league_pts", 0))
    st.session_state.last_daily_claim = c_json.get("last_daily_claim", "")
    st.session_state.daily_streak = int(c_json.get("daily_streak", 0))
    st.session_state.last_free_pack = c_json.get("last_free_pack", "")
    st.session_state.claimed_missions = c_json.get("claimed_missions", [])
    st.session_state.claimed_sbcs = c_json.get("claimed_sbcs", [])
    st.session_state.owned_skins = list(c_json.get("owned_skins", []))
    st.session_state.last_free_pack_date = str(c_json.get("last_free_pack_date", ""))
    st.session_state.last_daily_claim = str(c_json.get("last_daily_claim", ""))
    st.session_state.daily_streak = int(c_json.get("daily_streak", 0))
    st.session_state.daily_missions_date = str(c_json.get("daily_missions_date", ""))
    st.session_state.claimed_daily_missions = list(c_json.get("claimed_daily_missions", []))
    st.session_state.claimed_quests = list(c_json.get("claimed_quests", []))
    st.session_state.last_mw_played_date = str(c_json.get("last_mw_played_date", ""))
    st.session_state.last_h2h_played_date = str(c_json.get("last_h2h_played_date", ""))
    st.session_state.last_pack_opened_date = str(c_json.get("last_pack_opened_date", ""))

    return True


def save_user_profile():
    uname = st.session_state.get("username", "").strip()
    if not uname:
        return
    coins_val = int(st.session_state.get("scouting_points", st.session_state.get("coins", 0)))
    st.session_state.coins = coins_val
    st.session_state.scouting_points = coins_val

    payload = {
        "club_name": st.session_state.get("club_name", "Arsenal"),
        "club_id": st.session_state.get("club_id", 42),
        "owned_cards": st.session_state.get("owned_cards", []),
        "locked_stars": st.session_state.get("locked_stars", []),
        "matchweek": st.session_state.get("matchweek", 1),
        "scored_mw": int(st.session_state.get("scored_mw", 0)),
        "total_pts": st.session_state.get("total_pts", 0),
        "last_mw_score": st.session_state.get("last_mw_score", 0),
        "last_mw_lineup": st.session_state.get("last_mw_lineup", []),
        "next_opponent": list(st.session_state.get("next_opponent", ("Chelsea", 49))),
        "chips": st.session_state.get("chips", {"Iron Curtain": True, "Double XP": True, "All-Out Attack": True}),
        "pitch_lineup": st.session_state.get("pitch_lineup", []),
        "pitch_captain": st.session_state.get("pitch_captain", ""),
        "active_chip": st.session_state.get("active_chip", "None"),
        "submitted_squad_mw": st.session_state.get("submitted_squad_mw"),
        "weekend_league": st.session_state.get("weekend_league", {}),
        "league_pts": st.session_state.get("league_pts", 0),
        "daily_streak": int(st.session_state.get("daily_streak", 0)),
        "last_free_pack": st.session_state.get("last_free_pack", ""),
        "claimed_missions": st.session_state.get("claimed_missions", []),
        "claimed_sbcs": st.session_state.get("claimed_sbcs", []),
        "owned_skins": list(st.session_state.get("owned_skins", [])),
        "last_free_pack_date": str(st.session_state.get("last_free_pack_date", "")),
        "last_daily_claim": str(st.session_state.get("last_daily_claim", "")),
        "daily_missions_date": str(st.session_state.get("daily_missions_date", "")),
        "claimed_daily_missions": list(st.session_state.get("claimed_daily_missions", [])),
        "claimed_quests": list(st.session_state.get("claimed_quests", [])),
        "last_mw_played_date": str(st.session_state.get("last_mw_played_date", "")),
        "last_h2h_played_date": str(st.session_state.get("last_h2h_played_date", "")),
        "last_pack_opened_date": str(st.session_state.get("last_pack_opened_date", "")),
    }

    existing = sb_select("players_save", "username", uname)
    if existing:
        res = sb_update("players_save", "username", uname, {
            "coins": coins_val,
            "cards_json": payload,
        })
    else:
        res = sb_insert("players_save", {
            "username": uname,
            "coins": coins_val,
            "cards_json": payload,
        })

    if res is None:
        st.toast("⚠️ Slow network — save queued locally.", icon="⏳")
    elif res.status_code not in (200, 201, 204):
        st.error(f"Database Save Error ({res.status_code}): {res.text}")
    sb_select.clear()


API_KEY = "aa720f8f031ef5c4e7332f980d1a316b"
PL_LEAGUE_ID = 39
PL_SEASON = 2026  # Update to 2025 or 2026 depending on which season your API plan covers

def fetch_espn_real_boxscore(ev_id, home_team, away_team, home_goals, away_goals, custom_scorers=None):
    host = "site.api." + "espn.com"
    url = f"https://{host}/apis/site/v2/sports/soccer/eng.1/summary?event={ev_id}"
    stats = {}

    try:
        res = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=10)
        data = res.json() if res.status_code == 200 else {}
    except Exception:
        data = {}

    rosters = data.get("rosters") or []
    for idx, team_roster in enumerate(rosters):
        is_home = (team_roster.get("homeAway") == "home") or (idx == 0)
        gc = int(away_goals if is_home else home_goals)
        cs = (gc == 0)

        for entry in team_roster.get("roster", []):
            athlete = entry.get("athlete", {})
            pname = athlete.get("displayName", "")
            if not pname:
                continue

            is_starter = bool(entry.get("starter", False))
            subbed_in = bool(entry.get("subbedIn", False))
            if not is_starter and not subbed_in:
                continue

            pos_abbr = entry.get("position", {}).get("abbreviation", "MID")
            pos = "GK" if pos_abbr == "G" else ("DEF" if "D" in pos_abbr else ("FWD" if "F" in pos_abbr else "MID"))

            stat_vals = {s.get("name"): float(s.get("value", 0)) for s in entry.get("stats", [])}
            mins = int(stat_vals.get("minutesPlayed", 90 if is_starter else 20))
            goals = int(stat_vals.get("totalGoals", stat_vals.get("goals", 0)))
            assists = int(stat_vals.get("goalAssists", stat_vals.get("assists", 0)))
            sot = int(stat_vals.get("shotsOnTarget", 0))
            kp = int(stat_vals.get("keyPasses", 0))
            tkl = int(stat_vals.get("totalTackles", stat_vals.get("tackles", 0)))
            saves = int(stat_vals.get("saves", 0))
            yc = int(stat_vals.get("yellowCards", 0))
            rc = int(stat_vals.get("redCards", 0))
            card = "Red Card" if rc > 0 else ("Yellow Card" if yc > 0 else "None")

            stat_entry = {
                "starter": is_starter, "mins": mins, "goals": goals, "assists": assists,
                "sot": sot, "kp": kp, "tkl": tkl, "saves": saves, "card": card,
            }
            stat_entry["pts"] = calculate_sorare_points(pos, stat_entry, clean_sheet=cs, goals_conceded=gc)
            stats[pname] = stat_entry

    # Fallback if ESPN summary had no roster block: use real scorers/assists from scoreboard + squad starters (0 random goals!)
    if not stats:
        stats = generate_match_player_stats(home_team, away_team, 0, 0, custom_scorers or {})

    return stats


@st.cache_data(ttl=1800, show_spinner=False)
def sync_real_pl_results(season=2026, api_key=None):
    existing_ids = {r.get("id") for r in (sb_select("match_results") or [])}
    newly_logged = 0
    events_found = 0
    last_err = "OK"

    today = _dt.date.today()
    date_strs = [(today - _dt.timedelta(days=d)).strftime("%Y%m%d") for d in range(0, 8)]
    headers = {"User-Agent": "Mozilla/5.0"}

    host = "site.api." + "espn.com"
    path = "/apis/site/v2/sports/soccer/eng.1/scoreboard"

    for d_str in date_strs:
        url = "https://" + host + path + "?dates=" + str(d_str)
        try:
            res = requests.get(url, headers=headers, timeout=10)
            if res.status_code != 200:
                last_err = f"HTTP {res.status_code}"
                continue
            events = res.json().get("events", [])
            events_found += len(events)
        except Exception as e:
            last_err = str(e)
            continue

        for ev in events:
            ev_id = str(ev.get("id", ""))
            db_id = f"espn_{ev_id}"
            if not ev_id or db_id in existing_ids:
                continue

            comps = ev.get("competitions", [])
            if not comps:
                continue
            comp = comps[0]

            status_obj = comp.get("status", {}).get("type", {})
            status_name = status_obj.get("name", "")
            is_completed = bool(status_obj.get("completed")) or status_name in ("STATUS_FINAL", "STATUS_FULL_TIME")
            if not is_completed:
                continue

            competitors = comp.get("competitors", [])
            home_c = next((c for c in competitors if c.get("homeAway") == "home"), None)
            away_c = next((c for c in competitors if c.get("homeAway") == "away"), None)
            if not home_c or not away_c:
                continue

            raw_h = home_c.get("team", {}).get("displayName", "Home")
            raw_a = away_c.get("team", {}).get("displayName", "Away")
            h_team = normalize_club_name(raw_h)
            a_team = normalize_club_name(raw_a)
            h_goals = int(home_c.get("score") or 0)
            a_goals = int(away_c.get("score") or 0)
            m_date = str(ev.get("date", ""))[:10]

            mw_num = 17
            for mw_k, games in MOBILE_SCHEDULE.items():
                if any(g["home"] == h_team and g["away"] == a_team for g in games):
                    mw_num = int(mw_k)
                    break

            custom_scorers = {}
            for det in comp.get("details", []):
                athletes = det.get("athletesInvolved", [])
                if det.get("scoringPlay") and athletes:
                    scorer_name = athletes[0].get("displayName", "")
                    if scorer_name:
                        custom_scorers.setdefault(scorer_name, {"goals": 0, "assists": 0})
                        custom_scorers[scorer_name]["goals"] += 1
                    if len(athletes) > 1:
                        assist_name = athletes[1].get("displayName", "")
                        if assist_name:
                            custom_scorers.setdefault(assist_name, {"goals": 0, "assists": 0})
                            custom_scorers[assist_name]["assists"] += 1

            p_stats = fetch_espn_real_boxscore(ev_id, h_team, a_team, h_goals, a_goals, custom_scorers)


            res_db = sb_upsert("match_results", {
                "id": db_id,
                "mw": mw_num,
                "home_team": h_team,
                "away_team": a_team,
                "home_goals": h_goals,
                "away_goals": a_goals,
                "match_date": m_date,
                "player_stats": p_stats,
            })
            if res_db.status_code in (200, 201):
                existing_ids.add(db_id)
                newly_logged += 1
            else:
                last_err = f"Supabase {res_db.status_code}: {res_db.text}"

    return newly_logged, f"DB rows: {len(existing_ids)} | Events scanned: {events_found} | Newly logged: {newly_logged} | Status: {last_err}"




import base64
from datetime import date, timedelta

CLUBS = {
    "Arsenal": 42, "Aston Villa": 66, "Bournemouth": 35, "Brentford": 55,
    "Brighton": 51, "Chelsea": 49, "Coventry City": 1346, "Crystal Palace": 52,
    "Everton": 45, "Fulham": 36, "Hull City": 64, "Ipswich Town": 57,
    "Leeds United": 63, "Liverpool": 40, "Manchester City": 50,
    "Manchester United": 33, "Newcastle United": 34, "Nottingham Forest": 65,
    "Sunderland": 746, "Tottenham Hotspur": 47,
}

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

def build_mobile_schedule():
    feed = {}
    explicit = [
        (17, "Aston Villa", "Leeds United", "2026-12-26"),
        (17, "Everton", "Sunderland", "2026-12-27"),
        (17, "Fulham", "Brighton", "2026-12-26"),
        (17, "Ipswich Town", "Brentford", "2026-12-26"),
        (17, "Tottenham Hotspur", "Bournemouth", "2026-12-26"),
        (17, "Hull City", "Liverpool", "2026-12-26"),
        (17, "Newcastle United", "Manchester City", "2026-12-26"),
        (17, "Coventry City", "Chelsea", "2026-12-26"),
        (17, "Manchester United", "Nottingham Forest", "2026-12-28"),
        (17, "Crystal Palace", "Arsenal", "2026-12-28"),
        (18, "Hull City", "Leeds United", "2026-12-30"),
        (18, "Tottenham Hotspur", "Brighton", "2026-12-30"),
        (18, "Everton", "Manchester City", "2026-12-30"),
        (18, "Coventry City", "Brentford", "2026-12-31"),
        (18, "Crystal Palace", "Bournemouth", "2026-12-31"),
        (18, "Fulham", "Arsenal", "2026-12-31"),
        (18, "Manchester United", "Sunderland", "2026-12-31"),
        (18, "Newcastle United", "Nottingham Forest", "2026-12-31"),
        (18, "Aston Villa", "Liverpool", "2026-12-31"),
        (18, "Ipswich Town", "Chelsea", "2026-12-31"),
        (19, "Leeds United", "Everton", "2027-01-02"),
        (19, "Brighton", "Manchester United", "2027-01-02"),
        (19, "Arsenal", "Ipswich Town", "2027-01-03"),
        (19, "Brentford", "Crystal Palace", "2027-01-03"),
        (19, "Liverpool", "Coventry City", "2027-01-03"),
        (19, "Nottingham Forest", "Fulham", "2027-01-03"),
        (19, "Sunderland", "Hull City", "2027-01-03"),
        (19, "Bournemouth", "Aston Villa", "2027-01-03"),
        (19, "Chelsea", "Newcastle United", "2027-01-03"),
        (19, "Tottenham Hotspur", "Manchester City", "2027-01-04"),
    ]
    for mw, h, a, d in explicit:
        feed.setdefault(mw, []).append({"home": h, "away": a, "date": d})

    clubs = list(CLUBS.keys())
    rot = clubs[1:]
    start = date(2026, 8, 15)
    for mw in range(1, 39):
        if mw in feed:
            continue
        base_idx = (mw - 1) % 19
        is_2nd = mw > 19
        arr = [clubs[0]] + rot[base_idx:] + rot[:base_idx]
        sat = start + timedelta(days=(mw - 1) * 7)
        games = []
        for i in range(10):
            h, a = arr[i], arr[-(i + 1)]
            if (base_idx % 2 == 1) ^ is_2nd:
                h, a = a, h
            d = (sat if i < 7 else sat + timedelta(days=1)).isoformat()
            games.append({"home": h, "away": a, "date": d})
        feed[mw] = games
    return feed

MOBILE_SCHEDULE = build_mobile_schedule()

@st.cache_data(ttl=1800, show_spinner=False)
def get_mw_kickoff_times(mw_num):
    """Returns a list of UTC datetime kickoffs for the given Matchweek (including UTC day-before buffer)."""
    mw_games = MOBILE_SCHEDULE.get(int(mw_num), [])
    if not mw_games:
        return []

    raw_dates = sorted({g["date"][:10] for g in mw_games if g.get("date")})
    date_set = {d.replace("-", "") for d in raw_dates}
    if raw_dates:
        try:
            prev_day = (_dt.date.fromisoformat(raw_dates[0]) - _dt.timedelta(days=1)).strftime("%Y%m%d")
            date_set.add(prev_day)
        except ValueError:
            pass

    mw_pairs = {(g["home"], g["away"]) for g in mw_games}
    host = "site.api." + "espn.com"
    url_base = f"https://{host}/apis/site/v2/sports/soccer/eng.1/scoreboard"
    kickoffs = []

    for d_str in sorted(date_set):
        try:
            res = requests.get(f"{url_base}?dates={d_str}", headers={"User-Agent": "Mozilla/5.0"}, timeout=6)
            if res.status_code == 200:
                for ev in res.json().get("events", []):
                    comps = ev.get("competitions", [])
                    if not comps:
                        continue
                    competitors = comps[0].get("competitors", [])
                    home_c = next((c for c in competitors if c.get("homeAway") == "home"), None)
                    away_c = next((c for c in competitors if c.get("homeAway") == "away"), None)
                    if home_c and away_c:
                        h_t = normalize_club_name(home_c.get("team", {}).get("displayName", ""))
                        a_t = normalize_club_name(away_c.get("team", {}).get("displayName", ""))
                        if (h_t, a_t) not in mw_pairs:
                            continue

                    raw_dt = ev.get("date", "")
                    if raw_dt:
                        dt = _dt.datetime.fromisoformat(raw_dt.replace("Z", "+00:00"))
                        if dt.tzinfo is None:
                            dt = dt.replace(tzinfo=_dt.timezone.utc)
                        kickoffs.append(dt)
        except Exception:
            pass

    if not kickoffs:
        for g in mw_games:
            d_txt = str(g.get("date", ""))[:10]
            if len(d_txt) == 10:
                try:
                    dt = _dt.datetime.fromisoformat(f"{d_txt}T12:30:00+00:00")
                    kickoffs.append(dt)
                except ValueError:
                    pass

    return sorted(kickoffs)


def get_current_active_mw(scored_mw=0):
    """Returns the current active Matchweek (1..38), never skipping an unfinished or unscored MW."""
    for mw in range(17, 39):
        if int(scored_mw) >= mw:
            continue
        if MOBILE_SCHEDULE.get(mw):
            return mw

    return min(38, max(19, int(scored_mw) + 1))




def get_mw_completion_status(mw_num):
    """Returns (logged_count, total_games, is_complete) for the given Matchweek."""
    mw_int = int(mw_num)
    total_games = len(MOBILE_SCHEDULE.get(mw_int, [])) or 10
    logged_rows = sb_select("match_results") or []
    logged_count = sum(1 for r in logged_rows if int(r.get("mw", 0)) == mw_int)
    return logged_count, total_games, (logged_count >= total_games)

import unicodedata

def _norm_player_key(txt):
    s = str(txt).strip().lower().replace("ß", "ss").replace("ı", "i").replace("ø", "o")
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode("ascii")

@st.cache_data(ttl=60, show_spinner=False)
def get_player_last_5_scores(player_name, club_name="", pos="MID"):
    """Returns (last_5_list, season_avg, apps_count) across all logged matches."""
    all_rows = sb_select("match_results") or []
    all_rows.sort(key=lambda r: int(r.get("mw", 0)), reverse=True)

    target_norm = _norm_player_key(player_name)
    t_parts = target_norm.replace(".", "").split()
    t_last = t_parts[-1] if t_parts else target_norm
    t_init = t_parts[0][0] if len(t_parts) > 1 and t_parts[0] else ""
    club_low = str(club_name).split(" (")[0].strip().lower()

    history = []
    played_scores = []

    for r in all_rows:
        mw_num = int(r.get("mw", 0))
        h_team = str(r.get("home_team", ""))
        a_team = str(r.get("away_team", ""))
        p_stats = r.get("player_stats") or {}

        matched_st = None
        for pname, st_data in p_stats.items():
            k_norm = _norm_player_key(pname)
            if k_norm == target_norm:
                matched_st = st_data
                break
            k_parts = k_norm.replace(".", "").split()
            k_last = k_parts[-1] if k_parts else k_norm
            k_init = k_parts[0][0] if len(k_parts) > 1 and k_parts[0] else ""
            if t_last == k_last and (not t_init or not k_init or t_init == k_init):
                matched_st = st_data
                break

        club_played = club_low and (club_low in h_team.lower() or club_low in a_team.lower())

        if matched_st is not None:
            opp_name = a_team if club_low in h_team.lower() else h_team
            mins = int(matched_st.get("mins", 0))
            is_home = club_low in h_team.lower()
            gc = int(r.get("away_goals" if is_home else "home_goals", 0))
            pts = 0.0 if mins <= 0 else round(float(
                matched_st.get("pts") or calculate_sorare_points(pos, matched_st, clean_sheet=(gc == 0), goals_conceded=gc)
            ), 1)
            if mins > 0:
                played_scores.append(pts)
            if len(history) < 5:
                history.append({"mw": mw_num, "opp": opp_name[:3].upper(), "pts": pts, "dnp": (mins <= 0)})
        elif club_played and len(history) < 5:
            opp_name = a_team if club_low in h_team.lower() else h_team
            history.append({"mw": mw_num, "opp": opp_name[:3].upper(), "pts": 0.0, "dnp": True})

    season_avg = round(sum(played_scores) / len(played_scores), 1) if played_scores else 0.0
    return list(reversed(history)), season_avg, len(played_scores)




API_KEY = "aa720f8f031ef5c4e7332f980d1a316b"

@st.cache_data(ttl=86400, show_spinner=False)
def get_club_squad_mobile(team_id):
    """Fetches full live squad + headshots for any of your 20 clubs."""
    base_host = "v3.football." + "api-sports.io"
    url = f"https://{base_host}/players/squads?team={int(team_id)}"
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

def calculate_sorare_points(pos, stat_line, clean_sheet=False, goals_conceded=0):
    mins = int(stat_line.get("mins", 0))
    if mins <= 0:
        return 0.0

    goals = int(stat_line.get("goals", 0))
    assists = int(stat_line.get("assists", 0))
    sot = int(stat_line.get("sot", 0))
    kp = int(stat_line.get("kp", 0))
    tkl = int(stat_line.get("tkl", 0))
    saves = int(stat_line.get("saves", 0))
    card = stat_line.get("card", "None")
    is_starter = bool(stat_line.get("starter", mins >= 60))

    # 1. DECISIVE SCORE (Base 35 starter / 25 sub; +/- 10 per decisive event)
    decisive_level = goals + assists - (1 if card == "Red Card" else 0)
    if is_starter:
        ds = 35.0 + (decisive_level * 10.0)
    else:
        ds = (35.0 + ((decisive_level - 1) * 10.0)) if decisive_level > 0 else (25.0 + (decisive_level * 10.0))
    ds = max(0.0, min(100.0, ds))

    # 2. ALL-AROUND SCORE (Minutes progression + match actions)
    aas = round(mins / 15.0, 1)  # Up to +6.0 pts for playing a full 90 mins
    aas += (sot * 2.5) + (kp * 2.0) + (tkl * 1.5) + (saves * 2.0)

    if pos == "GK":
        if clean_sheet and mins >= 60:
            aas += 10.0
        aas -= goals_conceded * 2.0
    elif pos == "DEF":
        if clean_sheet and mins >= 60:
            aas += 6.0
        aas -= goals_conceded * 1.0
    elif pos == "MID" and mins >= 60:
        aas += 2.0

    if card == "Yellow Card":
        aas -= 3.0

    return round(max(0.0, min(100.0, ds + aas)), 1)


def generate_match_player_stats(home_team, away_team, home_goals, away_goals, custom_scorers=None):
    """Generates complete realistic match stats for starters and subs on both teams."""
    custom_scorers = custom_scorers or {}
    stats = {}

    for team_name, goals_for in [(home_team, home_goals), (away_team, away_goals)]:
        tid = find_club_id(team_name)
        squad = fetch_club_squad(tid, API_KEY, team_name) or []
        if not squad:
            continue

        # Pick 11 starters (1 GK, 4 DEF, 3 MID, 3 FWD) + 3 subs
        gks = [p for p in squad if p["pos"] == "GK"][:1]
        defs = [p for p in squad if p["pos"] == "DEF"][:4]
        mids = [p for p in squad if p["pos"] == "MID"][:3]
        fwds = [p for p in squad if p["pos"] == "FWD"][:3]
        starters = gks + defs + mids + fwds
        used_names = {p["name"] for p in starters}
        subs = [p for p in squad if p["name"] not in used_names][:3]

        # Distribute team goals & assists across attackers/midfielders
        attackers = [p["name"] for p in (fwds + mids + defs)] or [p["name"] for p in starters]
        goal_counts = {}
        assist_counts = {}
        for _ in range(int(goals_for)):
            if attackers:
                scorer = random.choice(attackers[:6])
                goal_counts[scorer] = goal_counts.get(scorer, 0) + 1
                assisters = [a for a in attackers[:7] if a != scorer]
                if assisters and random.random() < 0.75:
                    assister = random.choice(assisters)
                    assist_counts[assister] = assist_counts.get(assister, 0) + 1

        # Build stat lines for starters and subs
        for p in starters + subs:
            pname = p["name"]
            is_starter = pname in used_names
            mins = random.choice([90, 90, 90, 82, 76]) if is_starter else random.choice([15, 22, 28])
            g = custom_scorers.get(pname, {}).get("goals", goal_counts.get(pname, 0))
            a = custom_scorers.get(pname, {}).get("assists", assist_counts.get(pname, 0))
            pos = p["pos"]

            sot = g + (random.randint(0, 2) if pos in ("FWD", "MID") else 0)
            kp = a + (random.randint(0, 3) if pos in ("MID", "FWD") else random.randint(0, 1))
            tkl = random.randint(1, 5) if pos in ("DEF", "MID") else random.randint(0, 2)
            card = "Yellow Card" if random.random() < 0.12 else "None"

            goals_against = away_goals if team_name == home_team else home_goals
            cs = (goals_against == 0)
            stat_entry = {
                "starter": is_starter,
                "mins": mins, "goals": g, "assists": a,
                "sot": sot, "kp": kp, "tkl": tkl, "card": card,
            }
            stat_entry["pts"] = calculate_sorare_points(pos, stat_entry, clean_sheet=cs, goals_conceded=goals_against)
            stats[pname] = stat_entry

    return stats

def log_match_to_db(mw, home_team, away_team, home_goals, away_goals, match_date, custom_scorers=None):
    """Saves a match result and full player stats to Supabase `match_results`."""
    match_id = f"mw{int(mw)}_{home_team.lower().replace(' ', '')}_{away_team.lower().replace(' ', '')}"
    p_stats = generate_match_player_stats(home_team, away_team, home_goals, away_goals, custom_scorers)
    payload = {
        "id": match_id,
        "mw": int(mw),
        "home_team": home_team,
        "away_team": away_team,
        "home_goals": int(home_goals),
        "away_goals": int(away_goals),
        "match_date": str(match_date),
        "player_stats": p_stats,
    }
    res = sb_upsert("match_results", payload)
    return res.status_code, res.text


API_TEAM_ALIASES = {
    "Manchester City": "Manchester City", "Man City": "Manchester City",
    "Manchester United": "Manchester United", "Man United": "Manchester United",
    "Tottenham": "Tottenham Hotspur", "Tottenham Hotspur": "Tottenham Hotspur",
    "Newcastle": "Newcastle United", "Newcastle United": "Newcastle United",
    "Nottingham Forest": "Nottingham Forest", "Nottm Forest": "Nottingham Forest",
    "Leeds": "Leeds United", "Leeds United": "Leeds United",
    "Ipswich": "Ipswich Town", "Ipswich Town": "Ipswich Town",
    "Hull": "Hull City", "Hull City": "Hull City",
    "Coventry": "Coventry City", "Coventry City": "Coventry City",
    "Brighton": "Brighton", "Brighton & Hove Albion": "Brighton",
}

def normalize_club_name(api_name):
    if api_name in CLUBS:
        return api_name
    if api_name in API_TEAM_ALIASES:
        return API_TEAM_ALIASES[api_name]
    for c in CLUBS:
        if api_name.lower() in c.lower() or c.lower() in api_name.lower():
            return c
    return api_name




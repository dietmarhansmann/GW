import openpyxl
import json
import datetime
import random
random.seed(42)
from collections import defaultdict

wb = openpyxl.load_workbook('Tennis_Spielplan_Google_Drive_Native_Fix.xlsx', data_only=True)
sheet = wb['Gesamt-Spielplan']

global_pair_counts = defaultdict(int)
global_partner_counts = defaultdict(int)
global_time_counts = defaultdict(lambda: {19: 0, 20: 0, 21: 0})

def get_matchday_score(test_slots, einzel_keys, doppel_keys):
    score = 0
    # Strafe für doppelte Einzel-Begegnungen (Vermeidung von Wiederholungen gegen denselben Spieler)
    for i in range(0, len(einzel_keys), 2):
        if i + 1 < len(einzel_keys):
            p1 = test_slots.get(einzel_keys[i])
            p2 = test_slots.get(einzel_keys[i+1])
            if p1 and p2:
                count = global_pair_counts[tuple(sorted([p1, p2]))]
                score += count * 5000.0  # Hohe Strafe für doppelte Begegnungen

    if len(doppel_keys) == 4:
        t1 = [test_slots.get('d_t1_1'), test_slots.get('d_t1_2')]
        t2 = [test_slots.get('d_t2_1'), test_slots.get('d_t2_2')]
        t1 = [p for p in t1 if p]
        t2 = [p for p in t2 if p]

        # Partnerschaftszahlen prüfen (sehr hohe Strafe für doppelte Doppel-Partner)
        if len(t1) == 2:
            score += global_partner_counts[tuple(sorted(t1))] * 10000.0
        if len(t2) == 2:
            score += global_partner_counts[tuple(sorted(t2))] * 10000.0

        # Gegnerische Paare im Doppel prüfen
        for pa in t1:
            for pb in t2:
                score += global_pair_counts[tuple(sorted([pa, pb]))] * 5000.0
    else:
        p1 = test_slots.get('d_t1_1')
        p2 = test_slots.get('d_t2_1')
        if p1 and p2:
            score += global_pair_counts[tuple(sorted([p1, p2]))] * 5000.0

    # Fairness-Strafe für Zeitslots (Ausgleich von 19:00, 20:00, 21:00 über die Saison)
    slot_hours = [
        ('p1_1', 19), ('p1_2', 19),
        ('p2_1', 20), ('p2_2', 20),
        ('p3_1', 21), ('p3_2', 21)
    ]
    for sk, hour in slot_hours:
        p = test_slots.get(sk)
        if p:
            score += global_time_counts[p][hour] * 3.0

    return score

def register_matchday_pairs(test_slots, einzel_keys, doppel_keys):
    for i in range(0, len(einzel_keys), 2):
        if i + 1 < len(einzel_keys):
            p1 = test_slots.get(einzel_keys[i])
            p2 = test_slots.get(einzel_keys[i+1])
            if p1 and p2:
                global_pair_counts[tuple(sorted([p1, p2]))] += 1

    if len(doppel_keys) == 4:
        t1 = [test_slots.get('d_t1_1'), test_slots.get('d_t1_2')]
        t2 = [test_slots.get('d_t2_1'), test_slots.get('d_t2_2')]
        t1 = [p for p in t1 if p]
        t2 = [p for p in t2 if p]

        if len(t1) == 2:
            global_partner_counts[tuple(sorted(t1))] += 1
        if len(t2) == 2:
            global_partner_counts[tuple(sorted(t2))] += 1

        for pa in t1:
            for pb in t2:
                global_pair_counts[tuple(sorted([pa, pb]))] += 1
        for pair in [tuple(sorted(t1)), tuple(sorted(t2))]:
            if len(pair) == 2:
                global_pair_counts[pair] += 1
    else:
        p1 = test_slots.get('d_t1_1')
        p2 = test_slots.get('d_t2_1')
        if p1 and p2:
            global_pair_counts[tuple(sorted([p1, p2]))] += 1

    slot_hours = [
        ('p1_1', 19), ('p1_2', 19),
        ('p2_1', 20), ('p2_2', 20),
        ('p3_1', 21), ('p3_2', 21)
    ]
    for sk, hour in slot_hours:
        p = test_slots.get(sk)
        if p:
            global_time_counts[p][hour] += 1

# =========================================================================
# 📋 PRO-SPIELER REGELWERK (Verschachtelt unter "rules")
# Diese Regeln werden aktiv auf die dynamische Generierung der Tabelle angewandt.
# =========================================================================
PLAYER_RULES = {
    "Mönning": {
        "rules": [
            {
                "id": "slot_preference_monning",
                "target": "doppel_pref",
                "ratio": 0.0,
                "description": "Nur Einzel."
            },
            {
                "id": "abwesend",
                "spieltage": [2, 5, 6, 9],
                "description": "Abwesend: 13.10.26 (#2), 03.11.26 (#5), 10.11.26 (#6), 01.12.26 (#9)."
            }
        ]
    },
    "Hansmann": {
        "rules": [
            {
                "id": "slot_preference_hansmann",
                "target": "doppel_pref",
                "ratio": 0.3,
                "description": "70% Einzel, 30% Doppel."
            },
            {
                "id": "abwesend",
                "spieltage": [9],
                "description": "Abwesend: Spieltag 9."
            }
        ]
    },
    "Dedores": {
        "rules": [
            {
                "id": "slot_preference_dedores",
                "target": "doppel_pref",
                "ratio": 0.0,
                "description": "Nur Einzel."
            },
            {
                "id": "abwesend",
                "spieltage": [3, 4, 8, 13],
                "description": "Abwesend: 20.10.26 (#3), 27.10.26 (#4), 24.11.26 (#8), 29.12.26 (#13)."
            },
            {
                "id": "allowed_times",
                "times": ["19:00", "20:00"],
                "description": "Interne Zeitvorgabe: Nur um 19:00 oder 20:00 Uhr.",
                "visible": False
            }
        ]
    },
    "Hinz": {
        "rules": [
            {
                "id": "info_hinz",
                "description": "Nimmt erst 2027 teil."
            }
        ]
    },
    "Beumer": {
        "rules": [
            {
                "id": "slot_preference_beumer",
                "target": "doppel_pref",
                "ratio": 0.5,
                "description": "50% Einzel, 50% Doppel."
            }
        ]
    },
    "Prodehl": {
        "rules": [
            {
                "id": "slot_preference_prodehl",
                "target": "doppel_pref",
                "ratio": 0.6,
                "description": "Ca. 60% Doppel."
            },
            {
                "id": "abwesend",
                "spieltage": [5, 6],
                "description": "Abwesend: 03.11.26 (#5) und 10.11.26 (#6)."
            }
        ]
    },
    "Marschollek": {
        "rules": [
            {
                "id": "slot_preference_marschollek",
                "target": "doppel_pref",
                "ratio": 0.9,
                "description": "Ca. 90% Doppel."
            },
            {
                "id": "abwesend",
                "spieltage": [2, 3, 5, 10],
                "description": "Abwesend: 13.10.26 (#2), 20.10.26 (#3), 03.11.26 (#5), 08.12.26 (#10)."
            }
        ]
    },
    "Kissner": {
        "rules": [
            {
                "id": "slot_preference_kissner",
                "target": "doppel_pref",
                "ratio": 0.0,
                "description": "Nur Einzel."
            }
        ]
    },
    "Knust": {
        "rules": [
            {
                "id": "info_knust",
                "description": "Nimmt erst 2027 teil."
            }
        ]
    },
    "Heyn": {
        "rules": [
            {
                "id": "slot_preference_heyn",
                "target": "doppel_pref",
                "ratio": 0.5,
                "description": "50% Einzel, 50% Doppel."
            },
            {
                "id": "abwesend",
                "spieltage": [2, 4, 5, 6, 10, 13],
                "description": "Abwesend: 13.10.26 (#2), 27.10.26 (#4), 03.11.26 (#5), 10.11.26 (#6), 08.12.26 (#10), 29.12.26 (#13)."
            }
        ]
    },
    "Trojanski": {
        "rules": [
            {
                "id": "max_frequency_gap",
                "min_gap": 1,
                "description": "Regelmäßiger Rhythmus."
            },
            {
                "id": "slot_preference_trojanski",
                "target": "doppel_pref",
                "ratio": 0.0,
                "description": "Nur Einzel."
            },
            {
                "id": "abwesend",
                "spieltage": [2, 5, 10],
                "description": "Abwesend: 13.10.26 (#2), 03.11.26 (#5), 08.12.26 (#10)."
            }
        ]
    },
    "Kuhlhoff": {
        "rules": [
            {
                "id": "abwesend",
                "spieltage": [2, 3, 6, 7, 8, 10, 13],
                "description": "Abwesend: 13.10.26 (#2), 20.10.26 (#3), 10.11.26 (#6), 17.11.26 (#7), 24.11.26 (#8), 08.12.26 (#10), 29.12.26 (#13)."
            },
            {
                "id": "slot_preference_kuhlhoff",
                "target": "doppel_pref",
                "ratio": 0.0,
                "description": "Nur Einzel."
            }
        ]
    },
    "van de Loo": {
        "rules": [
            {
                "id": "max_frequency_gap",
                "min_gap": 4,
                "description": "Einmal im Monat (mindestens 3 Spieltage Pause dazwischen)."
            },
            {
                "id": "slot_preference_vandeloo",
                "target": "doppel_pref",
                "ratio": 0.0,
                "description": "Nur Einzel."
            }
        ]
    },
    "Wojtanowitsch": {
        "rules": [
            {
                "id": "slot_preference_wojtanowitsch",
                "target": "doppel_pref",
                "ratio": 0.0,
                "description": "Nur Einzel."
            }
        ]
    },
    "Nolte": {
        "rules": [
            {
                "id": "slot_preference_nolte",
                "target": "doppel_pref",
                "ratio": 0.0,
                "description": "Nur Einzel."
            },
            {
                "id": "abwesend",
                "spieltage": [3],
                "description": "Abwesend: Spieltag 3 (20.10.2026)."
            }
        ]
    },
    "Quante": {
        "rules": [
            {
                "id": "allowed_times",
                "times": ["21:00"],
                "description": "Spielt nur um 21:00 Uhr.",
                "visible": False
            },
            {
                "id": "abwesend",
                "spieltage": [1, 2, 3, 5, 6, 7, 8, 9, 11, 12, 13],
                "description": "Genau 2 Einsätze in der Saison.",
                "visible": False
            }
        ]
    }
}

def can_play_slot(player, stype, slot_time=None):
    for rule in PLAYER_RULES.get(player, {}).get("rules", []):
        if rule.get("id") == "allowed_times" and slot_time is not None:
            if slot_time not in rule.get("times", []):
                return False
        r_target = rule.get("target")
        r_id = rule.get("id", "")
        r_ratio = rule.get("ratio", 0.8)
        if (r_target == "doppel_pref" or r_id.startswith("slot_preference")):
            if stype == "einzel" and r_ratio >= 1.0:
                return False
            if stype == "doppel" and r_ratio <= 0.0:
                return False
    return True


# Alle eindeutigen Spieler aus Excel als Ersatzspieler-Pool ermitteln
all_excel_players = set()
raw_rows = [r for r in list(sheet.iter_rows(values_only=True))[6:] if r[0] is not None and int(r[0]) <= 13]
for r in raw_rows:
    if r[0] is not None:
        for col in [2, 4, 6, 8, 10, 12, 14, 15, 17, 18]:
            val = str(r[col] or '').strip()
            if val == 'Wojtanowtisch':
                val = 'Wojtanowitsch'
            if val and val != 'vs':
                all_excel_players.add(val)

all_excel_players.add("Kissner")
all_excel_players.add("Quante")
if "Höttinger" in all_excel_players:
    all_excel_players.remove("Höttinger")
player_pool = sorted(list(all_excel_players))

matches = []
players_set = set()

# Status-Tracking für Regeln über alle Spieltage hinweg
player_last_played = {p: -99 for p in player_pool}
player_total_games = {p: 0 for p in player_pool}
player_doppel_games = {p: 0 for p in player_pool}

for r in raw_rows:
    if r[0] is not None:
        try:
            spieltag = int(r[0])
        except:
            continue
        date_val = str(r[1])[:10] if r[1] else ''

        time_p1 = "19:00"
        time_p2 = "20:00"
        time_p3 = "21:00"
        time_doppel = "20:30"

        is_doppel_week = (spieltag % 2 == 1)
        if is_doppel_week:
            slot_keys = ['p1_1', 'p1_2', 'p2_1', 'p2_2', 'p3_1', 'p3_2', 'd_t1_1', 'd_t1_2', 'd_t2_1', 'd_t2_2']
            einzel_keys = ['p1_1', 'p1_2', 'p2_1', 'p2_2', 'p3_1', 'p3_2']
            doppel_keys = ['d_t1_1', 'd_t1_2', 'd_t2_1', 'd_t2_2']
            num_needed = 10
        else:
            slot_keys = ['p1_1', 'p1_2', 'p2_1', 'p2_2', 'p3_1', 'p3_2', 'd_t1_1', 'd_t2_1']
            einzel_keys = ['p1_1', 'p1_2', 'p2_1', 'p2_2', 'p3_1', 'p3_2', 'd_t1_1', 'd_t2_1']
            doppel_keys = []
            num_needed = 8

        if spieltag == 12 or date_val == '2026-12-22':
            status = 'Reserviert für alle'
            is_dw = (spieltag % 2 == 1)
            matches.append({
                'spieltag': spieltag,
                'date': date_val,
                'court2_type': 'doppel' if is_dw else 'einzel',
                'p1': {'p1': '', 'p2': '', 'time': time_p1},
                'p2': {'p1': '', 'p2': '', 'time': time_p2},
                'p3': {'p1': '', 'p2': '', 'time': time_p3},
                'doppel': {
                    'team1': ['', ''],
                    'team2': ['', ''],
                    'time': time_doppel
                } if is_dw else {
                    'p1': '', 'p2': '', 'time': time_doppel
                },
                'status': status
            })
            continue

        def can_play_slot(player, stype):
            for rule in PLAYER_RULES.get(player, {}).get("rules", []):
                r_target = rule.get("target")
                r_id = rule.get("id", "")
                r_ratio = rule.get("ratio", 0.8)
                if (r_target == "doppel_pref" or r_id.startswith("slot_preference")):
                    if stype == "einzel" and r_ratio >= 1.0:
                        return False
                    if stype == "doppel" and r_ratio <= 0.0:
                        return False
            return True

        def can_play_today(p, relax_freq=False):
            if p == "Knust":
                return False
            for rule in PLAYER_RULES.get(p, {}).get("rules", []):
                rule_id = rule.get("id")
                if rule_id == "abwesend":
                    if spieltag in rule.get("spieltage", []):
                        return False
                elif not relax_freq and rule_id in ["tshirt_size_frequency", "max_frequency_gap"]:
                    size = rule.get("size", "L").upper()
                    size_gaps = {"S": 4, "M": 3, "L": 2, "XL": 0}
                    min_gap = rule.get("min_gap", size_gaps.get(size, 2))
                    last_st = player_last_played.get(p, -99)
                    if spieltag - last_st < min_gap:
                        return False
            return True

        def get_substitute(occupied_today, exclude_set=None, slot_type='any'):
            if exclude_set is None:
                exclude_set = set()
            active_pool = [p for p in player_pool if p != "Knust" and p != "Hinz"]
            min_games = min(player_total_games.get(p, 0) for p in active_pool) if active_pool else 0
            for max_g in [min_games + 1, min_games + 2, min_games + 3, 99]:
                candidates = [
                    p for p in active_pool
                    if p not in occupied_today and p not in exclude_set
                    and player_total_games.get(p, 0) <= max_g and can_play_today(p, relax_freq=False)
                ]
                if candidates:
                    candidates.sort(key=lambda x: (player_total_games.get(x, 0), -(spieltag - player_last_played.get(x, -99)), random.random()))
                    return candidates[0]
            candidates = [
                p for p in active_pool
                if p not in occupied_today and p not in exclude_set
            ]
            if candidates:
                candidates.sort(key=lambda x: (player_total_games.get(x, 0), -(spieltag - player_last_played.get(x, -99)), random.random()))
                return candidates[0]
            return active_pool[0]

        active_pool = [p for p in player_pool if p != "Knust" and p != "Hinz"]

        eligible_players = [p for p in active_pool if can_play_today(p, relax_freq=False) and player_total_games.get(p, 0) < 7]
        if len(eligible_players) < num_needed:
            # Versuche, die Frequenz zu lockern, aber wenn möglich < 7 Spiele zu behalten
            fallback_relax = [p for p in active_pool if can_play_today(p, relax_freq=True) and player_total_games.get(p, 0) < 7]
            if len(fallback_relax) >= num_needed:
                eligible_players = fallback_relax
            else:
                # Wenn immer noch nicht genug, Spieler mit >= 7 Spielen erlauben, sortiert nach den wenigsten Spielen zuerst
                eligible_players = [p for p in active_pool if can_play_today(p, relax_freq=True)]
        if len(eligible_players) < num_needed:
            eligible_players = [p for p in active_pool if p != "Knust"]

        def get_sort_key(p):
            games = player_total_games.get(p, 0)
            if games >= 7:
                games += 100  # Starke Abwertung für jeden, der bereits 7 Spiele hat
            last_played = player_last_played.get(p, -99)
            played_last_time = 1 if (spieltag - last_played == 1) else 0
            return (games, played_last_time, -last_played, random.random())

        eligible_players.sort(key=get_sort_key)
        today_players = eligible_players[:num_needed]
        resting_today = set(active_pool) - set(today_players)

        slots = {k: '' for k in slot_keys}
        remaining_players = list(today_players)

        if is_doppel_week:
            doppel_candidates = [p for p in remaining_players if can_play_slot(p, "doppel") and not can_play_slot(p, "einzel")]
            random.shuffle(doppel_candidates)
            for dk in doppel_keys:
                if doppel_candidates and slots[dk] == '':
                    p = doppel_candidates.pop(0)
                    slots[dk] = p
                    remaining_players.remove(p)

        for k in slot_keys:
            if slots[k] == '' and remaining_players:
                stype = 'doppel' if (is_doppel_week and k in doppel_keys) else 'einzel'
                valid_p = None
                for p in remaining_players:
                    if can_play_slot(p, stype):
                        valid_p = p
                        break
                if not valid_p:
                    valid_p = remaining_players[0]
                slots[k] = valid_p
                remaining_players.remove(valid_p)

        # Interne Zeitbeschränkungen vor der Paarungs-Optimierung anwenden.
        slot_times = {
            'p1_1': '19:00', 'p1_2': '19:00',
            'p2_1': '20:00', 'p2_2': '20:00',
            'p3_1': '21:00', 'p3_2': '21:00',
            'd_t1_1': '20:30', 'd_t1_2': '20:30',
            'd_t2_1': '20:30', 'd_t2_2': '20:30'
        }
        for player, player_data in PLAYER_RULES.items():
            for rule in player_data.get("rules", []):
                if rule.get("id") == "allowed_times":
                    allowed = rule.get("times", [])
                    # Wenn ein Spieler zu einer unzulässigen Zeit eingeteilt ist, tausche mit einem berechtigten Spieler
                    for sk, time_str in slot_times.items():
                        if sk in slots and slots[sk] == player and time_str not in allowed:
                            # Finde einen anderen Slot mit erlaubter Zeit
                            for sk2, time_str2 in slot_times.items():
                                if sk2 in slots and time_str2 in allowed and slots[sk2] != player:
                                    other_p = slots[sk2]
                                    # Prüfe, ob other_p die Zeit sk übernehmen kann
                                    if time_str in allowed:
                                        slots[sk] = other_p
                                        slots[sk2] = player
                                        break
            allowed_rules = [r for r in player_data.get('rules', []) if r.get('id') == 'allowed_times']
            for rule in allowed_rules:
                allowed_times = set(rule.get('times', []))
                for current_key in slot_keys:
                    if slots[current_key] != player or slot_times[current_key] in allowed_times:
                        continue
                    replacement_key = next(
                        (k for k in einzel_keys + doppel_keys
                         if slots[k] != player and slot_times[k] in allowed_times),
                        None
                    )
                    if replacement_key:
                        slots[current_key], slots[replacement_key] = slots[replacement_key], slots[current_key]

        # 1. Spielerregeln dynamisch aus verschachtelter Struktur anwenden
        for player, player_data in PLAYER_RULES.items():
            rules_list = player_data.get("rules", [])
            for rule in rules_list:
                rule_id = rule.get("id")

                # Regel: Abwesenheit an Spieltagen
                if rule_id == "abwesend":
                    if spieltag in rule.get("spieltage", []):
                        for k in slot_keys:
                            if slots[k] == player:
                                stype = 'einzel' if k in einzel_keys else 'doppel'
                                sub = get_substitute(set(slots.values()).union(occupied_today), exclude_set={player}, slot_type=stype)
                                slots[k] = sub
                        resting_today.add(player)

                # Regel: Max. Frequenz-Abstand
                elif rule_id == "max_frequency_gap":
                    min_gap = rule.get("min_gap", 2)
                    last_spieltag = player_last_played.get(player, -99)
                    if spieltag - last_spieltag < min_gap:
                        for k in slot_keys:
                            if slots[k] == player:
                                stype = 'einzel' if k in einzel_keys else 'doppel'
                                sub = get_substitute(set(slots.values()).union(occupied_today), exclude_set={player}, slot_type=stype)
                                slots[k] = sub
                        resting_today.add(player)
                    else:
                        player_present = any(slots[k] == player for k in slot_keys)
                        if player_present:
                            player_last_played[player] = spieltag

                # Regel: T-Shirt-Größen-Frequenz
                elif rule_id == "tshirt_size_frequency":
                    size = rule.get("size", "L").upper()
                    size_gaps = {"S": 4, "M": 3, "L": 2, "XL": 0}
                    min_gap = rule.get("min_gap", size_gaps.get(size, 2))
                    last_spieltag = player_last_played.get(player, -99)
                    if spieltag - last_spieltag < min_gap:
                        for k in slot_keys:
                            if slots[k] == player:
                                stype = 'einzel' if k in einzel_keys else 'doppel'
                                sub = get_substitute(set(slots.values()).union(occupied_today), exclude_set={player}, slot_type=stype)
                                slots[k] = sub
                        resting_today.add(player)
                    else:
                        player_present = any(slots[k] == player for k in slot_keys)
                        if player_present:
                            player_last_played[player] = spieltag
                # Regel: Slot-Präferenz (Doppel- vs. Einzel-Verhältnis basierend auf tatsächlich gespielten Spielen)
                elif rule_id and (rule_id.startswith("slot_preference") or rule.get("target") == "doppel_pref"):
                    if player in resting_today:
                        continue
                    ratio = rule.get("ratio", 0.8)  # z.B. 0.8 für Heyn, 0.6 für Hinz
                    in_einzel = any(slots[k] == player for k in einzel_keys)
                    in_doppel = any(slots[k] == player for k in doppel_keys) if doppel_keys else False

                    if in_einzel or in_doppel:
                        total_g = player_total_games.get(player, 0) + 1
                        current_doppel = player_doppel_games.get(player, 0)

                        if ratio >= 1.0:
                            should_be_doppel = True
                        elif ratio <= 0.0:
                            should_be_doppel = False
                        else:
                            should_be_doppel = (current_doppel / total_g) < ratio

                        # doppel_keys ist bereits oben basierend auf is_doppel_week definiert

                        if should_be_doppel and in_einzel and doppel_keys:
                            moved = False
                            for sk in einzel_keys:
                                if slots[sk] == player:
                                    for dk in doppel_keys:
                                        dp = slots[dk]
                                        if dp and dp != player:
                                            slots[sk] = dp
                                            slots[dk] = player
                                            moved = True
                                            break
                                    if not moved:
                                        for dk in doppel_keys:
                                            if not slots[dk]:
                                                slots[sk] = ''
                                                slots[dk] = player
                                                moved = True
                                                break
                                    if not moved and doppel_keys:
                                        # Erzwinge direkten Tausch mit erstem Doppel-Spieler
                                        dk = doppel_keys[0]
                                        dp = slots[dk]
                                        slots[sk] = dp
                                        slots[dk] = player
                                        moved = True
                        elif not should_be_doppel and in_doppel and doppel_keys:
                            moved = False
                            for dk in doppel_keys:
                                if slots[dk] == player:
                                    for sk in einzel_keys:
                                        sp = slots[sk]
                                        if sp and sp != player:
                                            slots[dk] = sp
                                            slots[sk] = player
                                            moved = True
                                            break
                                    if not moved:
                                        for sk in einzel_keys:
                                            if not slots[sk]:
                                                slots[dk] = ''
                                                slots[sk] = player
                                                moved = True
                                                break
                                    if not moved:
                                        # Erzwinge direkten Tausch mit erstem Einzel-Spieler
                                        sk = einzel_keys[0]
                                        sp = slots[sk]
                                        slots[dk] = sp
                                        slots[sk] = player
                                        moved = True

                        final_in_doppel = any(slots[k] == player for k in doppel_keys)
                        if final_in_doppel:
                            player_doppel_games[player] = current_doppel + 1
                        else:
                            player_doppel_games[player] = current_doppel

        # Erzwinge strenge 100%- oder 0%-Verhältnisse, falls konfiguriert
        print(f"DEBUG Stg {spieltag} resting_today:", resting_today)
        for player, player_data in PLAYER_RULES.items():
            if player in resting_today:
                continue
            for rule in player_data.get("rules", []):
                if rule.get("target") == "doppel_pref" or rule.get("id", "").startswith("slot_preference"):
                    ratio = rule.get("ratio", 0.8)
                    if ratio >= 1.0:
                        for sk in einzel_keys:
                            if slots[sk] == player:
                                slots[sk] = ''
                        if not any(slots[dk] == player for dk in doppel_keys):
                            placed = False
                            for dk in doppel_keys:
                                if not slots[dk]:
                                    slots[dk] = player
                                    placed = True
                                    break
                            if not placed and doppel_keys:
                                slots[doppel_keys[0]] = player
                    elif ratio <= 0.0:
                        for dk in doppel_keys:
                            if slots[dk] == player:
                                slots[dk] = ''
                        if not any(slots[sk] == player for sk in einzel_keys):
                            placed = False
                            for sk in einzel_keys:
                                if not slots[sk]:
                                    slots[sk] = player
                                    placed = True
                                    break
                            if not placed and einzel_keys:
                                slots[einzel_keys[0]] = player

        # occupied_today aus aktuellen Zuweisungen aufbauen
        occupied_today = set()
        for k in slot_keys:
            p = slots[k]
            if p and p in player_pool:
                if p in occupied_today:
                    # Doppelbuchung erkannt, mit Ersatzspieler auflösen
                    stype = 'einzel' if k in einzel_keys else 'doppel'
                    sub = get_substitute(occupied_today, slot_type=stype)
                    slots[k] = sub
                    occupied_today.add(sub)
                else:
                    occupied_today.add(p)

        # Verbleibende leere Slots auffüllen (sicherstellen, dass Einzel 2 Spieler, Doppel 4 Spieler hat)
        for k in slot_keys:
            if not slots[k]:
                stype = 'einzel' if k in einzel_keys else 'doppel'
                sub = get_substitute(occupied_today, slot_type=stype)
                slots[k] = sub
                occupied_today.add(sub)

        # Paarungen optimieren, um doppelte Begegnungen über die Saison zu minimieren
        current_players = [slots[k] for k in slot_keys if slots[k]]
        best_slots = dict(slots)
        best_score = float('inf')

        def respects_constraints(test_slots):
            for slot_key, player in test_slots.items():
                for rule in PLAYER_RULES.get(player, {}).get("rules", []):
                    if rule.get("id") == "allowed_times" and slot_times[slot_key] not in rule.get("times", []):
                        return False

            # Dedores darf nicht gegen Spieler aus Topf A (Prodehl, Beumer, Heyn) im selben Match spielen
            topf_a_members = {"Prodehl", "Beumer", "Heyn"}
            einzel_match_pairs = [
                ('p1_1', 'p1_2'),
                ('p2_1', 'p2_2'),
                ('p3_1', 'p3_2')
            ]
            if not is_doppel_week:
                einzel_match_pairs.append(('d_t1_1', 'd_t2_1'))
            for s1, s2 in einzel_match_pairs:
                p1 = test_slots.get(s1)
                p2 = test_slots.get(s2)
                if (p1 == "Dedores" and p2 in topf_a_members) or (p2 == "Dedores" and p1 in topf_a_members):
                    return False

            for p in current_players:
                for rule in PLAYER_RULES.get(p, {}).get("rules", []):
                    r_target = rule.get("target")
                    r_id = rule.get("id", "")
                    r_ratio = rule.get("ratio", 0.8)
                    if (r_target == "doppel_pref" or r_id.startswith("slot_preference")) and r_ratio >= 1.0:
                        if any(test_slots[sk] == p for sk in einzel_keys):
                            return False
                    elif (r_target == "doppel_pref" or r_id.startswith("slot_preference")) and r_ratio <= 0.0:
                        if any(test_slots[dk] == p for dk in doppel_keys):
                            return False
            return True

        for _ in range(300):
            shuffled = list(current_players)
            random.shuffle(shuffled)
            test_slots = {k: shuffled[idx] for idx, k in enumerate(slot_keys)}
            if respects_constraints(test_slots):
                score = get_matchday_score(test_slots, einzel_keys, doppel_keys)
                if score < best_score:
                    best_score = score
                    best_slots = test_slots

        slots = best_slots
        register_matchday_pairs(slots, einzel_keys, doppel_keys)

        # Zuletzt gespielt und Gesamtspiele für alle teilnehmenden Spieler heute verfolgen
        for k in slot_keys:
            p = slots[k]
            if p and p in player_pool:
                player_last_played[p] = spieltag
                player_total_games[p] = player_total_games.get(p, 0) + 1

        # Aktive Spieler für Legende sammeln
        for k in slot_keys:
            if slots[k]:
                players_set.add(slots[k])

        status = str(r[19] or 'Geplant')
        if spieltag == 12 or date_val == '2026-12-22':
            status = 'Reserviert für alle'

        matches.append({
            'spieltag': spieltag,
            'date': date_val,
            'court2_type': 'doppel' if is_doppel_week else 'einzel',
            'p1': {'p1': slots['p1_1'], 'p2': slots['p1_2'], 'time': time_p1},
            'p2': {'p1': slots['p2_1'], 'p2': slots['p2_2'], 'time': time_p2},
            'p3': {'p1': slots['p3_1'], 'p2': slots['p3_2'], 'time': time_p3},
            'doppel': {
                'team1': [slots['d_t1_1'], slots['d_t1_2']],
                'team2': [slots['d_t2_1'], slots['d_t2_2']],
                'time': time_doppel
            } if is_doppel_week else {
                'p1': slots['d_t1_1'],
                'p2': slots['d_t2_1'],
                'time': time_doppel
            },
            'status': status
        })

players = sorted(list(players_set.union(PLAYER_RULES.keys()).union(player_pool)))

# Nachträglicher Verhältnis-Ausgleich für Spieler mit Quoten-Regeln
for player, player_data in PLAYER_RULES.items():
    for rule in player_data.get("rules", []):
        if rule.get("target") == "doppel_pref" or rule.get("id", "").startswith("slot_preference"):
            ratio = rule.get("ratio", 0.8)
            if ratio >= 1.0 or ratio <= 0.0:
                continue

            player_matches = []
            for m in matches:
                s_list = [m["p1"]["p1"], m["p1"]["p2"], m["p2"]["p1"], m["p2"]["p2"], m["p3"]["p1"], m["p3"]["p2"]]
                if m.get("court2_type") == 'einzel':
                    s_list.extend([m["doppel"]["p1"], m["doppel"]["p2"]])
                    d_list = []
                else:
                    d_list = m["doppel"]["team1"] + m["doppel"]["team2"]
                if player in s_list:
                    player_matches.append((m, 'einzel'))
                elif player in d_list:
                    player_matches.append((m, 'doppel'))

            total_p = len(player_matches)
            if total_p == 0:
                continue

            target_doppel = int(round(total_p * ratio))
            current_doppel_matches = [item for item in player_matches if item[1] == 'doppel']
            current_einzel_matches = [item for item in player_matches if item[1] == 'einzel']

            diff = len(current_doppel_matches) - target_doppel
            if diff > 0:
                to_convert = current_doppel_matches[:diff]
                for m, _ in to_convert:
                    d_slot = None
                    if m.get('court2_type') != 'einzel':
                        for t, idx in [('team1', 0), ('team1', 1), ('team2', 0), ('team2', 1)]:
                            if m["doppel"][t][idx] == player:
                                d_slot = (t, idx)
                                break
                    s_slot = None
                    for group, s_key in [('p1', 'p1'), ('p1', 'p2'), ('p2', 'p1'), ('p2', 'p2'), ('p3', 'p1'), ('p3', 'p2')]:
                        other = m[group][s_key]
                        if other and other != player and can_play_slot(other, "doppel"):
                            s_slot = (group, s_key)
                            break
                    if d_slot and s_slot:
                        t, idx = d_slot
                        group, s_key = s_slot
                        other = m[group][s_key]
                        m[group][s_key] = player
                        m["doppel"][t][idx] = other
            elif diff < 0:
                to_convert = current_einzel_matches[:abs(diff)]
                for m, _ in to_convert:
                    s_slot = None
                    for group, s_key in [('p1', 'p1'), ('p1', 'p2'), ('p2', 'p1'), ('p2', 'p2'), ('p3', 'p1'), ('p3', 'p2')]:
                        if m[group][s_key] == player:
                            s_slot = (group, s_key)
                            break
                    d_slot = None
                    if m.get('court2_type') != 'einzel':
                        for t, idx in [('team1', 0), ('team1', 1), ('team2', 0), ('team2', 1)]:
                            other = m["doppel"][t][idx]
                            if other and other != player and can_play_slot(other, 'einzel'):
                                d_slot = (t, idx)
                                break
                    if s_slot and d_slot:
                        group, s_key = s_slot
                        t, idx = d_slot
                        other = m["doppel"][t][idx]
                        m["doppel"][t][idx] = player
                        m[group][s_key] = other

# =========================================================================
# 🔍 AUTOMATED RULE VERIFICATION
# =========================================================================
print("\n" + "="*50)
print("🔍 AUTOMATE REGEL-VALIDIERUNG")
print("="*50)

errors_found = 0

for m in matches:
    stg = m["spieltag"]
    einzel = [m["p1"]["p1"], m["p1"]["p2"], m["p2"]["p1"], m["p2"]["p2"], m["p3"]["p1"], m["p3"]["p2"]]
    if m.get("court2_type") == 'einzel':
        einzel.extend([m["doppel"]["p1"], m["doppel"]["p2"]])
        doppel = []
    else:
        doppel = m["doppel"]["team1"] + m["doppel"]["team2"]
    all_today = einzel + doppel

    # 1. Abwesenheits-Prüfung (Dynamic for all players)
    for p, pdata in PLAYER_RULES.items():
        for rule in pdata.get("rules", []):
            if rule.get("id") == "abwesend":
                if stg in rule.get("spieltage", []) and p in all_today:
                    print(f"❌ Regelverstoß [Abwesend]: {p} spielt an Spieltag {stg} trotz Abwesenheit!")
                    errors_found += 1

    # 3. Double booking check per matchday
    seen_today = set()
    for p in all_today:
        if p and p != 'vs':
            if p in seen_today:
                print(f"❌ Regelverstoß [Doppelbelegung]: Spieler '{p}' spielt mehrfach am Spieltag {stg}!")
                errors_found += 1
            seen_today.add(p)

    # 4. Ratio constraint check (0% doppel or 100% doppel)
    for p in all_today:
        if p and p in PLAYER_RULES:
            for rule in PLAYER_RULES[p].get("rules", []):
                if rule.get("target") == "doppel_pref" or rule.get("id", "").startswith("slot_preference"):
                    ratio = rule.get("ratio", 0.8)
                    if ratio <= 0.0 and p in doppel:
                        print(f"❌ Regelverstoß [Nur-Einzel]: Spieler '{p}' spielt Doppel an Spieltag {stg}!")
                        errors_found += 1
                    elif ratio >= 1.0 and p in einzel:
                        print(f"❌ Regelverstoß [Nur-Doppel]: Spieler '{p}' spielt Einzel an Spieltag {stg}!")
                        errors_found += 1

if errors_found == 0:
    print("✅ Alle   wurden erfolgreich validiert! Keine Fehler gefunden.")
else:
    print(f"⚠️ {errors_found} Regelverstöße festgestellt!")
    import sys
    sys.exit(1)

# Prepare rules grouped by player for frontend display from nested structure
frontend_rules_by_player = {}
matchday_dates = {
    spieltag: (datetime.date(2026, 10, 6) + datetime.timedelta(weeks=spieltag - 1))
    for spieltag in range(1, 31)
}
for p, player_data in PLAYER_RULES.items():
    rules_list = []
    for rule in player_data.get("rules", []):
        if not rule.get('visible', True):
            continue
        if rule.get('id') == 'abwesend':
            dates = [matchday_dates[day].strftime('%d.%m.%Y') for day in rule.get('spieltage', [])]
            rules_list.append({'label': 'Abwesend', 'items': dates})
        else:
            rules_list.append(rule.get('description', ''))
    if rules_list:
        frontend_rules_by_player[p] = rules_list

# Add general rule/guideline for matchup avoidance
frontend_rules_by_player["Allgemeine Regeln"] = [
    "Jeder reguläre Spieler strebt nach Möglichkeit bis zu 7 Spiele an.",
    "Doppelte Begegnungen gegen exakt die gleichen Gegner/Paarungen werden über die Saison hinweg minimiert.",
    "Kostenanteil je Einzel-Einsatz: 0,50.",
    "Kostenanteil je Doppel-Einsatz: 1,50 werden auf 4 Spieler verteilt (= 0,375 je Spieler).",
    "Gesamtkosten je Spieler: (Einzel-Einsätze × 0,50) + (Doppel-Einsätze × 0,375), aufsummiert über alle Spieltage."
]

# Spielerstatistik berechnen (Einzel vs. Doppel)
player_stats = {}
for p in players:
    e_count = 0
    d_count = 0
    for m in matches:
        s_list = [m["p1"]["p1"], m["p1"]["p2"], m["p2"]["p1"], m["p2"]["p2"], m["p3"]["p1"], m["p3"]["p2"]]
        if m.get("court2_type") == "einzel":
            s_list.extend([m["doppel"]["p1"], m["doppel"]["p2"]])
            d_list = []
        else:
            d_list = m["doppel"]["team1"] + m["doppel"]["team2"]
        e_count += s_list.count(p)
        d_count += d_list.count(p)
    total = e_count + d_count
    ratio = int(round((d_count / total * 100))) if total > 0 else 0
    kosten = (e_count * 0.5) + (d_count * (1.5 / 4.0))
    player_stats[p] = {
        'einzel': e_count,
        'doppel': d_count,
        'total': total,
        'ratio': ratio,
        'kosten': round(kosten, 2)
    }

print(f'Generated {len(matches)} matches with nested per-player rules engine.')

html_template = """<!DOCTYPE html>
<html lang="de">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta name="theme-color" content="#075238">
    <link rel="manifest" href="manifest.webmanifest">
    <link rel="icon" type="image/png" sizes="192x192" href="icons/icon-192.png">
    <link rel="apple-touch-icon" href="icons/icon-192.png">
    <title>Tennis-Spielplan Wintersaison 2026/2027</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <script src="https://unpkg.com/vue@3/dist/vue.global.js"></script>
    <script>
        tailwind.config = {
            darkMode: 'class',
        }
    </script>
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
        body { font-family: 'Inter', sans-serif; background-color: #f3f4f6; }
        .dark body, body.dark { background-color: #111827; color: #f3f4f6; }
        body { background: radial-gradient(ellipse at 12% 0%, rgba(16, 185, 129, .11), transparent 34%), #f4f7f5; }
        #app { max-width: 1480px; margin-inline: auto; }
        .page-heading { display: flex; align-items: end; justify-content: space-between; gap: 16px; padding: 18px 4px 14px; }
        .heading-title { display: flex; align-items: center; flex-wrap: wrap; gap: 12px; }
        .heading-copy { display: flex; flex-direction: column; align-items: flex-start; gap: 3px; }
        .heading-guide-link { font-size: .72rem; font-weight: 600; line-height: 1.1; letter-spacing: 0; color: #08744f; text-decoration: underline; text-underline-offset: 2px; }
        .dark .heading-guide-link { color: #6ee7b7; }
        .heading-tournament-btn { display: inline-flex; align-items: center; gap: 6px; margin-top: 6px; padding: 10px 18px; border-radius: 12px; background: #fef3c7; border: 1px solid #fcd34d; color: #92400e; font-size: .9rem; font-weight: 700; text-decoration: none; box-shadow: 0 2px 8px rgba(146, 64, 14, .15); }
        .heading-tournament-btn:active { transform: scale(.97); }
        .dark .heading-tournament-btn { background: #422006; border-color: #92400e; color: #fcd34d; }
        .page-heading h1 { display: flex; align-items: center; gap: 12px; margin: 2px 0 0; color: #123b2d; font-size: clamp(1.35rem, 2.4vw, 1.8rem); font-weight: 750; letter-spacing: -.045em; line-height: 1.05; }
        .year-switcher { display: inline-flex; align-items: center; gap: 2px; margin: 0; padding: 2px; border: 1px solid #d5e6dc; border-radius: 999px; background: #eaf3ed; }
        .year-switcher a, .year-switcher span { display: inline-flex; align-items: center; min-height: 27px; padding: 4px 9px; border-radius: 999px; color: #456457; font-size: .78rem; font-weight: 700; text-decoration: none; transition: background-color .2s, color .2s; }
        .year-switcher a:hover { background: #d8ede0; color: #075238; }
        .year-switcher [aria-current="page"] { background: #08744f; color: #fff; box-shadow: 0 1px 3px rgba(6, 78, 59, .2); }
        .dark .year-switcher { border-color: #3b5848; background: #17271f; }
        .dark .year-switcher a, .dark .year-switcher span { color: #b7cbbf; }
        .dark .year-switcher a:hover { background: #294b38; color: #d1fae5; }
        .dark .year-switcher [aria-current="page"] { background: #08744f; color: #fff; }
        .page-heading p { margin: 7px 0 0; color: #64776e; font-size: .88rem; }
        .page-heading-mark { display: grid; width: 46px; height: 46px; place-items: center; border: 1px solid #d2e8dc; border-radius: 16px; background: linear-gradient(145deg, #fff, #e4f4eb); color: #08744f; font-size: 1.45rem; box-shadow: 0 8px 20px rgba(15, 75, 50, .08); }
        .schedule-overview { overflow: hidden; position: relative; min-height: 76px; padding: 16px 20px; border: 1px solid rgba(167, 243, 208, .32); border-radius: 20px; background: linear-gradient(115deg, #073d2e 0%, #08704f 68%, #16805a 100%); color: #f0fdf4; box-shadow: 0 14px 34px rgba(6, 78, 59, .17); }
        .schedule-overview::after { position: absolute; top: -62px; right: 13%; width: 180px; height: 180px; border: 1px solid rgba(255,255,255,.11); border-radius: 50%; content: ''; box-shadow: 0 0 0 24px rgba(255,255,255,.035), 0 0 0 48px rgba(255,255,255,.025); pointer-events: none; }
        .schedule-overview .overview-copy { position: relative; z-index: 1; color: #e7fff2; }
        .schedule-overview .overview-copy .text-gray-300 { color: rgba(236, 253, 245, .35); }
        .schedule-overview .overview-copy .text-emerald-800 { color: #d1fae5; }
        .schedule-overview .overview-copy b { color: #fff; }
        .schedule-overview a { border-color: rgba(255,255,255,.22); background: rgba(255,255,255,.1); color: #f0fdf4; }
        .schedule-overview a:hover { background: rgba(255,255,255,.2); }
        .schedule-overview a[href='anleitung.html'] { background: #d6f5e4; color: #075238; }
        .schedule-controls, .statistics-card, .rules-card, .schedule-table-card { border-radius: 18px; box-shadow: 0 8px 25px rgba(15, 45, 32, .055); }
        .schedule-controls { border-color: #e2ebe5; }
        .player-filter-pill { overflow: hidden; border-radius: 999px; box-shadow: 0 2px 5px rgba(15, 45, 32, .1); transition: transform .16s ease, box-shadow .16s ease, opacity .16s ease; }
        .player-filter-pill:hover { transform: translateY(-2px); box-shadow: 0 5px 12px rgba(15, 45, 32, .16); }
        .player-filter-pill.is-active { box-shadow: 0 0 0 2px #fff, 0 0 0 4px #059669, 0 5px 14px rgba(5, 150, 105, .22); }
        .player-filter-name { min-height: 34px; padding: 4px 10px 4px 6px; font-weight: 700; letter-spacing: .01em; }
        .player-filter-all { width: 34px; height: 34px; min-height: 34px; padding: 0; border-radius: 50%; justify-content: center; }
        .player-filter-avatar { position: relative; display: inline-grid; width: 28px; height: 28px; flex: 0 0 28px; place-items: center; overflow: hidden; border: 1px solid rgba(17, 24, 39, .16); border-radius: 50%; background: rgba(255, 255, 255, .58); font-size: 10px; font-weight: 800; }
        .player-filter-avatar.is-next-match-player { border-color: var(--next-match-avatar); background: var(--next-match-avatar); color: var(--next-match-avatar-text, #fff); }
        .player-filter-avatar.is-half-hour { grid-template-rows: 1fr 1px 1fr; gap: 1px; padding: 3px 0; font-size: 8px; line-height: 1; }
        .player-filter-avatar.is-half-hour span { display: block; }
        .player-filter-avatar.is-half-hour .time-divider { width: 12px; height: 1px; background: currentColor; }
        .player-filter-calendar { display: grid; width: 38px; min-height: 34px; place-items: center; padding-inline: 8px; border-left: 1px solid rgba(17, 24, 39, .14); }
        .player-filter-calendar svg { width: 19px; height: 19px; stroke: currentColor; stroke-width: 1.9; stroke-linecap: round; stroke-linejoin: round; }
        .dark .player-filter-pill.is-active { box-shadow: 0 0 0 2px #1f2937, 0 0 0 4px #34d399, 0 5px 14px rgba(5, 150, 105, .24); }
        .match-players .player-badge.is-filtered, .matchday-team .player-badge.is-filtered { position: relative; z-index: 1; border: 2px solid #064e3b !important; box-shadow: 0 0 0 2px #fff, 0 0 0 4px #059669, 0 3px 9px rgba(5, 78, 59, .28); font-weight: 900; transform: scale(1.06); }
        .dark .match-players .player-badge.is-filtered, .dark .matchday-team .player-badge.is-filtered { border-color: #a7f3d0 !important; box-shadow: 0 0 0 2px #1f2937, 0 0 0 4px #34d399, 0 3px 10px rgba(52, 211, 153, .3); }
        .schedule-table-card { overflow-x: auto; border-color: #dfe9e3; }
        #schedule-table thead th { padding: 12px 14px; color: #dcefe5; background: #174b39; font-size: 10px; letter-spacing: .12em; }
        #schedule-table thead th:last-child,
        #schedule-table thead th:last-child span { color: #fff !important; }
        #schedule-table tbody tr { transition: background-color .18s ease, opacity .18s ease; }
        #schedule-table tbody tr.is-next-match { background-color: #ecfdf5 !important; }
        .next-match-label { display: inline-flex; align-items: center; gap: 4px; margin-top: 4px; padding: 2px 7px; border-radius: 999px; background: #047857; color: #fff; font-size: 9px; font-weight: 800; letter-spacing: .04em; white-space: nowrap; }
        .schedule-table-hint { display: none; }
        .dark #schedule-table tbody tr.is-next-match { background-color: rgba(6, 78, 59, .45) !important; }
        #schedule-table td { padding: 11px 14px; }
        .statistics-card, .rules-card { border-color: #dfe9e3; }
        .statistics-card thead tr { background: #174b39; }
        .statistics-card thead th { padding-block: 11px; letter-spacing: .04em; }
        body.dark { background: radial-gradient(ellipse at 12% 0%, rgba(16, 185, 129, .08), transparent 34%), #111827 !important; }
        .dark .page-heading h1 { color: #e5f5ec; }
        .dark .page-heading p { color: #a5b8ae; }
        .dark .page-heading-mark { border-color: #345344; background: linear-gradient(145deg, #263b31, #17271f); color: #a7f3d0; }
        .dark .schedule-controls, .dark .statistics-card, .dark .rules-card, .dark .schedule-table-card { border-color: #37483e; }
        .dark #schedule-table thead th, .dark .statistics-card thead tr { background: #123b2d; }
        .player-name-short { display: none; }
        .matchday-overlay { display: none; }
        @media (max-width: 640px) {
            .page-heading { align-items: center; padding: 14px 2px 12px; }
            .page-heading-mark { width: 40px; height: 40px; }
            .schedule-overview { padding: 14px 16px; }
            .schedule-overview > div:last-child { width: 100%; flex-wrap: wrap; }
        }
        @media (max-width: 767px) {
            .schedule-overview, .schedule-table-hint, .player-filter-instructions, .filter-status { display: none !important; }
            .schedule-controls { padding: 12px; }
            .schedule-controls > div:first-child > div:first-child { align-items: stretch; }
            .schedule-controls > div:first-child > div:first-child > div { flex-wrap: wrap; }
            .schedule-controls input[type='text'] { width: min(100%, 220px); min-height: 42px; font-size: 14px; }
            .schedule-controls > div:last-child { width: 100%; }
            .schedule-controls > div:last-child button { width: 100%; min-height: 42px; justify-content: center; white-space: normal; }
            .player-filters { gap: 8px; }
            .player-filters > button, .player-filter-pill, .player-filter-name, .player-filter-calendar { min-height: 42px; }
            .player-filter-all { width: 42px; height: 42px; min-height: 42px; }
            .player-filter-name { padding-inline: 10px; }
            .player-filter-calendar { min-width: 44px; }
            .schedule-overview { align-items: flex-start; }
            .schedule-overview .overview-copy { gap: 8px 10px; }
            .schedule-overview > div:last-child { gap: 8px; }
            .schedule-overview > div:last-child a, .schedule-overview > div:last-child button { min-height: 42px; justify-content: center; }
            .schedule-table-hint { display: block; margin: 0 4px 6px; color: #64776e; font-size: 11px; }
            .dark .schedule-table-hint { color: #a5b8ae; }
            #schedule-table { min-width: 680px; }
            #schedule-table thead th:first-child { position: sticky; left: 0; z-index: 3; min-width: 82px; }
            #schedule-table tbody td:first-child:not([colspan]) { position: sticky; left: 0; z-index: 1; min-width: 82px; background-color: inherit; }
            #schedule-table td { padding: 0.5rem 0.35rem; }
            #schedule-table .match-players { gap: 0.2rem; }
            #schedule-table .player-name-full { display: none; }
            #schedule-table .player-name-short { display: inline; }
            #schedule-table .player-badge { padding: 0.2rem 0.35rem; font-size: 10px; }
            .next-match-label { font-size: 8px; padding: 2px 5px; }
            .statistics-card, .rules-card { padding: 12px; }
            .statistics-card > div:first-child { align-items: flex-start; gap: 8px; }
            .statistics-card h3 { line-height: 1.4; }
            .statistics-card table { min-width: 560px; }
            body.matchday-open { overflow: hidden; }
            .matchday-overlay { position: fixed; inset: 0; z-index: 1000; display: flex; align-items: stretch; justify-content: center; padding: 0; background: rgba(6, 22, 15, .68); backdrop-filter: blur(5px); }
            .matchday-sheet { width: 100%; max-height: 100dvh; overflow-y: auto; padding: max(18px, env(safe-area-inset-top)) 16px max(14px, env(safe-area-inset-bottom)); border: 0; border-radius: 0; background: #fff; color: #18352a; box-shadow: none; overscroll-behavior: contain; }
            .dark .matchday-sheet { border-color: #3c594a; background: #17231c; color: #ecfdf5; }
            .matchday-sheet-header { display: grid; grid-template-columns: 44px minmax(0, 1fr) 44px 38px; align-items: center; gap: 8px; }
            .matchday-title-group { flex: 1; text-align: center; }
            .matchday-title-group h2 { margin: 2px 0 0; font-size: 23px; font-weight: 800; letter-spacing: -.03em; }
            .matchday-date { color: #537265; font-size: 12px; font-weight: 600; }
            .dark .matchday-date { color: #a8c4b5; }
            .matchday-nav-button, .matchday-close { display: grid; width: 44px; height: 44px; flex: 0 0 44px; place-items: center; border: 1px solid #d5e5db; border-radius: 14px; background: #f1f8f4; color: #075238; font-size: 26px; font-weight: 700; }
            .dark .matchday-nav-button, .dark .matchday-close { border-color: #3b5848; background: #20352a; color: #d1fae5; }
            .matchday-nav-button:disabled { opacity: .35; }
            .matchday-close { width: 38px; height: 38px; flex-basis: 38px; font-size: 17px; }
            .matchday-nav-button[aria-label="Nächster Spieltag"] { grid-column: 3; grid-row: 1; }
            .matchday-close { grid-column: 4; grid-row: 1; }
            .matchday-swipetip { margin: 12px 0 14px; color: #6b8277; font-size: 11px; text-align: center; }
            .dark .matchday-swipetip { color: #a1b7aa; }
            .matchday-cards { display: grid; gap: 10px; }
            .matchday-slot-card { padding: 13px 14px; border: 1px solid #dcebe1; border-radius: 16px; background: #f8fbf9; }
            .dark .matchday-slot-card { border-color: #354b3d; background: #1c2b22; }
            .matchday-slot-heading { display: flex; align-items: center; justify-content: space-between; gap: 8px; margin-bottom: 11px; color: #47685a; font-size: 12px; font-weight: 750; }
            .dark .matchday-slot-heading { color: #b5d3c1; }
            .matchday-slot-time { padding: 4px 8px; border-radius: 999px; background: #d9f3e4; color: #075238; font-size: 12px; font-weight: 800; white-space: nowrap; }
            .dark .matchday-slot-time { background: #244b38; color: #d1fae5; }
            .matchday-slot-players { display: flex; align-items: center; justify-content: center; gap: 12px; min-height: 38px; }
            .matchday-team { display: flex; flex-wrap: wrap; justify-content: center; gap: 6px; }
            .matchday-team .player-badge { padding: 6px 10px; font-size: 14px; }
            .matchday-vs { color: #72897d; font-size: 11px; font-weight: 800; }
            .matchday-reserved { padding: 28px 12px; border-radius: 16px; background: #fff8e7; color: #795500; font-weight: 750; text-align: center; }
            .matchday-footer { display: flex; justify-content: space-between; margin-top: 14px; padding-top: 10px; border-top: 1px solid #e5eee8; color: #6b8277; font-size: 11px; }
            .dark .matchday-footer { border-color: #354b3d; color: #a1b7aa; }
            .matchday-row { cursor: pointer; }
            .matchday-row:focus-visible { outline: 3px solid #059669; outline-offset: -3px; }
        }
        @media print {
            .no-print { display: none !important; }
            body { background: white !important; color: black !important; font-size: 10pt; }
            table { page-break-inside: auto; }
            tr { page-break-inside: avoid; page-break-after: auto; }
            .bg-white, .bg-gray-50 { background-color: white !important; border-color: #ccc !important; }
        }
    </style>
</head>
<body class="bg-gray-50 dark:bg-gray-900 text-gray-800 dark:text-gray-100 antialiased min-h-screen p-2 md:p-3 transition-colors duration-200">
    <div id="app" class="max-w-[98%] mx-auto">
        <header class="page-heading">
            <div class="heading-title">
                <h1><img src="icons/icon-192.png" alt="" class="h-11 w-11 rounded-xl shadow-sm"><span class="heading-copy">GW Tennis<a href="tournament.html" class="heading-tournament-btn md:hidden" title="Turnier öffnen">🏆 Turnier</a><a href="anleitung.html" class="heading-guide-link md:hidden" title="Kurzanleitung öffnen">📖 Anleitung</a></span></h1>
                <nav class="year-switcher no-print" aria-label="Spielplanjahr">
                    <span aria-current="page">2026</span>
                    <a href="spielplan_2027.html">2027</a>
                </nav>
            </div>
        </header>
        <!-- Quick Stats & Global Export Bar -->
        <div class="no-print schedule-overview mb-3 flex flex-wrap justify-between items-center gap-3">
            <div class="overview-copy flex flex-wrap items-center gap-3 text-xs font-medium">
                <span>📊 <b>13</b> Spieltage (Saison 2026/2027)</span>
                <span class="text-gray-300 dark:text-gray-600">•</span>
                <span>👥 <b>{{ allPlayers.length }}</b> aktive Spieler</span>
                <span class="text-gray-300 dark:text-gray-600">•</span>
                <span class="text-emerald-800 dark:text-emerald-400 font-semibold">⭐ Nächster Spieltag: <b>{{ nextMatch ? formatFullDate(nextMatch.date) : 'Keiner' }}</b><span v-if="nextMatch"> (#{{ nextMatch.spieltag }})</span></span>
            </div>
            <div class="flex items-center gap-2">
                <button @click="printPage()" class="no-print bg-gray-100 hover:bg-gray-200 text-gray-700 px-2.5 py-1.5 rounded-lg text-xs font-semibold transition border border-gray-300 flex items-center gap-1 shadow-sm" title="Spielplan drucken">
                    <span>🖨️ Drucken</span>
                </button>
                <a href="tournament.html" class="no-print bg-amber-100 hover:bg-amber-200 text-amber-800 px-2.5 py-1.5 rounded-lg text-xs font-semibold transition border border-amber-300 flex items-center gap-1 shadow-sm" title="Turnier-Modus öffnen">
                    <span>🏆 Turnier</span>
                </a>
                <a href="anleitung.html" class="no-print bg-emerald-100 hover:bg-emerald-200 text-emerald-800 px-2.5 py-1.5 rounded-lg text-xs font-semibold transition border border-emerald-300 flex items-center gap-1 shadow-sm" title="Kurzanleitung öffnen">
                    <span>📖 Anleitung</span>
                </a>
            </div>
        </div>

        <!-- Player Legend & Controls Bar -->
        <div class="no-print schedule-controls bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 p-3 mb-3 flex flex-col md:flex-row justify-between items-start md:items-center gap-2.5">
            <div class="flex-1 w-full">
                <div class="flex flex-col md:flex-row justify-between items-start md:items-center mb-1.5 gap-2">
                    <span class="player-filter-instructions font-bold text-xs uppercase tracking-wider text-gray-700 dark:text-gray-300">Klick [NAME] = Spiele filtern | 📅 = Kalender herunterladen:</span>
                    <div class="flex items-center gap-2">
                        <span v-if="currentFilter !== 'ALL'" class="filter-status text-[11px] text-emerald-700 dark:text-emerald-400 font-semibold whitespace-nowrap">
                            Filter: {{ currentFilter }} ({{ filteredMatches.length }} Spieltage)
                        </span>
                    </div>
                </div>

                <div class="player-filters flex flex-wrap gap-2 items-center pt-1 pb-0.5">
                    <!-- 'Alle' button -->
                    <button @click="setFilter('ALL')"
                        :class="currentFilter === 'ALL' ? 'bg-black dark:bg-white dark:text-gray-900 text-white border-black dark:border-white ring-2 ring-gray-400 scale-105' : 'bg-gray-100 dark:bg-gray-700 hover:bg-gray-200 dark:hover:bg-gray-600 text-gray-800 dark:text-gray-200 border-gray-300 dark:border-gray-600'"
                        class="player-filter-all text-[10px] font-bold transition flex items-center border shadow-sm" title="Alle Spieler anzeigen" aria-label="Alle Spieler anzeigen">
                        <span>Alle</span>
                    </button>

                    <!-- Player pills -->
                    <div v-for="player in displayedPlayers" :key="player"
                        :style="{ backgroundColor: currentFilter === player ? '#111827' : (playerColors[player] ? playerColors[player].bg : '#eee'), borderColor: playerColors[player] ? playerColors[player].border : '#ccc' }"
                        :class="currentFilter === player ? 'is-active z-10' : 'hover:opacity-95'"
                        class="player-filter-pill inline-flex items-center border transition relative">
                        <button @click="setFilter(player)"
                            :style="{ color: currentFilter === player ? '#ffffff' : '#111827' }"
                            class="player-filter-name text-xs flex items-center gap-2 focus:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-emerald-700">
                            <span v-if="nextMatchTimes[player]" class="player-filter-avatar is-next-match-player" :class="{ 'is-half-hour': nextMatchTimes[player].time === '20:30' }" :style="{ '--next-match-avatar': nextMatchTimes[player].background, '--next-match-avatar-text': nextMatchTimes[player].text }" :title="'Spielt am nächsten Spieltag um ' + nextMatchTimes[player].time + ' Uhr'" aria-hidden="true"><template v-if="nextMatchTimes[player].time === '20:30'"><span>20</span><span class="time-divider"></span><span>30</span></template><template v-else>{{ nextMatchTimes[player].label }}</template></span>
                            <span>{{ player }}</span>
                        </button>
                        <button @click.stop="downloadPlayerIcs(player)"
                            :style="{ borderColor: playerColors[player] ? playerColors[player].border : '#ccc', color: currentFilter === player ? '#ffffff' : '#111827' }"
                            class="player-filter-calendar text-xs transition hover:bg-black/10 focus:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-emerald-700"
                            :title="'Kalenderdatei für ' + player + ' herunterladen'" aria-label="Kalenderdatei für Spieler herunterladen">
                            <svg viewBox="0 0 24 24" fill="none" aria-hidden="true"><rect x="3.5" y="5" width="17" height="16" rx="2.5"></rect><path d="M7.5 3.5v3M16.5 3.5v3M3.5 9.5h17M7.5 13h2M12 13h2M16.5 13h.01M7.5 17h2M12 17h2"></path></svg>
                        </button>
                    </div>
                </div>
            </div>
            <div class="no-print flex items-center gap-2">
                <button @click="togglePastMatches"
                    :class="showPastMatches ? 'bg-emerald-100 dark:bg-emerald-900/50 hover:bg-emerald-200 text-emerald-800 dark:text-emerald-300 border-emerald-300 dark:border-emerald-700' : 'bg-gray-100 dark:bg-gray-700 hover:bg-gray-200 dark:hover:bg-gray-600 text-gray-700 dark:text-gray-300 border-gray-300 dark:border-gray-600'"
                    class="text-xs font-medium px-3 py-1.5 rounded-lg border transition whitespace-nowrap">
                    {{ showPastMatches ? '📁 Vergangene Spiele ausblenden' : '📁 Vergangene Spiele anzeigen' }}
                </button>
            </div>
        </div>

        <!-- Ultra-Compact Table -->
        <p class="schedule-table-hint" aria-hidden="true">← Tabelle seitlich wischen für weitere Zeiten →</p>
        <div class="schedule-table-card bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded-lg shadow-sm overflow-x-auto mb-2.5">
            <table id="schedule-table" class="w-full text-left border-collapse text-xs table-auto">
                <thead>
                    <tr class="bg-gray-100 dark:bg-gray-900 text-gray-600 dark:text-gray-400 uppercase text-[10px] tracking-wider border-b border-gray-200 dark:border-gray-700">
                        <th class="py-2 px-1 whitespace-nowrap w-1">Datum</th>
                        <th class="py-2 px-1.5">19:00 Uhr</th>
                        <th class="py-2 px-1.5">20:00 Uhr</th>
                        <th class="py-2 px-1.5">21:00 Uhr</th>
                        <th class="py-2 px-1.5">Doppel / Einzel <span>(20:30)</span></th>
                    </tr>
                </thead>
                <tbody class="divide-y divide-gray-200 dark:divide-gray-700">
                    <tr v-if="displayedMatches.length === 0">
                        <td colspan="5" class="py-6 text-center text-gray-500 dark:text-gray-400 text-xs">Keine entsprechenden Spiele gefunden (Vergangene Spiele sind ausgeblendet).</td>
                    </tr>
                    <tr v-for="(m, idx) in displayedMatches" :key="m.spieltag"
                        :id="isNextUpcoming(m, idx) ? 'next-match-target' : null"
                        :class="[getRowClass(m, idx), { 'is-next-match': isNextUpcoming(m, idx) }]"
                        class="matchday-row" role="button" tabindex="0"
                        :aria-label="`Spieltag ${m.spieltag} öffnen`"
                        @click="openMatchday(m)" @keydown.enter="openMatchday(m)" @keydown.space.prevent="openMatchday(m)">
                        <template v-if="m.status === 'Reserviert für alle'">
                            <td colspan="5" class="py-3 px-3 text-center bg-amber-50 dark:bg-amber-950/40 border-amber-200 dark:border-amber-900">
                                <div class="flex items-center justify-center gap-2 text-amber-900 dark:text-amber-300 font-bold text-xs md:text-sm whitespace-nowrap">
                                    <span>🎾 Spieltag #{{ m.spieltag }} — {{ formatFullDate(m.date) }}:</span>
                                                                        <span class="bg-amber-200 dark:bg-amber-900 text-amber-900 dark:text-amber-100 px-2.5 py-1 rounded-md shadow-sm border border-amber-300 dark:border-amber-700 font-extrabold uppercase tracking-wide">
                                        Reserviert für alle
                                    </span>
                                </div>
                            </td>
                        </template>
                        <template v-else>
                        <td class="py-2 px-1" :class="m.status === 'Abgeschlossen' ? 'text-gray-400 dark:text-gray-600' : 'text-gray-600 dark:text-gray-300'">
                            <span class="md:hidden">{{ formatShortDate(m.date) }}</span>
                            <div class="hidden md:block leading-tight">
                                <span class="font-bold text-[10px]">#{{ m.spieltag }}</span>
                                <div class="text-[11px]">{{ formatFullDate(m.date) }}</div>
                                                            </div>
                        </td>
                        <!-- Platz 1 (19:00) -->
                        <td class="py-2 px-1.5">
                            <div class="match-players flex flex-wrap items-center gap-1">
                                <span v-html="formatPlayerBadge(m.p1.p1, m.status === 'Abgeschlossen')"></span>
                                <span v-if="m.p1.p1 && m.p1.p2" class="text-[9px] hidden md:inline" :class="m.status === 'Abgeschlossen' ? 'text-gray-300 dark:text-gray-700' : 'text-gray-400 dark:text-gray-500'">vs</span>
                                <span v-html="formatPlayerBadge(m.p1.p2, m.status === 'Abgeschlossen')"></span>
                            </div>
                        </td>
                        <!-- Platz 1 (20:00) -->
                        <td class="py-2 px-1.5">
                            <div class="match-players flex flex-wrap items-center gap-1">
                                <span v-html="formatPlayerBadge(m.p2.p1, m.status === 'Abgeschlossen')"></span>
                                <span v-if="m.p2.p1 && m.p2.p2" class="text-[9px] hidden md:inline" :class="m.status === 'Abgeschlossen' ? 'text-gray-300 dark:text-gray-700' : 'text-gray-400 dark:text-gray-500'">vs</span>
                                <span v-html="formatPlayerBadge(m.p2.p2, m.status === 'Abgeschlossen')"></span>
                            </div>
                        </td>
                        <!-- Platz 1 (21:00) -->
                        <td class="py-2 px-1.5">
                            <div class="match-players flex flex-wrap items-center gap-1">
                                <span v-html="formatPlayerBadge(m.p3.p1, m.status === 'Abgeschlossen')"></span>
                                <span v-if="m.p3.p1 && m.p3.p2" class="text-[9px] hidden md:inline" :class="m.status === 'Abgeschlossen' ? 'text-gray-300 dark:text-gray-700' : 'text-gray-400 dark:text-gray-500'">vs</span>
                                <span v-html="formatPlayerBadge(m.p3.p2, m.status === 'Abgeschlossen')"></span>
                            </div>
                        </td>
                        <!-- Platz 2 - Doppel / Einzel (20:30) -->
                        <td class="py-2 px-1.5">
                            <div v-if="m.court2_type !== 'einzel'" class="match-players flex flex-wrap items-center gap-1">
                                <span class="inline-flex flex-col gap-0.5">
                                    <span v-html="formatPlayerBadge(m.doppel.team1[0], m.status === 'Abgeschlossen')"></span>
                                    <span v-html="formatPlayerBadge(m.doppel.team1[1], m.status === 'Abgeschlossen')"></span>
                                </span>
                                <span v-if="(m.doppel.team1[0] || m.doppel.team1[1]) && (m.doppel.team2[0] || m.doppel.team2[1])" class="text-[9px] hidden md:inline" :class="m.status === 'Abgeschlossen' ? 'text-gray-300 dark:text-gray-700' : 'text-emerald-700 dark:text-emerald-400 font-bold'">vs</span>
                                <span class="inline-flex flex-col gap-0.5">
                                    <span v-html="formatPlayerBadge(m.doppel.team2[0], m.status === 'Abgeschlossen')"></span>
                                    <span v-html="formatPlayerBadge(m.doppel.team2[1], m.status === 'Abgeschlossen')"></span>
                                </span>
                            </div>
                            <div v-else class="match-players flex flex-wrap items-center gap-1">
                                <span v-html="formatPlayerBadge(m.doppel.p1, m.status === 'Abgeschlossen')"></span>
                                <span v-if="m.doppel.p1 && m.doppel.p2" class="text-[9px] hidden md:inline" :class="m.status === 'Abgeschlossen' ? 'text-gray-300 dark:text-gray-700' : 'text-gray-400 dark:text-gray-500'">vs</span>
                                <span v-html="formatPlayerBadge(m.doppel.p2, m.status === 'Abgeschlossen')"></span>
                            </div>
                        </td>
                        </template>
                    </tr>
                </tbody>
            </table>
        </div>

        <section v-if="selectedMatchday" class="matchday-overlay" role="dialog" aria-modal="true" tabindex="-1" :aria-label="`Spieltag ${selectedMatchday.spieltag}`" @click.self="closeMatchday()" @keydown.esc="closeMatchday()" @touchstart="handleMatchdayTouchStart" @touchend="handleMatchdayTouchEnd">
            <div class="matchday-sheet">
                <div class="matchday-sheet-header">
                    <button type="button" class="matchday-nav-button" :disabled="!hasAdjacentMatchday(-1)" @click="navigateMatchday(-1)" aria-label="Vorheriger Spieltag">‹</button>
                    <div class="matchday-title-group">
                        <span class="matchday-date">{{ formatFullDate(selectedMatchday.date) }}</span>
                        <h2>Spieltag #{{ selectedMatchday.spieltag }}</h2>
                    </div>
                    <button type="button" class="matchday-nav-button" :disabled="!hasAdjacentMatchday(1)" @click="navigateMatchday(1)" aria-label="Nächster Spieltag">›</button>
                    <button type="button" class="matchday-close" @click="closeMatchday()" aria-label="Spieltag schließen">✕</button>
                </div>
                <div class="matchday-swipetip">← nach links: nächster · nach rechts: vorheriger →</div>
                <div v-if="selectedMatchday.status === 'Reserviert für alle'" class="matchday-reserved">🎾 Dieser Spieltag ist für alle reserviert.</div>
                <div v-else class="matchday-cards">
                    <article v-for="slot in matchdaySlots(selectedMatchday)" :key="slot.time" class="matchday-slot-card">
                        <div class="matchday-slot-heading"><span>{{ slot.label }}</span><span class="matchday-slot-time">{{ slot.time }} Uhr</span></div>
                        <div class="matchday-slot-players">
                            <template v-for="(team, teamIndex) in slot.teams" :key="teamIndex">
                                <div class="matchday-team">
                                    <span v-for="player in team" :key="player" v-html="formatPlayerBadge(player, selectedMatchday.status === 'Abgeschlossen')"></span>
                                </div>
                                <span v-if="teamIndex < slot.teams.length - 1" class="matchday-vs">vs</span>
                            </template>
                        </div>
                    </article>
                </div>
                <div class="matchday-footer"><span>{{ selectedMatchday.status }}</span><span>{{ selectedMatchdayIndex + 1 }} / {{ displayedMatches.length }}</span></div>
            </div>
        </section>

        <!-- Player Statistics Matrix Section -->
        <div class="no-print bg-white dark:bg-gray-800 border border-emerald-200 dark:border-emerald-900 rounded-lg p-3 mb-2.5 shadow-sm">
            <div class="flex justify-between items-center mb-2 border-b border-gray-100 dark:border-gray-700 pb-1.5">
                <h3 class="text-xs font-bold uppercase tracking-wider text-emerald-800 dark:text-emerald-400 flex items-center gap-1.5">
                    <span>📊 Spieler-Statistik-Matrix (Einzel vs. Doppel)</span>
                </h3>
                <div class="flex items-center gap-2">
                    <label for="total-costs" class="text-[10px] text-gray-600 dark:text-gray-300 font-medium whitespace-nowrap">Gesamtkosten (€)</label>
                    <input id="total-costs" v-model.number="totalCosts" type="number" min="0" step="0.01" inputmode="decimal" placeholder="z. B. 250" class="w-24 px-2 py-1 rounded border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-900 text-xs text-gray-900 dark:text-gray-100" aria-label="Gesamtkosten in Euro eingeben">
                    <span class="text-[10px] text-gray-500 dark:text-gray-400 font-medium hidden sm:inline">Klick auf Spaltenköpfe zum Sortieren</span>
                    <button @click="exportStatsCsv()" class="no-print bg-emerald-800 hover:bg-emerald-900 text-white px-2.5 py-1 rounded text-[11px] font-semibold transition border border-emerald-700 flex items-center gap-1 shadow-xs" title="Statistik als CSV herunterladen">
                        <span>📥 CSV Export</span>
                    </button>
                </div>
            </div>
            <p class="mb-2 text-[10px] text-gray-500 dark:text-gray-400">Der Kostenanteil zeigt den prozentualen Anteil an den Gesamtkosten. Bei Eingabe eines Gesamtbetrags werden die individuellen Anteile in Euro angezeigt.</p>
            <div class="overflow-x-auto">
                <table class="w-full text-left border-collapse text-xs">
                    <thead>
                        <tr class="bg-emerald-800 text-white select-none">
                            <th @click="sortBy('name')" class="p-2 font-semibold cursor-pointer hover:bg-emerald-700">Spieler {{ sortColumn === 'name' ? (sortDirection === 'asc' ? '▲' : '▼') : '↕' }}</th>
                            <th @click="sortBy('einzel')" class="p-2 text-center font-semibold cursor-pointer hover:bg-emerald-700">Einzel {{ sortColumn === 'einzel' ? (sortDirection === 'asc' ? '▲' : '▼') : '↕' }}</th>
                            <th @click="sortBy('doppel')" class="p-2 text-center font-semibold cursor-pointer hover:bg-emerald-700">Doppel {{ sortColumn === 'doppel' ? (sortDirection === 'asc' ? '▲' : '▼') : '↕' }}</th>
                            <th @click="sortBy('total')" class="p-2 text-center font-semibold cursor-pointer hover:bg-emerald-700">Gesamt Spiele {{ sortColumn === 'total' ? (sortDirection === 'asc' ? '▲' : '▼') : '↕' }}</th>
                            <th @click="sortBy('ratio')" class="p-2 text-center font-semibold cursor-pointer hover:bg-emerald-700">Doppel-Anteil {{ sortColumn === 'ratio' ? (sortDirection === 'asc' ? '▲' : '▼') : '↕' }}</th>
                            <th @click="sortBy('kosten')" class="p-2 text-center font-semibold cursor-pointer hover:bg-emerald-700">
                                <span>Kosten</span>
                                {{ sortColumn === 'kosten' ? (sortDirection === 'asc' ? '▲' : '▼') : '↕' }}
                            </th>
                            <th @click="sortBy('kostenProzent')" class="p-2 text-center font-semibold cursor-pointer hover:bg-emerald-700">
                                {{ totalCosts !== null && totalCosts !== '' && totalCosts >= 0 ? 'Kostenanteil (€)' : 'Kostenanteil (%)' }}
                                {{ sortColumn === 'kostenProzent' ? (sortDirection === 'asc' ? '▲' : '▼') : '↕' }}
                            </th>
                        </tr>
                    </thead>
                    <tbody class="divide-y divide-gray-100 dark:divide-gray-700">
                        <tr v-for="stat in sortedPlayerStats" :key="stat.name" class="border-b border-gray-100 dark:border-gray-700 hover:bg-emerald-50/50 dark:hover:bg-emerald-950/30">
                            <td class="p-2 font-medium">
                                <span v-html="formatPlayerBadge(stat.name, false)"></span>
                            </td>
                            <td class="p-2 text-center font-semibold text-gray-700 dark:text-gray-300">{{ stat.einzel }}</td>
                            <td class="p-2 text-center font-semibold text-emerald-700 dark:text-emerald-400">{{ stat.doppel }}</td>
                            <td class="p-2 text-center font-bold text-gray-900 dark:text-gray-100">{{ stat.total }}</td>
                            <td class="p-2 text-center">
                                <span class="px-2 py-0.5 rounded text-[10px] font-bold bg-gray-100 dark:bg-gray-700 text-gray-800 dark:text-gray-200">
                                    {{ stat.ratio }}%
                                </span>
                            </td>
                            <td class="p-2 text-center font-bold text-emerald-800 dark:text-emerald-400">{{ stat.kosten }}</td>
                            <td class="p-2 text-center font-semibold text-gray-700 dark:text-gray-300">{{ stat.kostenEuro !== null ? formatStatCost(stat.kostenEuro) : `${stat.kostenProzent.toLocaleString('de-DE', { minimumFractionDigits: 1, maximumFractionDigits: 1 })}%` }}</td>
                        </tr>
                    </tbody>
                </table>
            </div>
        </div>

        <!-- Rules Section -->
        <div class="no-print bg-white dark:bg-gray-800 border border-emerald-200 dark:border-emerald-900 rounded-lg p-3 shadow-sm">
            <div class="flex justify-between items-center mb-2 border-b border-gray-100 dark:border-gray-700 pb-1.5">
                <h3 class="text-xs font-bold uppercase tracking-wider text-emerald-800 dark:text-emerald-400 flex items-center gap-1.5">
                    <span>📋 Aktive Spielerregeln & Abwesenheiten</span>
                </h3>
            </div>
            <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-2">
                <div v-for="(rulesList, player) in visibleRules" :key="player"
                    :class="currentFilter !== 'ALL' && player !== currentFilter && player !== 'Allgemeine Regeln' ? 'opacity-30' : 'opacity-100'"
                    class="bg-gray-50 dark:bg-gray-900 border border-gray-200 dark:border-gray-700 rounded p-2.5 text-xs flex flex-col justify-between shadow-2xs transition-opacity duration-200">
                    <div>
                        <div class="mb-2">
                            <span :style="{ backgroundColor: playerColors[player] ? playerColors[player].bg : '#eee', borderColor: playerColors[player] ? playerColors[player].border : '#ccc', color: '#111827' }"
                                class="inline-flex items-center px-2.5 py-0.5 rounded border text-xs font-bold shadow-2xs">
                                {{ player }}
                            </span>
                        </div>
                        <ul class="list-disc list-inside text-gray-600 dark:text-gray-300 text-[11px] space-y-1 pl-1">
                            <template v-for="(rule, idx) in rulesList" :key="idx">
                                <li v-if="typeof rule === 'string'">{{ rule }}</li>
                                <li v-else>
                                    {{ rule.label }}:
                                    <ul class="list-disc list-inside pl-3 mt-1 space-y-0.5">
                                        <li v-for="(item, itemIdx) in rule.items" :key="itemIdx">{{ item }}</li>
                                    </ul>
                                </li>
                            </template>
                        </ul>
                    </div>
                </div>
            </div>
        </div>

    </div>

    <script>
        const matchesData = /*JSON_DATA_PLACEHOLDER*/;
        const playerRules = /*RULES_JSON_PLACEHOLDER*/;
        const playerStats = /*PLAYER_STATS_JSON_PLACEHOLDER*/;
        const topfA = /*TOPF_A_JSON_PLACEHOLDER*/;

        const { createApp, ref, computed, onMounted, nextTick } = Vue;

        const app = createApp({
            setup() {
                const currentFilter = ref('ALL');
                const totalCosts = ref(null);
                const showPastMatches = ref(false);
                const visibleRules = computed(() => playerRules);
                const showTopfA = ref(false);
                const selectedMatchday = ref(null);
                const touchStartX = ref(null);

                function getMatchPlayers(m) {
                    const players = [
                        m.p1.p1, m.p1.p2,
                        m.p2.p1, m.p2.p2,
                        m.p3.p1, m.p3.p2
                    ];
                    if (m.court2_type === 'einzel') {
                        if (m.doppel.p1) players.push(m.doppel.p1);
                        if (m.doppel.p2) players.push(m.doppel.p2);
                    } else {
                        if (m.doppel.team1) players.push(...m.doppel.team1);
                        if (m.doppel.team2) players.push(...m.doppel.team2);
                    }
                    return players.filter(p => p && p !== 'vs');
                }

                const allPlayers = computed(() => {
                    return [...new Set(matchesData.flatMap(m => getMatchPlayers(m)))].sort();
                });

                const displayedPlayers = computed(() => allPlayers.value);

                const explicitPlayerColors = {
                    "Beumer": { bg: '#bfdbfe', text: '#111827', border: '#60a5fa' },   // Soft Blue
                    "Dedores": { bg: '#fecaca', text: '#111827', border: '#f87171' },  // Soft Red
                    "Hansmann": { bg: '#fef08a', text: '#111827', border: '#facc15' }, // Soft Yellow
                    "Heyn": { bg: '#bbf7d0', text: '#111827', border: '#4ade80' },     // Sanftes Grün
                    "Hinz": { bg: '#fed7aa', text: '#111827', border: '#fb923c' },     // Sanftes Orange
                    "Kissner": { bg: '#e9d5ff', text: '#111827', border: '#c084fc' },  // Soft Purple
                    "Kuhlhoff": { bg: '#a5f3fc', text: '#111827', border: '#22d3ee' }, // Soft Cyan
                    "Marschollek": { bg: '#fbcfe8', text: '#111827', border: '#f472b6' }, // Soft Pink
                    "Mönning": { bg: '#c7d2fe', text: '#111827', border: '#818cf8' },  // Soft Indigo
                    "Nolte": { bg: '#d9f99d', text: '#111827', border: '#a3e635' },    // Sanftes Lime
                    "Prodehl": { bg: '#99f6e4', text: '#111827', border: '#2dd4bf' },  // Soft Teal
                    "Redieker": { bg: '#fecdd3', text: '#111827', border: '#fb7185' }, // Soft Rose
                    "Rumpf": { bg: '#fed7aa', text: '#111827', border: '#f97316' },    // Markantes dunkles Orange/Amber für Rumpf
                    "Trojanski": { bg: '#cbd5e1', text: '#111827', border: '#94a3b8' }, // Soft Slate
                    "Weber": { bg: '#ddd6fe', text: '#111827', border: '#a78bfa' },    // Sanftes Violett
                    "Wojtanowitsch": { bg: '#a7f3d0', text: '#111827', border: '#34d399' }, // Soft Emerald
                    "van de Loo": { bg: '#bae6fd', text: '#111827', border: '#38bdf8' },  // Soft Sky
                    "Quante": { bg: '#e0e7ff', text: '#111827', border: '#818cf8' }
                };

                const playerColors = {};
                allPlayers.value.forEach((player) => {
                    if (explicitPlayerColors[player]) {
                        playerColors[player] = explicitPlayerColors[player];
                    } else {
                        // Fallback palette
                        playerColors[player] = { bg: '#e2e8f0', text: '#111827', border: '#64748b' };
                    }
                });

                const filteredMatches = computed(() => {
                    if (currentFilter.value === 'ALL') return matchesData;
                    return matchesData.filter(m => getMatchPlayers(m).includes(currentFilter.value));
                });

                const displayedMatches = computed(() => {
                    if (showPastMatches.value) return matchesData;
                    const today = new Date();
                    const todayStr = `${today.getFullYear()}-${String(today.getMonth() + 1).padStart(2, '0')}-${String(today.getDate()).padStart(2, '0')}`;
                    return matchesData.filter(m => m.date >= todayStr && m.status !== 'Abgeschlossen');
                });

                const selectedMatchdayIndex = computed(() => selectedMatchday.value
                    ? displayedMatches.value.findIndex(match => match.spieltag === selectedMatchday.value.spieltag)
                    : -1);

                function openMatchday(match) {
                    if (!window.matchMedia('(max-width: 767px)').matches) return;
                    selectedMatchday.value = match;
                    document.body.classList.add('matchday-open');
                    nextTick(() => document.querySelector('.matchday-overlay')?.focus());
                }

                function closeMatchday() {
                    selectedMatchday.value = null;
                    touchStartX.value = null;
                    document.body.classList.remove('matchday-open');
                }

                function navigateMatchday(direction) {
                    const nextIndex = selectedMatchdayIndex.value + direction;
                    if (nextIndex >= 0 && nextIndex < displayedMatches.value.length) {
                        selectedMatchday.value = displayedMatches.value[nextIndex];
                    }
                }

                function hasAdjacentMatchday(direction) {
                    const nextIndex = selectedMatchdayIndex.value + direction;
                    return nextIndex >= 0 && nextIndex < displayedMatches.value.length;
                }

                function matchdaySlots(match) {
                    if (!match || match.status === 'Reserviert für alle') return [];
                    const asTeams = (first, second) => [[first].filter(Boolean), [second].filter(Boolean)].filter(team => team.length);
                    const slots = [
                        { time: '19:00', label: 'Platz 1 · Einzel', teams: asTeams(match.p1.p1, match.p1.p2) },
                        { time: '20:00', label: 'Platz 1 · Einzel', teams: asTeams(match.p2.p1, match.p2.p2) },
                        { time: '21:00', label: 'Platz 1 · Einzel', teams: asTeams(match.p3.p1, match.p3.p2) }
                    ];
                    if (match.court2_type === 'einzel') {
                        slots.push({ time: '20:30', label: 'Platz 2 · Einzel', teams: asTeams(match.doppel.p1, match.doppel.p2) });
                    } else {
                        slots.push({ time: '20:30', label: 'Platz 2 · Doppel', teams: [match.doppel.team1 || [], match.doppel.team2 || []].filter(team => team.length) });
                    }
                    return slots.filter(slot => slot.teams.length);
                }

                function handleMatchdayTouchStart(event) {
                    touchStartX.value = event.changedTouches[0].clientX;
                }

                function handleMatchdayTouchEnd(event) {
                    if (touchStartX.value === null) return;
                    const deltaX = event.changedTouches[0].clientX - touchStartX.value;
                    if (Math.abs(deltaX) >= 55) navigateMatchday(deltaX < 0 ? 1 : -1);
                    touchStartX.value = null;
                }

                function matchHasPlayer(m, player) {
                    if (player === 'ALL') return true;
                    return getMatchPlayers(m).includes(player);
                }

                function getTodayDateString() {
                    const today = new Date();
                    return `${today.getFullYear()}-${String(today.getMonth() + 1).padStart(2, '0')}-${String(today.getDate()).padStart(2, '0')}`;
                }

                const nextMatch = computed(() => {
                    const todayStr = getTodayDateString();
                    return matchesData.find(match => match.date >= todayStr && match.status !== 'Abgeschlossen') || null;
                });

                const nextMatchPlayers = computed(() => {
                    const m = nextMatch.value;
                    if (!m) return [];
                    return [...new Set(getMatchPlayers(m))].sort();
                });

                const nextMatchTimes = computed(() => {
                    const colorsByTime = {
                        '19:00': { background: '#facc15', text: '#422006', label: '19' },
                        '20:00': { background: '#f97316', text: '#431407', label: '20' },
                        '20:30': { background: '#2563eb', text: '#ffffff', label: '20:30' },
                        '21:00': { background: '#dc2626', text: '#ffffff', label: '21' }
                    };
                    const times = {};
                    matchdaySlots(nextMatch.value).forEach(slot => {
                        slot.teams.flat().forEach(player => {
                            if (!times[player] || slot.time < times[player].time) {
                                times[player] = { ...colorsByTime[slot.time], time: slot.time };
                            }
                        });
                    });
                    return times;
                });

                const nextUpcomingIndex = computed(() => {
                    const todayStr = getTodayDateString();
                    return displayedMatches.value.findIndex(m => m.date >= todayStr && m.status !== 'Abgeschlossen');
                });

                function isNextUpcoming(m, idx) {
                    return idx === nextUpcomingIndex.value;
                }

                function formatShortDate(dateStr) {
                    const parts = dateStr.split('-');
                    if (parts.length === 3) return `${parts[2]}.${parts[1]}.`;
                    return dateStr;
                }

                function formatFullDate(dateStr) {
                    try {
                        const d = new Date(dateStr);
                        return d.toLocaleDateString('de-DE', { day: '2-digit', month: '2-digit' });
                    } catch (e) {
                        return dateStr;
                    }
                }

                function formatPlayerBadge(player, isFinished) {
                    if (!player || player === 'vs') return '';
                    const isFiltered = currentFilter.value === player;
                    const colors = playerColors[player] || { bg: '#e2e8f0', text: '#111827', border: '#cbd5e1' };

                    let opacityClass = '';
                    if (currentFilter.value !== 'ALL' && !isFiltered) {
                        opacityClass = 'opacity-30';
                    }

                    const filteredClass = currentFilter.value !== 'ALL' && isFiltered ? 'is-filtered' : '';
                    const shortName = player.length > 4 ? `${player.slice(0, 4)}...` : player;
                    return `<span title="${player}" style="background-color: ${colors.bg}; border-color: ${colors.border}; color: ${colors.text};" class="player-badge inline-flex items-center px-1.5 py-0.5 rounded border text-[11px] font-semibold shadow-2xs transition ${opacityClass} ${filteredClass}">
                        <span class="player-name-full">${player}</span><span class="player-name-short">${shortName}</span>
                    </span>`;
                }

                function getRowClass(m, idx) {
                    if (m.status === 'Abgeschlossen') {
                        let base = 'bg-gray-50 dark:bg-gray-900/50 text-gray-400 dark:text-gray-600 transition';
                        if (currentFilter.value !== 'ALL' && !getMatchPlayers(m).includes(currentFilter.value)) {
                            base += ' opacity-25';
                        }
                        return base;
                    }
                    let base = 'hover:bg-gray-50 dark:hover:bg-gray-800 transition';
                    if (isNextUpcoming(m, idx)) {
                        base += ' bg-emerald-50/70 dark:bg-emerald-950/40';
                    }
                    if (!isNextUpcoming(m, idx) && currentFilter.value !== 'ALL' && !getMatchPlayers(m).includes(currentFilter.value)) {
                        base += ' opacity-25';
                    }
                    return base;
                }

                function setFilter(player) {
                    const nextFilter = player !== 'ALL' && currentFilter.value === player ? 'ALL' : player;
                    currentFilter.value = nextFilter;
                    const url = new URL(window.location.href);
                    if (nextFilter === 'ALL') {
                        url.searchParams.delete('spieler');
                    } else {
                        url.searchParams.set('spieler', nextFilter);
                    }
                    window.history.replaceState({}, '', url);
                }

                function togglePastMatches() {
                    showPastMatches.value = !showPastMatches.value;
                }

                const sortColumn = ref('name');
                const sortDirection = ref('asc');

                function sortBy(column) {
                    if (sortColumn.value === column) {
                        sortDirection.value = sortDirection.value === 'asc' ? 'desc' : 'asc';
                    } else {
                        sortColumn.value = column;
                        sortDirection.value = column === 'name' ? 'asc' : 'desc';
                    }
                }

                const sortedPlayerStats = computed(() => {
                    const totalCostWeight = Object.values(playerStats).reduce((sum, stat) => sum + stat.kosten, 0);
                    const enteredTotalCosts = Number(totalCosts.value);
                    const hasEnteredTotalCosts = totalCosts.value !== null && totalCosts.value !== '' && Number.isFinite(enteredTotalCosts) && enteredTotalCosts >= 0;
                    const statsArr = Object.keys(playerStats).map(name => {
                        const stat = playerStats[name];
                        const kostenProzent = totalCostWeight > 0 ? stat.kosten / totalCostWeight * 100 : 0;
                        const kostenEuro = hasEnteredTotalCosts && totalCostWeight > 0
                            ? enteredTotalCosts * stat.kosten / totalCostWeight
                            : null;
                        return {
                            name,
                            ...stat,
                            kostenProzent,
                            kostenEuro
                        };
                    });

                    return statsArr.sort((a, b) => {
                        let valA = a[sortColumn.value];
                        let valB = b[sortColumn.value];

                        if (typeof valA === 'string') {
                            return sortDirection.value === 'asc'
                                ? valA.localeCompare(valB, 'de', { sensitivity: 'base' })
                                : valB.localeCompare(valA, 'de', { sensitivity: 'base' });
                        } else {
                            return sortDirection.value === 'asc' ? valA - valB : valB - valA;
                        }
                    });
                });

                function formatStatCost(cost) {
                    if (cost === null || cost === undefined) return '';
                    return new Intl.NumberFormat('de-DE', { style: 'currency', currency: 'EUR' }).format(cost);
                }

                function exportStatsCsv() {
                    const kostenanteilHeader = totalCosts.value !== null && totalCosts.value !== '' && Number.isFinite(Number(totalCosts.value)) && Number(totalCosts.value) >= 0 ? 'Kostenanteil (EUR)' : 'Kostenanteil (%)';
                    let csv = `Spieler;Einzel;Doppel;Gesamt Spiele;Doppel-Anteil (%);${kostenanteilHeader};Kosten\\n`;
                    sortedPlayerStats.value.forEach(s => {
                        const costShare = s.kostenEuro === null
                            ? `${s.kostenProzent.toFixed(1)}%`
                            : formatStatCost(s.kostenEuro);
                        csv += `${s.name};${s.einzel};${s.doppel};${s.total};${s.ratio}%;${costShare};${s.kosten}\\n`;
                    });
                    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
                    const link = document.createElement("a");
                    link.href = URL.createObjectURL(blob);
                    link.setAttribute("download", "tennis_spielplan_statistik_2026_2027.csv");
                    document.body.appendChild(link);
                    link.click();
                    document.body.removeChild(link);
                }

                function createIcsCalendar() {
                    return [
                        "BEGIN:VCALENDAR",
                        "VERSION:2.0",
                        "PRODID:-//Tennis Spielplan//DE",
                        "X-WR-CALNAME:GW Tennis",
                        "BEGIN:VTIMEZONE",
                        "TZID:Europe/Berlin",
                        "X-LIC-LOCATION:Europe/Berlin",
                        "BEGIN:DAYLIGHT",
                        "TZOFFSETFROM:+0100",
                        "TZOFFSETTO:+0200",
                        "TZNAME:CEST",
                        "DTSTART:19970330T020000",
                        "RRULE:FREQ=YEARLY;BYMONTH=3;BYDAY=-1SU",
                        "END:DAYLIGHT",
                        "BEGIN:STANDARD",
                        "TZOFFSETFROM:+0200",
                        "TZOFFSETTO:+0100",
                        "TZNAME:CET",
                        "DTSTART:19971026T030000",
                        "RRULE:FREQ=YEARLY;BYMONTH=10;BYDAY=-1SU",
                        "END:STANDARD",
                        "END:VTIMEZONE",
                    ];
                }

                function formatIcsDateTime(date, time) {
                    return date.split("-").join("") + "T" + time.split(":").join("") + "00";
                }

                function formatIcsTimestamp(date = new Date()) {
                    return date.toISOString().replace(/[-:]/g, '').replace(/\\.\\d{3}Z$/, 'Z');
                }

                function getMatchSlots(match) {
                    const slots = [match.p1, match.p2, match.p3];
                    if (match.doppel) slots.push(match.doppel);
                    return slots.filter(Boolean);
                }

                function getSlotPlayers(slot) {
                    return slot.team1 ? [...slot.team1, ...slot.team2] : [slot.p1, slot.p2];
                }

                function appendIcsEvent(ics, match, slot, dtstamp, player = null) {
                    const uid = `spieltag-${match.spieltag}-${match.date}-${slot.time.split(':').join('')}@gw-tennis`;
                    const players = getSlotPlayers(slot);
                    if (player && players.includes(player)) {
                        players.splice(players.indexOf(player), 1);
                        players.push(player);
                    }
                    const participants = players.join('-');
                    ics.push("BEGIN:VEVENT");
                    ics.push(`UID:${uid}`);
                    ics.push(`DTSTAMP:${dtstamp}`);
                    ics.push(`SUMMARY:GW Tennis #${match.spieltag} ${participants}`);
                    ics.push(`DTSTART;TZID=Europe/Berlin:${formatIcsDateTime(match.date, slot.time)}`);
                    ics.push("DURATION:PT1H");
                    ics.push(`DESCRIPTION:Tennis Spieltag #${match.spieltag}`);
                    ics.push("END:VEVENT");
                }

                function downloadPlayerIcs(player) {
                    const ics = createIcsCalendar();
                    const dtstamp = formatIcsTimestamp();
                    matchesData.forEach(match => {
                        if (match.status === 'Reserviert für alle') return;
                        getMatchSlots(match).forEach(slot => {
                            if (getSlotPlayers(slot).includes(player)) {
                                appendIcsEvent(ics, match, slot, dtstamp, player);
                            }
                        });
                    });
                    ics.push("END:VCALENDAR");
                    const blob = new Blob([ics.join('\\r\\n')], { type: 'text/calendar;charset=utf-8;' });
                    const link = document.createElement("a");
                    link.href = URL.createObjectURL(blob);
                    link.setAttribute("download", `tennis_spielplan_${player.toLowerCase().split(' ').join('_')}.ics`);
                    document.body.appendChild(link);
                    link.click();
                    document.body.removeChild(link);
                }

                function printPage() {
                    window.print();
                }


                onMounted(() => {
                    const playerFromUrl = new URLSearchParams(window.location.search).get('spieler');
                    if (playerFromUrl && allPlayers.value.includes(playerFromUrl)) {
                        currentFilter.value = playerFromUrl;
                    }
                    nextTick(() => {
                        if (window.matchMedia('(max-width: 767px)').matches && nextMatch.value) {
                            openMatchday(nextMatch.value);
                            return;
                        }
                        const el = document.getElementById('next-match-target');
                        if (el) {
                            el.scrollIntoView({ behavior: 'smooth', block: 'center' });
                        }
                    });
                });

                return {
                    matchesData,
                    currentFilter,
                    showPastMatches,
                    selectedMatchday,
                    selectedMatchdayIndex,
                    openMatchday,
                    closeMatchday,
                    navigateMatchday,
                    hasAdjacentMatchday,
                    matchdaySlots,
                    handleMatchdayTouchStart,
                    handleMatchdayTouchEnd,
                    visibleRules,
                    allPlayers,
                    displayedPlayers,
                    topfA,
                    showTopfA,
                    playerColors,
                    filteredMatches,
                    displayedMatches,
                    nextMatch,
                    nextMatchPlayers,
                    nextMatchTimes,
                    isNextUpcoming,
                    formatShortDate,
                    formatFullDate,
                    formatPlayerBadge,
                    getRowClass,
                    setFilter,
                    togglePastMatches,
                    sortColumn,
                    sortDirection,
                    sortBy,
                    totalCosts,
                    sortedPlayerStats,
                    formatStatCost,
                    exportStatsCsv,
                    downloadPlayerIcs,
                    printPage
                };
            }
        });
        app.config.compilerOptions.delimiters = ['{{', '}}'];
        app.mount('#app');

        if ('serviceWorker' in navigator && /^https?:$/.test(window.location.protocol)) {
            window.addEventListener('load', () => {
                navigator.serviceWorker.register('./service-worker.js').catch(error => {
                    console.error('Service Worker registration failed:', error);
                });
            });
        }
    </script>
</body>
</html>"""

today_str = datetime.date.today().strftime('%d.%m.%Y')
topf_a = ["Prodehl", "Beumer", "Heyn"]
html_output = html_template.replace('/*JSON_DATA_PLACEHOLDER*/', json.dumps(matches, ensure_ascii=False, indent=4))
html_output = html_output.replace('/*RULES_JSON_PLACEHOLDER*/', json.dumps(frontend_rules_by_player, ensure_ascii=False, indent=4))
html_output = html_output.replace('/*PLAYER_STATS_JSON_PLACEHOLDER*/', json.dumps(player_stats, ensure_ascii=False, indent=4))
html_output = html_output.replace('/*TOPF_A_JSON_PLACEHOLDER*/', json.dumps(topf_a, ensure_ascii=False, indent=4))
html_output = html_output.replace('/*UPDATE_DATE_PLACEHOLDER*/', today_str)

with open('index.html', 'w', encoding='utf-8') as f:
    f.write(html_output)
print("Successfully wrote index.html with real data!")

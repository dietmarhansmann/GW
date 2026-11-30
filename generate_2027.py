from collections import Counter, defaultdict
from datetime import date
from itertools import combinations, permutations
from pathlib import Path
import json
import re
import html
import random

# Independent 2027-only generator. It deliberately does not read or write index.html.
random.seed(20270105)

PLAYERS = [
    "Beumer", "Dedores", "Hansmann", "Heyn", "Hinz", "Kissner", "Knust",
    "Kuhlhoff", "Marschollek", "Mönning", "Nolte", "Prodehl", "Quante", "Redieker",
    "Rumpf", "Trojanski", "Van de Looh", "Weber", "Wojtanowitsch",
]

# Doubles share (ratio); 0.0 means singles only. None means no fixed preference.
RATIOS = {
    "Beumer": 0.50, "Dedores": 0.0, "Hansmann": 0.30, "Heyn": 0.30,
    "Hinz": 0.50, "Kissner": 0.0, "Kuhlhoff": 0.0, "Marschollek": 0.90,
    "Knust": 0.20, "Mönning": 0.0, "Nolte": 0.0, "Prodehl": 0.60, "Quante": 0.75, "Redieker": 0.20, "Rumpf": 0.0, "Trojanski": 0.0,
    "Van de Looh": 0.0, "Wojtanowitsch": 0.0,
}

ABSENCES = {
    "Beumer": {22},
    "Dedores": {16, 17, 20, 21, 25, 26, 28},
    "Heyn": {15, 19, 23, 26, 28, 30},
    "Hinz": {30},
    "Kuhlhoff": {14, 18},
    "Marschollek": {16, 24},
    "Mönning": {14, 15},
    "Nolte": {22, 25, 29, 30},
    "Trojanski": {20},
}

# A player is not scheduled after reaching their requested number of appearances.
MAX_APPEARANCES = {"Dedores": 7, "Quante": 4}
# Knust follows a biweekly cadence with slight shifts to balance the match formats.
KNUST_DAYS = {14, 16, 18, 21, 23, 25, 28, 30}

# Manual pairings live in manual_matches_2027.json next to this script.
# Edit that JSON file, then rerun this generator; overrides are validated and
# all statistics and exports are generated from the final schedule.
MANUAL_MATCHES_FILE = Path(__file__).with_name("manual_matches_2027.json")

START_DAY, END_DAY = 14, 30
DATES = {
    n: date.fromisoformat(f"2027-{month:02d}-{day:02d}")
    for n, month, day in [
        (14, 1, 5), (15, 1, 12), (16, 1, 19), (17, 1, 26),
        (18, 2, 2), (19, 2, 9), (20, 2, 16), (21, 2, 23),
        (22, 3, 2), (23, 3, 9), (24, 3, 16), (25, 3, 23),
        (26, 3, 30), (27, 4, 6), (28, 4, 13), (29, 4, 20), (30, 4, 27),
    ]
}

# Allocate Quante's three doubles and one singles appearance across 2027.
_quante_rng = random.Random(20270105)
QUANTE_DOUBLE_DAYS = set(_quante_rng.sample([day for day in DATES if day % 2], 3))
QUANTE_SINGLE_DAY = _quante_rng.choice([day for day in DATES if day % 2 == 0])
QUANTE_DAYS = QUANTE_DOUBLE_DAYS | {QUANTE_SINGLE_DAY}


def slots_for(day):
    # Keep the existing alternating pattern: odd matchdays have a doubles match.
    if day % 2:
        return ["19:00", "19:00", "20:00", "20:00", "21:00", "21:00", "D", "D", "D", "D"]
    return ["19:00", "19:00", "20:00", "20:00", "21:00", "21:00", "20:30", "20:30"]


def choose_attendees():
    counts = Counter()
    last_played = {p: -99 for p in PLAYERS}
    attendance = {}
    for day in range(START_DAY, END_DAY + 1):
        needed = 10 if day % 2 else 8
        candidates = []
        for p in PLAYERS:
            if day in ABSENCES.get(p, set()):
                continue
            if p == "Quante" and day not in QUANTE_DAYS:
                continue
            if counts[p] >= MAX_APPEARANCES.get(p, float("inf")):
                continue
            if p == "Knust" and day not in KNUST_DAYS:
                continue
            if p in {"Knust", "Trojanski"} and day - last_played[p] < 2:
                continue
            if p == "Van de Looh" and day - last_played[p] < 4:
                continue
            # Prefer fewer appearances; tie-break toward those resting longest.
            score = counts[p] + (0.55 if last_played[p] == day - 1 else 0)
            candidates.append((score, last_played[p], random.random(), p))
        candidates.sort()
        selected = [entry[3] for entry in candidates[:needed]]
        if day in QUANTE_DAYS and "Quante" not in selected:
            selected[-1] = next(entry[3] for entry in candidates if entry[3] == "Quante")
        if len(selected) != needed:
            raise RuntimeError(f"Not enough eligible players for matchday {day}")
        attendance[day] = selected
        for p in selected:
            counts[p] += 1
            last_played[p] = day

    # Schedule Knust on a roughly biweekly cadence, reserving two doubles-format weeks.
    knust_days = sorted(KNUST_DAYS)
    for day in knust_days:
        if "Knust" in attendance[day]:
            continue
        replaceable = [
            player for player in attendance[day]
            if player != "Knust"
            and day not in ABSENCES.get(player, set())
            and (player != "Quante" or day not in QUANTE_DAYS)
            and (player != "Trojanski" or day - last_played.get(player, -99) >= 2)
            and (player != "Van de Looh" or day - last_played.get(player, -99) >= 4)
        ]
        if not replaceable:
            raise RuntimeError(f"Could not reserve alternating appearance for Knust on matchday {day}")
        replacement = max(replaceable, key=lambda player: (counts[player], last_played[player]))
        attendance[day].remove(replacement)
        attendance[day].append("Knust")
        counts[replacement] -= 1
        last_played[replacement] = max(
            (previous for previous in range(START_DAY, day) if replacement in attendance[previous]),
            default=-99,
        )
        counts["Knust"] += 1
        last_played["Knust"] = day
    return attendance


def doubles_choices(day, attendees, doubles_so_far, games_so_far, time_counts):
    if day % 2 == 0:
        return set()
    eligible = [p for p in attendees if RATIOS.get(p, None) != 0.0]
    if len(eligible) < 4:
        raise RuntimeError(f"Not enough doubles-eligible players on matchday {day}")
    best, best_score = None, float("inf")
    for choice in combinations(eligible, 4):
        if day in QUANTE_DOUBLE_DAYS and "Quante" not in choice:
            continue
        if "Knust" in choice and doubles_so_far["Knust"] >= 2:
            continue
        score = 0.0
        for p in attendees:
            future = list(time_counts[p])
            if p in choice:
                future[TIME_SLOTS.index("20:30")] += 1
                score += 100 * (max(future) - min(future)) ** 2
        for p in attendees:
            ratio = RATIOS.get(p)
            if ratio is None:
                continue
            total = games_so_far[p] + 1
            future_doubles = doubles_so_far[p] + (1 if p in choice else 0)
            # Normalize deviations so high-frequency players do not dominate.
            score += ((future_doubles - ratio * total) ** 2) / max(total, 1)
        if score < best_score:
            best, best_score = set(choice), score
    if best is None:
        raise RuntimeError(f"Not enough doubles-eligible players on matchday {day}")
    return best


TIME_SLOTS = ("19:00", "20:00", "21:00", "20:30")
# Internal scheduling constraints: these are enforced but intentionally not all shown publicly.
TIME_RULES = {"Dedores": {"19:00", "20:00"}}


def assign_time_slots(singles, time_counts, slots, fixed_matches=(), fixed_time="20:30"):
    """Assign singles matches while balancing appearances across all four court times."""
    fixed = [(fixed_time, group) for group in fixed_matches]
    best_order, best_score = None, float("inf")
    for order in permutations(range(len(singles))):
        assigned = [(slot, singles[index]) for slot, index in zip(slots, order)] + fixed
        if any(
            slot not in TIME_RULES[player]
            for slot, group in assigned
            for player in group
            if player in TIME_RULES
        ):
            continue
        score = 0
        for player in {player for _, group in assigned for player in group}:
            future = list(time_counts[player])
            for slot, group in assigned:
                if player in group:
                    future[TIME_SLOTS.index(slot)] += 1
            # Minimize each player's difference between their most and least used time.
            imbalance = max(future) - min(future)
            score += imbalance * imbalance
        score += random.random() * 0.001
        if score < best_score:
            best_order, best_score = order, score
    if best_order is None:
        raise RuntimeError("Could not assign legal court times")
    ordered = [singles[index] for index in best_order]
    for slot, group in [(slot, group) for slot, group in zip(slots, ordered)] + fixed:
        slot_index = TIME_SLOTS.index(slot)
        for player in group:
            time_counts[player][slot_index] += 1
    return ordered


def pair_up(day, attendees, double_players, pair_counts, partner_counts, time_counts=None):
    if day % 2:
        singles = [p for p in attendees if p not in double_players]
        groups = [singles[i:i + 2] for i in range(0, 6, 2)]
        doubles = list(double_players)
        best = None
        best_score = float("inf")
        for _ in range(1000):
            random.shuffle(singles)
            random.shuffle(doubles)
            s_pairs = [tuple(singles[i:i + 2]) for i in range(0, 6, 2)]
            teams = [tuple(doubles[:2]), tuple(doubles[2:])]
            score = sum(pair_counts[tuple(sorted(x))] * 10 for x in s_pairs)
            if time_counts:
                for slot, pair in zip(TIME_SLOTS[:3], s_pairs):
                    for player in pair:
                        future = list(time_counts[player])
                        future[TIME_SLOTS.index(slot)] += 1
                        score += 500 * (max(future) - min(future)) ** 2
            if "Dedores" in singles[4:]:
                continue
            if any("Dedores" in pair and set(pair) & {"Prodehl", "Beumer", "Heyn"} for pair in s_pairs):
                continue
            score += partner_counts[tuple(sorted(teams[0]))] * 12
            score += partner_counts[tuple(sorted(teams[1]))] * 12
            for a in teams[0]:
                for b in teams[1]:
                    score += pair_counts[tuple(sorted((a, b)))] * 5
            if score < best_score:
                best, best_score = (s_pairs, teams), score
        singles, teams = best
        if time_counts:
            singles = assign_time_slots(singles, time_counts, TIME_SLOTS[:3], [list(double_players)])
        for pair in singles:
            pair_counts[tuple(sorted(pair))] += 1
        partner_counts[tuple(sorted(teams[0]))] += 1
        partner_counts[tuple(sorted(teams[1]))] += 1
        for a in teams[0]:
            for b in teams[1]:
                pair_counts[tuple(sorted((a, b)))] += 1
        return singles, teams

    singles = list(attendees)
    best_pairs, best_score = None, float("inf")
    for _ in range(1200):
        random.shuffle(singles)
        pairs = [tuple(singles[i:i + 2]) for i in range(0, 8, 2)]
        if any("Dedores" in pair and set(pair) & {"Prodehl", "Beumer", "Heyn"} for pair in pairs):
            continue
        if any("Dedores" in pair for pair in pairs[2:]):
            continue
        score = sum(pair_counts[tuple(sorted(pair))] * 10 for pair in pairs)
        for slot, pair in zip(TIME_SLOTS[:3], pairs[:3]):
            for player in pair:
                future = list(time_counts[player])
                future[TIME_SLOTS.index(slot)] += 1
                score += 500 * (max(future) - min(future)) ** 2
        for player in pairs[3]:
            future = list(time_counts[player])
            future[TIME_SLOTS.index("20:30")] += 1
            score += 500 * (max(future) - min(future)) ** 2
        if score < best_score:
            best_pairs, best_score = pairs, score
    for pair in best_pairs:
        pair_counts[tuple(sorted(pair))] += 1
    return best_pairs, None


def generate_once():
    time_counts = defaultdict(lambda: [0, 0, 0, 0])
    attendance = choose_attendees()
    games, doubles_counts = Counter(), Counter()
    pair_counts, partner_counts = Counter(), Counter()
    matches = []

    for day in range(START_DAY, END_DAY + 1):
        attendees = attendance[day]
        double_players = doubles_choices(day, attendees, doubles_counts, games, time_counts)
        if day % 2:
            singles, teams = pair_up(day, attendees, double_players, pair_counts, partner_counts, time_counts)
            matches.append({"day": day, "date": DATES[day], "singles": singles, "teams": teams})
            for p in attendees:
                games[p] += 1
            for p in double_players:
                doubles_counts[p] += 1
            # A doubles participant is fixed at 20:30, so rotate the other three slots
            # among as many attendees as possible to compensate for that fixed assignment.
        else:
            singles = pair_up(day, attendees, set(), pair_counts, partner_counts, time_counts)[0]
            singles = assign_time_slots(
                singles[:3], time_counts, TIME_SLOTS[:3], [singles[3]], fixed_time="20:30"
            ) + [singles[3]]
            matches.append({"day": day, "date": DATES[day], "singles": singles, "teams": None})
            for p in attendees:
                games[p] += 1

    return matches


def optimize_time_slots(matches):
    """Globally rebalance match-time assignments without changing players or matchups."""
    def counts_for(schedule):
        counts = defaultdict(lambda: [0, 0, 0, 0])
        for match in schedule:
            for slot, pair in zip(TIME_SLOTS[:3], match["singles"][:3]):
                for player in pair:
                    counts[player][TIME_SLOTS.index(slot)] += 1
            final_players = ([player for team in match["teams"] for player in team]
                             if match["teams"] else match["singles"][3])
            for player in final_players:
                counts[player][TIME_SLOTS.index("20:30")] += 1
        return counts

    def score(schedule):
        counts = counts_for(schedule)
        total_score = 0.0
        for player, values in counts.items():
            allowed = sorted(TIME_SLOTS.index(slot) for slot in TIME_RULES.get(player, TIME_SLOTS))
            active = [values[index] for index in allowed]
            target = sum(active) / len(allowed)
            total_score += sum((value - target) ** 2 for value in active)
        return total_score

    current_score = score(matches)
    for _ in range(12):
        improved = False
        for match in matches:
            movable = 3 if match["teams"] else 4
            original = list(match["singles"][:movable])
            best_order, best_score = original, current_score
            for order in permutations(original):
                match["singles"][:movable] = order
                legal = all(
                    slot in TIME_RULES.get(player, TIME_SLOTS)
                    for slot, pair in zip(TIME_SLOTS[:3], match["singles"][:3])
                    for player in pair
                )
                if not match["teams"]:
                    legal = legal and all(
                        "20:30" in TIME_RULES.get(player, TIME_SLOTS)
                        for player in match["singles"][3]
                    )
                if legal:
                    candidate_score = score(matches)
                    if candidate_score < best_score - 1e-9:
                        best_order, best_score = list(order), candidate_score
            match["singles"][:movable] = best_order
            if best_score < current_score - 1e-9:
                current_score = best_score
                improved = True
        if not improved:
            break
    return matches


def apply_manual_overrides(matches):
    """Apply optional, explicit 2027 pairings from the adjacent JSON file."""
    if not MANUAL_MATCHES_FILE.exists():
        return matches

    overrides = json.loads(MANUAL_MATCHES_FILE.read_text(encoding="utf-8"))
    if not isinstance(overrides, dict):
        raise ValueError(f"{MANUAL_MATCHES_FILE.name} must contain a JSON object")

    by_day = {match["day"]: match for match in matches}
    for day_text, override in overrides.items():
        if str(day_text).startswith("_"):
            continue  # Reserved for explanatory comments and copyable examples.
        try:
            day = int(day_text)
        except (TypeError, ValueError) as error:
            raise ValueError(f"Invalid matchday key in {MANUAL_MATCHES_FILE.name}: {day_text!r}") from error
        if day not in by_day:
            raise ValueError(f"Manual override references unknown matchday {day}")
        if not isinstance(override, dict) or "singles" not in override or "teams" not in override:
            raise ValueError(f"Matchday {day} override must define both 'singles' and 'teams'")
        by_day[day]["singles"] = [tuple(pair) for pair in override["singles"]]
        by_day[day]["teams"] = (
            [tuple(team) for team in override["teams"]]
            if override["teams"] is not None else None
        )

    return matches


def generate():
    best_schedule, best_score = None, float("inf")
    for _ in range(300):
        try:
            candidate = generate_once()
        except RuntimeError:
            continue
        candidate = optimize_time_slots(candidate)
        counts = defaultdict(lambda: [0, 0, 0, 0])
        for match in candidate:
            for slot, pair in zip(TIME_SLOTS[:3], match["singles"][:3]):
                for player in pair:
                    counts[player][TIME_SLOTS.index(slot)] += 1
            final_players = ([player for team in match["teams"] for player in team]
                             if match["teams"] else match["singles"][3])
            for player in final_players:
                counts[player][TIME_SLOTS.index("20:30")] += 1
        if any(
            max(values) - min(values) > 3
            for player, values in counts.items()
            if player not in TIME_RULES
        ):
            continue
        time_score = 0
        for player, values in counts.items():
            if player in TIME_RULES:
                continue
            # Compare this player's slots to the ideal integer split for their games.
            total = sum(values)
            quotient, remainder = divmod(total, len(TIME_SLOTS))
            ideal = [quotient + (1 if index < remainder else 0) for index in range(len(TIME_SLOTS))]
            time_score += sum((actual - target) ** 2 for actual, target in zip(values, ideal))

        games, doubles = Counter(), Counter()
        for match in candidate:
            for pair in match["singles"]:
                games.update(pair)
            if match["teams"]:
                for team in match["teams"]:
                    games.update(team)
                    doubles.update(team)
        ratio_score = sum(
            ((doubles[player] - ratio * games[player]) ** 2) / max(games[player], 1)
            for player, ratio in RATIOS.items()
            if games[player] and player != "Knust"
        )
        score = time_score + 20 * ratio_score
        if score < best_score:
            best_schedule, best_score = candidate, score
    if best_schedule is None:
        raise RuntimeError("Could not generate a valid 2027 schedule")
    return best_schedule


def validate(matches):
    games, doubles = Counter(), Counter()
    last = {}
    for m in matches:
        day = m["day"]
        if day % 2:
            attendees = [p for pair in m["singles"] for p in pair] + [p for team in m["teams"] for p in team]
        else:
            attendees = [p for pair in m["singles"] for p in pair]
        assert len(attendees) == (10 if day % 2 else 8)
        assert len(attendees) == len(set(attendees)), f"Double booking on #{day}"
        assert not (set(attendees) & {p for p, days in ABSENCES.items() if day in days}), f"Absence violation #{day}"
        if day in QUANTE_DAYS:
            assert "Quante" in attendees, f"Quante missing from reserved matchday #{day}"
            if day in QUANTE_DOUBLE_DAYS:
                assert "Quante" in [p for team in m["teams"] for p in team], f"Quante not in doubles on #{day}"
            else:
                assert not any("Quante" in team for team in (m["teams"] or [])), f"Quante scheduled in doubles on #{day}"
        else:
            assert "Quante" not in attendees, f"Quante scheduled outside reserved matchdays #{day}"
        for player, maximum in MAX_APPEARANCES.items():
            assert games[player] + attendees.count(player) <= maximum, f"{player} exceeds {maximum} appearances"
        if "Dedores" in attendees:
            if day % 2:
                assert all("Dedores" not in team for team in m["teams"])
                assert any("Dedores" in pair for pair in m["singles"])
            else:
                assert "Dedores" in [p for pair in m["singles"][:2] for p in pair], f"Dedores outside allowed time #{day}"
        for time, pair in zip(TIME_SLOTS[:3], m["singles"][:3]):
            for player in pair:
                if player in TIME_RULES:
                    assert time in TIME_RULES[player], f"Time rule violation for {player} on #{day}"
        fourth = ([player for team in m["teams"] for player in team] if m["teams"]
                  else m["singles"][3])
        for player in fourth:
            if player in TIME_RULES:
                assert "20:30" in TIME_RULES[player], f"Time rule violation for {player} on #{day}"
        for pair in m["singles"]:
            games.update(pair)
            if "Dedores" in pair:
                assert not (set(pair) & {"Prodehl", "Beumer", "Heyn"}), f"Topf A pairing #{day}"
        if m["teams"]:
            for team in m["teams"]:
                doubles.update(team)
                games.update(team)
            for team in m["teams"]:
                assert not (set(team) & {p for p, ratio in RATIOS.items() if ratio == 0.0}), f"Singles-only in doubles #{day}"
            assert "Dedores" not in [p for team in m["teams"] for p in team]
        if "Trojanski" in attendees:
            assert day - last.get("Trojanski", -99) >= 2
            last["Trojanski"] = day
        if "Van de Looh" in attendees:
            assert day - last.get("Van de Looh", -99) >= 4
            last["Van de Looh"] = day
    time_counts = defaultdict(lambda: [0, 0, 0, 0])
    for match in matches:
        for slot, pair in zip(TIME_SLOTS[:3], match["singles"][:3]):
            for player in pair:
                time_counts[player][TIME_SLOTS.index(slot)] += 1
        fourth = ([player for team in match["teams"] for player in team] if match["teams"]
                  else match["singles"][3])
        for player in fourth:
            time_counts[player][TIME_SLOTS.index("20:30")] += 1
    for player, counts in time_counts.items():
        if player not in TIME_RULES:
            assert max(counts) - min(counts) <= 3, f"Unbalanced court times for {player}: {counts}"
    knust_days = [m["day"] for m in matches if any("Knust" in pair for pair in m["singles"]) or (m["teams"] and any("Knust" in team for team in m["teams"]))]
    assert knust_days == sorted(KNUST_DAYS), f"Knust cadence violation: {knust_days}"
    knust_doubles = sum(
        bool(m["teams"]) and any("Knust" in team for team in m["teams"])
        for m in matches
    )
    assert knust_doubles <= 2, f"Knust exceeds the 20% doubles target: {knust_doubles} doubles in {len(knust_days)} appearances"
    assert len(matches) == 17
    return games, doubles


def render(matches, games, doubles):
    rows = []
    for m in matches:
        singles = m["singles"]
        s = [f"{html.escape(a)} vs {html.escape(b)}" for a, b in singles]
        if m["teams"]:
            t1, t2 = m["teams"]
            court2 = f"<span class='team'>{html.escape(t1[0])} &amp; {html.escape(t1[1])}</span><br>vs<br><span class='team'>{html.escape(t2[0])} &amp; {html.escape(t2[1])}</span>"
            slots = s + [court2]
        else:
            slots = s[:3] + [s[3]]
        rows.append(
            f"<tr><th>#{m['day']}</th><td>{m['date'].strftime('%d.%m.%Y')}</td>"
            + "".join(f"<td>{v}</td>" for v in slots) + "</tr>"
        )

    stat_rows = []
    for p in PLAYERS:
        total = games[p]
        dcount = doubles[p]
        ratio = round(100 * dcount / total) if total else 0
        wanted = RATIOS.get(p)
        preference = f"{round(wanted * 100)}%" if wanted is not None else "–"
        stat_rows.append(
            f"<tr><td>{html.escape(p)}</td><td>{total}</td><td>{total-dcount}</td>"
            f"<td>{dcount}</td><td>{ratio}%</td><td>{preference}</td></tr>"
        )

    return f'''<!doctype html>
<html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Tennis-Spielplan 2027</title>
<style>
:root{{--ink:#172b27;--muted:#586a64;--line:#d8e2dd;--paper:#fff;--bg:#f2f6f3;--green:#146b4b;--soft:#e8f2ec;--accent:#cb8b35}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif;padding:28px}}
main{{max-width:1200px;margin:0 auto}}header,.card{{background:var(--paper);border:1px solid var(--line);border-radius:14px;padding:22px;margin-bottom:18px;box-shadow:0 5px 20px #1735280b}}
h1{{font-size:clamp(1.5rem,4vw,2.2rem);margin:0 0 4px}}h2{{font-size:1.1rem;margin:0 0 14px;color:var(--green)}}p{{margin:7px 0;color:var(--muted)}}.notice{{border-left:4px solid var(--accent);background:#fff7e8;padding:12px 14px;border-radius:7px;color:#634619;margin-top:16px}}
.table-wrap{{overflow-x:auto}}table{{border-collapse:collapse;width:100%;min-width:760px}}th,td{{padding:10px 12px;border-bottom:1px solid var(--line);text-align:left;vertical-align:middle}}thead th{{background:var(--soft);color:var(--green);font-size:.84rem;white-space:nowrap}}tbody tr:nth-child(even){{background:#f8faf8}}tbody th{{white-space:nowrap;color:var(--green)}}.team{{font-weight:600}}.stats td:first-child{{font-weight:600}}.legend{{font-size:.9rem}}footer{{text-align:center;color:var(--muted);font-size:.83rem;padding:10px}}button{{border:0;background:var(--green);color:white;border-radius:8px;padding:9px 14px;font:inherit;cursor:pointer}}
@media(max-width:640px){{body{{padding:12px}}header,.card{{padding:16px;border-radius:10px}}th,td{{padding:8px}}}}
@media print{{body{{padding:0;background:white}}header,.card{{box-shadow:none;break-inside:avoid}}button{{display:none}}thead{{display:table-header-group}}tr{{break-inside:avoid}}}}
</style></head><body><main>
<header><button onclick="window.print()">Drucken / als PDF speichern</button><h1>🎾 Tennis-Spielplan – 2. Saisonhälfte 2027</h1>
<p>Spieltage 14–30 · 05.01.2027 bis 27.04.2027 · 19:00, 20:00, 21:00 und 20:30 Uhr</p>
<div class="notice"><strong>Abgrenzung:</strong> Diese eigenständige Planung enthält ausschließlich Spieltage 14–30. Der bestehende Plan und die festgelegten Regeln für 2026 wurden nicht verändert. Quante ist 2027 mit drei Doppel- und einem Einzel-Einsatz eingeplant.</div></header>
<section class="card"><h2>Spieltermine und Paarungen</h2><div class="table-wrap"><table><thead><tr><th>Spieltag</th><th>Datum</th><th>19:00</th><th>20:00</th><th>21:00</th><th>Platz 2 · 20:30</th></tr></thead><tbody>{''.join(rows)}</tbody></table></div>
<p class="legend">Ungerade Spieltage: Doppel auf Platz 2. Gerade Spieltage: Einzel auf Platz 2. Die Wünsche zu Einzel/Doppel werden soweit mit den verfügbaren Spieltypen vereinbar berücksichtigt.</p></section>
<section class="card"><h2>Einsatzübersicht 2027</h2><div class="table-wrap"><table class="stats"><thead><tr><th>Spieler</th><th>Einsätze</th><th>Einzel</th><th>Doppel</th><th>Doppelanteil</th><th>Wunsch Doppel</th></tr></thead><tbody>{''.join(stat_rows)}</tbody></table></div>
<p>Quoten sind Präferenzen, keine Garantie; der feste Spielrhythmus, Abwesenheiten und das wechselnde Einzel-/Doppelformat begrenzen die erreichbaren Anteile.</p></section>
<footer>Eigenständiger 2027-Spielplan · Quelldaten: Saisontermine 14–30 aus der Arbeitsmappe</footer>
</main></body></html>'''


def render_matching_2026(schedule, games, doubles):
    colors = {
        "Beumer": "#bfdbfe", "Dedores": "#fecaca", "Hansmann": "#fef08a", "Heyn": "#bbf7d0",
        "Hinz": "#fed7aa", "Kissner": "#e9d5ff", "Knust": "#e2e8f0", "Kuhlhoff": "#a5f3fc",
        "Marschollek": "#fbcfe8", "Mönning": "#c7d2fe", "Nolte": "#d9f99d", "Prodehl": "#99f6e4", "Quante": "#fde68a",
        "Redieker": "#fecdd3", "Rumpf": "#fed7aa", "Trojanski": "#cbd5e1", "Van de Looh": "#bae6fd",
        "Weber": "#ddd6fe", "Wojtanowitsch": "#a7f3d0",
    }

    def badge(player):
        color = colors.get(player, "#e2e8f0")
        return f'<button class="player-badge" data-player="{html.escape(player)}" style="background:{color};border-color:{color}">{html.escape(player)}</button>'

    rows = []
    for match in schedule:
        day, when = match["day"], match["date"]
        singles = match["singles"]
        cells = []
        for pair in (singles[:1], singles[1:2], singles[2:3]):
            cells.append("<br>".join(f"{badge(a)} <span class='vs'>vs</span> {badge(b)}" for a, b in pair))
        if match["teams"]:
            a, b = match["teams"]
            court = f"{badge(a[0])} {badge(a[1])}<br><span class='vs'>vs</span><br>{badge(b[0])} {badge(b[1])}"
        else:
            a, b = singles[3]
            court = f"{badge(a)} <span class='vs'>vs</span> {badge(b)}"
        players = sorted({p for pair in singles for p in pair} | ({p for team in match["teams"] for p in team} if match["teams"] else set()))
        rows.append(
            f'<tr data-players="|{"|".join(html.escape(p) for p in players)}|">'
            f'<td class="date"><b>#{day}</b><span>{when.strftime("%a, %d.%m.%Y")}</span></td>'
            + "".join(f"<td>{cell}</td>" for cell in cells)
            + f"<td>{court}</td></tr>"
        )

    stats = []
    for player in PLAYERS:
        total, dcount = games[player], doubles[player]
        share = round(100 * dcount / total) if total else 0
        ratio = RATIOS.get(player)
        target = f"{round(ratio * 100)}% Doppel" if ratio is not None else "Keine Quote festgelegt"
        stats.append(f"<tr><td>{badge(player)}</td><td>{total}</td><td>{total-dcount}</td><td>{dcount}</td><td>{share}%</td><td>{target}</td></tr>")

    rules = {
        "Beumer": ["50% Einzel / 50% Doppel.", {"label": "Abwesend", "items": ["02.03.2027"]}],
        "Dedores": ["Nur Einzel."],
        "Allgemeine Regeln": ["Für Spieler ohne Zeit-Sonderregel werden die Einsätze möglichst gleichmäßig auf 19:00, 20:00, 21:00 und 20:30 Uhr verteilt.", "Kostenanteil je Einzel-Einsatz: 0,50.", "Kostenanteil je Doppel-Einsatz: 1,50 werden auf 4 Spieler verteilt (= 0,375 je Spieler).", "Gesamtkosten je Spieler: (Einzel-Einsätze × 0,50) + (Doppel-Einsätze × 0,375), aufsummiert über alle Spieltage der zweiten Saisonhälfte 2027."],
        "Hansmann": ["Ca. 70% Einzel / 30% Doppel."],
        "Heyn": ["75% Einzel / 25% Doppel."],
        "Hinz": ["50% Einzel / 50% Doppel.", {"label": "Abwesend", "items": ["27.04.2027"]}],
        "Kissner": ["Nur Einzel."],
        "Kuhlhoff": ["Nur Einzel.", {"label": "Abwesend", "items": ["05.01.2027", "02.02.2027"]}],
        "Marschollek": ["Ca. 90% Doppel.", {"label": "Abwesend", "items": ["19.01.2027", "16.03.2027"]}],
        "Mönning": ["Nur Einzel.", {"label": "Abwesend", "items": ["05.01.2027", "12.01.2027"]}],
        "Nolte": ["Nur Einzel."],
        "Prodehl": ["Ca. 60% Doppel."],
        "Quante": ["Drei Doppel-Einsätze und ein Einzel-Einsatz in der zweiten Saisonhälfte 2027."],
        "Redieker": ["80% Einzel / 20% Doppel."],
        "Rumpf": ["Nur Einzel."],
        "Trojanski": ["Nur Einzel.", "Mindestens ein Spieltag Pause zwischen Einsätzen.", {"label": "Abwesend", "items": ["16.02.2027"]}],
        "Van de Looh": ["Nur Einzel.", "Mindestens drei Spieltage Pause zwischen Einsätzen."],
        "Knust": ["Grundsätzlich alle zwei Wochen; einzelne Verschiebungen für Formatbalance.", "80% Einzel / 20% Doppel."],
        "Wojtanowitsch": ["Nur Einzel."],
    }
    player_chips = "".join(
        f'<button class="player-badge" data-filter="{html.escape(p)}" data-player="{html.escape(p)}" style="background:{colors[p]};border-color:{colors[p]}">{html.escape(p)}</button>'
        for p in PLAYERS
    )
    rules_html = "".join(
        f'<div class="bg-gray-50 border border-gray-200 rounded p-2.5 text-xs"><strong>{html.escape(player)}</strong><ul class="list-disc list-inside text-gray-600 text-[11px] space-y-1">'
        + "".join(
            f"<li>{html.escape(rule['label'])}:<ul class=\"list-disc list-inside pl-3 mt-1 space-y-0.5\">"
            + "".join(f"<li>{html.escape(item)}</li>" for item in rule["items"])
            + "</ul></li>"
            if isinstance(rule, dict)
            else f"<li>{html.escape(rule)}</li>"
            for rule in player_rules
        )
        + "</ul></div>"
        for player, player_rules in rules.items()
    )

    return f'''<!DOCTYPE html>
<html lang="de"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Tennis-Spielplan zweite Saisonhälfte 2027</title>
<script src="https://cdn.tailwindcss.com"></script>
<style>
body{{font-family:Inter,Arial,sans-serif;background:#f3f4f6;color:#1f2937}}.player-badge{{display:inline-block;border:1px solid;border-radius:5px;padding:2px 6px;font-size:11px;font-weight:700;color:#111827;white-space:nowrap;cursor:pointer}}.vs{{font-size:10px;color:#9ca3af}}.schedule td{{vertical-align:middle}}.date span{{display:block;font-size:11px;white-space:nowrap}}.filter-chip{{border:0;background:none;padding:0}}tr.dimmed{{opacity:.23}}tr[hidden]{{display:none}}
@media(max-width:767px){{.player-badge{{font-size:10px;padding:2px 4px}}.date span{{font-size:9px}}.schedule td{{padding:4px 3px!important}}}}
@media print{{.no-print{{display:none!important}}body{{background:white!important}}}}
</style></head><body class="min-h-screen p-2 md:p-3">
<div class="max-w-[98%] mx-auto">
<div class="bg-white border border-emerald-200 rounded-lg px-3 py-2 mb-2.5 shadow-sm text-xs flex flex-wrap justify-between items-center gap-2 no-print">
<div class="flex items-center gap-3 text-gray-700 font-medium"><span>📊 <b>17</b> Spieltage · Saison 2026/2027</span><span>•</span><span>👥 <b>19</b> Spieler im Kader 2027</span><span>•</span><span class="text-emerald-800 font-semibold">⭐ 2. Saisonhälfte · Spieltage 14–30</span></div>
<div class="flex items-center gap-2"><a href="index.html" class="bg-blue-100 hover:bg-blue-200 text-blue-800 px-2.5 py-1.5 rounded-lg text-xs font-semibold border border-blue-300">↩ Spielplan 2026</a><button onclick="window.print()" class="bg-gray-100 hover:bg-gray-200 px-2.5 py-1.5 rounded-lg border">🖨️ Drucken</button></div></div>
<div class="bg-white border border-gray-200 rounded-lg p-2.5 mb-2.5 shadow-sm no-print"><div class="font-bold text-xs uppercase tracking-wider text-gray-700 mb-2">Spieler anklicken zum Filtern</div><button class="filter-chip" data-filter="ALL"><span class="player-badge" style="background:#111827;color:white;border-color:#111827">Alle</span></button> {player_chips}</div>
<div class="bg-white border border-gray-200 rounded-lg shadow-sm overflow-x-auto mb-2.5"><table id="schedule-table" class="schedule w-full text-left border-collapse text-xs table-auto"><thead><tr class="bg-gray-100 text-gray-600 uppercase text-[10px] tracking-wider"><th class="py-2 px-1">Spieltag / Datum</th><th class="py-2 px-1.5">19:00 Uhr</th><th class="py-2 px-1.5">20:00 Uhr</th><th class="py-2 px-1.5">21:00 Uhr</th><th class="py-2 px-1.5">Doppel / Einzel (20:30)</th></tr></thead><tbody class="divide-y divide-gray-200">{''.join(rows)}</tbody></table></div>
<div class="no-print bg-white border border-emerald-200 rounded-lg p-3 mb-2.5 shadow-sm"><h2 class="text-xs font-bold uppercase tracking-wider text-emerald-800 mb-2">📊 Spieler-Statistik-Matrix (2027)</h2><div class="overflow-x-auto"><table class="w-full text-left border-collapse text-xs"><thead><tr class="bg-emerald-800 text-white"><th class="p-2">Spieler</th><th class="p-2">Gesamt</th><th class="p-2">Einzel</th><th class="p-2">Doppel</th><th class="p-2">Doppel-Anteil</th><th class="p-2">Wunsch</th></tr></thead><tbody class="divide-y divide-gray-100">{''.join(stats)}</tbody></table></div></div>
<div class="no-print bg-white border border-emerald-200 rounded-lg p-3 shadow-sm"><h2 class="text-xs font-bold uppercase tracking-wider text-emerald-800 mb-2">📋 Aktive Spielerregeln & Abwesenheiten · 2027</h2><div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-2">{rules_html}</div><p class="mt-3 text-[11px] text-gray-500">Die 2026er Regeln und Spieltermine bleiben unverändert. Ungerade Spieltage: Doppel auf Platz 2; gerade Spieltage: Einzel.</p></div>
</div><script>
document.querySelectorAll('[data-filter]').forEach(button=>button.addEventListener('click',()=>{{const player=button.dataset.filter;document.querySelectorAll('#schedule-table tbody tr').forEach(row=>{{const match=player==='ALL'||row.dataset.players.includes('|'+player+'|');row.hidden=!match;row.classList.toggle('dimmed',!match)}})}}));
</script></body></html>'''


# ---------------------------------------------------------------------------
# 2027-spezifische Ergänzungen für die aus index.html abgeleitete Seite.
# Werden in render_from_2026_template über strikt geprüfte Anker eingesetzt.
# ---------------------------------------------------------------------------
SEASON_2027_CSS = """    <style id="season-2027">
        /* Saison-Akzent 2027: Petrol statt 2026-Grün */
        .schedule-overview { border-color: rgba(165, 243, 252, .3); background: linear-gradient(115deg, #0b3550 0%, #0f5f73 62%, #12796d 100%); box-shadow: 0 14px 34px rgba(12, 74, 110, .18); }
        .schedule-overview .overview-copy .text-emerald-800 { color: #cffafe; }
        .schedule-overview a[href='anleitung.html'] { background: #d5f3f8; color: #0b3550; }
        .year-switcher [aria-current="page"], .dark .year-switcher [aria-current="page"] { background: #0f5f73; }
        .season-badge { display: inline-flex; align-items: center; min-height: 27px; padding: 4px 11px; border: 1px solid #a5dfe8; border-radius: 999px; background: #e6f6f9; color: #0b4a5c; font-size: .74rem; font-weight: 750; letter-spacing: .01em; white-space: nowrap; }
        .dark .season-badge { border-color: #24576a; background: #102a33; color: #a5f3fc; }
        #schedule-table thead th, .statistics-card thead tr { background: #0f4c5c; }
        .dark #schedule-table thead th { background: #0d3a46; }

        /* Monatstrenner (Punkt 5) */
        #schedule-table tbody tr.month-separator td { padding: 7px 14px; background: #eef7f9; color: #0f5f73; font-size: 10px; font-weight: 800; letter-spacing: .12em; text-transform: uppercase; }
        #schedule-table tbody tr.month-separator td span { position: sticky; left: 12px; }
        .dark #schedule-table tbody tr.month-separator td { background: #132c34; color: #a5f3fc; }

        /* Abwesenheit des gefilterten Spielers (Punkt 2) */
        #schedule-table tbody tr.is-absent-row { background: repeating-linear-gradient(135deg, #f8fafc 0 9px, #eef2f6 9px 18px) !important; }
        .dark #schedule-table tbody tr.is-absent-row { background: repeating-linear-gradient(135deg, #1f2937 0 9px, #18212e 9px 18px) !important; }
        .absence-pill { display: inline-flex; margin-top: 4px; padding: 1px 7px; border: 1px solid #cbd5e1; border-radius: 999px; background: #fff; color: #475569; font-size: 9px; font-weight: 800; letter-spacing: .04em; text-transform: uppercase; white-space: nowrap; }
        .dark .absence-pill { border-color: #475569; background: #111827; color: #cbd5e1; }

        /* Spieler-Überblick (Punkt 3) */
        .player-overview { display: flex; flex-wrap: wrap; align-items: center; gap: 6px 14px; margin-top: 10px; padding: 9px 12px; border: 1px solid #c7e6ec; border-radius: 12px; background: #f1f9fb; color: #234650; font-size: 12px; }
        .player-overview b { color: #0b3550; font-weight: 750; }
        .player-overview-name { font-weight: 800; color: #0b3550; }
        .player-overview-time { display: inline-flex; align-items: center; gap: 4px; font-weight: 750; white-space: nowrap; }
        .dark .player-overview { border-color: #24576a; background: #102a33; color: #cfe8ee; }
        .dark .player-overview b, .dark .player-overview-name { color: #e0f7fb; }

        /* Uhrzeiten-Verteilung (Punkt 1) */
        .time-dot { display: inline-block; width: 8px; height: 8px; flex: 0 0 8px; border-radius: 50%; }
        .time-dist { display: flex; flex-direction: column; gap: 4px; min-width: 150px; }
        .time-dist-bar { display: flex; height: 8px; overflow: hidden; border-radius: 999px; background: #e5e7eb; }
        .time-dist-bar span { flex-basis: 0; min-width: 0; }
        .time-dist-bar span + span { border-left: 1px solid rgba(255, 255, 255, .85); }
        .time-dist-meta { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
        .time-dist-nums { display: inline-flex; gap: 7px; color: #374151; font-size: 11px; font-weight: 700; font-variant-numeric: tabular-nums; }
        .time-dist-nums > span { display: inline-flex; align-items: center; gap: 3px; }
        .time-dist-state { padding: 1px 7px; border-radius: 999px; font-size: 9px; font-weight: 800; white-space: nowrap; }
        .time-dist-state.is-ok { background: #dcfce7; color: #166534; }
        .time-dist-state.is-warn { background: #fef3c7; color: #92400e; }
        .time-dist-state.is-bad { background: #fee2e2; color: #991b1b; }
        .time-dist-state.is-rule, .time-dist-state.is-none { background: #e5e7eb; color: #374151; }
        .time-dist-legend { display: flex; flex-wrap: wrap; align-items: center; gap: 4px 12px; margin: -2px 0 8px; color: #6b7280; font-size: 10px; }
        .time-dist-legend > span { display: inline-flex; align-items: center; gap: 4px; }
        .dark .time-dist-bar { background: #374151; }
        .dark .time-dist-bar span + span { border-left-color: rgba(17, 24, 39, .85); }
        .dark .time-dist-nums { color: #d1d5db; }
        .dark .time-dist-legend { color: #9ca3af; }
        @media print { .player-overview, .month-separator { display: none !important; } }
    </style>
"""

PLAYER_OVERVIEW_HTML = """                <div v-if="playerOverview" class="player-overview" aria-live="polite">
                    <span class="player-overview-name">{{ playerOverview.name }}</span>
                    <span v-if="playerOverview.next"><b>Nächstes Spiel:</b> {{ playerOverview.next.when }} · {{ playerOverview.next.date }} · <span class="player-overview-time"><i class="time-dot" :style="{ background: seasonTimeColors[playerOverview.next.time] }"></i>{{ playerOverview.next.time }} Uhr</span> · {{ playerOverview.next.type }}{{ playerOverview.next.withText ? ' ' + playerOverview.next.withText : '' }}</span>
                    <span v-else>Keine weiteren Spiele geplant.</span>
                    <span><b>Einsätze:</b> {{ playerOverview.remaining }} von {{ playerOverview.total }} noch offen</span>
                    <span v-if="playerOverview.rhythm"><b>Rhythmus:</b> {{ playerOverview.rhythm }}</span>
                    <span v-if="playerOverview.nextAbsence"><b>Nächste Abwesenheit:</b> {{ playerOverview.nextAbsence }}</span>
                </div>
"""

TIME_CELL_HTML = """                            <td class="p-2">
                                <div class="time-dist" :title="seasonTimes.map((t, i) => `${t}: ${stat.time.values[i]}`).join(' · ')">
                                    <div class="time-dist-bar" role="img" :aria-label="'Einsätze je Uhrzeit: ' + seasonTimes.map((t, i) => `${t} ${stat.time.values[i]}`).join(', ')">
                                        <span v-for="(t, i) in seasonTimes" :key="t" :style="{ flexGrow: stat.time.values[i], background: seasonTimeColors[t] }"></span>
                                    </div>
                                    <div class="time-dist-meta">
                                        <span class="time-dist-nums"><span v-for="(t, i) in seasonTimes" :key="t"><i class="time-dot" :style="{ background: seasonTimeColors[t] }"></i>{{ stat.time.values[i] }}</span></span>
                                        <span class="time-dist-state" :class="'is-' + stat.time.level" :title="stat.time.note">{{ timeLevelLabel(stat.time) }}</span>
                                    </div>
                                </div>
                            </td>
"""

TIME_LEGEND_HTML = """            <p class="time-dist-legend">
                <span>Uhrzeiten:</span>
                <span v-for="t in seasonTimes" :key="t"><i class="time-dot" :style="{ background: seasonTimeColors[t] }"></i>{{ t }}</span>
                <span>· „ausgeglichen“ = so gleichmäßig wie möglich verteilt (Doppel finden immer um 20:30 statt)</span>
            </p>
"""

SEASON_2027_JS = """                // ---- 2027: Uhrzeiten-Verteilung, Abwesenheiten, Spieler-Überblick, Monatstrenner ----
                const seasonTimes = ['19:00', '20:00', '21:00', '20:30'];
                const seasonTimeColors = { '19:00': '#facc15', '20:00': '#f97316', '21:00': '#dc2626', '20:30': '#2563eb' };

                const timeDistribution = computed(() => {
                    const counts = {};
                    matchesData.forEach(match => {
                        matchdaySlots(match).forEach(slot => {
                            const isDouble = slot.teams.some(team => team.length > 1);
                            slot.teams.flat().forEach(player => {
                                if (!counts[player]) counts[player] = { ...Object.fromEntries(seasonTimes.map(t => [t, 0])), doubles: 0 };
                                counts[player][slot.time] += 1;
                                if (isDouble) counts[player].doubles += 1;
                            });
                        });
                    });
                    return counts;
                });

                function timeBalance(name) {
                    const counts = timeDistribution.value[name] || {};
                    const values = seasonTimes.map(t => counts[t] || 0);
                    const total = values.reduce((sum, value) => sum + value, 0);
                    // Doppel finden immer um 20:30 statt. Bewertet wird daher die Abweichung
                    // von der bestmöglichen Verteilung bei dieser Anzahl Doppel-Einsätze.
                    const doubles = counts.doubles || 0;
                    const fair = Math.max(Math.ceil(total / seasonTimes.length), doubles);
                    const rest = total - Math.min(fair, total);
                    const restValues = [0, 1, 2].map(i => Math.floor(rest / 3) + (i < rest % 3 ? 1 : 0));
                    const bestValues = doubles > Math.ceil(total / seasonTimes.length)
                        ? [...restValues, doubles]
                        : seasonTimes.map((_, i) => Math.floor(total / 4) + (i < total % 4 ? 1 : 0));
                    const bestSpread = total ? Math.max(...bestValues) - Math.min(...bestValues) : 0;
                    // Anzahl Einsätze, die verlegt werden müssten, um die bestmögliche Verteilung zu erreichen.
                    const desc = list => [...list].sort((x, y) => y - x);
                    const bestSorted = desc(bestValues);
                    const moves = desc(values).reduce((sum, value, i) => sum + Math.max(0, value - bestSorted[i]), 0);
                    let note = season2027.timeNotes[name] || '';
                    let level = 'none';
                    if (total) level = note ? 'rule' : (moves === 0 ? 'ok' : (moves === 1 ? 'warn' : 'bad'));
                    if (!note && bestSpread > 1) note = `${doubles} Doppel-Einsätze finden um 20:30 statt`;
                    if (!note && moves) note = `${moves} Einsatz/Einsätze zu verlegen für eine optimale Verteilung`;
                    return { values, total, spread: moves, level, note };
                }

                function timeLevelLabel(balance) {
                    return {
                        ok: 'ausgeglichen',
                        warn: 'leicht ungleich',
                        bad: 'ungleich',
                        rule: 'Sonderregel',
                        none: '–'
                    }[balance.level];
                }

                const absenceSets = Object.fromEntries(
                    Object.entries(season2027.absences).map(([player, dates]) => [player, new Set(dates)])
                );

                function isFilteredPlayerAbsent(m) {
                    const player = currentFilter.value;
                    return player !== 'ALL' && !!absenceSets[player] && absenceSets[player].has(m.date);
                }

                const filteredAbsenceCount = computed(() => matchesData.filter(isFilteredPlayerAbsent).length);

                function monthLabel(idx) {
                    const list = displayedMatches.value;
                    const m = list[idx];
                    if (!m || (idx > 0 && list[idx - 1].date.slice(0, 7) === m.date.slice(0, 7))) return '';
                    return new Date(`${m.date}T00:00:00`).toLocaleDateString('de-DE', { month: 'long', year: 'numeric' });
                }

                function formatWeekdayDate(dateStr) {
                    return new Date(`${dateStr}T00:00:00`).toLocaleDateString('de-DE', { weekday: 'short', day: '2-digit', month: '2-digit', year: 'numeric' });
                }

                function relativeWhen(dateStr) {
                    const days = Math.round((new Date(`${dateStr}T00:00:00`) - new Date(`${getTodayDateString()}T00:00:00`)) / 86400000);
                    if (days <= 0) return 'heute';
                    if (days === 1) return 'morgen';
                    if (days < 7) return `in ${days} Tagen`;
                    const weeks = Math.round(days / 7);
                    return weeks === 1 ? 'in 1 Woche' : `in ${weeks} Wochen`;
                }

                const playerOverview = computed(() => {
                    const name = currentFilter.value;
                    if (name === 'ALL') return null;
                    const todayStr = getTodayDateString();
                    const ownMatches = matchesData.filter(m => getMatchPlayers(m).includes(name));
                    const upcoming = ownMatches.filter(m => m.date >= todayStr && m.status !== 'Abgeschlossen');
                    let next = null;
                    const nextMatchday = upcoming[0];
                    const slot = nextMatchday && matchdaySlots(nextMatchday).find(s => s.teams.some(team => team.includes(name)));
                    if (slot) {
                        const ownTeam = slot.teams.find(team => team.includes(name));
                        const partners = ownTeam.filter(player => player !== name);
                        const opponents = slot.teams.filter(team => team !== ownTeam).flat();
                        const isDouble = slot.teams.some(team => team.length > 1);
                        next = {
                            when: relativeWhen(nextMatchday.date),
                            date: formatWeekdayDate(nextMatchday.date),
                            time: slot.time,
                            type: isDouble ? 'Doppel' : 'Einzel',
                            withText: [
                                partners.length ? `mit ${partners.join(', ')}` : '',
                                opponents.length ? `gegen ${opponents.join(' & ')}` : ''
                            ].filter(Boolean).join(' ')
                        };
                    }
                    const nextAbsence = (season2027.absences[name] || []).find(date => date >= todayStr);
                    return {
                        name,
                        next,
                        total: ownMatches.length,
                        remaining: upcoming.length,
                        rhythm: season2027.rhythm[name] || '',
                        nextAbsence: nextAbsence ? formatWeekdayDate(nextAbsence) : ''
                    };
                });

"""

SEASON_2027_EXPORTS = """                    seasonTimes,
                    seasonTimeColors,
                    timeLevelLabel,
                    isFilteredPlayerAbsent,
                    filteredAbsenceCount,
                    monthLabel,
                    playerOverview,
"""


SEASON_2027_DESIGN_CSS = """    <style id="season-2027-design">
        /* ===== 2027 Design-Feinschliff ===== */
        :root { --s27-ink: #0b3550; --s27-petrol: #0f5f73; --s27-teal: #12796d; --s27-mist: #eef7f9; --s27-line: #d7e9ee; }
        body { background: radial-gradient(ellipse at 10% -10%, rgba(15, 95, 115, .13), transparent 38%), radial-gradient(ellipse at 95% 0%, rgba(18, 121, 109, .08), transparent 30%), #f3f7f8; }
        body.dark { background: radial-gradient(ellipse at 10% -10%, rgba(34, 211, 238, .08), transparent 38%), #0f172a !important; }
        .page-heading h1 { color: var(--s27-ink); }

        /* Übersichtsleiste mit Tennisplatz-Linien */
        .schedule-overview::before { position: absolute; inset: 0; content: ''; pointer-events: none; opacity: .14;
            background:
                linear-gradient(90deg, transparent calc(70% - 1px), #fff calc(70% - 1px), #fff 70%, transparent 70%),
                linear-gradient(0deg, transparent calc(50% - 1px), #fff calc(50% - 1px), #fff 50%, transparent 50%) right / 30% 100% no-repeat; }
        .schedule-overview .overview-copy > span:not(.text-gray-300) { padding: 5px 11px; border: 1px solid rgba(255, 255, 255, .16); border-radius: 999px; background: rgba(255, 255, 255, .08); }

        /* Karten */
        .schedule-controls, .schedule-table-card, .season-card { border-color: var(--s27-line) !important; border-radius: 18px; box-shadow: 0 1px 2px rgba(11, 53, 80, .04), 0 10px 28px rgba(11, 53, 80, .06); }
        .season-card { padding: 16px !important; }
        .season-card h3 { color: var(--s27-ink) !important; font-size: 12px; letter-spacing: .1em; }
        .season-card .bg-emerald-800 { border-color: var(--s27-petrol) !important; background: var(--s27-petrol) !important; }
        .season-card .bg-emerald-800:hover { background: var(--s27-ink) !important; }
        .player-filter-pill.is-active { box-shadow: 0 0 0 2px #fff, 0 0 0 4px var(--s27-petrol), 0 5px 14px rgba(15, 95, 115, .25); }
        .match-players .player-badge.is-filtered, .matchday-team .player-badge.is-filtered { border-color: var(--s27-ink) !important; box-shadow: 0 0 0 2px #fff, 0 0 0 4px var(--s27-petrol), 0 3px 9px rgba(11, 53, 80, .25); }

        /* Spielplantabelle */
        #schedule-table thead th { padding: 13px 14px 11px; background: var(--s27-ink); vertical-align: bottom; }
        #schedule-table thead th small { display: block; margin-top: 3px; color: rgba(207, 250, 254, .62); font-size: 9px; font-weight: 600; letter-spacing: .06em; text-transform: none; }
        #schedule-table thead th:last-child small { color: rgba(207, 250, 254, .62) !important; }
        .th-time { display: inline-flex; align-items: center; gap: 6px; color: #fff; }
        .th-time .time-dot { width: 9px; height: 9px; flex-basis: 9px; box-shadow: 0 0 0 2px rgba(255, 255, 255, .18); }
        #schedule-table thead th.court2-head { background: #0d4459; }
        #schedule-table td { padding: 12px 14px; }
        #schedule-table td.court2-cell { background: rgba(15, 95, 115, .035); }
        #schedule-table .player-badge { padding: 3px 9px; border-radius: 999px; font-size: 11.5px; box-shadow: 0 1px 1px rgba(15, 23, 42, .05); }
        #schedule-table .match-players { gap: 6px; }
        #schedule-table .match-players > .hidden.md\\:inline { display: inline-grid; width: 18px; height: 18px; place-items: center; border-radius: 50%; background: #f1f5f9; color: #94a3b8 !important; font-size: 8px; font-weight: 800; text-transform: uppercase; }
        #schedule-table .team-stack { gap: 4px !important; padding: 4px; border: 1px dashed #cfe3e9; border-radius: 12px; background: rgba(255, 255, 255, .7); }
        #schedule-table tbody tr.matchday-row:hover { background-color: #f6fbfc; }
        #schedule-table tbody tr.is-next-match { background-color: #ecf8fa !important; box-shadow: inset 4px 0 0 var(--s27-petrol); }
        .next-match-label { background: var(--s27-petrol); }

        /* Monatstrenner als Pille mit Linie */
        #schedule-table tbody tr.month-separator td { padding: 14px 14px 6px; background: #fff; }
        #schedule-table tbody tr.month-separator td span { display: inline-flex; align-items: center; gap: 10px; padding: 4px 12px; border-radius: 999px; background: var(--s27-mist); color: var(--s27-petrol); }

        /* Statistik */
        .season-card .stats-head { background: var(--s27-ink) !important; }
        .season-card .stats-head th { padding-block: 11px; font-size: 11px; letter-spacing: .03em; }
        .season-card .stats-head th:hover { background: var(--s27-petrol) !important; }
        .season-card .stats-head th:first-child { border-top-left-radius: 10px; }
        .season-card .stats-head th:last-child { border-top-right-radius: 10px; }
        .season-card tbody tr:nth-child(even) { background: #f8fbfc; }
        .season-card tbody td { font-variant-numeric: tabular-nums; }

        /* Regelkarten mit Spielerfarbe */
        .rule-card { position: relative; overflow: hidden; border-color: var(--s27-line) !important; border-radius: 12px !important; background: #fff !important; padding-top: 14px !important; }
        .rule-card::before { position: absolute; inset: 0 0 auto; height: 4px; content: ''; background: var(--rule-accent, var(--s27-petrol)); }
        .rule-card ul ul { display: flex; flex-wrap: wrap; gap: 4px; margin-top: 5px !important; padding-left: 0 !important; list-style: none; }
        .rule-card ul ul > li { margin: 0 !important; padding: 1px 8px; border: 1px solid #e2e8f0; border-radius: 999px; background: #f8fafc; color: #475569; font-size: 10px; font-weight: 600; font-variant-numeric: tabular-nums; }
        .dark .rule-card ul ul > li { border-color: #334155; background: #1f2937; color: #cbd5e1; }

        /* Dark Mode */
        .dark .page-heading h1 { color: #e0f7fb; }
        .dark .schedule-controls, .dark .schedule-table-card, .dark .season-card { border-color: #1f3b47 !important; }
        .dark #schedule-table thead th { background: #0b2a36; }
        .dark #schedule-table thead th.court2-head { background: #0a3443; }
        .dark #schedule-table td.court2-cell { background: rgba(34, 211, 238, .03); }
        .dark #schedule-table .team-stack { border-color: #24576a; background: rgba(15, 23, 42, .4); }
        .dark #schedule-table .match-players > .hidden.md\\:inline { background: #1f2937; }
        .dark #schedule-table tbody tr.matchday-row:hover { background-color: #132c34; }
        .dark #schedule-table tbody tr.is-next-match { background-color: rgba(15, 95, 115, .3) !important; }
        .dark #schedule-table tbody tr.month-separator td { background: #1f2937; }
        .dark #schedule-table tbody tr.month-separator td span { background: #132c34; color: #a5f3fc; }
        .dark .season-card h3 { color: #a5f3fc !important; }
        .dark .season-card tbody tr:nth-child(even) { background: rgba(255, 255, 255, .02); }
        .dark .rule-card { border-color: #1f3b47 !important; background: #111827 !important; }

        @media (max-width: 767px) {
            #schedule-table td { padding: .5rem .35rem; }
            #schedule-table .player-badge { padding: .2rem .45rem; font-size: 10px; }
            #schedule-table .match-players { gap: .25rem; }
            #schedule-table thead th small { display: none; }
        }
        @media print {
            #schedule-table thead th, .season-card .stats-head { background: #fff !important; color: #000 !important; }
            .th-time { color: #000; }
            .schedule-overview::before { display: none; }
        }
    </style>
"""



def apply_2027_design(page, replace_once, replace_every):
    """Visual polish for 2027; markup hooks for SEASON_2027_DESIGN_CSS."""
    page = replace_once(page, "</head>", SEASON_2027_DESIGN_CSS + "</head>", "</head> (Design)")
    for time, color, sub in (("19:00", "#facc15", "Platz 1 · Einzel"), ("20:00", "#f97316", "Platz 1 · Einzel"), ("21:00", "#dc2626", "Platz 1 · Einzel")):
        page = replace_once(
            page,
            f'<th class="py-2 px-1.5">{time} Uhr</th>',
            f'<th class="py-2 px-1.5"><span class="th-time"><i class="time-dot" style="background:{color}"></i>{time} Uhr</span><small>{sub}</small></th>',
            f"Tabellenkopf {time}",
        )
    page = replace_once(
        page,
        '<th class="py-2 px-1.5">Doppel / Einzel <span>(20:30)</span></th>',
        '<th class="py-2 px-1.5 court2-head"><span class="th-time"><i class="time-dot" style="background:#2563eb"></i>20:30 Uhr</span><small>Platz 2 · Doppel / Einzel</small></th>',
        "Tabellenkopf 20:30",
    )
    page = replace_once(
        page,
        '<!-- Platz 2 - Doppel / Einzel (20:30) -->\n                        <td class="py-2 px-1.5">',
        '<!-- Platz 2 - Doppel / Einzel (20:30) -->\n                        <td class="py-2 px-1.5 court2-cell">',
        "Platz-2-Zelle",
    )
    page = replace_every(
        page,
        '<span class="inline-flex flex-col gap-0.5">',
        '<span class="team-stack inline-flex flex-col gap-0.5">',
        "Doppel-Teams",
        expected=2,
    )
    card = '<div class="no-print bg-white dark:bg-gray-800 border border-emerald-200 dark:border-emerald-900 rounded-lg p-3'
    page = replace_every(page, card, card.replace('class="no-print ', 'class="no-print season-card '), "Statistik-/Regelkarten", expected=2)
    page = replace_once(page, '<tr class="bg-emerald-800 text-white select-none">', '<tr class="stats-head bg-emerald-800 text-white select-none">', "Statistik-Kopfzeile")
    page = replace_once(
        page,
        'class="bg-gray-50 dark:bg-gray-900 border border-gray-200 dark:border-gray-700 rounded p-2.5 text-xs flex flex-col justify-between shadow-2xs transition-opacity duration-200">',
        ':style="{ \'--rule-accent\': playerColors[player] ? playerColors[player].border : \'#0f5f73\' }"\n'
        '                    class="rule-card bg-gray-50 dark:bg-gray-900 border border-gray-200 dark:border-gray-700 rounded p-2.5 text-xs flex flex-col justify-between shadow-2xs transition-opacity duration-200">',
        "Regelkarte",
    )
    return page


def render_from_2026_template(schedule, games, doubles):
    template_path = Path(__file__).with_name("index.html")
    page = template_path.read_text(encoding="utf-8")

    matches_data = []
    for match in schedule:
        singles = match["singles"]
        day = match["day"]
        court2_type = "doppel" if day % 2 else "einzel"
        item = {
            "spieltag": day,
            "date": match["date"].isoformat(),
            "court2_type": court2_type,
            "p1": {"p1": singles[0][0], "p2": singles[0][1], "time": "19:00"},
            "p2": {"p1": singles[1][0], "p2": singles[1][1], "time": "20:00"},
            "p3": {"p1": singles[2][0], "p2": singles[2][1], "time": "21:00"},
            "status": "Geplant",
        }
        if court2_type == "doppel":
            item["doppel"] = {"team1": list(match["teams"][0]), "team2": list(match["teams"][1]), "time": "20:30"}
        else:
            item["doppel"] = {"p1": singles[3][0], "p2": singles[3][1], "time": "20:30"}
        matches_data.append(item)

    rules = {
        "Beumer": ["50% Einzel, 50% Doppel.", {"label": "Abwesend", "items": ["02.03.2027"]}],
        "Dedores": ["Nur Einzel.", {"label": "Abwesend", "items": ["19.01.2027", "26.01.2027", "16.02.2027", "23.02.2027", "23.03.2027", "30.03.2027", "13.04.2027"]}, "Bis zu 7 Einsätze."],
        "Hansmann": ["Ca. 70% Einzel, 30% Doppel."],
        "Heyn": ["70% Einzel, 30% Doppel.", {"label": "Abwesend", "items": ["12.01.2027", "09.02.2027", "09.03.2027", "30.03.2027", "13.04.2027", "27.04.2027"]}],
        "Hinz": ["50% Einzel, 50% Doppel.", {"label": "Abwesend", "items": ["27.04.2027"]}],
        "Kissner": ["Nur Einzel."],
        "Knust": ["Grundsätzlich alle zwei Wochen; einzelne Verschiebungen gleichen die Einzel-/Doppel-Formate aus.", "80% Einzel, 20% Doppel."],
        "Kuhlhoff": ["Nur Einzel.", {"label": "Abwesend", "items": ["05.01.2027", "02.02.2027"]}],
        "Marschollek": ["Ca. 90% Doppel.", {"label": "Abwesend", "items": ["19.01.2027", "16.03.2027"]}],
        "Mönning": ["Nur Einzel.", {"label": "Abwesend", "items": ["05.01.2027", "12.01.2027"]}],
        "Nolte": ["Nur Einzel.", {"label": "Abwesend", "items": ["02.03.2027", "23.03.2027", "20.04.2027", "27.04.2027"]}],
        "Prodehl": ["Ca. 60% Doppel."],
        "Quante": ["Drei Doppel-Einsätze und ein Einzel-Einsatz."],
        "Redieker": ["80% Einzel, 20% Doppel."],
        "Rumpf": ["Nur Einzel."],
        "Trojanski": ["Nur Einzel.", "Mindestens ein Spieltag Pause zwischen Einsätzen.", {"label": "Abwesend", "items": ["16.02.2027"]}],
        "Van de Looh": ["Nur Einzel.", "Mindestens drei Spieltage Pause zwischen Einsätzen."],
        "Wojtanowitsch": ["Nur Einzel."],
        "Allgemeine Regeln": ["Faire Verteilung der Einsätze innerhalb der zweiten Saisonhälfte.", "Spielzeiten 19:00, 20:00, 21:00 und 20:30 werden ohne Sondervorgabe je Spieler möglichst gleichmäßig verteilt.", "Doppelte Begegnungen und Partnerschaften werden möglichst vermieden.", "Kostenanteil je Einzel-Einsatz: 0,50.", "Kostenanteil je Doppel-Einsatz: 1,50 werden auf 4 Spieler verteilt (= 0,375 je Spieler).", "Gesamtkosten je Spieler: (Einzel-Einsätze × 0,50) + (Doppel-Einsätze × 0,375), aufsummiert über alle Spieltage der zweiten Saisonhälfte 2027."],
    }
    stats = {}
    for player in PLAYERS:
        total = games[player]
        dcount = doubles[player]
        ecount = total - dcount
        stats[player] = {
            "einzel": ecount,
            "doppel": dcount,
            "total": total,
            "ratio": round(100 * dcount / total) if total else 0,
            "kosten": round(ecount * 0.5 + dcount * (1.5 / 4.0), 2),
        }

    def replace_assignment(source, name, next_name, value):
        pattern = rf"const {name} = .*?;\s*const {next_name} ="
        replacement = f"const {name} = {json.dumps(value, ensure_ascii=False, indent=4)};\n        const {next_name} ="
        updated, count = re.subn(pattern, replacement, source, count=1, flags=re.S)
        if count != 1:
            raise RuntimeError(f"Could not replace {name} data in index.html")
        return updated

    def replace_once(source, old, new, label):
        # Strict replacement: fail loudly instead of silently producing an outdated 2027 page.
        count = source.count(old)
        if count != 1:
            raise RuntimeError(f"2027-Template: Anker '{label}' {count}× statt genau 1× in index.html gefunden")
        return source.replace(old, new)

    def replace_every(source, old, new, label, expected):
        count = source.count(old)
        if count != expected:
            raise RuntimeError(f"2027-Template: Anker '{label}' {count}× statt {expected}× in index.html gefunden")
        return source.replace(old, new)

    # --- Spielerfarben & Badges (2027 dimmt Spieler je nach Beteiligung statt ganzer Zeilen) ---
    page = replace_once(
        page,
        '"van de Loo": { bg: \'#bae6fd\', text: \'#111827\', border: \'#38bdf8\' }',
        '"Van de Looh": { bg: \'#bae6fd\', text: \'#111827\', border: \'#38bdf8\' }',
        "Spielerfarbe van de Loo",
    )
    page, count = re.subn(
        r"formatPlayerBadge\(([^,\n]+), (m\.status === 'Abgeschlossen')\)",
        lambda match: f"formatPlayerBadge({match.group(1)}, {match.group(2)}, getSlotPlayers(m.{match.group(1).split('.')[1]}))",
        page,
    )
    if count != 12:
        raise RuntimeError(f"2027-Template: {count} statt 12 Spieler-Badges in der Spielplantabelle gefunden")
    page = replace_once(
        page,
        "function formatPlayerBadge(player, isFinished) {",
        "function formatPlayerBadge(player, isFinished, matchPlayers = []) {",
        "formatPlayerBadge-Signatur",
    )
    page = replace_once(
        page,
        """let opacityClass = '';\n                    if (currentFilter.value !== 'ALL' && !isFiltered) {\n                        opacityClass = 'opacity-30';\n                    }""",
        """const opacity = currentFilter.value === 'ALL' || isFiltered\n                        ? 1\n                        : (matchPlayers.includes(currentFilter.value) ? 0.7 : 0.4);""",
        "Badge-Deckkraft",
    )
    page = replace_once(page, "color: ${colors.text};\"", "color: ${colors.text}; opacity: ${opacity} !important;\"", "Badge-Stil")
    page = replace_once(page, "shadow-2xs transition ${opacityClass}", "shadow-2xs transition", "Badge-Klassen")
    page = replace_every(page, " opacity-25", "", "Zeilen-Abblendung", expected=2)

    # --- Daten ---
    page = replace_assignment(page, "matchesData", "playerRules", matches_data)
    page = replace_assignment(page, "playerRules", "playerStats", rules)
    page = replace_assignment(page, "playerStats", "topfA", stats)
    season = {
        "absences": {p: [DATES[d].isoformat() for d in sorted(days)] for p, days in ABSENCES.items()},
        "timeNotes": {
            "Dedores": "Zeitvorgabe 19:00/20:00",
            "Quante": "Sonderplanung (3× Doppel, 1× Einzel)",
        },
        "rhythm": {
            "Trojanski": "mindestens 1 Spieltag Pause",
            "Van de Looh": "mindestens 3 Spieltage Pause (ca. monatlich)",
            "Knust": "ca. alle zwei Wochen",
        },
    }
    pattern = r"const topfA = .*?;\s*const \{ createApp"
    replacement = (
        f"const topfA = {json.dumps(['Prodehl', 'Beumer', 'Heyn'], ensure_ascii=False)};\n"
        f"        const season2027 = {json.dumps(season, ensure_ascii=False, indent=4)};\n\n"
        "        const { createApp"
    )
    page, count = re.subn(pattern, lambda _: replacement, page, count=1, flags=re.S)
    if count != 1:
        raise RuntimeError("Could not replace topfA data in index.html")

    # --- Kopfbereich & Saison-Akzent (Punkt 4) ---
    page = re.sub(r"<title>.*?</title>", "<title>Tennis-Spielplan zweite Saisonhälfte 2027</title>", page, count=1)
    page = replace_once(page, '<meta name="theme-color" content="#075238">', '<meta name="theme-color" content="#0f5f73">', "theme-color")
    page = replace_once(page, "<b>13</b> Spieltage (Saison 2026/2027)", "<b>17</b> Spieltage (2. Saisonhälfte 2027)", "Spieltage-Zähler")
    heading = (
        '<div class="heading-title">\n'
        '                <h1><img src="icons/icon-192.png" alt="" class="h-11 w-11 rounded-xl shadow-sm">'
        '<span class="heading-copy">GW Tennis<a href="anleitung.html" class="heading-guide-link md:hidden" title="Kurzanleitung öffnen">📖 Anleitung</a></span>'
    )
    if page.count(heading) != 1:
        raise RuntimeError("Could not locate plan heading in index.html")
    old_switcher = (
        '<nav class="year-switcher no-print" aria-label="Spielplanjahr">\n'
        '                    <span aria-current="page">2026</span>\n'
        '                    <a href="spielplan_2027.html">2027</a>\n'
        '                </nav>'
    )
    new_switcher = (
        '<nav class="year-switcher no-print" aria-label="Spielplanjahr">\n'
        '                    <a href="index.html">2026</a>\n'
        '                    <span aria-current="page">2027</span>\n'
        '                </nav>\n'
        '                <span class="season-badge">2. Saisonhälfte · Jan–Apr 2027</span>'
    )
    page = replace_once(page, old_switcher, new_switcher, "Jahresumschalter")
    page = replace_once(
        page,
        "`tennis_spielplan_${player.toLowerCase().split(' ').join('_')}.ics`",
        "`tennis_spielplan_2027_${player.toLowerCase().split(' ').join('_')}.ics`",
        "ICS-Dateiname",
    )
    page = replace_once(page, '"X-WR-CALNAME:GW Tennis",', '"X-WR-CALNAME:GW Tennis 2027",', "Kalendername")
    page = replace_once(page, "</head>", SEASON_2027_CSS + "</head>", "</head>")

    # --- Spieler-Überblick unter dem Filter (Punkt 3) & Abwesenheiten im Filterstatus (Punkt 2) ---
    page = replace_once(
        page,
        "Filter: {{ currentFilter }} ({{ filteredMatches.length }} Spieltage)",
        "Filter: {{ currentFilter }} ({{ filteredMatches.length }} Spieltage<template v-if=\"filteredAbsenceCount\"> · {{ filteredAbsenceCount }}× abwesend</template>)",
        "Filterstatus",
    )
    page = replace_once(
        page,
        '            </div>\n            <div class="no-print flex items-center gap-2">\n                <button @click="togglePastMatches"',
        PLAYER_OVERVIEW_HTML + '            </div>\n            <div class="no-print flex items-center gap-2">\n                <button @click="togglePastMatches"',
        "Spieler-Überblick",
    )

    # --- Spielplantabelle: Monatstrenner (Punkt 5) & Abwesenheit (Punkt 2) ---
    page = replace_once(
        page,
        '                    <tr v-for="(m, idx) in displayedMatches" :key="m.spieltag"\n',
        '                    <template v-for="(m, idx) in displayedMatches" :key="m.spieltag">\n'
        '                    <tr v-if="monthLabel(idx)" class="month-separator"><td colspan="5"><span>{{ monthLabel(idx) }}</span></td></tr>\n'
        '                    <tr\n',
        "Tabellenzeile",
    )
    page = replace_once(
        page,
        "                        </template>\n                    </tr>\n                </tbody>",
        "                        </template>\n                    </tr>\n                    </template>\n                </tbody>",
        "Tabellenende",
    )
    page = replace_once(
        page,
        ":class=\"[getRowClass(m, idx), { 'is-next-match': isNextUpcoming(m, idx) }]\"",
        ":class=\"[getRowClass(m, idx), { 'is-next-match': isNextUpcoming(m, idx), 'is-absent-row': isFilteredPlayerAbsent(m) }]\"",
        "Zeilenklassen",
    )
    page = replace_once(
        page,
        "                        </td>\n                        <!-- Platz 1 (19:00) -->",
        "                            <span v-if=\"isFilteredPlayerAbsent(m)\" class=\"absence-pill\" :title=\"currentFilter + ' ist an diesem Spieltag abwesend'\">abwesend</span>\n"
        "                        </td>\n                        <!-- Platz 1 (19:00) -->",
        "Datumszelle",
    )

    # --- Statistik: Uhrzeiten-Verteilung (Punkt 1) ---
    ratio_th = "<th @click=\"sortBy('ratio')\" class=\"p-2 text-center font-semibold cursor-pointer hover:bg-emerald-700\">Doppel-Anteil {{ sortColumn === 'ratio' ? (sortDirection === 'asc' ? '▲' : '▼') : '↕' }}</th>\n"
    page = replace_once(
        page,
        ratio_th,
        ratio_th
        + "                            <th @click=\"sortBy('timeSpread')\" class=\"p-2 text-center font-semibold cursor-pointer hover:bg-emerald-700\" title=\"Einsätze je Uhrzeit: 19:00 · 20:00 · 21:00 · 20:30\">Uhrzeiten {{ sortColumn === 'timeSpread' ? (sortDirection === 'asc' ? '▲' : '▼') : '↕' }}</th>\n",
        "Statistik-Kopf Doppel-Anteil",
    )
    ratio_td = "                                    {{ stat.ratio }}%\n                                </span>\n                            </td>\n"
    page = replace_once(page, ratio_td, ratio_td + TIME_CELL_HTML, "Statistik-Zelle Doppel-Anteil")
    cost_hint = '<p class="mb-2 text-[10px] text-gray-500 dark:text-gray-400">Der Kostenanteil zeigt den prozentualen Anteil an den Gesamtkosten. Bei Eingabe eines Gesamtbetrags werden die individuellen Anteile in Euro angezeigt.</p>\n'
    page = replace_once(page, cost_hint, cost_hint + TIME_LEGEND_HTML, "Statistik-Hinweis")
    page = replace_once(
        page,
        "                            kostenProzent,\n                            kostenEuro\n                        };",
        "                            kostenProzent,\n                            kostenEuro,\n                            time: timeBalance(name),\n                            timeSpread: timeBalance(name).spread\n                        };",
        "Statistik-Zeile",
    )
    page = replace_once(
        page,
        "let csv = `Spieler;Einzel;Doppel;Gesamt Spiele;Doppel-Anteil (%);${kostenanteilHeader};Kosten\\n`;",
        "let csv = `Spieler;Einzel;Doppel;Gesamt Spiele;Doppel-Anteil (%);19:00;20:00;21:00;20:30;Uhrzeiten;${kostenanteilHeader};Kosten\\n`;",
        "CSV-Kopf",
    )
    page = replace_once(
        page,
        "csv += `${s.name};${s.einzel};${s.doppel};${s.total};${s.ratio}%;${costShare};${s.kosten}\\n`;",
        "csv += `${s.name};${s.einzel};${s.doppel};${s.total};${s.ratio}%;${s.time.values.join(';')};${timeLevelLabel(s.time)};${costShare};${s.kosten}\\n`;",
        "CSV-Zeile",
    )
    page = replace_once(page, "tennis_spielplan_statistik_2026_2027.csv", "tennis_spielplan_statistik_2027_zweite_haelfte.csv", "CSV-Dateiname")

    # --- Vue-Logik für alle 2027-Ergänzungen ---
    page = replace_once(page, "                return {\n                    matchesData,\n", SEASON_2027_JS + "                return {\n                    matchesData,\n" + SEASON_2027_EXPORTS, "setup-Rückgabe")
    page = replace_once(
        page,
        "                    formatPlayerBadge,\n                    getRowClass,",
        "                    formatPlayerBadge,\n                    getSlotPlayers,\n                    getRowClass,",
        "setup-Rückgabe getSlotPlayers",
    )
    page = apply_2027_design(page, replace_once, replace_every)
    return page


SCHEDULE_FILE = Path(__file__).with_name("schedule_2027.json")


def load_frozen_schedule():
    """Load the published 2027 schedule so re-rendering never reshuffles pairings."""
    doc = json.loads(SCHEDULE_FILE.read_text(encoding="utf-8"))
    matches = []
    for entry in doc["matchdays"]:
        day = int(entry["day"])
        if DATES[day].isoformat() != entry["date"]:
            raise ValueError(f"{SCHEDULE_FILE.name}: Datum von Spieltag {day} passt nicht zu DATES")
        matches.append({
            "day": day,
            "date": DATES[day],
            "singles": [tuple(pair) for pair in entry["singles"]],
            "teams": [tuple(team) for team in entry["teams"]] if entry["teams"] is not None else None,
        })
    return matches


def save_frozen_schedule(matches):
    doc = json.loads(SCHEDULE_FILE.read_text(encoding="utf-8")) if SCHEDULE_FILE.exists() else {}
    doc["matchdays"] = [
        {
            "day": m["day"],
            "date": m["date"].isoformat(),
            "singles": [list(pair) for pair in m["singles"]],
            "teams": [list(team) for team in m["teams"]] if m["teams"] else None,
        }
        for m in matches
    ]
    SCHEDULE_FILE.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    import sys

    # Default: render the published plan from schedule_2027.json.
    # `python3 generate_2027.py --neu` draws a completely new plan and overwrites that file.
    regenerate = "--neu" in sys.argv[1:] or not SCHEDULE_FILE.exists()
    base_schedule = generate() if regenerate else load_frozen_schedule()
    schedule = apply_manual_overrides(base_schedule)
    games, doubles = validate(schedule)
    if regenerate:
        save_frozen_schedule(schedule)
    output = Path(__file__).with_name("spielplan_2027.html")
    generated_html = render_from_2026_template(schedule, games, doubles)
    output.write_text(generated_html, encoding="utf-8")

    # Keep the established 2026 page intact except for the reciprocal navigation link.
    main_page = Path(__file__).with_name("index.html")
    main_html = main_page.read_text(encoding="utf-8")
    link = '''                <a href="spielplan_2027.html" class="no-print bg-blue-100 hover:bg-blue-200 text-blue-800 px-2.5 py-1.5 rounded-lg text-xs font-semibold transition border border-blue-300 flex items-center gap-1 shadow-sm" title="Spielplan zweite Saisonhälfte 2027 öffnen">
                    <span>📅 Spielplan 2027</span>
                </a>
'''
    if 'href="spielplan_2027.html"' not in main_html:
        anchor = '            <div class="flex items-center gap-2">\n                <button @click="printPage()"'
        if anchor not in main_html:
            raise RuntimeError("Could not locate navigation area in index.html")
        main_html = main_html.replace(anchor, '            <div class="flex items-center gap-2">\n' + link + '                <button @click="printPage()"', 1)
        main_page.write_text(main_html, encoding="utf-8")
    print(f"Erstellt: {output.name} ({len(schedule)} Spieltage)")
    for p in PLAYERS:
        print(f"{p}: {games[p]} Spiele, davon {doubles[p]} Doppel")

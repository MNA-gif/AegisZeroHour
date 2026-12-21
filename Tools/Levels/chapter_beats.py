# Chapter pacing as data (level-design skill, Pattern 2; Nebil 20.12.2026 item 7).
# One row per beat in play order, from the LDD pacing chart (docs/levels/L_Ch1_RustyRain_LDD.md §6) and GDD §7.2 (Chapter 2).
#   zone       label prefix that must exist in the level (proves the table matches the build)
#   type       teach / explore / stealth / combat / arena / rest / story / sprint / climax
#   intensity  0..1 intended tension
#   director   the AegisArenaDirector of the beat (every director in the level must be in the table, and the reverse)
#   save       a checkpoint actor that must exist (required on the beat right before the climax)
# Checked by test_ch1.py / test_ch2.py (s_pacing) through pacing_problems() and level_problems().

HIGH = 0.7          # a beat at or above this is a spike
MAX_HIGH_RUN = 2    # no more than 2 spikes in a row

CH1 = [
    {"zone": "A1", "type": "teach",  "intensity": 0.1, "note": "railway bridge: orientation, radio briefing, 3 landmarks"},
    {"zone": "A2", "type": "teach",  "intensity": 0.3, "note": "descent: movement set, first takedown"},
    {"zone": "B1", "type": "arena",  "intensity": 0.7, "director": "B1_Yard_Storm_Director", "note": "yard: stealth or Storm, first route choice"},
    {"zone": "T1", "type": "rest",   "intensity": 0.2, "save": "Ch1_Checkpoint_02", "note": "gate passage: ammo, crane framed"},
    {"zone": "C2", "type": "arena",  "intensity": 0.9, "director": "C2_Plaza_Arena_Director", "note": "plaza: 3 waves, Support intro"},
    {"zone": "T2", "type": "rest",   "intensity": 0.2, "save": "Ch1_Checkpoint_03", "note": "loading ramp down"},
    {"zone": "D1", "type": "rest",   "intensity": 0.2, "note": "quiet customs hall"},
    {"zone": "D2", "type": "arena",  "intensity": 0.7, "director": "D2_Glass_Chrono_Director", "note": "Chrono teaching spike"},
    {"zone": "T3", "type": "explore", "intensity": 0.4, "save": "Ch1_Checkpoint_04", "note": "mezzanine overlook"},
    {"zone": "E1", "type": "arena",  "intensity": 0.6, "director": "E1_Drydock_Storm_Director", "note": "dry dock: stealth or short fight"},
    {"zone": "E2", "type": "story",  "intensity": 0.1, "note": "office block and the empty cell: emotional drop"},
    {"zone": "T4", "type": "sprint", "intensity": 0.5, "save": "Ch1_Checkpoint_06", "note": "burning quay sprint, checkpoints 05/06 at the pier gate"},
    {"zone": "F1", "type": "climax", "intensity": 1.0, "director": "F1_Pier_Boss_StandIn_Director", "note": "Malik"},
    {"zone": "F2", "type": "story",  "intensity": 0.1, "note": "helipad: interrogation, helicopter, end"},
]
# Deliberate exceptions to the pacing rules, with the reason (the skill: each remaining line must be a choice we can explain).
CH1_ALLOW = {
    "F1: no rest beat right before the climax":
        "LDD v2 §2: the burning sprint leads straight into the boss on purpose; the save is there (checkpoints 05/06).",
}

CH2 = [
    {"zone": "T1", "type": "teach",  "intensity": 0.1, "save": "Ch2_Checkpoint_01", "note": "transport plane: first bench, Emre"},
    {"zone": "Z1", "type": "arena",  "intensity": 0.5, "director": "Z1_ShaftAmbush_Director", "note": "elevator shaft ambush, Breacher lesson"},
    {"zone": "Z2", "type": "stealth", "intensity": 0.6, "director": "Z2_CoolingHall_Director", "save": "Ch2_Checkpoint_02", "note": "cooling tunnels"},
    {"zone": "Z2", "type": "arena",  "intensity": 0.7, "director": "Z2_HackDoorHold_Director", "note": "hold the hack door"},
    {"zone": "Z3", "type": "arena",  "intensity": 0.9, "director": "Z3_PodHall_Director", "save": "Ch2_Checkpoint_03", "note": "cryo pod hall: freeze and shatter"},
    {"zone": "Z4", "type": "explore", "intensity": 0.4, "save": "Ch2_Checkpoint_04", "note": "turbine gallery: platforms, stashes"},
    {"zone": "Z5", "type": "rest",   "intensity": 0.1, "save": "Ch2_Checkpoint_05", "note": "high-security pod: it is empty"},
    {"zone": "Z6", "type": "climax", "intensity": 1.0, "director": "Z6_FrostGuards_Director", "note": "Warden Frost"},
    {"zone": "Z7", "type": "story",  "intensity": 0.1, "note": "control room: Emre decodes the flight logs"},
]
CH2_ALLOW = {}


def pacing_problems(beats, high=HIGH, max_high_run=MAX_HIGH_RUN):
    """The level-design skill's pacing check: opens with a teach beat, no long run of spikes, a rest right before the climax."""
    problems, run = [], 0
    for i, b in enumerate(beats):
        run = run + 1 if b["intensity"] >= high else 0
        if run > max_high_run:
            problems.append("%s: %d high-intensity beats in a row" % (b["zone"], run))
        if b["type"] == "climax":
            if i == 0 or beats[i - 1]["type"] != "rest":
                problems.append("%s: no rest beat right before the climax" % b["zone"])
            if i == 0 or not beats[i - 1].get("save"):
                problems.append("%s: no checkpoint on the beat before the climax" % b["zone"])
    if beats and beats[0]["type"] != "teach":
        problems.append("%s: the chapter does not open with a teach beat" % beats[0]["zone"])
    if sum(1 for b in beats if b["type"] == "climax") != 1:
        problems.append("the chapter needs exactly one climax")
    return problems


def level_problems(beats, labels, directors):
    """The table must match the built level: every zone prefix, director and checkpoint exists, and no director is missing."""
    problems = []
    for b in beats:
        if not any(l.startswith(b["zone"] + "_") for l in labels):
            problems.append("zone %s: no actor in the level" % b["zone"])
        for key in ("director", "save"):
            if b.get(key) and b[key] not in labels:
                problems.append("%s %s: not in the level" % (key, b[key]))
    listed = {b["director"] for b in beats if b.get("director")}
    for d in directors:
        if d not in listed:
            problems.append("director %s: in the level but not in the beat table" % d)
    return problems

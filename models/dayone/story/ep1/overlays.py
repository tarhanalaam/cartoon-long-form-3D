"""Episode 1 phone overlays and end card -> video_1/tmp/overlays.json (contracts.md section 8), timed from the current
lines (video_1/voice/lines.json, scenes.json). Re-run after every voice_takes.py place (or voice_lines.py synth).

usage: py models/dayone/story/ep1/overlays.py

Screen shapes: cast's Screen union (models/captions/overlays.ts). Every field is optional; the defaults are the script's
lines and numbers, so only what a scene changes is given here. Each phone stays up at least ~4 s (bookings and the
neighbors post ~8 s, a balance roll ~6 s) so cast's counters finish (cast_to_lead.md).
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
V = ROOT / "video_1"
L = {l["id"]: l for l in json.loads((V / "voice" / "lines.json").read_text(encoding="utf-8"))}
S = json.loads((V / "voice" / "scenes.json").read_text(encoding="utf-8"))


def r(x):
    return round(x, 3)


def span(a, b, lo, pad_a=0.2, pad_b=0.3):
    """from just before line a to just after line b, stretched to at least lo seconds (forward)"""
    s, e = L[a]["start"] - pad_a, L[b]["end"] + pad_b
    return r(s), r(max(e, s + lo))


def phone(a, b, lo, screen, **kw):
    s, e = span(a, b, lo, **kw)
    return {"kind": "phone", "start": s, "end": e, "screen": screen}


OV = [
    # sc 3: Dana's text over "Dana says the room is ready. Just nine more days."
    phone("3_10", "3_10", 4.0, {"type": "dana_text"}),
    # sc 6: the clinic confirms (Ben: "Supervised detox. Yes. Nine o'clock is perfect.")
    phone("6_2", "6_2", 4.0, {"type": "clinic_appt"}),
    # sc 6: the countdown number: $11.40 vs $4,200 due by the 30th
    phone("6_10", "6_11", 5.0, {"type": "bank_balance"}),
    # sc 14: Gloria's $60 lands
    phone("14_3", "14_3", 6.0, {"type": "balance_roll", "from": 11.4, "to": 71.4,
                                "credit": {"from": "Gloria", "amount": 60, "memo": "For the car"}}, pad_a=0.4),
    # sc 16: the payoff: the post, the bookings, the balance roll
    phone("16_3", "16_3", 8.0, {"type": "neighbors_post"}),
    phone("16_4", "16_5", 8.0, {"type": "bookings"}, pad_a=0.0),
    phone("16_6", "16_6", 6.0, {"type": "balance_roll"}, pad_a=0.0),
    {"kind": "endcard", "start": r(S["endCard"]), "part": 2},
]

# phones must not overlap: each one ends before the next starts
ph = [o for o in OV if o["kind"] == "phone"]
for a, b in zip(ph, ph[1:]):
    if a["end"] > b["start"] - 0.1:
        a["end"] = r(b["start"] - 0.1)
(V / "tmp" / "overlays.json").write_text(json.dumps(OV, indent=1), encoding="utf-8")
print(f"{len(OV)} overlays -> video_1/tmp/overlays.json")
for o in OV:
    print(f"  {o['kind']:8s} {o['start']:7.2f} - {o.get('end', o['start']):7.2f}  {o.get('screen', {}).get('type', '')}")

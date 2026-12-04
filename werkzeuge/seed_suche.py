"""Findet einen passenden Seed fuer einen Song.

Der Seed bestimmt die komplette Ball-Physik (Startwinkel der Ringe, kleine Zufallsstoesse).
Gesucht wird ein Seed, bei dem der Ball zwischen MIN und MAX Sekunden entkommt und dabei
mindestens so viele Aufpralle hat, wie die Melodie Noten hat (damit das Lied ganz durchlaeuft).
Seeds, die schon ein anderer Song in songs/ benutzt, werden uebersprungen, damit keine zwei
Videos dieselbe Bewegung haben.

Nutzung:  python3 seed_suche.py songs/mein-song.json [--min 20] [--max 35] [--von 1] [--bis 300] [--schreiben]
Mit --schreiben wird der beste Seed direkt in die JSON-Datei eingetragen.
"""
import argparse, glob, json, os, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor

HIER = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser()
ap.add_argument("song")
ap.add_argument("--min", type=float, default=20)
ap.add_argument("--max", type=float, default=35)
ap.add_argument("--von", type=int, default=1)
ap.add_argument("--bis", type=int, default=300)
ap.add_argument("--schreiben", action="store_true")
a = ap.parse_args()

cfg = json.load(open(a.song))
L = len(cfg["melody"].split())
belegt = set()
for p in glob.glob(os.path.join(HIER, "songs", "*.json")):
    if os.path.abspath(p) != os.path.abspath(a.song):
        belegt.add(json.load(open(p)).get("seed"))
tmpdir = tempfile.mkdtemp()

def sim(seed):
    t = os.path.join(tmpdir, f"{seed}.json")
    json.dump(dict(cfg, seed=seed), open(t, "w"))
    r = subprocess.run([sys.executable, os.path.join(HIER, "bounce_gen.py"), t, "x", "--sim"], capture_output=True, text=True)
    return seed, json.loads(r.stdout)

with ThreadPoolExecutor(os.cpu_count() or 4) as ex:
    res = [x for x in ex.map(sim, range(a.von, a.bis + 1)) if x[0] not in belegt]
gut = [(s, r) for s, r in res if r["escaped_at"] and a.min <= r["escaped_at"] <= a.max]
if not gut:
    sys.exit("Kein passender Seed gefunden - Bereich mit --von/--bis vergroessern oder --min/--max lockern.")
gut.sort(key=lambda x: (0 if x[1]["notes"] >= L else 1, abs(x[1]["notes"] - L)))
for s, r in gut[:5]:
    print(f"seed {s:4d}: entkommt nach {r['escaped_at']:.1f}s, {r['notes']} Aufpralle (Melodie: {L} Noten)")
if a.schreiben:
    cfg["seed"] = gut[0][0]
    json.dump(cfg, open(a.song, "w"), indent=1, ensure_ascii=False)
    print(f"-> seed {gut[0][0]} in {a.song} eingetragen")

"""Checks a month of X posts and prints the SQL that queues them.

Usage: python3 scripts/x-posts/load.py scripts/x-posts/2027-01.txt > out.sql
One post per line under a "# YYYY-MM-DD" heading. Posts are queued as ready.
"""
import re, sys

BRAND = "cc388f8e-0903-4853-891f-f9a204660062"
BANNED = re.compile(r"[—–]|daddy|paypig|findom|tribute", re.I)
day, rows, seen, bad = None, [], set(), []
for line in open(sys.argv[1], encoding="utf-8"):
    line = line.strip()
    if not line:
        continue
    m = re.fullmatch(r"# (\d{4}-\d\d-\d\d)", line)
    if m:
        day = m[1]
        continue
    # X counts emoji as two characters.
    length = sum(2 if ord(c) > 0x2000 else 1 for c in line)
    if length > 280 or BANNED.search(line) or line in seen or not day:
        bad.append(line)
    seen.add(line)
    rows.append((day, line))
if bad:
    sys.exit("Fix these first:\n" + "\n".join(bad))
days = {}
for d, _ in rows:
    days[d] = days.get(d, 0) + 1
print(len(rows), "posts,", len(days), "days,", {d: n for d, n in days.items() if n != 6}, file=sys.stderr)
q = lambda s: "'" + s.replace("'", "''") + "'"
print("insert into content_items (brand_id, idea, pillar, status, scheduled_for, tw_caption, platforms, template)")
print(f"select '{BRAND}'::uuid, 'X · queued text · ' || left(v.t, 60), 'Monthly text queue', 'ready', v.d::date, v.t, array['twitter'], 'x-post' from (values")
print(",\n".join(f"({q(d)},{q(t)})" for d, t in rows))
print(") v(d,t) where not exists (select 1 from content_items c where c.brand_id = '" + BRAND + "'::uuid and c.tw_caption = v.t);")

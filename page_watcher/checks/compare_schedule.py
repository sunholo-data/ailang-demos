"""Compare schedule.ail with a minute-by-minute search written from the rules.

    python3 checks/compare_schedule.py        (run it in page_watcher/)

Python's zoneinfo says what the wall clock shows at every minute. The rules:
a schedule that names every hour runs whenever the wall clock matches. Any other
runs the first time the wall clock matches, and once at the moment the clocks
jump over a matching time. Nothing here is shared with the AILANG code.
"""
import os
import random
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

ZONES = """UTC Europe/Copenhagen Europe/London America/New_York America/Sao_Paulo America/St_Johns
Australia/Lord_Howe Australia/Sydney Pacific/Apia Africa/Casablanca Africa/Cairo Asia/Beirut Asia/Gaza
Asia/Kolkata Asia/Kathmandu America/Asuncion America/Havana Antarctica/Troll Pacific/Chatham""".split()
MINUTE = timedelta(minutes=1)
EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)


def ms(t):
    return int((t - EPOCH).total_seconds()) * 1000


def field(text, low, high):
    found = set()
    for item in text.split(","):
        body, _, step = item.partition("/")
        if body == "*":
            a, b = low, high
        elif "-" in body:
            a, b = map(int, body.split("-"))
        else:
            a = int(body)
            b = high if step else a
        found.update(range(a, b + 1, int(step or 1)))
    return found


class Cron:
    def __init__(self, text):
        parts = text.split()
        self.minutes, self.hours, self.days, self.months = (
            field(p, lo, hi) for p, (lo, hi) in zip(parts, [(0, 59), (0, 23), (1, 31), (1, 12)]))
        self.weekdays = field(parts[4], 0, 6)
        self.either = parts[2] != "*" and parts[4] != "*"

    def matches(self, w):
        day, weekday = w.day in self.days, w.isoweekday() % 7 in self.weekdays
        return (w.minute in self.minutes and w.hour in self.hours and w.month in self.months
                and ((day or weekday) if self.either else (day and weekday)))


def walls(zone, start, stop):
    """(UTC minute, wall time, repeated?, skipped wall minutes just before it)"""
    z = ZoneInfo(zone)
    t = start
    before = (start - MINUTE).astimezone(z)
    while t <= stop:
        w = t.astimezone(z)
        naive, last = w.replace(tzinfo=None), before.replace(tzinfo=None)
        skipped = []
        s = last + MINUTE
        while s < naive:
            skipped.append(s)
            s += MINUTE
        yield t, naive, w.fold == 1, skipped
        before = w
        t += MINUTE


def expected(cron, table, start):
    every = len(cron.hours) == 24
    return [ms(t) for t, wall, repeated, skipped in table if t > start and (
        (cron.matches(wall) and (every or not repeated))
        or (not every and any(cron.matches(s) for s in skipped)))]


def changes(zone, year):
    """Moments in `year` when the offset of the zone changes."""
    z = ZoneInfo(zone)
    t = datetime(year, 1, 1, tzinfo=timezone.utc)
    found = []
    while t.year == year:
        u = t + timedelta(hours=1)
        if t.astimezone(z).utcoffset() != u.astimezone(z).utcoffset():
            found.append(u)
        t = u
    return found


def main():
    rng = random.Random(20261229)
    fixed = ["30 2 * * *", "0 3 * * *", "*/20 1-3 * * *", "0 * * * *", "*/15 * * * *", "0 0 * * *", "30 */2 * * *", "59 23 * * *", "0 0 1,15 * 1", "5 4 * * 0"]
    cases, want = [], []
    for zone in ZONES:
        for year in rng.sample(range(2005, 2036), 5) + [2011]:
            moments = changes(zone, year) or [datetime(year, 6, 1, tzinfo=timezone.utc)]
            for moment in moments:
                start = moment - timedelta(hours=rng.randint(20, 40), minutes=rng.randint(0, 59))
                stop = moment + timedelta(hours=rng.randint(20, 40), minutes=rng.randint(0, 59))
                table = list(walls(zone, start, stop + timedelta(days=1)))
                for text in fixed + ["%d %d * * *" % (rng.randint(0, 59), rng.randint(0, 4)) for _ in range(4)]:
                    cron = Cron(text)
                    runs = expected(cron, table, start)
                    cases.append("%s|%s|%d|%d" % (text, zone, ms(start), ms(stop)))
                    want.append(([r for r in runs if r <= ms(stop)], [r for r in runs if r > ms(stop)]))
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as f:
        f.write("\n".join(cases) + "\n")
    try:
        out = subprocess.run(["ailang", "run", "--caps", "IO,FS,Env", "--entry", "main", "checks/schedule_dump.ail", "--", f.name],
                             capture_output=True, text=True, check=True).stdout.splitlines()
    finally:
        os.unlink(f.name)
    assert len(out) == len(cases), "expected %d lines, got %d" % (len(cases), len(out))
    wrong = runs_seen = 0
    for case, line, (inside, later) in zip(cases, out, want):
        got_runs, got_latest, got_next = line.split("|")
        numbers = [int(x) for x in got_runs.split(",") if x]
        nexts = [int(x) for x in got_next.split(",") if x]
        ok = numbers == inside
        ok = ok and (not inside or got_latest == str(inside[-1]))
        ok = ok and nexts[:len(later)] == later[:3]
        runs_seen += len(inside)
        if not ok:
            wrong += 1
            if wrong <= 5:
                print("DIFFERS", case, "\n  want", inside, later[:3], "\n  got ", line)
    print("%d of %d schedules agree (%d runs, %d zones), Python %s" % (len(cases) - wrong, len(cases), runs_seen, len(ZONES), sys.version.split()[0]))
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())

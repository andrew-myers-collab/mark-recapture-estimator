"""Command line: petersen, schnabel, check, plan."""
import argparse
import csv
import io as stdio
import json
import os
import sys

from . import checks, history, petersen, plan as planner, schnabel
from . import io as capio
from .checks import Finding, has_error


class UsageError(Exception):
    pass


def num(x):
    return "n/a" if x is None else f"{x:.1f}"


def pct(level):
    return f"{level * 100:g}%"


# ---------- loading ----------

def load_rows(args):
    """Return (rows, findings, animals). rows is empty when an error blocks the estimate."""
    if args.counts:
        rows, finds = capio.read_counts(args.counts)
        return rows, finds, None
    recs, finds = capio.read_history(args.history)
    animals, more = history.parse(recs)
    finds = finds + more
    if has_error(finds):
        return [], finds, None
    return history.to_counts(animals), finds, animals


def load_path(path, kind):
    if kind == "history":
        recs, finds = capio.read_history(path)
        animals, more = history.parse(recs)
        finds = finds + more
        return ([], finds) if has_error(finds) else (history.to_counts(animals), finds)
    return capio.read_counts(path)


def check_level(level):
    if not 0 < level < 1:
        raise UsageError("--level must be between 0 and 1")


# ---------- output ----------

def finding_dicts(findings):
    return [f._asdict() for f in findings]


def emit(args, text):
    if args.out:
        with open(args.out, "w", encoding="utf-8", newline="\n") as f:
            f.write(text + "\n")
    else:
        print(text)


def csv_text(header, row):
    buf = stdio.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(header)
    w.writerow([num(v) if isinstance(v, float) or v is None else v for v in row])
    return buf.getvalue().rstrip("\n")


def report(findings):
    for f in findings:
        print(f, file=sys.stderr)


# ---------- petersen ----------

def pick_window(rows, animals, first, second):
    names = [r.session for r in rows]
    fi = 0 if first is None else _index(names, first)
    si = 1 if second is None else _index(names, second)
    if fi >= si:
        raise UsageError("--first must come before --second")
    if animals:
        return history.to_counts(animals, fi, si + 1)
    win = rows[fi:si + 1]
    # the first window session only marks; earlier recaptures are outside the window
    win[0] = win[0]._replace(recaptured=0)
    return win


def _index(names, name):
    if name not in names:
        raise UsageError(f"unknown session {name!r}; sessions are {', '.join(names)}")
    return names.index(name)


def cmd_petersen(args):
    check_level(args.level)
    rows, finds, animals = load_rows(args)
    if not has_error(finds) and len(rows) < 2:
        finds += checks.check_rows(rows, 2)
    if has_error(finds):
        return fail(args, finds)
    win = pick_window(rows, animals, args.first, args.second)
    finds += checks.check_rows(win, 2)
    last = win[-1]
    m = schnabel.marked_at_large(win)[-1]
    if has_error(finds):
        return fail(args, finds)
    res = petersen.estimate(m, last.caught, last.recaptured, args.ci, args.level)
    finds += checks.check_recaptures(last.recaptured)
    if res["clamped"]:
        finds.append(Finding("MRC020", "info",
                             f"lower limit raised to minimum known alive {res['mka']:g}"))
    res["findings"] = finding_dicts(finds)
    if args.format == "json":
        emit(args, json.dumps(res, indent=2))
    elif args.format == "csv":
        keys = ["m", "c", "r", "lincoln_petersen", "chapman", "variance", "se",
                "ci_low", "ci_high", "ci_method", "level", "mka"]
        emit(args, csv_text(keys, [res[k] for k in keys]))
    else:
        emit(args, petersen_text(res))
    report(finds)
    return 0


def petersen_text(res):
    m, c, r = res["m"], res["c"], res["r"]
    lines = [
        f"Lincoln-Petersen N = {num(res['lincoln_petersen'])}  (M = {m}, C = {c}, R = {r})",
        f"Chapman N = {num(res['chapman'])}  {pct(res['level'])} CI "
        f"{num(res['ci_low'])} .. {num(res['ci_high'])} ({res['ci_method']}, R = {r})"
        f"  min known alive {res['mka']:g}",
        f"Variance = {num(res['variance'])}  SE = {num(res['se'])}",
    ]
    return "\n".join(lines)


def fail(args, finds):
    """Print findings and return exit code 1 (an error finding fired)."""
    report(finds)
    return 1


# ---------- schnabel ----------

def cmd_schnabel(args):
    check_level(args.level)
    rows, finds, _ = load_rows(args)
    if not has_error(finds):
        finds += checks.check_rows(rows, 3)
    if has_error(finds):
        return fail(args, finds)
    res = schnabel.estimate(rows, args.ci, args.level)
    finds += checks.check_recaptures(res["r"]) + checks.check_trend(rows)
    if res["clamped"]:
        finds.append(Finding("MRC020", "info",
                             f"lower limit raised to minimum known alive {res['mka']:g}"))
    res["findings"] = finding_dicts(finds)
    if args.format == "json":
        out = dict(res)
        out["sessions"] = [dict(zip(("session", "caught", "recaptured", "marked", "cxm"), t))
                           for t in res["sessions"]]
        emit(args, json.dumps(out, indent=2))
    elif args.format == "csv":
        keys = ["s", "r", "schnabel", "raw", "ci_low", "ci_high", "ci_method", "level", "mka"]
        emit(args, csv_text(keys, [res[k] for k in keys]))
    else:
        emit(args, schnabel_text(res))
    report(finds)
    return 0


def schnabel_text(res):
    lines = [f"{'session':<8}{'C_t':>6}{'R_t':>6}{'M_t':>7}{'C_t x M_t':>11}"]
    for s, c, r, m, cm in res["sessions"]:
        lines.append(f"{s:<8}{c:>6}{r:>6}{m:>7g}{cm:>11g}")
    lines.append(f"Raw S / R = {num(res['raw'])}  (S = {res['s']:g}, R = {res['r']})")
    lines.append(f"Schnabel N = {num(res['schnabel'])}  {pct(res['level'])} CI "
                 f"{num(res['ci_low'])} .. {num(res['ci_high'])} "
                 f"({res['ci_method']}, R = {res['r']})")
    lines.append(f"Minimum known alive {res['mka']:g}")
    return "\n".join(lines)


# ---------- check ----------

def check_file(path, kind):
    """Return the findings for one file."""
    rows, finds = load_path(path, kind)
    if not has_error(finds):
        finds = finds + checks.check_rows(rows, 2)
    if not has_error(finds):
        finds += checks.check_recaptures(sum(r.recaptured for r in rows))
        finds += checks.check_trend(rows) if len(rows) >= 3 else []
    return finds


def cmd_check(args):
    target = args.counts or args.history
    kind = "counts" if args.counts else "history"
    if os.path.isdir(target):
        files = sorted(os.path.join(target, n) for n in os.listdir(target)
                       if n.lower().endswith(".csv"))
        jobs = [(p, capio.sniff(p)) for p in files]
    else:
        jobs = [(target, kind)]
    code = 0
    for path, kind in jobs:
        finds = check_file(path, kind)
        if len(jobs) > 1:
            print(f"== {os.path.basename(path)}")
        for f in finds:
            print(f)
        if not finds:
            print("no findings")
        if has_error(finds):
            code = 1
    return code


# ---------- plan ----------

def cmd_plan(args):
    check_level(args.level)
    if args.guess < 1 or not 1 <= args.marked <= args.guess:
        raise UsageError("need --guess >= 1 and 1 <= --marked <= --guess")
    print(f"Planner: guess N = {args.guess}, marked M = {args.marked}, level {pct(args.level)}")
    for target, c in planner.plan(args.guess, args.marked, args.level):
        print(f"Within {target * 100:g}% of N: second-session catch C = {c}")
    return 0


# ---------- parser ----------

def source_args(p, required=True):
    g = p.add_mutually_exclusive_group(required=required)
    g.add_argument("--counts", metavar="FILE", help="counts CSV")
    g.add_argument("--history", metavar="FILE", help="capture history CSV")


def build_parser():
    p = argparse.ArgumentParser(prog="mark_recapture",
                                description="Closed-population mark-recapture estimates.")
    sub = p.add_subparsers(dest="cmd", required=True)

    def common(sp):
        sp.add_argument("--ci", choices=["auto", "poisson", "normal"], default="auto")
        sp.add_argument("--level", type=float, default=0.95)
        sp.add_argument("--format", choices=["text", "csv", "json"], default="text")
        sp.add_argument("--out", metavar="FILE")

    sp = sub.add_parser("petersen", help="Lincoln-Petersen and Chapman estimate")
    source_args(sp)
    sp.add_argument("--first", metavar="S")
    sp.add_argument("--second", metavar="S")
    common(sp)
    sp.set_defaults(func=cmd_petersen)

    sp = sub.add_parser("schnabel", help="Schnabel estimate, 3 or more sessions")
    source_args(sp)
    common(sp)
    sp.set_defaults(func=cmd_schnabel)

    sp = sub.add_parser("check", help="check a capture file or a folder of files")
    source_args(sp)
    sp.set_defaults(func=cmd_check)

    sp = sub.add_parser("plan", help="plan the second-session catch size")
    sp.add_argument("--guess", type=int, required=True, help="guess of N")
    sp.add_argument("--marked", type=int, required=True, help="animals marked, M")
    sp.add_argument("--level", type=float, default=0.95)
    sp.set_defaults(func=cmd_plan)
    return p


def main(argv=None):
    try:
        args = build_parser().parse_args(argv)
    except SystemExit as e:
        return int(e.code or 0)
    try:
        return args.func(args)
    except (OSError, UsageError, UnicodeDecodeError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2

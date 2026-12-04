"""Write the synthetic sample files to samples/. Standard library only."""
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "samples")
HEAD = "session,caught,recaptured,released_marked"


def write(name, text):
    path = os.path.join(OUT, name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def counts(rows):
    """rows: (caught, recaptured, released) per session -> CSV text."""
    lines = [HEAD] + [f"S{i}," + ",".join(str(v) for v in r)
                      for i, r in enumerate(rows, 1)]
    return "\n".join(lines) + "\n"


def history_files():
    rng = random.Random(14)
    sessions, p, n_true = 5, 0.15, 300
    histories = []
    for _ in range(n_true):
        h = "".join("1" if rng.random() < p else "0" for _ in range(sessions))
        if "1" in h:  # an animal never caught is not in a capture file
            histories.append(h)
    lines = ["animal_id,history,removed"]
    lines += [f"DEMO-A{i:04d},{h}," for i, h in enumerate(histories, 1)]
    write("history.csv", "\n".join(lines) + "\n")
    # Count form worked out here, without the package, for the round-trip test.
    rows = []
    for t in range(sessions):
        caught = sum(h[t] == "1" for h in histories)
        recap = sum(h[t] == "1" and "1" in h[:t] for h in histories)
        rows.append((caught, recap, caught))
    write("history_counts.csv", counts(rows))


def main():
    write("petersen.csv", counts([(120, 0, 120), (100, 25, 100)]))
    write("schnabel.csv", counts([(40, 0, 40), (45, 6, 45), (50, 12, 50),
                                  (42, 14, 42), (48, 20, 48)]))
    write("schnabel4.csv", counts([(40, 0, 40), (45, 6, 45), (50, 12, 50), (42, 14, 42)]))
    history_files()
    d = "defects/"
    write(d + "r_gt_c.csv", counts([(50, 0, 50), (40, 45, 40)]))            # MRC001
    write(d + "negative.csv", counts([(50, 0, 50), (-5, 3, 40)]))           # MRC002
    write(d + "one_session.csv", counts([(50, 0, 50)]))                     # MRC003
    write(d + "r_zero.csv", counts([(120, 0, 120), (100, 0, 100)]))         # MRC004
    write(d + "r_small.csv", counts([(120, 0, 120), (100, 4, 100)]))        # MRC005
    write(d + "released_gt_caught.csv", counts([(50, 0, 60), (40, 10, 40)]))  # MRC009
    hist = "animal_id,history,removed\n"
    write(d + "history_length.csv",
          hist + "DEMO-A0001,01101,\nDEMO-A0002,0110,\nDEMO-A0003,11000,\n")   # MRC006
    write(d + "history_char.csv",
          hist + "DEMO-A0001,01101,\nDEMO-A0002,01201,\nDEMO-A0003,11000,\n")  # MRC006
    write(d + "history_dup.csv",
          hist + "DEMO-A0001,01101,\nDEMO-A0001,10100,\nDEMO-A0003,11000,\n")  # MRC007
    write(d + "history_removed.csv",
          hist + "DEMO-A0001,01101,2\nDEMO-A0002,10100,\nDEMO-A0003,11000,\n")  # MRC008


if __name__ == "__main__":
    main()

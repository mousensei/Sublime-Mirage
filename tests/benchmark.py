"""Compare an extracted reference tree with this checkout. No editor or user profile needed."""

import argparse
import gc
import runpy
import statistics
import timeit
import tracemalloc
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]


def compare(name, functions, iterations, memory=False):
    if functions[0]() != functions[1]():
        raise ValueError("Different results for " + name)
    samples = [[], []]
    for i in range(9):
        for index in (i % 2, 1 - i % 2):
            elapsed = timeit.timeit(functions[index], number=iterations)
            samples[index].append(elapsed * 1000 / iterations)
    before, after = map(statistics.median, samples)
    print(f"{name:20} {before:9.4f} -> {after:9.4f} ms  {(after / before - 1):+6.1%}")
    if memory:
        peaks = []
        for func in functions:
            gc.collect()
            tracemalloc.start()
            func()
            peaks.append(tracemalloc.get_traced_memory()[1] / 1024)
            tracemalloc.stop()
        print(f"{'peak Python heap':20} {peaks[0]:9.1f} -> {peaks[1]:9.1f} KiB")


def menu_case(frame):
    base = [{"id": str(i), "command": "test"} for i in range(500)]
    overrides = [{"id": str(i), "caption": str(i)} for i in range(500)]
    frame.sublime = SimpleNamespace(find_resources=lambda _: [base, overrides],
                                    load_resource=lambda path: path, decode_value=lambda data: data)
    return frame.menu_source


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path, help="Path to the unmodified source tree")
    roots = [parser.parse_args().reference.resolve(), ROOT]
    modules = [runpy.run_path(str(root / "tests/test_mirage.py")) for root in roots]
    for name, source, runs in [
        ("ordinary", "fn(x,[y])\n" * 1000, 10),
        ("dense", "([])" * 12000, 2),
        ("over limit", "()" * 30000, 2),
        ("sparse", "x" * 1000000 + "()", 4),
        ("plain", "x" * 1000000, 4),
        ("mixed", (" " * 86 + "fn([x]);\n") * 10000, 1),
    ]:
        functions = [lambda b=m["b"], s=source: b.pairs(s, lambda _: False, lambda: False)
                     for m in modules]
        compare(name, functions, runs, name in ("dense", "over limit"))
    raw = modules[0]["m"].dump([{"keys": [f"ctrl+alt+{i}"], "command": "abc"} for i in range(1000)])
    compare("decode keymap", [lambda m=m: m["m"].decode(raw) for m in modules], 4)
    compare("merge menus", [menu_case(m["frame"]) for m in modules], 2)


if __name__ == "__main__":
    main()

"""Exhaustive, closed-form-free check of exact accumulator widths for OCP MX dot products.

Decodes every bit pattern of each element format into an exact rational (no floats),
drops non-finite codes, forms ALL pairwise products of the two operand formats, and finds
the smallest two's-complement register that holds every sum of k products on the product
grid, checking that one bit fewer fails. Works for same-format and mixed-format pairs.

    python verify_exhaustive.py            # all tables
"""
from fractions import Fraction
import itertools, json

FP = {"E2M1": (2, 1, 1), "E2M3": (2, 3, 1), "E3M2": (3, 2, 3), "E4M3": (4, 3, 7), "E5M2": (5, 2, 15)}


def values(name):
    if name.startswith("INT8"):
        lo = -128 if name == "INT8-128" else -127
        return sorted({Fraction(c, 64) for c in range(lo, 128)})
    e, m, b = FP[name]
    out = set()
    for code in range(1 << (1 + e + m)):
        s, ex, man = code >> (e + m), (code >> m) & ((1 << e) - 1), code & ((1 << m) - 1)
        if name == "E5M2" and ex == (1 << e) - 1:
            continue                                   # Inf / NaN
        if name == "E4M3" and ex == (1 << e) - 1 and man == (1 << m) - 1:
            continue                                   # NaN
        v = (Fraction(man, 1 << m) * Fraction(2) ** (1 - b) if ex == 0
             else (1 + Fraction(man, 1 << m)) * Fraction(2) ** (ex - b))
        out.add(-v if s else v)
    return sorted(out)


def grid(fracs):
    """Largest power of two 2^-t such that every value is an integer multiple of it."""
    t = 0
    while any((f * 2 ** t).denominator != 1 for f in fracs):
        t += 1
    return Fraction(1, 2 ** t)


def width(lo, hi):
    w = 1
    while not (-(1 << (w - 1)) <= lo and hi <= (1 << (w - 1)) - 1):
        w += 1
    return w


def exact(fa, fb, k):
    va, vb = values(fa), values(fb)
    prods = {a * b for a in va for b in vb}
    g = grid(prods)
    nz = min(abs(p) for p in prods if p)
    assert nz == g, "smallest nonzero product equals the grid step"   # LSB is attained
    lo, hi = int(k * min(prods) / g), int(k * max(prods) / g)
    w = width(lo, hi)
    assert not (-(1 << (w - 2)) <= lo and hi <= (1 << (w - 2)) - 1)    # w-1 fails
    return w, lo, hi


def clog2(k):               # ceil(log2(k)) for integers k >= 1, no floating point
    return (k - 1).bit_length()


def w_gen(f, k):            # Eq. (2): Abdurakhmanov & Fahmy; integer product rule for MXINT8
    if f.startswith("INT8"):
        return 2 * 8 + clog2(k)
    e, m, _ = FP[f]
    return 2 * (2 ** e + m) + clog2(k)


def w_agg(fa, fb, k):       # Eq. (3): Aggarwal, Damsgaard et al. (minifloat MAC)
    (ea, ma, _), (eb, mb, _) = FP[fa], FP[fb]
    return 2 ** ea + ma + 2 ** eb + mb + clog2(k) - 1


if __name__ == "__main__":
    ALL = ["E2M1", "E2M3", "E3M2", "E4M3", "E5M2", "INT8", "INT8-128"]   # INT8: -127..127; INT8-128: -128 admitted
    res = {}
    # Table 2: equal formats, k = 32
    res["table2_k32"] = {f: dict(zip(("w", "lo", "hi"), exact(f, f, 32)),
                                 w_AD=w_agg(f, f, 32) if f in FP else None,
                                 w_gen=w_gen(f, 32)) for f in ALL}
    # Table 3: equal formats by block size
    res["table3_by_k"] = {f: {k: exact(f, f, k)[0] for k in (8, 16, 32, 64)} for f in ALL}
    # Table 4 and text: every unordered pair of different formats, k = 32 (21 pairs)
    res["table4_pairs_k32"] = {f"{a}x{b}": dict(w=exact(a, b, 32)[0],
                                               w_AD=w_agg(a, b, 32) if a in FP and b in FP else None)
                               for a, b in itertools.combinations(ALL, 2)}
    # Text, Section 4
    res["gap_vs_gen_k1to64"] = {f: sorted({w_gen(f, k) - exact(f, f, k)[0] for k in range(1, 65)}) for f in FP}
    res["E5M2_k5"] = dict(w=exact("E5M2", "E5M2", 5)[0], w_gen=w_gen("E5M2", 5))
    res["INT8-128_k3"] = dict(w=exact("INT8-128", "INT8-128", 3)[0], w_gen=w_gen("INT8-128", 3))
    print(json.dumps(res, indent=1))

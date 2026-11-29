# Adder-tree gate counts (Table 5 of the note)

32-input signed adder tree, 31 two-input adders. Level-i adders are W[i] bits wide
(W[0] = product width, W[5] = accumulator width). Each design receives products at its
own width: the extra high input bits of the wider designs are free primary inputs, not
tied to sign extension. The comparison is therefore between two trees, not between two
complete MX units fed with identical products.

    python gen_tree.py                     # writes e4m3_*.v, e5m2_*.v
    for d in e4m3_exact e4m3_gen e5m2_exact e5m2_gen e5m2_ad c_e4m3_gen c_e5m2_gen c_e5m2_ad; do
      sed "s/TOP/$d/g" run.ys.tmpl > $d.ys && yosys -q -s $d.ys   # writes $d.stat
    done

Flow (Yosys 0.33, git 2584903a060, bundled ABC): `synth -flatten` (which itself runs
`abc -fast`), then a second `abc -g AND,NAND,OR,NOR,XOR,XNOR,ANDNOT,ORNOT,MUX`,
`opt_clean`, `stat`. Counts are generic cells, not area or power in any process.

| design | widths (product -> sum) | cells |
|---|---|---|
| e4m3_gen | 38 -> 43 | 6033 |
| e4m3_exact | 37 -> 42 | 5877 |
| e5m2_gen | 68 -> 73 | 10744 |
| e5m2_ad | 67 -> 72 | 10589 |
| e5m2_exact | 65 -> 70 | 10280 |

## Control: identical products

    python gen_tree.py   # also writes c_e4m3_gen.v, c_e5m2_gen.v, c_e5m2_ad.v

Here every tree receives the same products at the tight product width (37 bits for
E4M3, 65 for E5M2), sign-extended into its own wider adders.

| design | widths (product -> sum) | cells |
|---|---|---|
| c_e4m3_gen | 37 sign-extended into 38 -> 43 | 5877 |
| c_e5m2_gen | 65 sign-extended into 68 -> 73 | 10280 |
| c_e5m2_ad | 65 sign-extended into 67 -> 72 | 10280 |

All equal the tight trees (5877, 10280): a flattening tool that sees the sign extension
removes the redundant bits itself. The saving in the first table exists only when the
extra high bits are not visibly redundant.

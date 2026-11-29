"""Emit a 32-input signed adder tree whose level-i adders are W[i] bits wide."""
import sys
def tree(name, W):            # W[0] product width, W[1..5] widths of sums of 2,4,..,32
    L=[f"module {name}(input wire [{32*W[0]-1}:0] p, output wire signed [{W[5]-1}:0] s);"]
    for j in range(32):
        L.append(f"  wire signed [{W[0]-1}:0] l0_{j} = p[{(j+1)*W[0]-1}:{j*W[0]}];")
    n=32
    for i in range(1,6):
        n//=2
        for j in range(n):
            L.append(f"  wire signed [{W[i]-1}:0] l{i}_{j} = $signed(l{i-1}_{2*j}) + $signed(l{i-1}_{2*j+1});")
    L.append("  assign s = l5_0;\nendmodule")
    return "\n".join(L)
cfg = {  # bitlen(C^2): E4M3 36, E5M2 64 ; general formula operand width n=2^E+M: product 2n
 "e4m3_exact":[1+36+i for i in range(6)], "e4m3_gen":[2*19+i for i in range(6)],
 "e5m2_exact":[1+64+i for i in range(6)], "e5m2_gen":[2*34+i for i in range(6)],
 "e5m2_ad":[67+i for i in range(6)],   # Aggarwal, Damsgaard et al.: 72-bit sum
}
for k,W in cfg.items():
    open(k+".v","w").write(tree(k,W)); print(k,W)

# Control: every tree receives the SAME products at the tight product width, sign-extended
# into its own wider adders (Section 6 of the note). All variants map to the same count.
def ctrl(name, pin, W):
    v = tree(name, W).replace(f"input wire [{32*W[0]-1}:0] p", f"input wire [{32*pin-1}:0] p")
    for j in range(32):
        v = v.replace(f"= p[{(j+1)*W[0]-1}:{j*W[0]}];", f"= $signed(p[{(j+1)*pin-1}:{j*pin}]);")
    return v
ctl = {"c_e4m3_gen": (37, cfg["e4m3_gen"]), "c_e5m2_gen": (65, cfg["e5m2_gen"]), "c_e5m2_ad": (65, cfg["e5m2_ad"])}
for k, (pin, W) in ctl.items():
    open(k + ".v", "w").write(ctrl(k, pin, W)); print(k, pin, W)

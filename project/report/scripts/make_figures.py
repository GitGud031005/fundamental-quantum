"""Draw every data figure of the report as a vector PDF.

    python scripts/make_figures.py [path/to/project]

Reads the CSV files and the saved phases from the project folder and imports
src/qsvt_demo.py, so every curve comes from the same code as the experiments.
Output: figures/*.pdf, plus scripts/derived_numbers.txt with the numbers that
the report quotes but that are not stored in project/data.
"""
import csv
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from numpy.polynomial import chebyshev as C
from scipy.optimize import linprog, minimize

HERE = Path(__file__).resolve().parent
REPORT = HERE.parent
OUT = REPORT / "figures"
OUT.mkdir(exist_ok=True)

candidates = [Path(sys.argv[1])] if len(sys.argv) > 1 else []
candidates += [REPORT.parent, REPORT.parent / "repo" / "project", REPORT.parent / "project"]
PROJECT = next(p for p in candidates if (p / "src" / "qsvt_demo.py").exists())
DATA = PROJECT / "data"
sys.path.insert(0, str(PROJECT / "src"))
import qsvt_demo as q  # noqa: E402

BLUE, ORANGE, AQUA = "#2a78d6", "#eb6834", "#1baf7a"
INK, INK2, GRID = "#0b0b0b", "#52514e", "#e4e3de"
FULL, HALF = 6.2, 4.6                         # inches; text block is 6.3 in wide

plt.rcParams.update({
    "font.family": "STIXGeneral", "mathtext.fontset": "stix", "font.size": 9.5,
    "axes.labelsize": 9.5, "axes.titlesize": 9.5, "legend.fontsize": 8.5,
    "xtick.labelsize": 8.5, "ytick.labelsize": 8.5,
    "axes.edgecolor": INK2, "axes.labelcolor": INK, "text.color": INK,
    "xtick.color": INK2, "ytick.color": INK2,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True,
    "axes.linewidth": 0.7, "lines.linewidth": 1.6, "lines.markersize": 4.5,
    "legend.frameon": False, "pdf.fonttype": 42,
})

derived = []


def note(text):
    derived.append(text)
    print("  " + text)


def read(name):
    with open(DATA / name, encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    return {k: np.array([r[k] for r in rows]) for k in rows[0]}


def save(fig, name):
    fig.savefig(OUT / f"{name}.pdf", bbox_inches="tight", pad_inches=0.03,
                metadata={"CreationDate": None, "Creator": None, "Producer": None})
    plt.close(fig)
    print("wrote figures/" + name + ".pdf")


def label(ax, x, y, s, **kw):
    kw.setdefault("fontsize", 8.5)
    kw.setdefault("color", INK)
    ax.text(x, y, s, **kw)


f1 = lambda x: 0.8 * np.cos(3 * x)
PHIS = np.load(DATA / "phases_cos3x_d10.npy")

# ------------------------------------------------------------------ E3 Grover
e3 = read("e3_grover.csv")
fig, ax = plt.subplots(figsize=(HALF, 2.6))
for M, col, mk, ls in [("1", BLUE, "o", "-"), ("3", ORANGE, "s", "--")]:
    m = e3["M"] == M
    k = e3["k"][m].astype(float)
    theta = np.arcsin(np.sqrt(float(M) / 64))
    kk = np.linspace(0, 12, 400)
    ax.plot(kk, np.sin((2 * kk + 1) * theta) ** 2, ls, color=col, lw=1.2)
    ax.plot(k, e3["statevector"][m].astype(float), mk, color=col, mec="white", mew=0.6,
            label=f"$M={M}$: simulation (marks), $\\sin^2((2k+1)\\theta)$ (line)")
ax.axvline(6, color=INK2, lw=0.7, ls=":")
label(ax, 6.1, 1.05, "$k^*=6$ for $M=1$", color=INK2)
ax.set_xlabel("Grover iterations $k$")
ax.set_ylabel("success probability")
ax.set_ylim(-0.02, 1.14)
ax.set_xticks(range(0, 13, 2))
ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.22), ncol=1)
save(fig, "fig_grover")

# ------------------------------------------------------- E1a zero phases = T_d
xs = np.linspace(-1, 1, 601)
fig, ax = plt.subplots(figsize=(HALF, 2.6))
for d, col, ls in [(3, BLUE, "-"), (6, ORANGE, "--"), (9, AQUA, "-.")]:
    P = np.array([q.qsp(np.zeros(d + 1), x, "Wx")[0, 0].real for x in xs])
    ax.plot(xs, P, ls, color=col, label=f"$d={d}$: $T_{d}(x)$")
ax.set_xlabel("$x$")
ax.set_ylabel("$P(x)$ with all phases zero")
ax.set_xlim(-1, 1)
ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=3)
save(fig, "fig_chebyshev")

# ------------------------------------------------------- degree vs smoothness
e5, e6, e11 = read("e5_degrees.csv"), read("e6_degrees.csv"), read("e11_pca_degrees.csv")
fig, axs = plt.subplots(1, 3, figsize=(FULL, 2.15))
t = e5["t"].astype(float)
axs[0].plot(t, e5["deg_cos_1e-6"].astype(float), "o-", color=BLUE)
axs[0].set_xlabel("time $t$"); axs[0].set_ylabel("degree")
axs[0].set_title("$\\cos(tx)$, $\\varepsilon=10^{-6}$")
m8 = e6["n"] == "8"
kap = e6["kappa"][m8].astype(float)
axs[1].plot(kap, e6["degree"][m8].astype(float), "o-", color=BLUE)
axs[1].set_xlabel("condition number $\\kappa$")
axs[1].set_title("smoothed $1/x$, $\\varepsilon=10^{-3}$")
dl = e11["delta"].astype(float)
axs[2].plot(1 / dl, e11["degree"].astype(float), "o-", color=BLUE)
axs[2].set_xlabel("inverse gap $1/\\delta$")
axs[2].set_title("smoothed step, $\\varepsilon=10^{-2}$")
for a in axs:
    a.set_ylim(0, None); a.set_xlim(0, None)
label(axs[0], 32.5, 22, "degree$/t=1.5$\nat $t=32$", ha="right", va="top", color=INK2)
label(axs[1], 32, 110, "about $13.3\\,\\kappa$", ha="right", color=INK2)
label(axs[2], 19, 50, "about $5/\\delta$", ha="right", color=INK2)
fig.tight_layout(w_pad=1.2)
save(fig, "fig_degree_smoothness")

# ----------------------------------------------------------- E1 phase fit
grid = np.linspace(-1, 1, 2001)
P = np.array([q.qsp(PHIS, x)[0, 0] for x in grid])
res = P.real - f1(grid)
note(f"E1 max|Re P - f| on 2001 points = {np.max(np.abs(res)):.3e}")
fig, axs = plt.subplots(2, 1, figsize=(HALF + 0.4, 2.6), sharex=True, height_ratios=[1.7, 1])
axs[0].plot(grid, f1(grid), color=BLUE, lw=4, alpha=0.35, label="target $0.8\\cos(3x)$")
axs[0].plot(grid, P.real, "--", color=INK, lw=1.2, label="$\\mathrm{Re}\\,P(x)$ from the 11 phases")
axs[0].set_ylabel("value")
axs[0].legend(loc="lower center")
axs[1].plot(grid, res * 1e6, color=ORANGE, lw=1.1)
axs[1].axhline(0, color=INK2, lw=0.6)
axs[1].set_ylabel("error $\\times10^{6}$")
axs[1].set_xlabel("$x$")
axs[1].set_xlim(-1, 1)
fig.tight_layout(h_pad=0.6)
save(fig, "fig_phase_fit")

# ------------------------------------------- restarts and what limits the fit
m = 11
nodes = np.cos((2 * np.arange(m) + 1) * np.pi / (2 * m))


def loss(ph):
    return sum((q.qsp(ph, x)[0, 0].real - f1(x)) ** 2 for x in nodes)


q.reset_rng()
errs = []
for _ in range(8):
    r = minimize(loss, q.rng.uniform(-np.pi, np.pi, m), method="BFGS")
    errs.append(max(abs(q.qsp(r.x, x)[0, 0].real - f1(x)) for x in grid))
note("restart max errors: " + ", ".join(f"{e:.1e}" for e in errs))
degs = np.arange(2, 17, 2)
cheb = [np.max(np.abs(C.chebval(grid, C.chebinterpolate(f1, d)) - f1(grid))) for d in degs]
note("Chebyshev interpolation error: " + ", ".join(f"d={d}:{e:.2e}" for d, e in zip(degs, cheb)))
pol = minimize(loss, PHIS, method="BFGS", options={"gtol": 1e-12})
perr = max(abs(q.qsp(pol.x, x)[0, 0].real - f1(x)) for x in grid)
note(f"phases polished with gtol=1e-12: max error {perr:.2e}")
q.reset_rng()
tight = [minimize(loss, q.rng.uniform(-np.pi, np.pi, m), method="BFGS", options={"gtol": 1e-8}).x for _ in range(8)]
note("restart max errors with gtol=1e-8: " + ", ".join(
    f"{max(abs(q.qsp(p_, x)[0, 0].real - f1(x)) for x in grid):.1e}" for p_ in tight))
fig, axs = plt.subplots(1, 2, figsize=(FULL, 2.1))
axs[0].semilogy(degs, cheb, "o-", color=BLUE, label="Chebyshev interpolant")
axs[0].semilogy([10], [np.max(np.abs(res))], "D", color=ORANGE, ms=6, mec="white", mew=0.6,
                label="saved phases ($d=10$)")
axs[0].set_xlabel("degree $d$"); axs[0].set_ylabel("maximum error")
axs[0].set_xticks(degs)
axs[0].legend(loc="lower left")
axs[1].bar(range(1, 9), errs, width=0.62, color=BLUE)
axs[1].axhline(1e-4, color=ORANGE, lw=1.1, ls="--")
label(axs[1], 0.55, 1.25e-4, "pass criterion $10^{-4}$", color=INK)
axs[1].set_yscale("log"); axs[1].set_ylim(1e-6, 5e-4)
axs[1].set_xlabel("BFGS restart"); axs[1].set_ylabel("maximum error")
axs[1].set_xticks(range(1, 9)); axs[1].grid(axis="x", visible=False)
fig.tight_layout(w_pad=1.6)
save(fig, "fig_fit_limits")

# ------------------------------------------------ QSVT: one QSP per eigenvalue
q.reset_rng()
A = q.random_hermitian(4, scale=1.1)
lam, V = np.linalg.eigh(A)
Pl = np.array([q.qsp(PHIS, l)[0, 0] for l in lam])
w = (V.T @ (np.ones(4) / 2)) ** 2
note("eigenvalues " + ", ".join(f"{x:.4f}" for x in lam))
note("weights " + ", ".join(f"{x:.4f}" for x in w))
note("|P|^2 " + ", ".join(f"{abs(x)**2:.4f}" for x in Pl) + " | (Re P)^2 " + ", ".join(f"{x.real**2:.4f}" for x in Pl))
note("p(complex P) for the eight gtol=1e-8 solutions: " + ", ".join(
    f"{sum(w * np.abs([q.qsp(p_, l)[0, 0] for l in lam]) ** 2):.4f}" for p_ in tight))
note(f"p(complex P) = {np.sum(w*abs(Pl)**2):.4f}, p(real part) = {np.sum(w*Pl.real**2):.4f}")
fig, ax = plt.subplots(figsize=(HALF + 0.6, 2.8))
ax.plot(grid, P.real, color=BLUE, label="$\\mathrm{Re}\\,P(x)=0.8\\cos(3x)$")
ax.plot(grid, P.imag, "--", color=ORANGE, label="$\\mathrm{Im}\\,P(x)$ (left over)")
for i, l in enumerate(lam):
    ax.axvline(l, color=INK2, lw=0.7, ls=":")
    label(ax, l, 1.06, f"$\\lambda_{i+1}$", ha="center", color=INK2)
ax.plot(lam, Pl.real, "o", color=BLUE, mec="white", mew=0.7, ms=6)
ax.plot(lam, Pl.imag, "s", color=ORANGE, mec="white", mew=0.7, ms=5.5)
ax.set_xlim(-1, 1); ax.set_ylim(-1, 1.02)
ax.set_xlabel("$x$ (signal) or $\\lambda$ (eigenvalue of $A$)")
ax.set_ylabel("value")
ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=2)
save(fig, "fig_qsvt_eigen")

# ------------------------------------------------------- QSVT circuit (Qiskit)
qc = q.QuantumCircuit(3)                      # same gates as qsvt_circuit, wider box label
UA = q.Operator(q.block_encode(A))
qc.rz(-2 * PHIS[-1], 2)
for p in PHIS[-2::-1]:
    qc.unitary(UA, [0, 1, 2], label="    $U_A$  ")
    qc.rz(-2 * p, 2)
assert np.allclose(q.Operator(qc).data, q.Operator(q.qsvt_circuit(A, PHIS)).data)
style = {"displaycolor": {"rz": ("#cfe1f7", "#0b0b0b"), "unitary": ("#f3f2ee", "#0b0b0b")},
         "linecolor": "#52514e", "textcolor": "#0b0b0b", "backgroundcolor": "#ffffff",
         "fontsize": 13, "subfontsize": 11}
fig = qc.draw("mpl", fold=12, scale=0.9, style=style)
save(fig, "fig_qsvt_circuit")

# ------------------------------------------------------------ E4 fixed point
e4 = read("e4_success.csv")
a = e4["a"].astype(float)
fig, ax = plt.subplots(figsize=(HALF + 0.4, 2.7))
ax.semilogx(a, e4["grover"].astype(float), "--", color=ORANGE, lw=1.3, label="Grover, $k=7$ iterations ($T_{15}$)")
ax.semilogx(a, e4["fixed_point"].astype(float), color=BLUE, lw=1.9, label="fixed-point, $L=15$ (7 generalised iterations)")
ax.axhline(0.99, color=INK2, lw=0.7, ls=":")
ax.axvline(0.05, color=INK2, lw=0.7, ls=":")
label(ax, 0.0535, 1.03, "$a=w=0.05$", color=INK2)
label(ax, 0.00105, 1.005, "$1-\\delta^2=0.99$", color=INK2, va="bottom")
ax.set_ylim(-0.02, 1.1); ax.set_xlim(1e-3, 1)
ax.set_xlabel("fraction of marked items $a$"); ax.set_ylabel("success probability")
ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.21), ncol=1)
save(fig, "fig_fixed_point")
s = a >= 0.05
note(f"E4: Grover min on a>=0.05 = {e4['grover'].astype(float)[s].min():.1e}, fixed-point min = {e4['fixed_point'].astype(float)[s].min():.4f}")
note(f"E4: guarantee starts at w = tanh^2(arccosh(1/delta)/L) = {np.tanh(np.arccosh(10)/15)**2:.4f}")

# ---------------------------------------------------------------- E5 Trotter
fig, ax = plt.subplots(figsize=(HALF + 0.6, 2.9))
for key, col, mk, ls, lab in [("trotter1_steps", ORANGE, "s", "--", "first-order Trotter: steps"),
                              ("trotter2_steps", AQUA, "^", "-.", "second-order Trotter: steps"),
                              ("qsvt_degree_1e-3", BLUE, "o", "-", "QSVT: polynomial degree")]:
    y = e5[key].astype(float)
    ax.loglog(t, y, ls, marker=mk, color=col, mec="white", mew=0.6, label=lab)
    label(ax, 35, y[-1], f"{int(y[-1]):,}", va="center")
ax.set_xlim(0.9, 80); ax.set_xticks(t); ax.set_xticklabels([f"{int(v)}" for v in t]); ax.minorticks_off()
ax.set_xlabel("evolution time $t$"); ax.set_ylabel("count for error $10^{-3}$")
ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=2)
save(fig, "fig_trotter")
for key in ["qsvt_degree_1e-3", "trotter1_steps", "trotter2_steps"]:
    y = e5[key].astype(float)
    note(f"E5 slope of {key} over the last three times: {np.polyfit(np.log(t[-3:]), np.log(y[-3:]), 1)[0]:.2f}")


def true_degree(f, d):
    """Degree of the interpolant; one below d when the parity of f differs from that of d."""
    return int(np.max(np.nonzero(np.abs(C.chebinterpolate(f, d)) > 1e-12)[0]))


for tt in (1, 2, 4, 8, 16, 32):
    dc = true_degree(lambda x: np.cos(tt * x), q.min_degree(lambda x: np.cos(tt * x), 5e-4))
    ds = true_degree(lambda x: np.sin(tt * x), q.min_degree(lambda x: np.sin(tt * x), 5e-4))
    note(f"E5 t={tt}: deg cos {dc}, deg sin {ds}, sum {dc+ds}, times three for one round of oblivious amplification {3*(dc+ds)}")
q.reset_rng()
H = q.random_hermitian(8, scale=1.0)
Ad = np.diag(np.diag(H)); B = H - Ad
cm = np.linalg.norm(Ad @ B - B @ Ad, 2)
note(f"E5 ||[A,B]|| = {cm:.4f}; commutator bound t^2||[A,B]||/(2 eps): t=1 -> {cm/2e-3:.0f}, t=32 -> {32**2*cm/2e-3:.0f}")

# ------------------------------------------------------------ E6 smoothed 1/x
fig, axs = plt.subplots(1, 2, figsize=(FULL, 2.6))
g = q.g_inv(8)
axs[0].plot(grid, 2 * g(grid), "--", color=ORANGE, lw=1.3, label="without the factor 0.5")
axs[0].plot(grid, g(grid), color=BLUE, label="with the factor 0.5")
for y in (-1, 1):
    axs[0].axhline(y, color=INK2, lw=0.8, ls=":")
label(axs[0], -0.97, 1.08, "bound $|f|\\leq1$", color=INK2)
axs[0].set_xlabel("$x$"); axs[0].set_ylabel("$g(x)$ for $\\kappa=8$"); axs[0].set_xlim(-1, 1)
axs[0].legend(loc="upper center", bbox_to_anchor=(0.5, -0.3), ncol=1)
axs[1].loglog(kap, e6["degree"][m8].astype(float), "o", color=BLUE, label="minimum degree ($\\varepsilon=10^{-3}$)")
axs[1].loglog(kap, 13.3 * kap, ":", color=INK2, lw=1, label="$13.3\\,\\kappa$")
for k_, d_ in zip(kap, e6["degree"][m8]):
    label(axs[1], k_ * 1.1, float(d_) * 0.78, d_)
axs[1].set_xticks(kap); axs[1].set_xticklabels([f"{int(v)}" for v in kap]); axs[1].minorticks_off()
axs[1].set_ylim(17, 700); axs[1].set_yticks([25, 50, 100, 200, 400]); axs[1].set_yticklabels(["25", "50", "100", "200", "400"])
axs[1].set_xlabel("condition number $\\kappa$"); axs[1].set_ylabel("degree (log scale)")
axs[1].legend(loc="upper center", bbox_to_anchor=(0.5, -0.3), ncol=1)
fig.tight_layout(w_pad=1.6)
save(fig, "fig_inverse")
note(f"E6 max|g| kappa=8: {np.max(np.abs(2*g(np.linspace(-1,1,4001)))):.3f} before, {q.check_bounded(g):.3f} after")
for k_, d_ in zip(kap, e6["degree"][m8].astype(int)):
    c = C.chebinterpolate(q.g_inv(k_), d_)
    note(f"E6 kappa={int(k_)}: interpolant max {np.max(np.abs(C.chebval(np.linspace(-1,1,20001), c))):.4f}")

# ---------------------------------------------------- E8 polynomial method, OR
e8 = read("e8_or_degree.csv")
N, d = 64, 6
k = np.arange(N + 1)
Vm = C.chebvander(2 * k / N - 1, d)
lo, hi = np.where(k == 0, -1 / 3, 2 / 3), np.where(k == 0, 1 / 3, 4 / 3)
sol = linprog(np.zeros(d + 1), A_ub=np.vstack([Vm, -Vm]), b_ub=np.concatenate([hi, -lo]),
              bounds=[(None, None)] * (d + 1), method="highs")
fig, axs = plt.subplots(1, 2, figsize=(FULL, 2.5), width_ratios=[1.35, 1])
kk = np.linspace(0, N, 800)
axs[0].axhspan(2 / 3, 4 / 3, color="#dfeaf8", lw=0)
axs[0].plot([0, 0], [-1 / 3, 1 / 3], color=ORANGE, lw=5, alpha=0.5, solid_capstyle="butt")
axs[0].plot(kk, C.chebval(2 * kk / N - 1, sol.x), color=BLUE, lw=1.3)
axs[0].plot(k, Vm @ sol.x, "o", color=BLUE, ms=2.2)
label(axs[0], 63, 1.36, "allowed for $k\\geq1$: $|q(k)-1|\\leq 1/3$", ha="right", va="bottom", color=INK2)
label(axs[0], 2.5, -0.30, "allowed at $k=0$: $|q(0)|\\leq 1/3$", color=INK2)
axs[0].set_xlabel("number of ones $k$ ($N=64$)"); axs[0].set_ylabel("$q(k)$, degree 6")
axs[0].set_xlim(-1.5, 64); axs[0].set_ylim(-0.45, 1.55)
Ns = e8["N"].astype(float); ds = e8["min_degree"].astype(float)
axs[1].plot(np.sqrt(Ns), ds, "o-", color=BLUE, label="minimum degree $d$")
axs[1].plot([0, 17], [0, 17 * 0.7], ":", color=INK2, lw=1, label="$0.7\\sqrt{N}$")
for n_, d_ in zip(Ns, ds):
    label(axs[1], np.sqrt(n_) + 0.3, d_ - 1.4, f"$N={int(n_)}$: {int(d_)}")
axs[1].set_xlim(0, 24); axs[1].set_ylim(0, 13.5)
axs[1].set_xlabel("$\\sqrt{N}$"); axs[1].set_ylabel("degree")
axs[1].legend(loc="upper left")
fig.tight_layout(w_pad=1.4)
save(fig, "fig_or")

# ----------------------------------------------------------------- E11 PCA
q.reset_rng()
svals = np.concatenate([[0.95, 0.8], q.rng.uniform(0, 0.25, 14)])
X = q.matrix_with_singular_values(16, 16, svals)
_, _, Vt = np.linalg.svd(X)
Pt = Vt[:2].T @ Vt[:2]
Hd = q.hermitian_dilation(X)
fine = np.linspace(-1, 1, 40001)
for dl_, dg in zip(dl, e11["degree"].astype(int)):
    c = C.chebinterpolate(q.smooth_step(0.5, dl_), dg)
    mx = np.max(np.abs(C.chebval(fine, c)))
    e_raw = np.linalg.norm(q.f_of_A(lambda x: C.chebval(x, c), Hd)[16:, 16:] - Pt, 2)
    e_res = np.linalg.norm(q.f_of_A(lambda x: C.chebval(x, c) / mx, Hd)[16:, 16:] - Pt, 2)
    note(f"E11 delta={dl_}: degree {dg}, max|p| = {mx:.4f}, projector error {e_raw:.2e}, after dividing by max|p| {e_res:.2e}")
ratios = []
for dl_ in (0.3, 0.2, 0.1):
    d0 = q.min_degree(q.smooth_step(0.5, dl_), 1e-2)
    for fac in (2, 4, 8):
        ratios.append(q.min_degree(q.smooth_step(0.5 / fac, dl_ / fac), 1e-2) / d0 / fac)
note(f"step degree after loading factors 2, 4, 8, relative to the factor: {min(ratios):.2f} to {max(ratios):.2f}")
fig, axs = plt.subplots(1, 2, figsize=(FULL, 2.6), width_ratios=[1.35, 1])
xx = np.linspace(0, 1, 1200)
fs = q.smooth_step(0.5, 0.1)
cc = C.chebinterpolate(fs, 50)
axs[0].plot(xx, C.chebval(xx, cc), color=BLUE, label="degree-50 polynomial")
axs[0].plot(xx, fs(xx), "--", color=INK, lw=0.9, label="smoothed step, $\\tau=0.5$, $\\delta=0.1$")
axs[0].axhline(1, color=INK2, lw=0.7, ls=":")
axs[0].plot(svals[2:], np.full(14, -0.09), "|", color=ORANGE, ms=7, mew=1.2)
axs[0].plot(svals[:2], np.full(2, -0.09), "|", color=AQUA, ms=9, mew=2)
label(axs[0], 0.0, -0.15, "14 noise values", ha="left", va="top", color=INK2)
label(axs[0], 0.875, -0.15, "2 components", ha="center", va="top", color=INK2)
axs[0].set_ylim(-0.3, 1.12); axs[0].set_xlim(-0.02, 1); axs[0].set_yticks([0, 0.25, 0.5, 0.75, 1])
axs[0].set_xlabel("singular value $\\sigma$"); axs[0].set_ylabel("filter value")
axs[0].legend(loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=2, columnspacing=1.0, handlelength=1.6)
axs[1].plot(1 / dl, e11["degree"].astype(float), "o-", color=BLUE)
for dl_, dg in zip(dl, e11["degree"]):
    label(axs[1], 1 / dl_ + 0.5, float(dg) - 9, f"$\\delta={dl_:g}$: {dg}")
axs[1].set_xlim(0, 28); axs[1].set_ylim(0, 105)
axs[1].set_xlabel("$1/\\delta$"); axs[1].set_ylabel("degree")
fig.tight_layout(w_pad=1.4)
save(fig, "fig_pca")

# ------------------------------------------------------------- E12 loading
e12 = read("e12_frobenius_ratio.csv")
fig, ax = plt.subplots(figsize=(HALF, 2.5))
NN = np.array([256, 512, 1024.0])
full = e12["fro_over_spectral"][e12["matrix"] == "full rank"].astype(float)
low = e12["fro_over_spectral"][e12["matrix"] == "rank 5"].astype(float)
nn = np.linspace(200, 1100, 200)
ax.plot(nn, np.sqrt(nn) / 2, ":", color=INK2, lw=1, label="$\\sqrt{N}/2$")
ax.plot(NN, full, "s-", color=ORANGE, label="full-rank Gaussian matrix")
ax.plot(NN, low, "o-", color=BLUE, label="rank-5 matrix ($\\leq\\sqrt{5}$)")
for n_, v in zip(NN, full):
    label(ax, n_ - 12, v + 0.8, f"{v:.1f}", ha="right")
for n_, v in zip(NN, low):
    label(ax, n_, v + 0.8, f"{v:.1f}", ha="center")
ax.set_xticks(NN); ax.set_xlim(200, 1100); ax.set_ylim(0, 19)
ax.set_xlabel("matrix size $N$"); ax.set_ylabel("$\\|A\\|_F/\\|A\\|$")
ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.23), ncol=1)
save(fig, "fig_loading")

(HERE / "derived_numbers.txt").write_text("\n".join(derived) + "\n", encoding="utf-8")

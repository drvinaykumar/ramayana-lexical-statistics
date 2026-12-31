#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Lexical statistics of the Valmiki Ramayana  (release v2.1)
=========================================================
Data and code for

    Vinay Kumar, Rahul Upadhyay and Shruti Krishna Bhat,
    "What Word Frequencies Reveal: Analysis of the Valmiki Ramayana with
    Computational Linguistic Techniques" (ISCLS).

One command reproduces every number, table and figure in the paper.

USAGE
    python ramayana_analysis.py              # rebuild everything from data/Ramayan_copy.xlsx
    python ramayana_analysis.py WORKBOOK     # ... from another copy of the workbook
    python ramayana_analysis.py --matrix     # start from analysis_out/word_by_kanda_matrix.csv

Without a workbook the script starts from the committed matrix, so every result
except the cleaning counts of Section 2 can be regenerated from the matrix alone.

OUTPUT (written to analysis_out/; numbers refer to the corrected paper)
    word_by_kanda_matrix.csv    the corpus (Section 2)
    cleaning_report.txt         Section 2: what was removed (workbook runs only)
    stats_per_kanda.csv         Tables 1 and 5
    top_words.csv               Table 2
    spectrum.csv                Table 3
    heaps.csv                   Table 4
    cosine_raw.csv              Table 6
    cosine_tfidf.csv            Table 7
    tfidf_top_forms.csv         Section 5.2 (each book's highest-weighted forms)
    jaccard.csv                 Table 8
    spearman.csv                Section 5.1
    chi_square.txt              Section 5.1
    delta_mfw300.csv            Table 9
    delta_robustness.csv        Table 10
    jsd.csv                     Section 5.4
    bootstrap_support.txt       Section 5.4 and Figure 5 (seed 42)
    bootstrap_seeds.csv         Section 5.4 (the same bootstrap with seeds 0, 1, 42, 123)
    exclusive_pairs.csv         Table 11
    keyness_frame_vs_core.csv   Table 12
    paper_numbers.md            every number quoted in the text, section by section
    fig_sizes.png, fig_zipf.png, fig_coverage.png, fig_cosine.png, fig_dendrogram.png
                                Figures 1-5

Dependencies: pandas, numpy, scipy, matplotlib; openpyxl to read the workbook.
"""

import argparse
import os
import platform
import re
import time

import numpy as np
import pandas as pd
from scipy import stats
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# ----------------------------------------------------------------------
# 0. Configuration
# ----------------------------------------------------------------------
OUT = "analysis_out"
WORKBOOK = os.path.join("data", "Ramayan_copy.xlsx")
MATRIX = os.path.join(OUT, "word_by_kanda_matrix.csv")
COLS = ["bal", "ayodya", "arany", "kiskndha", "sundar", "yuddh", "uttar"]
# Plot labels with IAST diacritics (CSV outputs keep plain ASCII names)
LABEL = {"Bala": "Bāla", "Ayodhya": "Ayodhyā", "Aranya": "Araṇya", "Kishkindha": "Kiṣkindhā",
         "Sundara": "Sundara", "Yuddha": "Yuddha", "Uttara": "Uttara"}
NAMES = {"bal": "Bala", "ayodya": "Ayodhya", "arany": "Aranya",
         "kiskndha": "Kishkindha", "sundar": "Sundara",
         "yuddh": "Yuddha", "uttar": "Uttara"}
NM = [NAMES[c] for c in COLS]
CORE = ["Ayodhya", "Aranya", "Kishkindha", "Sundara", "Yuddha"]

N_MFW = 300                              # Burrows's Delta (Table 9) and the bootstrap
MFW_SIZES = (100, 200, 300, 500, 1000)   # Table 10
N_BOOT = 200                             # multinomial resamples per bootstrap
SEED = 42                                # the bootstrap reported in the text and Figure 5
SEEDS = (0, 1, 42, 123)                  # the same bootstrap repeated with four seeds
N_TFIDF_TOP = 15                         # forms listed per book in tfidf_top_forms.csv

# ----------------------------------------------------------------------
# 1. Reconstruction and cleaning  (paper, Section 2)
#
# The sheet "With repetition" is seven per-kanda frequency lists stacked
# vertically (one block per kanda, each sorted by frequency, each starting
# with "ca"). Within block k ONLY column k is genuine: the other six columns
# were filled by a case-INSENSITIVE lookup (e.g. Excel VLOOKUP), which is
# invalid for Harvard-Kyoto, where case is phonemic (a/A = a/aa, t/T, s/S...).
# The correct matrix is therefore rebuilt from the diagonal blocks only.
# The second sheet, "With Out repetition", is not used.
# ----------------------------------------------------------------------
HEADER_TOKENS = {"ASCII", "Encoding", "Last", "Mon", "Wed", "Jun", "Jul",
                 "Ramayana", "Yuddhakanda", "Uttarakanda"}   # e-text header lines


def is_word(w) -> bool:
    """Harvard-Kyoto word (letters, avagraha apostrophe), not header text."""
    if not isinstance(w, str):
        return False
    if re.fullmatch(r"\d{7}[a-z]?", w):          # e-text verse locators, e.g. 1076018c
        return False
    if not re.fullmatch(r"[A-Za-z']+", w):         # punctuation such as ; &
        return False
    return w not in HEADER_TOKENS


def token_kind(w) -> str:
    """Why a cell of the workbook is kept or removed (for the cleaning report)."""
    if not isinstance(w, str):
        return "non-text cell"
    if w == "":
        return "empty cell"
    if re.fullmatch(r"\d{7}[a-z]?", w):
        return "verse locator"
    if not re.fullmatch(r"[A-Za-z']+", w):
        return "punctuation"
    if w in HEADER_TOKENS:
        return "e-text header"
    return "word"


def load_and_clean(path: str):
    """Rebuild the word-by-kanda matrix from the workbook; return it with a cleaning report."""
    raw = pd.read_excel(path, sheet_name="With repetition",
                        keep_default_na=False).reset_index(drop=True)   # keep HK tokens like "NA"
    starts = raw.index[raw["Words"] == "ca"].tolist()        # first row of each block
    assert len(starts) == 7, "expected seven kanda blocks"
    bounds = starts + [len(raw)]
    recs = []
    for k, (a, b) in enumerate(zip(bounds[:-1], bounds[1:])):
        blk = raw.iloc[a:b]
        recs += [(w, COLS[k], int(n)) for w, n in zip(blk["Words"], blk[COLS[k]])]
    L = pd.DataFrame(recs, columns=["w", "k", "n"])
    kind = L["w"].map(token_kind)
    W = L[L["w"].map(is_word)]
    # a few forms occur twice inside one block (strings that differed only in
    # invisible characters before export): their counts are summed.
    twice = int((W.groupby(["w", "k"]).size() > 1).sum())
    M = W.groupby(["w", "k"])["n"].sum().unstack("k").reindex(columns=COLS)
    M = M.fillna(0).astype(int).sort_index()
    return M, cleaning_report(path, L, kind, twice, M)


def cleaning_report(path, L, kind, twice, M) -> str:
    tok = L.groupby(kind)["n"].sum()
    by = lambda k, key: L[kind == k].groupby(key)["n"].sum()
    loc = by("verse locator", "k")
    punct = by("punctuation", "w")
    head = by("e-text header", "w")
    t = lambda k: int(tok.get(k, 0))
    lines = [
        "Reconstruction of the word-by-kanda matrix (paper, Section 2)",
        f"source: {path}, sheet 'With repetition' (seven per-kanda blocks)",
        f"read: {int(L['n'].sum()):,} tokens in {len(L):,} rows",
        "",
        "removed",
        f"  verse-locator strings (e.g. 1076018c): {t('verse locator'):,} tokens"
        f"  [{', '.join(f'{NAMES[k]} {int(v):,}' for k, v in loc.items())}]",
        f"  punctuation tokens: {t('punctuation'):,}"
        f"  [{', '.join(f'{w} {int(v)}' for w, v in punct.items())}]",
        f"  e-text header tokens: {t('e-text header'):,}"
        f"  [{', '.join(f'{w} {int(v)}' for w, v in head.items())}]",
        f"  empty cells: {t('empty cell'):,} token(s)",
    ] + ([f"  non-text cells: {t('non-text cell'):,} token(s)"] if t("non-text cell") else []) + [
        "",
        f"forms listed more than once within one kanda's list (counts summed): {twice}",
        f"result: {int(M.values.sum()):,} tokens, {len(M):,} distinct word forms",
    ]
    return "\n".join(lines) + "\n"


# ----------------------------------------------------------------------
# 2. Lexical statistics  (paper, Section 3)
# ----------------------------------------------------------------------
def lexstats(freqs: np.ndarray) -> dict:
    f = np.array([x for x in freqs if x > 0])
    N, V = int(f.sum()), len(f)
    spec = pd.Series(f).value_counts().sort_index()               # m -> V_m
    V1, V2 = int(spec.get(1, 0)), int(spec.get(2, 0))
    yule_k = 1e4 * (sum(m * m * v for m, v in spec.items()) - N) / N ** 2
    p = f / N
    H = -(p * np.log2(p)).sum()
    simpson = float((p ** 2).sum())
    fs = np.sort(f); n = len(fs)
    gini = (2 * np.arange(1, n + 1) - n - 1).dot(fs) / (n * fs.sum())
    fr = np.sort(f)[::-1]; r = np.arange(1, len(fr) + 1)
    sl, _, rv, _, _ = stats.linregress(np.log10(r), np.log10(fr))          # all ranks
    m5 = fr >= 5
    sl5, _, rv5, _, _ = stats.linregress(np.log10(r[m5]), np.log10(fr[m5]))  # f >= 5
    cum = np.cumsum(fr) / N
    return dict(
        N=N, V=V, V1=V1, V2=V2, hapax_pct=V1 / V, TTR=V / N,
        Guiraud=V / np.sqrt(N), HerdanC=np.log(V) / np.log(N),
        Maas_a2=(np.log(N) - np.log(V)) / np.log(N) ** 2,
        DugastU=np.log(N) ** 2 / (np.log(N) - np.log(V)),
        YuleK=yule_k, Shannon_bits=H, Hmax_bits=np.log2(V),
        Evenness=H / np.log2(V), Perplexity=2 ** H,
        SimpsonD=simpson, InvSimpson=1 / simpson, Gini=gini,
        Zipf_slope=sl, Zipf_R2=rv ** 2, Zipf5_slope=sl5, Zipf5_R2=rv5 ** 2,
        Cov10=cum[9], Cov100=cum[99], Cov1000=cum[999],
        mean=f.mean(), median=float(np.median(f)), sd=f.std(ddof=1),
        skew=stats.skew(f), kurt=stats.kurtosis(f), fmax=int(f.max()),
    )


def cosmat(X, nm=NM):
    Xn = X / np.sqrt((X ** 2).sum(axis=0))
    return pd.DataFrame(Xn.T.values @ Xn.values, index=nm, columns=nm)


def weights(M):
    """Relative frequencies and TF-IDF weights, ln(7/n_w) (paper, Section 3.4)."""
    tf = M[COLS].div(M[COLS].sum(axis=0), axis=1)
    idf = np.log(7 / (M[COLS] > 0).sum(axis=1))
    return tf, tf.mul(idf, axis=0)


def heaps_fit(M):
    seen, tot, rows = set(), 0, []
    for c in COLS:
        tot += int(M[c].sum()); seen |= set(M.index[M[c] > 0])
        rows.append((NAMES[c], tot, len(seen)))
    hp = pd.DataFrame(rows, columns=["through", "cumN", "cumV"])
    fit = stats.linregress(np.log(hp.cumN), np.log(hp.cumV))
    hp["heaps_pred"] = (np.exp(fit.intercept) * hp.cumN ** fit.slope).round(0)
    return hp, fit


HK_IAST = [("lRR", "ḹ"), ("lR", "ḷ"), ("RR", "ṝ"), ("R", "ṛ"), ("A", "ā"), ("I", "ī"), ("U", "ū"),
           ("M", "ṁ"), ("H", "ḥ"), ("G", "ṅ"), ("J", "ñ"), ("T", "ṭ"), ("D", "ḍ"), ("N", "ṇ"),
           ("z", "ś"), ("S", "ṣ")]


def hk_to_iast(w: str) -> str:
    """Harvard-Kyoto to IAST, for display only (the data stay in Harvard-Kyoto)."""
    for a, b in HK_IAST:
        w = w.replace(a, b)
    return w


# ----------------------------------------------------------------------
# 3. Tables 1-8 and Figures 1-4
# ----------------------------------------------------------------------
def main():
    M = pd.read_csv(MATRIX, index_col=0, keep_default_na=False)
    M["total"] = M[COLS].sum(axis=1)
    print(f"Corpus: {int(M['total'].sum()):,} tokens, {len(M):,} types")

    # ---- per-kanda + whole-corpus statistics (Tables 1 & 5) ----
    res = {NAMES[c]: lexstats(M[c].values) for c in COLS}
    res["Whole corpus"] = lexstats(M["total"].values)
    S = pd.DataFrame(res).T
    S.to_csv(f"{OUT}/stats_per_kanda.csv")

    # ---- top words (Table 2) ----
    M.nlargest(25, "total").to_csv(f"{OUT}/top_words.csv")

    # ---- frequency spectrum (Table 3) ----
    f = M["total"].values
    spec = pd.Series(f).value_counts().sort_index().head(15).rename("Vm").to_frame()
    spec["share_of_types"] = spec.Vm / len(f)
    spec.to_csv(f"{OUT}/spectrum.csv")

    # ---- Heaps' law, canonical order (Table 4) ----
    hp, fit = heaps_fit(M)
    hp.to_csv(f"{OUT}/heaps.csv", index=False)
    print(f"Heaps: V = {np.exp(fit.intercept):.2f} * N^{fit.slope:.4f}   (R2 = {fit.rvalue**2:.5f})")

    # ---- similarity matrices (Tables 6-8, Sections 5.1-5.2) ----
    nm = NM
    tf, tfidf = weights(M)
    cosmat(tf).round(4).to_csv(f"{OUT}/cosine_raw.csv")
    cosmat(tfidf).round(4).to_csv(f"{OUT}/cosine_tfidf.csv")

    # each book's highest-weighted forms under TF-IDF (Section 5.2)
    rows = []
    for c in COLS:
        for r, (w, x) in enumerate(tfidf[c].nlargest(N_TFIDF_TOP).items(), 1):
            rows.append((NAMES[c], r, w, hk_to_iast(w), int(M.loc[w, c]), round(float(x), 6)))
    pd.DataFrame(rows, columns=["kanda", "rank", "form_HK", "form_IAST", "count", "tfidf_weight"]) \
        .to_csv(f"{OUT}/tfidf_top_forms.csv", index=False)

    jac = pd.DataFrame(np.eye(7), index=nm, columns=nm)
    spr = jac.copy()
    for i, a in enumerate(COLS):
        for j, b in enumerate(COLS):
            if i >= j:
                continue
            A = set(M.index[M[a] > 0]); B = set(M.index[M[b] > 0])
            jac.iloc[i, j] = jac.iloc[j, i] = len(A & B) / len(A | B)
            common = list(A & B)
            rho, _ = stats.spearmanr(M.loc[common, a], M.loc[common, b])
            spr.iloc[i, j] = spr.iloc[j, i] = rho
    jac.round(4).to_csv(f"{OUT}/jaccard.csv")
    spr.round(4).to_csv(f"{OUT}/spearman.csv")

    # ---- chi-square homogeneity, top-50 forms (Section 5.1) ----
    top50 = M.nlargest(50, "total")
    chi2, p, dof, _ = stats.chi2_contingency(top50[COLS].values)
    cram = np.sqrt(chi2 / (top50[COLS].values.sum() * 6))
    with open(f"{OUT}/chi_square.txt", "w") as fh:
        fh.write(f"chi2({dof}) = {chi2:.1f}, p = {p:.3g}, Cramer's V = {cram:.4f}\n")
    print(f"chi2({dof}) = {chi2:.1f}, Cramer's V = {cram:.4f}")

    # ---- Figures 1-4 ----
    Ns = [res[NAMES[c]]["N"] for c in COLS]
    Vs = [res[NAMES[c]]["V"] for c in COLS]

    fig, ax = plt.subplots(figsize=(7, 4.5), dpi=150)             # Figure 1
    x, w = np.arange(7), .38
    ax.bar(x - w / 2, Ns, w, label="Tokens (N)", color="#8B0000")
    ax.bar(x + w / 2, Vs, w, label="Types (V)", color="#C9A227")
    ax.set_xticks(x); ax.set_xticklabels([LABEL[n] for n in nm], rotation=20)
    ax.set_title("Corpus size by kāṇḍa"); ax.legend(); ax.grid(axis="y", alpha=.3)
    plt.tight_layout(); plt.savefig(f"{OUT}/fig_sizes.png"); plt.close()

    fig, ax = plt.subplots(figsize=(7, 5), dpi=150)               # Figure 2
    fr = np.sort(f)[::-1]
    ax.loglog(np.arange(1, len(fr) + 1), fr, lw=1.8, color="#8B0000", label="Whole corpus")
    for c in COLS:
        fk = np.sort(M[c][M[c] > 0].values)[::-1]
        ax.loglog(np.arange(1, len(fk) + 1), fk, lw=.7, alpha=.55, label=LABEL[NAMES[c]])
    ax.set_xlabel("Rank (log scale)"); ax.set_ylabel("Frequency (log scale)")
    ax.set_title("Rank–frequency (Zipf) profile, Vālmīki Rāmāyaṇa")
    ax.legend(fontsize=7, ncol=2); ax.grid(alpha=.3, which="both")
    plt.tight_layout(); plt.savefig(f"{OUT}/fig_zipf.png"); plt.close()

    fig, ax = plt.subplots(figsize=(7, 5), dpi=150)               # Figure 3
    cum = np.cumsum(fr) / fr.sum()
    ax.semilogx(np.arange(1, len(fr) + 1), cum * 100, color="#00468B", lw=2)
    for k in (10, 100, 1000):
        ax.axvline(k, ls=":", color="gray", lw=.8)
        ax.annotate(f"top {k}: {cum[k-1]*100:.1f}%", (k, cum[k - 1] * 100),
                    fontsize=8, xytext=(k * 1.3, cum[k - 1] * 100 - 6))
    ax.set_xlabel("Number of most frequent word forms (log scale)")
    ax.set_ylabel("Cumulative % of tokens covered")
    ax.set_title("Vocabulary coverage curve"); ax.grid(alpha=.3)
    plt.tight_layout(); plt.savefig(f"{OUT}/fig_coverage.png"); plt.close()

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.6), dpi=150)    # Figure 4
    for ax, (mat, t) in zip(axes, [(cosmat(tf), "Cosine (relative frequencies)"),
                                   (cosmat(tfidf), "Cosine (TF-IDF weighted)")]):
        im = ax.imshow(mat.values, cmap="YlOrRd")
        ax.set_xticks(range(7)); ax.set_yticks(range(7))
        ax.set_xticklabels([LABEL[n] for n in nm], rotation=45, ha="right", fontsize=8)
        ax.set_yticklabels([LABEL[n] for n in nm], fontsize=8)
        for i in range(7):
            for j in range(7):
                ax.text(j, i, f"{mat.values[i, j]:.2f}", ha="center", va="center",
                        fontsize=6.5,
                        color="white" if mat.values[i, j] > .5 * mat.values.max() else "black")
        ax.set_title(t, fontsize=10)
        fig.colorbar(im, ax=ax, fraction=.046)
    plt.tight_layout(); plt.savefig(f"{OUT}/fig_cosine.png"); plt.close()


# ----------------------------------------------------------------------
# 4. Testing the Bala-Uttara affinity  (paper, Section 5.4)
#    Burrows's Delta, its robustness to the number of words, Jensen-Shannon
#    divergence, bootstrap clustering, size-adjusted exclusive shared
#    vocabulary, and G2 keyness.
# ----------------------------------------------------------------------
def load_named():
    M = pd.read_csv(MATRIX, index_col=0, keep_default_na=False)
    M.columns = NM
    return M


def delta_matrix(Mx, n_mfw=N_MFW):
    """Burrows's Delta on the n_mfw most frequent words (ties broken by index order)."""
    mfw = Mx.sum(axis=1).nlargest(n_mfw).index
    F = Mx.loc[mfw].div(Mx.sum(axis=0), axis=1)
    Z = F.sub(F.mean(axis=1), axis=0).div(F.std(axis=1, ddof=1), axis=0)
    D = pd.DataFrame(0.0, index=NM, columns=NM)
    for i, a in enumerate(NM):
        for b in NM[i + 1:]:
            D.loc[a, b] = D.loc[b, a] = (Z[a] - Z[b]).abs().mean()
    return D


def clusters(D):
    from scipy.cluster.hierarchy import linkage
    from scipy.spatial.distance import squareform
    Z = linkage(squareform(D.values), method="average")
    members = {i: {i} for i in range(len(NM))}
    out = set()
    for k, (a, b, *_) in enumerate(Z):
        s = members[int(a)] | members[int(b)]
        members[len(NM) + k] = s
        out.add(frozenset(NM[i] for i in s))
    return Z, out


def bootstrap(M, seed, n_boot=N_BOOT, n_mfw=N_MFW):
    """Multinomial bootstrap: how often {Bala, Uttara} and the vanara triad form clusters."""
    rng = np.random.default_rng(seed)
    Ntok = M.sum(axis=0)
    hits_bu = hits_vanara = 0
    for _ in range(n_boot):
        Mb = pd.DataFrame(
            np.column_stack([rng.multinomial(int(Ntok[c]), M[c] / Ntok[c]) for c in NM]),
            index=M.index, columns=NM)
        _, cl = clusters(delta_matrix(Mb, n_mfw))
        hits_bu += frozenset({"Bala", "Uttara"}) in cl
        hits_vanara += frozenset({"Kishkindha", "Sundara", "Yuddha"}) in cl
    return hits_bu, hits_vanara


def jsd(p, q):
    m = (p + q) / 2
    kl = lambda a, b: (a[a > 0] * np.log2(a[a > 0] / b[a > 0])).sum()
    return 0.5 * kl(p, m) + 0.5 * kl(q, m)


def pair_list():
    return [(a, b) for i, a in enumerate(NM) for b in NM[i + 1:]]


def frame_hypothesis_analyses():
    from scipy.cluster.hierarchy import dendrogram

    M = load_named()

    # ---- 4.1 Burrows's Delta on 300 MFW (Table 9) ----
    Dl = delta_matrix(M)
    Dl.round(4).to_csv(f"{OUT}/delta_mfw{N_MFW}.csv")

    # ---- 4.2 the same at 100 to 1,000 MFW (Table 10) ----
    rows = []
    for n in MFW_SIZES:
        D = Dl if n == N_MFW else delta_matrix(M, n)
        bu = D.loc["Bala", "Uttara"]
        rank = 1 + sum(D.loc[a, b] < bu for a, b in pair_list())
        rows.append((n, D.loc["Bala"].drop("Bala").idxmin(), D.loc["Uttara"].drop("Uttara").idxmin(),
                     round(float(bu), 4), rank))
    pd.DataFrame(rows, columns=["MFW", "Bala_nearest", "Uttara_nearest", "Delta_Bala_Uttara",
                                "rank_among_21_pairs"]).to_csv(f"{OUT}/delta_robustness.csv", index=False)

    # ---- 4.3 Jensen-Shannon divergence over full distributions ----
    P = M.div(M.sum(axis=0), axis=1)
    J = pd.DataFrame(0.0, index=NM, columns=NM)
    for a, b in pair_list():
        J.loc[a, b] = J.loc[b, a] = jsd(P[a].values, P[b].values)
    J.round(4).to_csv(f"{OUT}/jsd.csv")

    # ---- 4.4 Multinomial bootstrap support for the two clusters ----
    Z0, _ = clusters(Dl)
    hits_bu, hits_vanara = bootstrap(M, SEED)
    with open(f"{OUT}/bootstrap_support.txt", "w") as fh:
        fh.write(f"multinomial bootstrap, {N_BOOT} resamples, Delta({N_MFW} MFW), average linkage\n")
        fh.write(f"{{Bala, Uttara}} cluster support:            {100*hits_bu/N_BOOT:.0f}%\n")
        fh.write(f"{{Kishkindha, Sundara, Yuddha}} support:     {100*hits_vanara/N_BOOT:.0f}%\n")
    print(f"Bootstrap support (seed {SEED}): Bala-Uttara {100*hits_bu/N_BOOT:.0f}%, "
          f"vanara triad {100*hits_vanara/N_BOOT:.0f}%")

    # the same bootstrap with four seeds (Section 5.4)
    rows = []
    for s in SEEDS:
        h = (hits_bu, hits_vanara) if s == SEED else bootstrap(M, s)
        rows.append((s, N_BOOT, h[0], round(100 * h[0] / N_BOOT, 1), h[1], round(100 * h[1] / N_BOOT, 1)))
        print(f"  seed {s:>3}: Bala-Uttara {rows[-1][3]:.1f}%, vanara triad {rows[-1][5]:.1f}%")
    pd.DataFrame(rows, columns=["seed", "resamples", "Bala_Uttara_hits", "Bala_Uttara_pct",
                                "vanara_triad_hits", "vanara_triad_pct"]) \
        .to_csv(f"{OUT}/bootstrap_seeds.csv", index=False)

    # ---- Figure 5: dendrogram ----
    fig, ax = plt.subplots(figsize=(7, 4.2), dpi=150)
    dendrogram(Z0, labels=[LABEL[n] for n in NM], ax=ax, color_threshold=0, link_color_func=lambda k: "#8B0000")
    ax.set_ylabel(f"Burrows's Delta ({N_MFW} MFW), average linkage")
    ax.set_ylim(0, ax.get_ylim()[1] * 1.15)            # headroom for the annotation
    ax.set_title("Stylometric clustering of the kāṇḍas")
    ax.text(.02, .95, f"bootstrap support: {{Bāla, Uttara}} {100*hits_bu/N_BOOT:.0f}%   "
                      f"{{Kiṣk., Sund., Yud.}} {100*hits_vanara/N_BOOT:.0f}%",
            transform=ax.transAxes, fontsize=8, va="top")
    plt.xticks(rotation=20)
    plt.tight_layout(); plt.savefig(f"{OUT}/fig_dendrogram.png"); plt.close()

    # ---- 4.5 Size-adjusted exclusive shared vocabulary (Table 11) ----
    df2, pairs, marg, Zc = two_book_forms(M)
    rows = []
    for a, b in pair_list():
        pr = marg[a] * marg[b] / Zc
        o = pairs.get(tuple(sorted((a, b))), 0)
        e = len(df2) * pr
        pv = stats.binomtest(o, len(df2), pr, alternative="greater").pvalue
        rows.append((f"{a}-{b}", o, round(e, 1), round(o / e, 3), pv))
    (pd.DataFrame(rows, columns=["pair", "observed", "expected", "obs_over_exp", "p_greater"])
        .sort_values("obs_over_exp", ascending=False)
        .to_csv(f"{OUT}/exclusive_pairs.csv", index=False))

    # ---- 4.6 Keyness: G2 log-likelihood, (Bala+Uttara) vs core (Table 12) ----
    keyness(M).sort_values("G2", ascending=False).head(50).to_csv(f"{OUT}/keyness_frame_vs_core.csv")
    print("Frame-hypothesis outputs written.")


def two_book_forms(M):
    """Forms attested in exactly two kanda, with each book's propensity to host them."""
    att = M > 0
    df2 = M.index[att.sum(axis=1) == 2]
    marg = att.loc[df2].sum(axis=0) / (2 * len(df2))
    Zc = sum(marg[a] * marg[b] for a, b in pair_list())
    pairs = {}
    for w in df2:
        ks = tuple(sorted(att.columns[att.loc[w]]))
        pairs[ks] = pairs.get(ks, 0) + 1
    return df2, pairs, marg, Zc


def keyness(M):
    A = M[["Bala", "Uttara"]].sum(axis=1)
    B = M[CORE].sum(axis=1)
    NA, NB = A.sum(), B.sum()

    def g2(a, b):
        E1, E2 = NA * (a + b) / (NA + NB), NB * (a + b) / (NA + NB)
        t = (a * np.log(a / E1) if a > 0 else 0) + (b * np.log(b / E2) if b > 0 else 0)
        return 2 * t

    key = pd.DataFrame({"frame": A, "core": B})
    key = key[(key.frame + key.core) >= 10]
    key["G2"] = [g2(a, b) for a, b in zip(key.frame, key.core)]
    key["direction"] = np.where(key.frame / NA > key.core / NB, "frame", "core")
    return key


# ----------------------------------------------------------------------
# 5. Every number quoted in the text  (paper_numbers.md)
# ----------------------------------------------------------------------
def write_paper_numbers(workbook_used, seconds):
    M = load_named()
    tot = M.sum(axis=1)
    N, V = int(tot.sum()), int((tot > 0).sum())
    S = pd.read_csv(f"{OUT}/stats_per_kanda.csv", index_col=0)
    B = S.drop("Whole corpus"); W = S.loc["Whole corpus"]
    lab = lambda n: LABEL.get(n, n)
    pct = lambda x, d=1: f"{100 * x:.{d}f}%"
    num = lambda x: f"{x:,}"
    lo = lambda col: (lab(B[col].idxmin()), B[col].min())
    hi = lambda col: (lab(B[col].idxmax()), B[col].max())
    pairs = pair_list()
    pname = lambda a, b: f"{lab(a)}–{lab(b)}"
    out = []

    def section(title, rows):
        out.append(f"\n## {title}\n\n| Quantity | Value |\n|---|---|")
        out.extend(f"| {q} | {v} |" for q, v in rows)

    # Section 2
    rows = [("Tokens N", num(N)), ("Distinct word forms V", num(V))]
    rep = os.path.join(OUT, "cleaning_report.txt")
    if workbook_used and os.path.exists(rep):
        txt = open(rep, encoding="utf-8").read()
        grab = lambda label: re.search(label + r": ([\d,]+)", txt).group(1)
        rows += [("Removed: verse-locator strings (all in Bāla)", grab("verse-locator strings \\(e.g. 1076018c\\)")),
                 ("Removed: punctuation tokens (; and &)", grab("punctuation tokens")),
                 ("Removed: e-text header tokens", grab("e-text header tokens")),
                 ("Removed: empty cells", grab("empty cells")),
                 ("Forms listed twice in one kāṇḍa's list (counts summed)", grab(r"counts summed\)"))]
    else:
        rows += [("Cleaning counts", "run with the workbook to regenerate them (see cleaning_report.txt)")]
    section("Section 2 · The corpus", rows)

    # Section 4.1
    lnN = np.log(B["N"].astype(float)); lnV = np.log(B["V"].astype(float))
    r, p = stats.pearsonr(lnN, lnV)
    section("Section 4.1 · Corpus overview (Table 1)", [
        ("Shortest book: Bāla, tokens", num(int(B.loc["Bala", "N"]))),
        ("Longest book: Yuddha, tokens (share of the epic)", f"{num(int(B.loc['Yuddha', 'N']))} ({pct(B.loc['Yuddha', 'N'] / N, 0)})"),
        ("Correlation of log N and log V across the seven books", f"r = {r:.3f} (p = {p:.1e})"),
        ("Type–token ratio, lowest", f"{lo('TTR')[1]:.3f} ({lo('TTR')[0]})"),
        ("Type–token ratio, highest", f"{hi('TTR')[1]:.3f} ({hi('TTR')[0]})"),
        ("Forms occurring once (hapax), share of all forms", pct(W["V1"] / W["V"])),
        ("Forms occurring twice, share of all forms", pct(W["V2"] / W["V"])),
    ])

    # Section 4.2
    s5 = B["Zipf5_slope"]
    section("Section 4.2 · Frequency structure (Tables 2, 3; Figures 2, 3)", [
        ("*ca*: tokens (share of the epic)", f"{num(int(tot['ca']))} ({pct(tot['ca'] / N, 2)})"),
        ("Zipf slope, all ranks (R²)", f"{W['Zipf_slope']:.3f} ({W['Zipf_R2']:.3f})"),
        ("Zipf slope, forms with f ≥ 5 (R²)", f"{W['Zipf5_slope']:.3f} ({W['Zipf5_R2']:.3f})"),
        ("Zipf slope f ≥ 5, flattest book", f"{s5.max():.3f} ({lab(s5.idxmax())})"),
        ("Zipf slope f ≥ 5, steepest book", f"{s5.min():.3f} ({lab(s5.idxmin())})"),
        ("Coverage by the 10 / 100 / 1,000 most frequent forms", f"{pct(W['Cov10'])} / {pct(W['Cov100'])} / {pct(W['Cov1000'])}"),
        ("Gini coefficient", f"{W['Gini']:.3f}"),
        ("Simpson's index (inverse)", f"{W['SimpsonD']:.5f} ({W['InvSimpson']:.0f})"),
        ("Shannon entropy (maximum), bits", f"{W['Shannon_bits']:.2f} ({W['Hmax_bits']:.2f})"),
        ("Evenness", f"{W['Evenness']:.3f}"),
        ("Perplexity", f"{W['Perplexity']:,.0f}"),
    ])

    # Section 4.3
    hp, fit = heaps_fit(M.rename(columns={v: k for k, v in NAMES.items()}))
    dev = (hp.cumV - hp.heaps_pred) / hp.heaps_pred
    worst = dev.abs().idxmax()
    section("Section 4.3 · Heaps' law (Table 4)", [
        ("Fit V = K·N^β: K, β, R²", f"{np.exp(fit.intercept):.2f}, {fit.slope:.3f}, {fit.rvalue ** 2:.4f}"),
        ("Deviation from the curve, book by book", ", ".join(f"{lab(t)} {100 * d:+.1f}%" for t, d in zip(hp.through, dev))),
        ("Largest deviation", f"{lab(hp.through[worst])}: {100 * dev[worst]:+.1f}% "
                              f"({num(int(hp.cumV[worst]))} types against {num(int(hp.heaps_pred[worst]))} predicted)"),
    ])

    # Section 4.4
    section("Section 4.4 · Diversity across the books (Table 5)", [
        ("Herdan's C, highest two", ", ".join(f"{lab(n)} {x:.4f}" for n, x in B["HerdanC"].nlargest(2).items())),
        ("Herdan's C, lowest", f"{lab(B['HerdanC'].idxmin())} {B['HerdanC'].min():.4f}"),
        ("Hapax share of forms, highest", f"{lab(B['hapax_pct'].idxmax())} {pct(B['hapax_pct'].max())}"),
        ("Hapax share of forms, lowest two", ", ".join(f"{lab(n)} {pct(x)}" for n, x in B["hapax_pct"].nsmallest(2).items())),
        ("Yule's K, lowest and highest", f"{lab(B['YuleK'].idxmin())} {B['YuleK'].min():.1f}; {lab(B['YuleK'].idxmax())} {B['YuleK'].max():.1f}"),
        ("Coverage by each book's 10 most frequent forms, highest two",
         ", ".join(f"{lab(n)} {100 * x:.2f}%" for n, x in B["Cov10"].nlargest(2).items())),
        ("Evenness, range", f"{lo('Evenness')[1]:.3f} ({lo('Evenness')[0]}) to {hi('Evenness')[1]:.3f} ({hi('Evenness')[0]})"),
        ("Gini, range", f"{lo('Gini')[1]:.3f} ({lo('Gini')[0]}) to {hi('Gini')[1]:.3f} ({hi('Gini')[0]})"),
    ])

    # Sections 5.1 and 5.2
    tf, tfidf = weights(M.rename(columns={v: k for k, v in NAMES.items()}))
    cr, ct = cosmat(tf), cosmat(tfidf)
    J = pd.read_csv(f"{OUT}/jaccard.csv", index_col=0)
    SP = pd.read_csv(f"{OUT}/spearman.csv", index_col=0)
    top50 = M.loc[tot.nlargest(50).index]
    chi2, _, dof, _ = stats.chi2_contingency(top50.values)
    cramer = np.sqrt(chi2 / (top50.values.sum() * 6))
    val = lambda X: pd.Series({(a, b): X.loc[a, b] for a, b in pairs})
    vr, vt, vj, vs = val(cr), val(ct), val(J), val(SP)
    mean_cos = {n: cr.loc[n].drop(n).mean() for n in NM}
    section("Section 5.1 · The uniform grammatical register (Table 6)", [
        ("Cosine (relative frequencies), range over 21 pairs", f"{vr.min():.3f} to {vr.max():.3f}"),
        ("Most and least similar pairs", f"{pname(*vr.idxmax())} {vr.max():.3f}; {pname(*vr.idxmin())} {vr.min():.3f}"),
        ("Mean cosine of each book with the other six", ", ".join(f"{lab(n)} {x:.3f}" for n, x in mean_cos.items())),
        ("χ² homogeneity test, 50 most frequent forms",
         f"χ²({dof}) = {chi2:,.0f}, p < .001 (the exact p underflows to 0); Cramér's V = {cramer:.3f}"),
        ("Spearman's ρ over shared forms, range", f"{vs.min():.3f} to {vs.max():.3f}"),
    ])
    core_best = max((ct.loc["Bala", b], b) for b in CORE)
    ara = ct.loc["Aranya"].drop("Aranya")
    section("Section 5.2 · The partitioned content vocabulary (Tables 7, 8)", [
        ("Cosine (TF–IDF), range over 21 pairs", f"{vt.min():.3f} to {vt.max():.3f}"),
        ("Vānara pairs (rank among 21 pairs)", ", ".join(
            f"{pname(a, b)} {vt[(a, b)]:.3f} ({1 + int((vt > vt[(a, b)]).sum())})"
            for a, b in [("Sundara", "Yuddha"), ("Kishkindha", "Yuddha"), ("Kishkindha", "Sundara")])),
        ("Two highest pairs overall", ", ".join(f"{pname(a, b)} {x:.3f}" for (a, b), x in vt.nlargest(2).items())),
        ("Bāla–Uttara (TF–IDF)", f"{ct.loc['Bala', 'Uttara']:.3f}"),
        ("Bāla's highest TF–IDF with a core book", f"{core_best[0]:.3f} ({lab(core_best[1])})"),
        ("Uttara–Yuddha (TF–IDF)", f"{ct.loc['Uttara', 'Yuddha']:.3f}"),
        ("Araṇya's strongest TF–IDF partner", f"{lab(ara.idxmax())} {ara.max():.3f}"),
        ("Jaccard, highest pair", f"{pname(*vj.idxmax())} {vj.max():.3f}"),
        ("Each book's highest-weighted forms", "see tfidf_top_forms.csv"),
    ])

    # Section 5.3
    JS = pd.read_csv(f"{OUT}/jsd.csv", index_col=0)
    far = lambda X, big_is_far: lab((X.loc["Bala"].drop("Bala").idxmax() if big_is_far
                                      else X.loc["Bala"].drop("Bala").idxmin()))
    section("Section 5.3 · A stylistic profile of each book", [
        ("Book farthest from Bāla: cosine, TF–IDF, Jaccard, Jensen–Shannon",
         f"{far(cr, False)}, {far(ct, False)}, {far(J, False)}, {far(JS, True)}"),
        ("Most central book by mean cosine", f"{lab(max(mean_cos, key=mean_cos.get))} {max(mean_cos.values()):.3f}"),
        ("Steepest full-range Zipf slope", f"{lab(B['Zipf_slope'].idxmin())} {B['Zipf_slope'].min():.3f}"),
    ])

    # Section 5.4
    D = pd.read_csv(f"{OUT}/delta_mfw{N_MFW}.csv", index_col=0)
    vd, vjs = val(D), val(JS)
    R = pd.read_csv(f"{OUT}/delta_robustness.csv")
    BS = pd.read_csv(f"{OUT}/bootstrap_seeds.csv")
    b42 = BS[BS.seed == SEED].iloc[0]
    df2, _, _, _ = two_book_forms(M)
    X = pd.read_csv(f"{OUT}/exclusive_pairs.csv")
    K = pd.read_csv(f"{OUT}/keyness_frame_vs_core.csv", index_col=0)
    kf = K[K.direction == "frame"]
    jrank = 1 + int((vjs < JS.loc["Bala", "Uttara"]).sum())
    section("Section 5.4 · Testing the Bāla–Uttara affinity (Tables 9–12, Figure 5)", [
        (f"Delta ({N_MFW} MFW): Bāla–Uttara, and rank among 21 pairs", f"{D.loc['Bala', 'Uttara']:.3f}, rank {1 + int((vd < D.loc['Bala', 'Uttara']).sum())}"),
        ("Delta: Bāla's smallest distance to a core book", f"{min(D.loc['Bala', c] for c in CORE):.3f}"),
    ] + [(f"Table 10 · {int(t.MFW)} MFW: Bāla's nearest; Uttara's nearest; Δ(Bāla, Uttara); rank",
          f"{lab(t.Bala_nearest)}; {lab(t.Uttara_nearest)}; {t.Delta_Bala_Uttara:.3f}; {int(t.rank_among_21_pairs)}")
         for t in R.itertuples()] + [
        ("Jensen–Shannon: Bāla–Uttara (bits), rank among 21 pairs", f"{JS.loc['Bala', 'Uttara']:.3f}, rank {jrank}"),
        ("Jensen–Shannon: smallest pair", f"{pname(*vjs.idxmin())} {vjs.min():.3f}"),
        ("Jensen–Shannon: Bāla's next-nearest book", f"{lab(JS.loc['Bala'].drop(['Bala', 'Uttara']).idxmin())} "
                                                     f"{JS.loc['Bala'].drop(['Bala', 'Uttara']).min():.3f}"),
        (f"Bootstrap, seed {SEED}: Bāla–Uttara pair",
         f"{int(b42.Bala_Uttara_hits)} of {N_BOOT} = {b42.Bala_Uttara_pct:.1f}% (printed {b42.Bala_Uttara_pct:.0f}%)"),
        (f"Bootstrap, seed {SEED}: vānara triad",
         f"{int(b42.vanara_triad_hits)} of {N_BOOT} = {b42.vanara_triad_pct:.1f}% (printed {b42.vanara_triad_pct:.0f}%)"),
        (f"Bootstrap, seeds {', '.join(map(str, SEEDS))}: Bāla–Uttara range",
         f"{BS.Bala_Uttara_pct.min():.1f}% to {BS.Bala_Uttara_pct.max():.1f}% "
         f"(printed {BS.Bala_Uttara_pct.min():.0f}% to {BS.Bala_Uttara_pct.max():.0f}%)"),
        (f"Bootstrap, seeds {', '.join(map(str, SEEDS))}: vānara triad range",
         f"{BS.vanara_triad_pct.min():.1f}% to {BS.vanara_triad_pct.max():.1f}% "
         f"(printed {BS.vanara_triad_pct.min():.0f}% to {BS.vanara_triad_pct.max():.0f}%)"),
        ("Forms attested in exactly two books", num(len(df2))),
        ("Bāla–Uttara exclusive forms: observed, expected, ratio, p",
         f"{int(X.observed[0])}, {X.expected[0]:.0f}, {X.obs_over_exp[0]:.2f}, {X.p_greater[0]:.1e}"),
        ("Next two pairs by enrichment", ", ".join(
            f"{pname(*t.pair.split('-'))} {t.obs_over_exp:.2f}" for t in X.iloc[1:3].itertuples())),
        ("Keyness: critical G² for p < .001 (1 df)", f"{stats.chi2.isf(0.001, 1):.2f}"),
        ("Keyness: strongest frame form, G² (frame count, core count)",
         f"{hk_to_iast(kf.index[0])} {kf.G2.iloc[0]:.1f} ({int(kf.frame.iloc[0])}, {int(kf.core.iloc[0])})"),
    ])

    head = ["# Numbers quoted in the paper, regenerated",
            "",
            "Written by `ramayana_analysis.py` (release v2.1) from "
            f"`{'data/Ramayan_copy.xlsx' if workbook_used else 'analysis_out/word_by_kanda_matrix.csv'}`. "
            "Section and table numbers refer to the corrected paper, which reports 213,789 tokens.",
            "",
            f"Run with Python {platform.python_version()}, pandas {pd.__version__}, NumPy {np.__version__}, "
            f"SciPy {__import__('scipy').__version__}, matplotlib {matplotlib.__version__}; {seconds:.0f} s."]
    out.append("\n## A note on rounding\n\nBootstrap percentages are multiples of 0.5 (200 resamples). "
               "`bootstrap_support.txt`, Figure 5 and the paper print them with Python's rounding, "
               "which sends an exact half to the even neighbour: 84.5% is printed as 84%.")
    with open(f"{OUT}/paper_numbers.md", "w", encoding="utf-8") as fh:
        fh.write("\n".join(head + out) + "\n")


# ----------------------------------------------------------------------
# 6. Run
# ----------------------------------------------------------------------
def run():
    ap = argparse.ArgumentParser(description="Reproduce every number, table and figure in the paper.")
    ap.add_argument("workbook", nargs="?", help=f"raw frequency workbook (default: {WORKBOOK} if present)")
    ap.add_argument("--matrix", action="store_true",
                    help="skip the workbook and start from analysis_out/word_by_kanda_matrix.csv")
    args = ap.parse_args()
    t0 = time.time()
    os.makedirs(OUT, exist_ok=True)

    wb = None if args.matrix else (args.workbook or (WORKBOOK if os.path.exists(WORKBOOK) else None))
    if wb:
        M, report = load_and_clean(wb)
        M.to_csv(MATRIX)
        with open(f"{OUT}/cleaning_report.txt", "w", encoding="utf-8") as fh:
            fh.write(report)
        print(f"Rebuilt {MATRIX} from {wb}")
    elif os.path.exists(MATRIX):
        print(f"Starting from {MATRIX} (no workbook used)")
    else:
        raise SystemExit(f"Neither {WORKBOOK} nor {MATRIX} was found.")

    main()
    frame_hypothesis_analyses()
    write_paper_numbers(bool(wb), time.time() - t0)
    print(f"All outputs written to ./{OUT}/  ({time.time() - t0:.0f} s)")


if __name__ == "__main__":
    run()

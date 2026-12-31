# Numbers quoted in the paper, regenerated

Written by `ramayana_analysis.py` (release v2.1) from `data/Ramayan_copy.xlsx`. Section and table numbers refer to the corrected paper, which reports 213,789 tokens.

Run with Python 3.13.18, pandas 3.0.5, NumPy 2.5.3, SciPy 1.18.1, matplotlib 3.11.2; 34 s.

## Section 2 · The corpus

| Quantity | Value |
|---|---|
| Tokens N | 213,789 |
| Distinct word forms V | 61,664 |
| Removed: verse-locator strings (all in Bāla) | 3,943 |
| Removed: punctuation tokens (; and &) | 34 |
| Removed: e-text header tokens | 14 |
| Removed: empty cells | 1 |
| Forms listed twice in one kāṇḍa's list (counts summed) | 47 |

## Section 4.1 · Corpus overview (Table 1)

| Quantity | Value |
|---|---|
| Shortest book: Bāla, tokens | 21,695 |
| Longest book: Yuddha, tokens (share of the epic) | 49,427 (23%) |
| Correlation of log N and log V across the seven books | r = 0.991 (p = 1.6e-05) |
| Type–token ratio, lowest | 0.398 (Yuddha) |
| Type–token ratio, highest | 0.475 (Kiṣkindhā) |
| Forms occurring once (hapax), share of all forms | 70.2% |
| Forms occurring twice, share of all forms | 12.4% |

## Section 4.2 · Frequency structure (Tables 2, 3; Figures 2, 3)

| Quantity | Value |
|---|---|
| *ca*: tokens (share of the epic) | 6,889 (3.22%) |
| Zipf slope, all ranks (R²) | -0.761 (0.913) |
| Zipf slope, forms with f ≥ 5 (R²) | -0.883 (0.997) |
| Zipf slope f ≥ 5, flattest book | -0.779 (Bāla) |
| Zipf slope f ≥ 5, steepest book | -0.838 (Ayodhyā) |
| Coverage by the 10 / 100 / 1,000 most frequent forms | 9.1% / 23.7% / 44.8% |
| Gini coefficient | 0.662 |
| Simpson's index (inverse) | 0.00185 (541) |
| Shannon entropy (maximum), bits | 13.32 (15.91) |
| Evenness | 0.837 |
| Perplexity | 10,220 |

## Section 4.3 · Heaps' law (Table 4)

| Quantity | Value |
|---|---|
| Fit V = K·N^β: K, β, R² | 2.77, 0.818, 0.9992 |
| Deviation from the curve, book by book | Bāla -1.9%, Ayodhyā +1.5%, Araṇya +1.1%, Kiṣkindhā +1.3%, Sundara +1.5%, Yuddha -0.7%, Uttara -2.6% |
| Largest deviation | Uttara: -2.6% (61,664 types against 63,310 predicted) |

## Section 4.4 · Diversity across the books (Table 5)

| Quantity | Value |
|---|---|
| Herdan's C, highest two | Kiṣkindhā 0.9258, Sundara 0.9246 |
| Herdan's C, lowest | Yuddha 0.9148 |
| Hapax share of forms, highest | Kiṣkindhā 77.4% |
| Hapax share of forms, lowest two | Bāla 73.1%, Uttara 73.3% |
| Yule's K, lowest and highest | Bāla 16.1; Kiṣkindhā 23.6 |
| Coverage by each book's 10 most frequent forms, highest two | Kiṣkindhā 9.99%, Sundara 9.95% |
| Evenness, range | 0.878 (Yuddha) to 0.898 (Bāla) |
| Gini, range | 0.486 (Kiṣkindhā) to 0.555 (Yuddha) |

## Section 5.1 · The uniform grammatical register (Table 6)

| Quantity | Value |
|---|---|
| Cosine (relative frequencies), range over 21 pairs | 0.871 to 0.958 |
| Most and least similar pairs | Kiṣkindhā–Yuddha 0.958; Bāla–Sundara 0.871 |
| Mean cosine of each book with the other six | Bāla 0.900, Ayodhyā 0.932, Araṇya 0.933, Kiṣkindhā 0.936, Sundara 0.925, Yuddha 0.938, Uttara 0.924 |
| χ² homogeneity test, 50 most frequent forms | χ²(294) = 2,450, p < .001 (the exact p underflows to 0); Cramér's V = 0.103 |
| Spearman's ρ over shared forms, range | 0.448 to 0.551 |

## Section 5.2 · The partitioned content vocabulary (Tables 7, 8)

| Quantity | Value |
|---|---|
| Cosine (TF–IDF), range over 21 pairs | 0.024 to 0.119 |
| Vānara pairs (rank among 21 pairs) | Sundara–Yuddha 0.119 (1), Kiṣkindhā–Yuddha 0.113 (2), Kiṣkindhā–Sundara 0.090 (5) |
| Two highest pairs overall | Sundara–Yuddha 0.119, Kiṣkindhā–Yuddha 0.113 |
| Bāla–Uttara (TF–IDF) | 0.101 |
| Bāla's highest TF–IDF with a core book | 0.062 (Ayodhyā) |
| Uttara–Yuddha (TF–IDF) | 0.101 |
| Araṇya's strongest TF–IDF partner | Yuddha 0.086 |
| Jaccard, highest pair | Bāla–Uttara 0.148 |
| Each book's highest-weighted forms | see tfidf_top_forms.csv |

## Section 5.3 · A stylistic profile of each book

| Quantity | Value |
|---|---|
| Book farthest from Bāla: cosine, TF–IDF, Jaccard, Jensen–Shannon | Sundara, Sundara, Sundara, Sundara |
| Most central book by mean cosine | Yuddha 0.938 |
| Steepest full-range Zipf slope | Yuddha -0.663 |

## Section 5.4 · Testing the Bāla–Uttara affinity (Tables 9–12, Figure 5)

| Quantity | Value |
|---|---|
| Delta (300 MFW): Bāla–Uttara, and rank among 21 pairs | 0.976, rank 1 |
| Delta: Bāla's smallest distance to a core book | 1.158 |
| Table 10 · 100 MFW: Bāla's nearest; Uttara's nearest; Δ(Bāla, Uttara); rank | Uttara; Kiṣkindhā; 1.100; 8 |
| Table 10 · 200 MFW: Bāla's nearest; Uttara's nearest; Δ(Bāla, Uttara); rank | Uttara; Bāla; 1.002; 2 |
| Table 10 · 300 MFW: Bāla's nearest; Uttara's nearest; Δ(Bāla, Uttara); rank | Uttara; Bāla; 0.976; 1 |
| Table 10 · 500 MFW: Bāla's nearest; Uttara's nearest; Δ(Bāla, Uttara); rank | Uttara; Bāla; 1.004; 2 |
| Table 10 · 1000 MFW: Bāla's nearest; Uttara's nearest; Δ(Bāla, Uttara); rank | Uttara; Bāla; 1.049; 5 |
| Jensen–Shannon: Bāla–Uttara (bits), rank among 21 pairs | 0.453, rank 2 |
| Jensen–Shannon: smallest pair | Araṇya–Yuddha 0.452 |
| Jensen–Shannon: Bāla's next-nearest book | Ayodhyā 0.493 |
| Bootstrap, seed 42: Bāla–Uttara pair | 169 of 200 = 84.5% (printed 84%) |
| Bootstrap, seed 42: vānara triad | 117 of 200 = 58.5% (printed 58%) |
| Bootstrap, seeds 0, 1, 42, 123: Bāla–Uttara range | 84.5% to 90.5% (printed 84% to 90%) |
| Bootstrap, seeds 0, 1, 42, 123: vānara triad range | 50.0% to 63.5% (printed 50% to 64%) |
| Forms attested in exactly two books | 7,475 |
| Bāla–Uttara exclusive forms: observed, expected, ratio, p | 373, 254, 1.47, 6.4e-13 |
| Next two pairs by enrichment | Bāla–Ayodhyā 1.25, Sundara–Yuddha 1.22 |
| Keyness: critical G² for p < .001 (1 df) | 10.83 |
| Keyness: strongest frame form, G² (frame count, core count) | viśvāmitro 145.5 (62, 4) |

## A note on rounding

Bootstrap percentages are multiples of 0.5 (200 resamples). `bootstrap_support.txt`, Figure 5 and the paper print them with Python's rounding, which sends an exact half to the even neighbour: 84.5% is printed as 84%.

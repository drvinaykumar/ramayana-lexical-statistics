# What Word Frequencies Reveal: lexical statistics of the Vālmīki Rāmāyaṇa

[![Code: MIT](https://img.shields.io/badge/Code-MIT-yellow.svg)](LICENSE)
[![Data: CC BY 4.0](https://img.shields.io/badge/Data-CC%20BY%204.0-lightgrey.svg)](https://creativecommons.org/licenses/by/4.0/)
[![Python 3.8+](https://img.shields.io/badge/Python-3.8%2B-blue.svg)](https://www.python.org/)

Data and code for

> Vinay Kumar, Rahul Upadhyay and Shruti Krishna Bhat. *What Word Frequencies
> Reveal: Analysis of the Vālmīki Rāmāyaṇa with Computational Linguistic
> Techniques.* International Sanskrit Computational Linguistics Symposium
> (ISCLS). [Proceedings details to be added on publication.]

The repository holds the word frequencies of the Vālmīki Rāmāyaṇa
(**213,789 tokens; 61,664 distinct surface word forms** in seven kāṇḍas) and two
Python scripts. `ramayana_analysis.py` regenerates every number, table and
figure in the paper, starting from the raw frequency workbook or from the
cleaned word-by-kāṇḍa matrix; `tokenize_etext.py` repeats the paper's
comparison with the e-text itself.

## Reproduce the paper

```bash
git clone https://github.com/drvinaykumar/ramayana-lexical-statistics
cd ramayana-lexical-statistics
pip install -r requirements.txt
python ramayana_analysis.py
```

The script reads `data/Ramayan_copy.xlsx`, rebuilds the word-by-kāṇḍa matrix,
and writes every output into `analysis_out/` in about a minute. Then open
**`analysis_out/paper_numbers.md`**: it lists every number quoted in the
paper's text, section by section, as the run computed it.

To start from the cleaned matrix instead of the workbook:

```bash
python ramayana_analysis.py --matrix
```

This regenerates everything except the cleaning counts of Section 2, which need
the workbook.

## Where each result comes from

Table, figure and section numbers refer to the corrected paper, which reports
213,789 tokens.

| In the paper | File in `analysis_out/` |
|---|---|
| Section 2: what the cleaning removed | `cleaning_report.txt` |
| Table 1: tokens, types, hapax legomena, TTR | `stats_per_kanda.csv` |
| Table 2: the 25 most frequent forms | `top_words.csv` |
| Table 3: frequency spectrum | `spectrum.csv` |
| Table 4: vocabulary growth (Heaps' law) | `heaps.csv` |
| Table 5: size-corrected diversity and concentration | `stats_per_kanda.csv` |
| Table 6: cosine similarity, relative frequencies | `cosine_raw.csv` |
| Table 7: cosine similarity, TF–IDF | `cosine_tfidf.csv` |
| Section 5.2: each book's highest-weighted forms | `tfidf_top_forms.csv` |
| Table 8: Jaccard similarity | `jaccard.csv` |
| Section 5.1: Spearman's ρ | `spearman.csv` |
| Section 5.1: χ² test and Cramér's V | `chi_square.txt` |
| Table 9: Burrows's Delta, 300 most frequent words | `delta_mfw300.csv` |
| Table 10: Delta at 100 to 1,000 most frequent words | `delta_robustness.csv` |
| Section 5.4: Jensen–Shannon divergence | `jsd.csv` |
| Section 5.4 and Figure 5: bootstrap cluster support (seed 42) | `bootstrap_support.txt` |
| Section 5.4: the same bootstrap with seeds 0, 1, 42 and 123 | `bootstrap_seeds.csv` |
| Table 11: exclusively shared vocabulary | `exclusive_pairs.csv` |
| Table 12: keyness, frame books against the core | `keyness_frame_vs_core.csv` |
| Figures 1 to 5 | `fig_sizes.png`, `fig_zipf.png`, `fig_coverage.png`, `fig_cosine.png`, `fig_dendrogram.png` |
| Every number quoted in the text | `paper_numbers.md` |

## The data

### `data/Ramayan_copy.xlsx`: the raw workbook

The word-frequency workbook from which the corpus is built. Its sheet
*With repetition* stacks seven per-kāṇḍa frequency lists, each sorted by
frequency and each starting with *ca*. Within each list only that kāṇḍa's own
column is genuine: the other six columns were filled by a case-insensitive
lookup, which conflates Harvard–Kyoto forms that differ only in case (for
example `tasya` and `tasyA`). The script therefore rebuilds the matrix from the
seven diagonal blocks, treats case as significant, sums the few forms listed
twice in one list, and removes verse-locator strings (such as `1076018c`),
punctuation, e-text header words and an empty cell. `cleaning_report.txt`
records what was removed. The second sheet, *With Out repetition*, is not used.

### `analysis_out/word_by_kanda_matrix.csv`: the corpus

Rows are surface word forms in **Harvard–Kyoto transliteration**, unlemmatized
and in sandhi; columns are the seven kāṇḍas:

| column | kāṇḍa | tokens |
|---|---|---|
| `bal` | Bāla | 21,695 |
| `ayodya` | Ayodhyā | 37,444 |
| `arany` | Araṇya | 23,646 |
| `kiskndha` | Kiṣkindhā | 22,447 |
| `sundar` | Sundara | 28,030 |
| `yuddh` | Yuddha | 49,427 |
| `uttar` | Uttara | 31,100 |

Read it with `keep_default_na=False` (pandas) so that forms such as `NA` stay
words. Counts are of surface forms, **not lemmata**; see the paper's limitations
section before comparing values with lemmatized corpora.

### Source

The frequencies derive from the electronic text of the Critical Edition of the
Rāmāyaṇa, input by Muneo Tokunaga and converted and revised by John D. Smith,
distributed at <https://bombay.indology.info/ramayana/welcome.html>, tokenized
on whitespace.

## An independent check from the e-text

`tokenize_etext.py` tabulates the seven distributed ASCII files (`Ram01.txt` to
`Ram07.txt`, downloaded from the address above) directly and reports how the
result differs from the matrix. This is the comparison reported in Section 2
of the paper:

```bash
python tokenize_etext.py path/to/ascii_files analysis_out/word_by_kanda_matrix.csv
```

## Reproducibility notes

* The outputs committed here are the files used in the paper. With Python
  3.13, pandas 3.0, NumPy 2.5, SciPy 1.18 and matplotlib 3.11, re-running the
  script reproduced every CSV and text file byte for byte, except that a few
  regression statistics in `stats_per_kanda.csv` differed in the 14th
  significant digit. Regenerated figures show the same results but may differ
  in fonts and file bytes. `requirements.txt` lists the minimum versions.
* The bootstrap uses NumPy's default random generator with fixed seeds: 42 for
  the support reported in the text and Figure 5, and 0, 1, 42 and 123 for the
  repeat across seeds. With 200 resamples every percentage is a multiple of
  0.5; the text rounds an exact half to the even neighbour (84.5% is printed as
  84%), as Python does.

## Key results

* Corpus: 213,789 tokens; 61,664 distinct forms; 70.2% of forms occur once.
* Zipf slope −0.88 (forms with f ≥ 5, R² = 0.997); Heaps' law V = 2.77·N^0.818
  (R² = 0.9992).
* The grammatical register is nearly uniform across the seven books (Cramér's
  V = 0.10; cosine on relative frequencies 0.87 to 0.96), while the content
  vocabulary divides the epic into narrative blocks, with Kiṣkindhā, Sundara and
  Yuddha forming a cohesive cluster.
* Bāla and Uttara, the books most often regarded as later additions, show a
  consistent mutual affinity. Under Burrows's Delta, Uttara is Bāla's nearest
  neighbour at every feature-set size from 100 to 1,000 most frequent words;
  the pair clusters together in 84% of bootstrap resamples (84% to 90% across
  four seeds); and the two books share the highest vocabulary overlap and the
  strongest size-adjusted enrichment of exclusively shared vocabulary
  (obs/exp = 1.47, p < 10⁻¹²), whose keyness profile is the language of sages,
  hermitage and formal address. Uttara's content is also close to Yuddha's.

## Versions

* **v2.1** (this release): the corrected corpus of 213,789 tokens. Adds the raw
  workbook, Table 10, the bootstrap across four seeds, each book's
  highest-weighted TF–IDF forms, the cleaning report and `paper_numbers.md`,
  and lets the script start from either the workbook or the matrix.
* **1.x**: superseded. An earlier cleaning step read all seven columns of the
  workbook as genuine and merged forms differing only in case; it under-counted
  the corpus by about 6%.

## Citing

Please cite the paper; `CITATION.cff` gives the details, and GitHub's
**Cite this repository** button turns them into BibTeX or APA. To cite the data
alone, cite this repository with the release tag (v2.1) and acknowledge the
e-text by Tokunaga and Smith.

## Licences

Code: [MIT](LICENSE). Data in `data/` and `analysis_out/`: CC BY 4.0. The data
derive from the Tokunaga–Smith e-text; please also respect the terms of that
source.

## Contact

Vinay Kumar (vinay.kumar@thapar.edu), Thapar School of Liberal Arts & Sciences,
Thapar Institute of Engineering & Technology, Patiala, India.

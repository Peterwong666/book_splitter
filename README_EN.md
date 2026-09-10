# book_splitter

[![Python](https://img.shields.io/badge/python-3.7+-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](./LICENSE)

> Split a long text file into one file per chapter, with a verification report.
>
> Built for batches: drop a folder of books in and let it work through them, warning you when something looks wrong.

**中文版本 → [README.md](./README.md)**

---

## Contents

- [1. What problem it solves](#1-what-problem-it-solves)
- [2. Installation](#2-installation)
- [3. Quick start](#3-quick-start)
- [4. Command-line options](#4-command-line-options)
- [5. The three presets](#5-the-three-presets)
- [6. Processing pipeline](#6-processing-pipeline)
- [7. Output](#7-output)
- [8. Custom configuration](#8-custom-configuration)
- [9. FAQ](#9-faq)
- [10. Known limitations](#10-known-limitations)
- [11. License](#11-license)

---

## 1. What problem it solves

Text pipelines — TTS narration, corpus preparation, close reading chapter by chapter — usually need one large text file broken into per-chapter files. Doing it by hand is not viable, and naive splitting by character count cuts chapters in half.

This tool locates split points by **matching chapter headings with regular expressions**, with three presets tuned for different sources. After splitting it runs a **size check**: if the total output diverges too far from the source, or if any chapter is suspiciously small or large, it warns you rather than letting you discover it later.

Scope is deliberately narrow: no format conversion, no encoding repair, no OCR. It assumes the input is plain text with **correct encoding and intact paragraphs**, and leaves everything else upstream. When that assumption does not hold, the tool reports it instead of guessing.

---

## 2. Installation

One dependency, [PyYAML](https://pyyaml.org/). Everything else is standard library.

```bash
pip install pyyaml
```

Or, from a clone:

```bash
pip install -r requirements.txt
```

Python 3.7 or newer (the code uses `dataclasses` and type annotations).

---

## 3. Quick start

```bash
# 1. Put your txt files into input/
# 2. Run it
python book_splitter.py

# Preview first, then run for real (recommended)
python book_splitter.py --dry-run
```

Output lands in `output/<book name>/`, one file per chapter, named `001_Chapter title.txt`.

> **Path behaviour**: the program changes its working directory to the **script's own directory** at startup. Relative paths such as `-i ./books` are therefore resolved against the script location, not your shell's current directory.

---

## 4. Command-line options

| Option | Default | Description |
|--------|---------|-------------|
| `-i, --input-dir` | `input` | Input folder |
| `-o, --output-dir` | `output` | Output folder |
| `-l, --log-dir` | `logs` | Log folder |
| `-p, --preset` | none (built-in default) | Preset: `default` / `novel` / `academic` |
| `-f, --file` | none | Process a single file (path relative to the input directory) |
| `--dry-run` | off | Preview mode: detect and print the chapter structure, write nothing |
| `--no-pause` | off | Do not wait for a keypress when finished (for scripts and scheduled jobs) |

Common combinations:

```bash
python book_splitter.py -p novel                      # web novels
python book_splitter.py -f "my_novel.txt"             # a single book
python book_splitter.py -i ./mybooks -o ./result      # explicit input and output
python book_splitter.py -p academic --dry-run         # preview a paper
python book_splitter.py --no-pause                    # unattended
```

---

## 5. The three presets

Chapter heading conventions vary a lot by source. The presets differ in their **regex rules** and their **format-anomaly thresholds**:

| Preset | For | Matching rules (by priority) | Metadata chapters |
|--------|-----|------------------------------|-------------------|
| `default` | general Chinese books | `第X章/第X节/第X篇`, `number.title` | 前言, 序言, 引言, 后记, 结束语, 结语, 目录 |
| `novel` | web novels (Qidian, Jinjiang, …) | `第X章`, `第X节`, `第X卷`, `卷X`, `章X`, `number.title` | 前言, 序章, 楔子, 后记, 尾声, 番外 |
| `academic` | papers, technical docs | `1. English Title`, `1.1 hierarchy`, `Chapter X`, `Section X`, Chinese numerals | Abstract, Introduction, Conclusion, References, Acknowledgments, Appendix |

Headings marked as metadata (`is_meta: true`) still create a split point but are **excluded from the body numbering**, so a preface does not push chapter 1 into second place.

### Format-anomaly thresholds

Thresholds differ too, because normal line length varies by genre:

| Preset | Short-line | Short-line ratio | Max consecutive short | Blank-line ratio | TOC scan range |
|--------|-----------|------------------|----------------------|------------------|----------------|
| `default` | 30 chars | 0.7 | 3 | 0.5 | first 100 lines |
| `novel` | 25 chars | 0.8 | 5 | 0.6 | first 50 lines |
| `academic` | 40 chars | 0.6 | 2 | 0.4 | first 30 lines |

---

## 6. Processing pipeline

```
Read txt
  ↓
① TOC detection   Find a standalone "目录" line within the first N lines, mark its
                  range, and skip it during splitting so table-of-contents entries
                  are not treated as body text
  ↓
② Chapter match   Scan line by line against the regexes (ordered by priority);
                  a hit starts a new chapter
  ↓
③ Format check    Measure short-line ratio, consecutive short lines, blank-line
                  ratio; warn when thresholds are exceeded
  ↓
④ Write files     Save as 001_title.txt, sanitising illegal characters and
                  truncating long names
  ↓
⑤ Verify output   Compare total size, flag chapters that are too small or too
                  large; record anything odd in the log and the report
```

### Verification thresholds

| Check | Threshold | Meaning |
|-------|-----------|---------|
| Total size drift | > 30% | Severe warning: splitting probably went wrong. The 30% margin accounts for skipped TOC lines and added heading lines |
| Chapter too small | < 50 B | Probably a heading with no content |
| Chapter too large | > 3× average (and average > 1000 B) | Several chapters may have been merged |

---

## 7. Output

```
output/
└── book name/
    ├── 001_Preface.txt
    ├── 002_Chapter 1 Title.txt
    ├── 003_Chapter 2 Title.txt
    └── _processing report.txt     # run time, source file info, chapter list

logs/
└── book name_20260910_213000.log  # per-chapter start/end lines, warnings, errors
```

Each book gets its own subdirectory. Re-running overwrites chapter files with the same name.

---

## 8. Custom configuration

Presets are plain YAML files in `configs/`; the filename is the value you pass to `-p`. To support a new format, copy one and edit the regexes:

```yaml
name: "My custom book"
description: "Describe the heading format"

chapter_patterns:
  - name: "Chapter X"
    pattern: '^\s*第\s*\d+\s*章\s*'
    priority: 1
  - name: "Metadata"
    pattern: '^\s*(?:Preface|Afterword)'
    priority: 2
    is_meta: true      # excluded from body numbering

toc_detection:
  enabled: true
  max_lines: 100

format_check:
  short_line_threshold: 30
  short_line_ratio: 0.7
  max_consecutive_short: 3
  empty_line_ratio: 0.5

output:
  filename_max_length: 50
  add_title_prefix: true
  preserve_empty_lines: false
```

Your file is merged with the built-in defaults, so you only need to specify the fields you change. Regexes are compiled at load time, so a bad pattern is reported immediately with the offending rule named — not discovered halfway through a run.

---

## 9. FAQ

**Q: It warns that the file may have formatting problems and lots of short lines.**

Your paragraphs are broken across many short lines by hard returns — common in text extracted from scanned PDFs or copied straight off a web page. Chapter detection accuracy drops sharply in that case. Fix it at the source: re-export so that **each paragraph is a single line**. The tool reports the problem; it does not guess at where to merge.

**Q: It says no chapters were recognised.**

In order of likelihood:

1. The file is not UTF-8 (re-save it as UTF-8)
2. The heading style is not covered by the current preset — try another `-p`, or run `--dry-run` to see what matched
3. The text has no reliable line breaks (common with OCR output)

**Q: The split points are wrong.**

- Check that you picked the right preset
- Preview with `--dry-run` before committing
- Read the log in `logs/`, which lists the start and end line of every chapter

**Q: I get "file too small / too large" warnings.**

The verification step is telling you a chapter may have been missed or merged. Check which chapters the report names, then look at that heading in the source file.

**Q: How large a file can it handle?**

No hard limit. It reads line by line, so memory use is independent of file size. Files over 100 MB take noticeably longer to split and write.

---

## 10. Known limitations

Listed plainly to prevent misuse:

- **UTF-8 plain text only** — no docx, pdf, or epub; convert first
- **Does not repair formatting** — it detects and warns. Quality degrades when paragraphs are broken by hard returns
- **Depends on well-formed headings.** Books without identifiable headings (some essay collections) are out of scope
- Filenames are sanitised and truncated (50 characters by default), so very long headings get cut
- Same-named chapter files are overwritten — back up before re-running

---

## 11. License

[MIT License](./LICENSE)

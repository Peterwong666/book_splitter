# book_splitter
This book chapter splitting tool splits long text (txt) files into individual txt files by chapter. It supports batch processing and various directory formats.  
书籍章节分割工具 将长文本txt文件按章节分割成独立的txt文件 支持批量处理和多种目录格式

# book2txt User Guide

Splits long text files (books) into individual txt files by chapter.

## Features

- Automatically identifies chapter titles and splits a book into multiple independent files.

- Supports batch processing of multiple files.

- Intelligently detects directory structure to avoid duplicate splitting.

- Automatically detects file format issues and provides warnings.

- Detailed log recording for easy problem location.

- Output file size verification to ensure correct splitting.

## Directory Structure

```
book2txt/

├── input/ # Places the txt files to be processed.

├── output/ # Outputs the split chapter files here.

├── logs/ # Processing log files.

├── configs/ # Preset configuration files.

├── book_splitter.py # Main program.

└── config.py # Configuration management module.

```

## Quick Start

### 1. Preparing Files

Place the txt files to be split into the `input` folder.

### 2. Running the Program

```bash
python book_splitter.py

```
The program will automatically process all txt files in the `input` folder, and place the split chapters in the `output/filename/` directory.

### 3. Viewing Results

- The split files are located in the `output/filename/` directory.

- Each chapter has its own file, format: `001_chapter title.txt`

- Detailed processing logs are located in the `logs/` directory.

## Command Line Arguments

| Parameter | Description | Example |

|------|------|------|

| `-i, --input-dir` | Specifies the input folder | `python book_splitter.py -i ./books` |

| `-o, --output-dir` | Specifies the output folder | `python book_splitter.py -o ./result` |

| `-l, --log-dir` | Specifies the log folder | `python book_splitter.py -l ./logs` |

| `-p, --preset` | Select the preset configuration | `python book_splitter.py -p novel` |

| `--dry-run` | Preview mode, no actual writing to files | `python book_splitter.py --dry-run` |

| `-f, --file` | Process only the specified file | `python book_splitter.py -f book.txt` |

| `--no-pause` | Do not wait for key presses after processing | `python book_splitter.py --no-pause` |

## Configure Presets

Different book formats require different chapter recognition rules. Provides 3 presets:

### default (Default Configuration)
Suitable for general Chinese books

- Matches: `Chapter 1`, `Section 2`, `1. Title`

- Special chapters: `Foreword`, `Introduction`, `Epilogue`, etc.

```bash python book_splitter.py -p default`

```

### novel (Online Novels)
Suitable for Qidian.com, Jinjiang Literature City, and other formats

- Matches: `Chapter 1`, `Section 2`, `Volume 3`, `Volume 1`, `Chapter 1`

- Special chapters: `Foreword`, `Prologue`, `Prologue`, `Epilogue`, `Epilogue`, `Extra Chapters`

```bash python book_splitter.py -p novel`

```

### academic (Academic Papers)
Suitable for academic papers and technical documents

- Matches: `1. Introduction`, `1.1 Method`, `Chapter 1`

- Special Chapters: `Abstract`, `Introduction`, `Conclusion`, `References`

- Chinese Numerals: `一、二、三`

```bash
python book_splitter.py -p academic

```
## Supported Chapter Formats

The program can recognize the following common chapter title formats:

```
Chapter 1 Title
Section 2 Title
Part 3 Title
1. Title
1.1 Subheading
Chapter 1
Section 1 Preface Introduction Epilogue

```
## Preview Mode

Preview the detected chapter structure before actual splitting:

```bash
python book_splitter.py --dry-run

```
Output Example:

```
[Preview Mode] Expected to generate 15 files:

• 001_Preface.txt (approx. 1,234B, original file lines 1-50)

• 002_Chapter 1 Title.txt (approx. 5,678B, original file lines 51-200)

• 003_Chapter 2 Title.txt (approx. 4,567B, original file lines 201-350)

...
```

## Frequently Asked Questions

### 1. Formatting Error Warning

If you see the following warning, it indicates a formatting problem with the file:

```

⚠️ Warning: The file may have a formatting problem! A large number of short lines were detected (82.4% of lines are less than 25 characters).

This may be because every line in the text contains a hard return.

```

**Cause**: Paragraphs in the file are broken into many short lines by hard returns; each paragraph is not a single line.

**Solution**: Re-obtain the correct txt file format, ensuring that each paragraph is a single line.

### 2. No Chapters Found

If you receive the message "Failed to recognize any chapters," possible reasons include:

- The file encoding is not UTF-8 (you can save it as UTF-8 using Notepad).

- The chapter title format is not in the supported list.

- The file is text converted from a scanned image and does not have correct line breaks.

### 3. Chapter Segmentation Error

If you find the segmentation result is incorrect:

- Check if the correct configuration preset (`-p` parameter) is selected.

- View the log file for a detailed understanding of the recognition process.

- Use `--dry-run` to preview the chapter structure.

### 4. Output File Too Small or Too Large

The program will automatically detect anomalies:

- File too small (<50B): May only have a title and no content.

- File too large (>3 times the average): May have multiple chapters merged.

If you encounter these warnings, please check if the chapter recognition is correct.

## Log Files

Each processing operation generates a detailed log file, saved in the `logs/` directory. The filename format is: `book_title_year_month_day_hour_minute_second.log`

Log content includes:

- The path and size of the processed file

- A list of identified chapters

- The start and end line numbers of each chapter

- Warnings and error messages

## Processing Report

Each output folder will generate a `_processing report.txt` file, containing:

- Processing time

- Original file information

- The number of identified chapters

- Detailed information for each chapter

## Examples

### Example 1: Batch Processing All Files

```bash
python book_splitter.py

```

### Example 2: Processing a Single File

```bash
python book_splitter.py -f "my_novel.txt"

```

### Example 3: Using Preset Processing Methods for Online Novels

```bash
python book_splitter.py -p novel

```

### Example 4: Previewing Academic Paper Splitter

```bash
python book_splitter.py -p academic --dry-run

```

### Example 5: Specifying Input and Output Directories

```bash
python book_splitter.py -i ./mybooks -o ./splitter_results

```

## Notes

1. Ensure the txt file is UTF-8 encoded.

2. Do not use special characters in the filename.

3. Processing large files (>100MB) may take a long time.

4. It is recommended to preview the file using `--dry-run` before splitting.

## Technical Support

For any issues, please check the logs in the `logs/` directory, which contains detailed processing information and error records.



# book2txt 使用说明

将长篇文本文件（书籍）按章节分割成独立的 txt 文件。

## 功能简介

- 自动识别章节标题，将一本书分割成多个独立文件
- 支持批量处理多个文件
- 智能检测目录，避免重复分割
- 自动检测文件格式问题并提示
- 详细的日志记录，方便定位问题
- 输出文件大小验证，确保分割正确

## 目录结构

```
book2txt/
├── input/          # 放置待处理的 txt 文件
├── output/         # 分割后的章节文件输出到这里
├── logs/           # 处理日志文件
├── configs/        # 配置文件预设
├── book_splitter.py    # 主程序
└── config.py           # 配置管理模块
```

## 快速开始

### 1. 准备文件

将需要分割的 txt 文件放入 `input` 文件夹。

### 2. 运行程序

```bash
python book_splitter.py
```

程序会自动处理 `input` 文件夹中的所有 txt 文件，分割后的章节放在 `output/文件名/` 目录下。

### 3. 查看结果

- 分割后的文件在 `output/文件名/` 目录中
- 每个章节一个文件，格式：`001_章节标题.txt`
- 详细的处理日志在 `logs/` 目录中

## 命令行参数

| 参数 | 说明 | 示例 |
|------|------|------|
| `-i, --input-dir` | 指定输入文件夹 | `python book_splitter.py -i ./books` |
| `-o, --output-dir` | 指定输出文件夹 | `python book_splitter.py -o ./result` |
| `-l, --log-dir` | 指定日志文件夹 | `python book_splitter.py -l ./logs` |
| `-p, --preset` | 选择配置预设 | `python book_splitter.py -p novel` |
| `--dry-run` | 预览模式，不实际写入文件 | `python book_splitter.py --dry-run` |
| `-f, --file` | 只处理指定文件 | `python book_splitter.py -f book.txt` |
| `--no-pause` | 处理完成后不等待按键 | `python book_splitter.py --no-pause` |

## 配置预设

不同的书籍格式需要不同的章节识别规则。提供 3 种预设：

### default（默认配置）
适用于一般中文书籍
- 匹配：`第1章`、`第2节`、`1. 标题`
- 特殊章节：`前言`、`序言`、`后记` 等

```bash
python book_splitter.py -p default
```

### novel（网络小说）
适用于起点中文网、晋江文学城等格式
- 匹配：`第1章`、`第2节`、`第3卷`、`卷1`、`章1`
- 特殊章节：`前言`、`序章`、`楔子`、`后记`、`尾声`、`番外`

```bash
python book_splitter.py -p novel
```

### academic（学术论文）
适用于学术论文、技术文档
- 匹配：`1. Introduction`、`1.1 Method`、`Chapter 1`
- 特殊章节：`Abstract`、`Introduction`、`Conclusion`、`References`
- 中文数字：`一、二、三`

```bash
python book_splitter.py -p academic
```

## 支持的章节格式

程序能识别以下常见的章节标题格式：

```
第1章 标题
第2节 标题
第3篇 标题
1. 标题
1.1 子标题
Chapter 1
Section 1
前言
序言
后记
```

## 预览模式

在实际分割前，先预览检测到的章节结构：

```bash
python book_splitter.py --dry-run
```

输出示例：
```
[预览模式] 预计生成 15 个文件:
  • 001_前言.txt (约 1,234B, 原文件第1-50行)
  • 002_第1章 标题.txt (约 5,678B, 原文件第51-200行)
  • 003_第2章 标题.txt (约 4,567B, 原文件第201-350行)
  ...
```

## 常见问题

### 1. 格式异常提示

如果看到以下警告，说明文件格式有问题：

```
⚠️ 警告：文件可能存在格式问题！检测到大量短行（82.4%的行少于25字符）。
      这可能是因为文本中每一行都有硬回车。
```

**原因**：文件中的段落被硬回车分成很多短行，每个段落不是一整行。

**解决方法**：重新获取正确的 txt 文件格式，确保一个段落是一整行。

### 2. 未识别到章节

如果提示"未能识别到任何章节"，可能原因：

- 文件编码不是 UTF-8（可用记事本另存为 UTF-8）
- 章节标题格式不在支持的列表中
- 文件是扫描版图片转的文字，没有正确换行

### 3. 章节分割错误

如果发现分割结果不对：

- 检查是否选择了正确的配置预设（`-p` 参数）
- 查看日志文件了解详细的识别过程
- 使用 `--dry-run` 预览章节结构

### 4. 输出文件太小或太大

程序会自动检测异常：
- 文件太小（<50B）：可能只有标题没有内容
- 文件太大（>平均值3倍）：可能多个章节合并了

如果发现这类警告，请检查章节识别是否正确。

## 日志文件

每次处理都会生成详细的日志文件，保存在 `logs/` 目录下，文件名格式：`书名_年月日_时分秒.log`

日志内容包括：
- 处理的文件路径和大小
- 识别到的章节列表
- 每个章节的起始和结束行号
- 警告和错误信息

## 处理报告

每个输出文件夹中会生成 `_处理报告.txt`，包含：
- 处理时间
- 原文件信息
- 识别的章节数量
- 每个章节的详细信息

## 示例

### 示例 1：批量处理所有文件

```bash
python book_splitter.py
```

### 示例 2：处理单个文件

```bash
python book_splitter.py -f "我的小说.txt"
```

### 示例 3：使用网络小说预设处理

```bash
python book_splitter.py -p novel
```

### 示例 4：预览学术论文分割

```bash
python book_splitter.py -p academic --dry-run
```

### 示例 5：指定输入输出目录

```bash
python book_splitter.py -i ./我的书籍 -o ./分割结果
```

## 注意事项

1. 确保 txt 文件是 UTF-8 编码
2. 文件名不要有特殊字符
3. 大文件（>100MB）处理可能需要较长时间
4. 分割前建议先用 `--dry-run` 预览

## 技术支持

遇到问题请查看日志文件 `logs/` 目录下的相关日志，包含详细的处理信息和错误记录。

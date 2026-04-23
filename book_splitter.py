#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
书籍章节分割工具
将长文本txt文件按章节分割成独立的txt文件
支持批量处理和多种目录格式
"""

import os
import re
import sys
import argparse
import logging
from datetime import datetime
from pathlib import Path
from dataclasses import dataclass
from typing import List, Tuple, Optional, Pattern

from config import ConfigManager, BookConfig, ChapterPattern


# 强制把工作目录定位到当前脚本所在的文件夹
os.chdir(os.path.dirname(os.path.abspath(__file__)))

@dataclass
class Chapter:
    """章节数据结构"""
    title: str
    content: List[str]
    start_line: int
    end_line: int
    chapter_num: int


class BookSplitter:
    """书籍分割器主类"""

    # 默认章节标题匹配模式（当没有配置时使用）
    DEFAULT_PATTERNS = [
        # 第X章、第X节、第X篇
        (r'^\s*第\s*\d+\s*[章节篇]\s*[一-龥a-zA-Z]*', '第X章'),
        # 数字.标题 或 数字．标题
        (r'^\s*\d+[\.．]\s*[一-龥a-zA-Z《》【】]+', '数字.标题'),
        # 数字.数字 格式 (如 1.1, 2.3)
        (r'^\s*\d+\.\d+\s*[一-龥a-zA-Z]+', '数字.数字'),
        # 前言、序言、后记、结束语等
        (r'^\s*(?:前言|序言|引言|后记|结束语|结语|目录|作者简介|内容简介)', '特殊章节'),
        # 纯数字标题（在目录后可能遇到）
        (r'^\s*\d+\s*[\.．、]?\s*[《一-龥]', '纯数字'),
    ]

    # 可能的目录结束标记
    CONTENT_INDICATORS = [
        '前言', '序言', '引言', '第', '1.', '1．', '1《',
        '作者', '说明', '简介'
    ]

    def __init__(self, input_dir: str = "input", output_dir: str = "output", log_dir: str = "logs",
                 dry_run: bool = False, preset: str = None, config: BookConfig = None):
        self.input_dir = Path(input_dir)
        self.output_dir = Path(output_dir)
        self.log_dir = Path(log_dir)
        self.dry_run = dry_run
        self.preset = preset
        self.config = config
        self.logger = None
        self.current_file = ""
        self.total_chapters = 0
        self.warnings = []

        # 如果提供了预设但未提供配置，加载配置
        if self.config is None and self.preset:
            self._load_config()

    def _load_config(self):
        """加载配置预设"""
        try:
            manager = ConfigManager()
            self.config = manager.get_config(self.preset)
        except Exception as e:
            print(f"⚠️  加载配置预设 '{self.preset}' 失败: {e}")
            print("   将使用默认配置")
            self.config = None

    def setup_logging(self, filename: str) -> logging.Logger:
        """设置日志记录"""
        self.log_dir.mkdir(exist_ok=True)
        log_file = self.log_dir / f"{filename}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"

        logger = logging.getLogger(f"BookSplitter_{filename}")
        logger.setLevel(logging.DEBUG)

        # 清除之前的处理器（先关闭避免句柄泄漏）
        for handler in logger.handlers:
            handler.close()
        logger.handlers.clear()

        # 文件处理器
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(logging.DEBUG)
        file_format = logging.Formatter(
            '%(asctime)s [%(levelname)s] %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        file_handler.setFormatter(file_format)

        # 控制台处理器
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.INFO)
        console_format = logging.Formatter('%(message)s')
        console_handler.setFormatter(console_format)

        logger.addHandler(file_handler)
        logger.addHandler(console_handler)

        self.logger = logger
        return logger

    def is_chapter_title(self, line: str) -> Tuple[bool, str]:
        """判断是否为章节标题"""
        line = line.strip()
        if not line:
            return False, ""

        # 如果有配置，使用配置的章节模式
        if self.config and self.config.chapter_patterns:
            for pattern in self.config.get_patterns_by_priority():
                if pattern.match(line):
                    return True, pattern.name
        else:
            # 使用默认模式
            for pattern, pattern_name in self.DEFAULT_PATTERNS:
                if re.match(pattern, line):
                    return True, pattern_name

        return False, ""

    def detect_format_issues(self, lines: List[str]) -> List[str]:
        """检测文件格式问题"""
        issues = []

        # 获取格式检查配置
        if self.config:
            fc = self.config.format_check
            short_threshold = fc.short_line_threshold
            short_ratio_limit = fc.short_line_ratio
            max_short_limit = fc.max_consecutive_short
            empty_ratio_limit = fc.empty_line_ratio
        else:
            short_threshold = 30
            short_ratio_limit = 0.7
            max_short_limit = 3
            empty_ratio_limit = 0.5

        # 检测是否每行都有硬回车（短行过多）
        short_lines = 0
        total_content_lines = 0
        consecutive_short = 0
        max_consecutive_short = 0

        for i, line in enumerate(lines[:100]):  # 检查前100行
            stripped = line.strip()
            if not stripped:
                continue

            total_content_lines += 1
            # 如果一行少于阈值个字符，认为是短行
            if len(stripped) < short_threshold:
                short_lines += 1
                consecutive_short += 1
                max_consecutive_short = max(max_consecutive_short, consecutive_short)
            else:
                consecutive_short = 0

        if total_content_lines > 0:
            short_ratio = short_lines / total_content_lines
            if short_ratio > short_ratio_limit and max_consecutive_short > max_short_limit:
                issues.append(
                    f"警告：文件可能存在格式问题！检测到大量短行（{short_ratio*100:.1f}%的行少于{short_threshold}字符）。\n"
                    f"      这可能是因为文本中每一行都有硬回车。建议重新上传正确格式的文档。\n"
                    f"      （连续短行数：{max_consecutive_short}）"
                )

        # 检测是否有过多空行
        empty_lines = sum(1 for line in lines if not line.strip())
        if len(lines) > 0 and empty_lines / len(lines) > empty_ratio_limit:
            issues.append(f"警告：文件中空行过多（{empty_lines}/{len(lines)}），可能影响分割准确性。")

        return issues

    def find_toc_range(self, lines: List[str]) -> Tuple[int, int]:
        """查找目录范围"""
        toc_start = -1
        toc_end = -1

        # 获取目录检测配置
        max_toc_lines = self.config.toc_detection.max_lines if self.config else 50

        # 查找目录开始
        for i, line in enumerate(lines[:max_toc_lines]):  # 在前N行找
            if '目录' in line and len(line.strip()) < 10:
                toc_start = i
                break

        if toc_start == -1:
            return -1, -1

        # 查找目录结束（遇到第一个非目录章节标题或空行分隔）
        in_toc = True
        content_line_count = 0

        for i in range(toc_start + 1, min(len(lines), toc_start + 200)):
            line = lines[i].strip()

            if not line:
                continue

            # 如果连续遇到非章节标题的内容，认为目录结束
            is_chapter, _ = self.is_chapter_title(line)

            if is_chapter:
                content_line_count = 0
            else:
                content_line_count += 1
                if content_line_count >= 2:  # 连续2行非章节标题，认为目录结束
                    toc_end = i - content_line_count
                    break

        if toc_end == -1:
            # 如果没找到明确的结束，尝试找第一个内容章节
            for i in range(toc_start + 1, min(len(lines), toc_start + 150)):
                line = lines[i].strip()
                if not line:
                    continue
                is_chapter, _ = self.is_chapter_title(line)
                if is_chapter and len(line) > 10:
                    # 检查这是否是实际内容章节（而非目录条目）
                    if i + 1 < len(lines) and len(lines[i + 1].strip()) > 0:
                        toc_end = i - 1
                        break

        return toc_start, toc_end if toc_end > toc_start else toc_start + 20

    def extract_chapters(self, lines: List[str], filename: str) -> List[Chapter]:
        """提取章节"""
        chapters = []
        current_chapter = None
        current_content = []
        chapter_num = 0
        line_num = 0

        # 查找目录范围
        toc_start, toc_end = self.find_toc_range(lines)
        if toc_start >= 0:
            self.logger.info(f"检测到目录：第{toc_start + 1}行 到 第{toc_end + 1}行")
            print(f"检测到目录：第{toc_start + 1}行 到 第{toc_end + 1}行，将跳过目录部分")

        # 检测内容开始的位置（实际章节开始）
        content_start_line = 0
        seen_chapters = set()  # 用于追踪已经见过的章节标题

        for i, line in enumerate(lines):
            stripped = line.strip()
            if not stripped:
                continue

            is_chapter, _ = self.is_chapter_title(stripped)
            if is_chapter and len(stripped) < 100:
                # 如果这个章节标题已经见过，说明这是正文部分
                if stripped in seen_chapters:
                    content_start_line = i
                    self.logger.info(f"检测到正文开始于第{i+1}行: {stripped}")
                    print(f"检测到正文开始于第{i+1}行")
                    break
                else:
                    seen_chapters.add(stripped)

        for i, line in enumerate(lines):
            line_num = i + 1
            stripped = line.strip()

            # 跳过目录部分和目录前的元数据
            if content_start_line > 0 and i < content_start_line:
                continue  # 跳过直到正文开始
            elif toc_start >= 0 and content_start_line == 0 and i <= toc_end:
                continue  # 如果没有找到content_start_line，则使用toc_end
    
            # 检测章节标题
            is_chapter, pattern_type = self.is_chapter_title(stripped)

            if is_chapter and len(stripped) < 100:  # 章节标题通常不会太长
                # 判断这是否是真实的章节（而非目录中的条目）
                # 真实章节后面应该有实际内容
                has_real_content = False
                for j in range(i + 1, min(len(lines), i + 10)):
                    next_stripped = lines[j].strip()
                    if next_stripped and not self.is_chapter_title(next_stripped)[0]:
                        # 后面有非空且非标题的内容，说明是真实章节
                        has_real_content = True
                        break
                    elif self.is_chapter_title(next_stripped)[0]:
                        # 紧跟着又是另一个标题，说明这是目录条目
                        break

                if not has_real_content:
                    continue  # 跳过目录条目

                # 保存之前的章节
                if current_chapter is not None:
                    current_chapter.content = current_content
                    current_chapter.end_line = i
                    chapters.append(current_chapter)
                    self.logger.debug(
                        f"章节完成: {current_chapter.title} "
                        f"(第{current_chapter.start_line}-{current_chapter.end_line}行, "
                        f"{len(current_chapter.content)}行内容)"
                    )

                # 开始新章节
                chapter_num += 1
                current_chapter = Chapter(
                    title=stripped,
                    content=[],
                    start_line=line_num,
                    end_line=0,
                    chapter_num=chapter_num
                )
                current_content = []
                self.logger.debug(f"发现章节 {chapter_num}: '{stripped}' (第{line_num}行, 模式:{pattern_type})")
            else:
                if current_chapter is not None:
                    current_content.append(line)

        # 保存最后一个章节
        if current_chapter is not None:
            current_chapter.content = current_content
            current_chapter.end_line = len(lines)
            chapters.append(current_chapter)

        return chapters

    def sanitize_filename(self, title: str, max_length: int = None) -> str:
        """清理文件名中的非法字符"""
        # 获取配置的文件名长度限制
        if max_length is None:
            max_length = self.config.output.filename_max_length if self.config else 50

        # 移除或替换非法字符
        illegal_chars = '<>:"/\\|?*'
        filename = title.strip()
        for char in illegal_chars:
            filename = filename.replace(char, '_')
        # 限制长度，避免Windows不兼容的长文件名
        if len(filename) > max_length:
            filename = filename[:max_length]
        # 移除开头和结尾的空格和点号（Windows不允许以点号结尾的文件名）
        filename = filename.strip('. ')
        return filename or "untitled"

    def write_chapter(self, chapter: Chapter, output_subdir: Path) -> Tuple[str, int]:
        """写入章节文件，返回文件名和字节数"""
        filename = f"{chapter.chapter_num:03d}_{self.sanitize_filename(chapter.title)}.txt"
        filepath = output_subdir / filename

        content = [chapter.title + '\n', '\n'] + chapter.content

        with open(filepath, 'w', encoding='utf-8') as f:
            f.writelines(content)

        file_size = os.path.getsize(filepath)
        return filename, file_size

    def validate_output(self, original_size: int, chapter_sizes: List[int],
                       output_subdir: Path) -> Tuple[bool, str]:
        """验证输出文件"""
        total_output_size = sum(chapter_sizes)

        # 计算差异百分比（考虑换行符等额外开销）
        size_diff = abs(original_size - total_output_size)
        diff_percent = (size_diff / original_size * 100) if original_size > 0 else 0

        # 允许30%的差异（因为添加了标题行，且跳过了目录部分）
        if diff_percent > 30:
            return False, (
                f"严重警告：输出文件总大小({total_output_size}B)与原文件({original_size}B)"
                f"差异过大({diff_percent:.1f}%)！\n"
                f"      可能存在分割错误，请检查输出文件。"
            )

        # 检查异常文件大小
        avg_size = total_output_size / len(chapter_sizes) if chapter_sizes else 0
        small_files = []
        large_files = []

        for i, size in enumerate(chapter_sizes):
            if size < 50:  # 小于50字节可能是只有标题
                small_files.append((i + 1, size))
            elif size > avg_size * 3 and avg_size > 1000:  # 超过平均值3倍
                large_files.append((i + 1, size))

        warnings = []
        if small_files:
            file_list = ", ".join([f"第{n}章({s}B)" for n, s in small_files[:5]])
            if len(small_files) > 5:
                file_list += f" 等共{len(small_files)}个"
            warnings.append(f"警告：检测到{len(small_files)}个可能过小的文件: {file_list}")

        if large_files:
            file_list = ", ".join([f"第{n}章({s}B)" for n, s in large_files[:3]])
            warnings.append(f"警告：检测到{len(large_files)}个可能过大的文件: {file_list}")

        return True, "\n".join(warnings) if warnings else "验证通过"

    def process_file(self, filepath: Path) -> bool:
        """处理单个文件"""
        self.current_file = filepath.name
        filename = filepath.stem

        print(f"\n{'='*60}")
        print(f"正在处理: {filepath.name}")
        print(f"{'='*60}")

        # 设置日志
        self.setup_logging(filename)
        self.logger.info(f"开始处理文件: {filepath}")

        try:
            # 读取文件
            with open(filepath, 'r', encoding='utf-8') as f:
                lines = f.readlines()

            original_size = os.path.getsize(filepath)
            self.logger.info(f"文件大小: {original_size} 字节, 总行数: {len(lines)}")
            print(f"文件大小: {original_size} 字节")
            print(f"总行数: {len(lines)}")

            # 检测格式问题
            format_issues = self.detect_format_issues(lines)
            for issue in format_issues:
                self.logger.warning(issue)
                print(f"\n⚠️ {issue}")

            # 提取章节
            print(f"\n正在分析章节结构...")
            chapters = self.extract_chapters(lines, filename)

            if not chapters:
                error_msg = "错误：未能识别到任何章节！请检查文件格式。"
                self.logger.error(error_msg)
                print(f"❌ {error_msg}")
                return False

            print(f"✓ 识别到 {len(chapters)} 个章节")
            self.logger.info(f"共识别到 {len(chapters)} 个章节")

            # 创建输出子目录
            output_subdir = self.output_dir / filename

            if self.dry_run:
                # 预览模式：只显示预计输出，不实际写入
                print(f"\n[预览模式] 预计输出到: {output_subdir}")
                print(f"预计生成 {len(chapters)} 个文件:")
                total_size = 0
                for chapter in chapters:
                    filename_preview = f"{chapter.chapter_num:03d}_{self.sanitize_filename(chapter.title)}.txt"
                    content_preview = chapter.title + '\n\n' + ''.join(chapter.content[:5])  # 前5行内容
                    estimated_size = len(content_preview.encode('utf-8'))
                    total_size += estimated_size
                    print(f"  • {filename_preview} (约 {estimated_size:,}B, 原文件第{chapter.start_line}-{chapter.end_line}行)")
                print(f"\n[预览模式] 预计总大小: {total_size:,} 字节")
                print(f"\n✅ 预览完成。实际运行请去掉 --dry-run 参数")
                return True

            # 实际处理模式
            self.output_dir.mkdir(parents=True, exist_ok=True)  # 确保输出目录存在
            output_subdir.mkdir(exist_ok=True)

            # 写入章节文件
            print(f"\n正在写入章节文件到: {output_subdir}")
            chapter_sizes = []

            for chapter in chapters:
                written_filename, size = self.write_chapter(chapter, output_subdir)
                chapter_sizes.append(size)
                self.logger.info(
                    f"写入文件: {written_filename} ({size}B) - "
                    f"原文件第{chapter.start_line}-{chapter.end_line}行"
                )
                print(f"  ✓ {written_filename} ({size:,}B)")

            # 验证输出
            print(f"\n正在验证输出...")
            is_valid, validation_msg = self.validate_output(
                original_size, chapter_sizes, output_subdir
            )

            if is_valid:
                print(f"✓ {validation_msg}")
            else:
                print(f"⚠️ {validation_msg}")

            self.logger.info(validation_msg)

            # 生成详细报告
            self.generate_report(filename, filepath, output_subdir, chapters,
                               chapter_sizes, original_size, format_issues)

            print(f"\n✅ 处理完成！输出目录: {output_subdir}")
            print(f"📄 详细日志: {self.log_dir}")
            return True

        except UnicodeDecodeError:
            error_msg = f"错误：文件编码错误，请确保文件是UTF-8编码: {filepath}"
            self.logger.error(error_msg)
            print(f"❌ {error_msg}")
            return False

        except Exception as e:
            error_msg = f"错误：处理文件时发生异常: {str(e)}"
            self.logger.exception(error_msg)
            print(f"❌ {error_msg}")
            import traceback
            traceback.print_exc()
            return False

    def generate_report(self, filename: str, input_path: Path, output_dir: Path,
                       chapters: List[Chapter], sizes: List[int],
                       original_size: int, format_issues: List[str]):
        """生成处理报告"""
        report_file = output_dir / "_处理报告.txt"

        with open(report_file, 'w', encoding='utf-8') as f:
            f.write(f"处理报告 - {filename}\n")
            f.write("=" * 60 + "\n\n")
            f.write(f"处理时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"原文件: {input_path}\n")
            f.write(f"原文件大小: {original_size:,} 字节\n")
            f.write(f"识别章节数: {len(chapters)}\n\n")

            if format_issues:
                f.write("格式警告:\n")
                for issue in format_issues:
                    f.write(f"  - {issue}\n")
                f.write("\n")

            f.write("章节详情:\n")
            f.write("-" * 60 + "\n")

            for i, (chapter, size) in enumerate(zip(chapters, sizes), 1):
                f.write(f"\n第{i}章: {chapter.title}\n")
                f.write(f"  原文件位置: 第{chapter.start_line}行 - 第{chapter.end_line}行\n")
                f.write(f"  内容行数: {len(chapter.content)}\n")
                f.write(f"  输出文件大小: {size:,} 字节\n")

            f.write(f"\n{'=' * 60}\n")
            total_size = sum(sizes)
            f.write(f"输出文件总大小: {total_size:,} 字节\n")
            f.write(f"大小差异: {abs(original_size - total_size):,} 字节\n")

    def process_all(self) -> None:
        """处理input目录中的所有txt文件"""
        # 确保目录存在
        self.input_dir.mkdir(exist_ok=True)
        self.output_dir.mkdir(exist_ok=True)
        self.log_dir.mkdir(exist_ok=True)

        # 获取所有txt文件
        txt_files = list(self.input_dir.glob("*.txt"))

        if not txt_files:
            print(f"\n⚠️ 未在 {self.input_dir} 目录中找到 .txt 文件")
            print("请将需要处理的txt文件放入 input 文件夹")
            return

        print(f"\n📚 找到 {len(txt_files)} 个txt文件")
        print(f"输入目录: {self.input_dir.absolute()}")
        print(f"输出目录: {self.output_dir.absolute()}")

        success_count = 0
        fail_count = 0

        for filepath in txt_files:
            if filepath.name.startswith("_"):  # 跳过报告文件
                continue
            if self.process_file(filepath):
                success_count += 1
            else:
                fail_count += 1

        # 最终总结
        print(f"\n{'='*60}")
        print("处理完成总结")
        print(f"{'='*60}")
        print(f"成功: {success_count} 个文件")
        print(f"失败: {fail_count} 个文件")
        print(f"日志文件: {self.log_dir.absolute()}")


def create_parser() -> argparse.ArgumentParser:
    """创建命令行参数解析器"""
    parser = argparse.ArgumentParser(
        description='书籍章节分割工具 - 将长文本按章节分割成独立的txt文件',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  python book_splitter.py                          # 使用默认参数运行
  python book_splitter.py -i ./books -o ./output   # 指定输入输出目录
  python book_splitter.py --dry-run                # 只检测章节结构，不实际写入文件
  python book_splitter.py --no-pause               # 处理完成后不等待用户按键
        """
    )

    parser.add_argument(
        '-i', '--input-dir',
        default='input',
        help='输入文件夹路径 (默认: input)'
    )

    parser.add_argument(
        '-o', '--output-dir',
        default='output',
        help='输出文件夹路径 (默认: output)'
    )

    parser.add_argument(
        '-l', '--log-dir',
        default='logs',
        help='日志文件夹路径 (默认: logs)'
    )

    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='只检测章节结构，不实际写入文件 (预览模式)'
    )

    parser.add_argument(
        '--no-pause',
        action='store_true',
        help='处理完成后不等待用户按键 (适用于自动化脚本)'
    )

    parser.add_argument(
        '-f', '--file',
        help='只处理指定的单个文件 (相对于输入目录的路径)'
    )

    parser.add_argument(
        '-p', '--preset',
        choices=['default', 'novel', 'academic'],
        help='使用预设配置 (default: 默认配置, novel: 网络小说, academic: 学术论文)'
    )

    return parser


def main():
    """主函数"""
    parser = create_parser()
    args = parser.parse_args()

    print("="*60)
    print("  书籍章节分割工具")
    print("="*60)

    if args.dry_run:
        print("\n⚠️  预览模式 (dry-run): 只检测章节结构，不实际写入文件\n")

    print("\n功能说明:")
    print("  1. 将长文本按章节分割成独立的txt文件")
    print("  2. 支持批量处理多个文件")
    print("  3. 自动检测格式问题并提示")
    print("  4. 详细日志记录便于问题定位")
    print("\n配置:")
    print(f"  输入目录: {args.input_dir}")
    print(f"  输出目录: {args.output_dir}")
    print(f"  日志目录: {args.log_dir}")
    if args.file:
        print(f"  指定文件: {args.file}")

    # 显示配置信息
    if args.preset:
        print(f"  配置预设: {args.preset}")
        try:
            manager = ConfigManager()
            config_info = manager.load_preset(args.preset)
            print(f"            {config_info.name} - {config_info.description}")
        except Exception as e:
            print(f"            (加载失败: {e})")
    print("="*60)

    splitter = BookSplitter(
        input_dir=args.input_dir,
        output_dir=args.output_dir,
        log_dir=args.log_dir,
        dry_run=args.dry_run,
        preset=args.preset
    )

    if args.file:
        # 处理单个文件
        filepath = Path(args.input_dir) / args.file
        if filepath.exists():
            splitter.process_file(filepath)
        else:
            print(f"\n❌ 文件不存在: {filepath}")
            sys.exit(1)
    else:
        # 批量处理
        splitter.process_all()

    if not args.no_pause:
        try:
            input("\n按回车键退出...")
        except (EOFError, KeyboardInterrupt):
            pass  # 在非交互环境或Ctrl+C时正常退出


if __name__ == "__main__":
    main()

"""Configuration management for book2txt."""

import re
import yaml
from pathlib import Path
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field


@dataclass
class ChapterPattern:
    """章节匹配规则定义"""
    name: str
    pattern: str
    priority: int
    is_meta: bool = False
    compiled: Optional[re.Pattern] = field(default=None, repr=False)

    def __post_init__(self):
        if self.compiled is None and self.pattern:
            try:
                self.compiled = re.compile(self.pattern)
            except re.error as e:
                raise ValueError(f"Invalid regex pattern '{self.pattern}': {e}")

    def match(self, line: str) -> bool:
        """检查行是否匹配此模式"""
        if self.compiled is None:
            return False
        return self.compiled.match(line) is not None


@dataclass
class TOConfig:
    """目录检测配置"""
    enabled: bool = True
    max_lines: int = 100


@dataclass
class FormatCheckConfig:
    """格式异常检测配置"""
    short_line_threshold: int = 30
    short_line_ratio: float = 0.7
    max_consecutive_short: int = 3
    empty_line_ratio: float = 0.5


@dataclass
class OutputConfig:
    """输出配置"""
    filename_max_length: int = 50
    add_title_prefix: bool = True
    preserve_empty_lines: bool = False


@dataclass
class BookConfig:
    """完整的书籍处理配置"""
    name: str = "默认配置"
    description: str = ""
    chapter_patterns: List[ChapterPattern] = field(default_factory=list)
    toc_detection: TOConfig = field(default_factory=TOConfig)
    format_check: FormatCheckConfig = field(default_factory=FormatCheckConfig)
    output: OutputConfig = field(default_factory=OutputConfig)

    def get_patterns_by_priority(self) -> List[ChapterPattern]:
        """按优先级排序返回匹配规则"""
        return sorted(self.chapter_patterns, key=lambda p: p.priority)


class ConfigManager:
    """配置管理器 - 加载、验证、合并配置文件"""

    # 默认配置，用于合并
    DEFAULT_CONFIG = {
        'name': '默认配置',
        'description': '',
        'chapter_patterns': [],
        'toc_detection': {
            'enabled': True,
            'max_lines': 100
        },
        'format_check': {
            'short_line_threshold': 30,
            'short_line_ratio': 0.7,
            'max_consecutive_short': 3,
            'empty_line_ratio': 0.5
        },
        'output': {
            'filename_max_length': 50,
            'add_title_prefix': True,
            'preserve_empty_lines': False
        }
    }

    def __init__(self, config_dir: str = "configs"):
        """
        初始化配置管理器

        Args:
            config_dir: 配置文件目录路径
        """
        self.config_dir = Path(config_dir)
        self._cached_configs: Dict[str, BookConfig] = {}
        self._ensure_config_dir()

    def _ensure_config_dir(self):
        """确保配置目录存在，不存在则创建"""
        if not self.config_dir.exists():
            self.config_dir.mkdir(parents=True, exist_ok=True)

    def list_presets(self) -> List[Dict[str, str]]:
        """
        列出所有可用的配置预设

        Returns:
            预设列表，每项包含 name 和 description
        """
        presets = []
        if not self.config_dir.exists():
            return presets

        for config_file in sorted(self.config_dir.glob("*.yaml")):
            try:
                with open(config_file, 'r', encoding='utf-8') as f:
                    data = yaml.safe_load(f)
                    if data and 'name' in data:
                        presets.append({
                            'id': config_file.stem,
                            'name': data.get('name', config_file.stem),
                            'description': data.get('description', '')
                        })
            except Exception:
                # 跳过无效的配置文件
                continue

        return presets

    def load_preset(self, name: str) -> BookConfig:
        """
        加载指定的配置预设

        Args:
            name: 预设名称（文件名，不含扩展名）

        Returns:
            BookConfig 配置对象

        Raises:
            FileNotFoundError: 配置文件不存在
            ValueError: 配置文件格式错误
        """
        # 检查缓存
        if name in self._cached_configs:
            return self._cached_configs[name]

        config_path = self.config_dir / f"{name}.yaml"
        if not config_path.exists():
            available = [p['id'] for p in self.list_presets()]
            raise FileNotFoundError(
                f"配置预设 '{name}' 不存在。可用预设: {available}"
            )

        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                data = yaml.safe_load(f)
        except yaml.YAMLError as e:
            raise ValueError(f"YAML 格式错误: {e}")
        except Exception as e:
            raise ValueError(f"读取配置文件失败: {e}")

        # 合并配置
        merged = self._merge_config(data)

        # 验证配置
        self.validate_config(merged)

        # 转换为对象
        config = self._dict_to_config(merged)

        # 缓存
        self._cached_configs[name] = config

        return config

    def _merge_config(self, user_config: Dict[str, Any]) -> Dict[str, Any]:
        """
        将用户配置与默认配置合并

        Args:
            user_config: 用户配置文件内容

        Returns:
            合并后的配置字典
        """
        merged = self.DEFAULT_CONFIG.copy()

        # 顶层字段
        for key in ['name', 'description']:
            if key in user_config:
                merged[key] = user_config[key]

        # 嵌套配置
        for section in ['toc_detection', 'format_check', 'output']:
            if section in user_config and isinstance(user_config[section], dict):
                merged[section].update(user_config[section])

        # 章节模式（完全替换，不合并）
        if 'chapter_patterns' in user_config:
            merged['chapter_patterns'] = user_config['chapter_patterns']

        return merged

    def _dict_to_config(self, data: Dict[str, Any]) -> BookConfig:
        """
        将配置字典转换为 BookConfig 对象

        Args:
            data: 配置字典

        Returns:
            BookConfig 对象
        """
        # 解析章节模式
        patterns = []
        for p in data.get('chapter_patterns', []):
            try:
                pattern = ChapterPattern(
                    name=p.get('name', '未命名'),
                    pattern=p.get('pattern', ''),
                    priority=p.get('priority', 99),
                    is_meta=p.get('is_meta', False)
                )
                patterns.append(pattern)
            except ValueError as e:
                # 记录无效模式但继续处理
                print(f"警告: 跳过无效的模式 '{p.get('name')}': {e}")

        return BookConfig(
            name=data.get('name', '默认配置'),
            description=data.get('description', ''),
            chapter_patterns=patterns,
            toc_detection=TOConfig(**data.get('toc_detection', {})),
            format_check=FormatCheckConfig(**data.get('format_check', {})),
            output=OutputConfig(**data.get('output', {}))
        )

    @staticmethod
    def validate_config(config: Dict[str, Any]) -> bool:
        """
        验证配置格式是否正确

        Args:
            config: 配置字典

        Returns:
            True 如果配置有效

        Raises:
            ValueError: 配置无效时抛出具体错误
        """
        # 验证章节模式
        patterns = config.get('chapter_patterns', [])
        if not isinstance(patterns, list):
            raise ValueError("chapter_patterns 必须是列表")

        for i, pattern in enumerate(patterns):
            if not isinstance(pattern, dict):
                raise ValueError(f"chapter_patterns[{i}] 必须是字典")

            if 'name' not in pattern:
                raise ValueError(f"chapter_patterns[{i}] 缺少 'name' 字段")

            if 'pattern' not in pattern:
                raise ValueError(f"chapter_patterns[{i}] 缺少 'pattern' 字段")

            # 验证正则表达式
            try:
                re.compile(pattern['pattern'])
            except re.error as e:
                raise ValueError(
                    f"chapter_patterns[{i}] ('{pattern.get('name')}') "
                    f"正则表达式无效: {e}"
                )

            # 验证 priority
            if 'priority' in pattern:
                if not isinstance(pattern['priority'], int):
                    raise ValueError(
                        f"chapter_patterns[{i}] 'priority' 必须是整数"
                    )

        # 验证数值配置范围
        format_check = config.get('format_check', {})
        if format_check.get('short_line_ratio', 0.7) > 1.0:
            raise ValueError("format_check.short_line_ratio 不能大于 1.0")
        if format_check.get('empty_line_ratio', 0.5) > 1.0:
            raise ValueError("format_check.empty_line_ratio 不能大于 1.0")

        return True

    def get_config(self, preset: Optional[str] = None) -> BookConfig:
        """
        获取配置，如果不指定预设则返回默认配置

        Args:
            preset: 预设名称，None 则使用默认配置

        Returns:
            BookConfig 对象
        """
        if preset is None:
            return self._dict_to_config(self.DEFAULT_CONFIG)

        return self.load_preset(preset)

    def clear_cache(self):
        """清除配置缓存"""
        self._cached_configs.clear()


def test_config_manager():
    """测试配置管理器"""
    print("测试 ConfigManager...")

    # 从正确目录运行测试
    import os
    script_dir = Path(__file__).parent
    os.chdir(script_dir)

    manager = ConfigManager("configs")

    # 列出可用预设
    print("\n可用预设:")
    presets = manager.list_presets()
    for p in presets:
        print(f"  - {p['id']}: {p['name']} ({p['description']})")

    # 测试加载每个预设
    for p in presets:
        preset_id = p['id']
        print(f"\n加载预设 '{preset_id}':")
        try:
            config = manager.load_preset(preset_id)
            print(f"  名称: {config.name}")
            print(f"  描述: {config.description}")
            print(f"  章节模式数: {len(config.chapter_patterns)}")
            for pattern in config.get_patterns_by_priority():
                print(f"    [{pattern.priority}] {pattern.name}: {pattern.pattern[:50]}...")
        except Exception as e:
            print(f"  错误: {e}")

    print("\n测试完成!")


if __name__ == "__main__":
    test_config_manager()

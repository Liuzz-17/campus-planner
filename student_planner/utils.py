"""
student_planner/utils.py
=========================
核心数据层：数据模型定义、JSON 持久化、UI 样式工具。
设计思路：
1. 使用 @dataclass 明确定义每个实体，让类型本身成为文档。
2. 统一通过 JsonStore 类读写，所有页面共享同一数据文件，保证一致性。
3. 样式通过 CSS 字符串集中管理，便于统一调整橙色主题。
"""

from __future__ import annotations

import json
import os
import uuid
from dataclasses import asdict, dataclass, field, is_dataclass
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

import streamlit as st

# =============================================================================
# 0. 常量与配置
# =============================================================================

DATA_FILE = os.environ.get("STUDENT_PLANNER_DATA", "data/student_data.json")

# 橙色主题色阶 —— 从深到浅，用于进度条、标签、图表
ORANGE_900 = "#C2542A"   # 最深，用于强调文字
ORANGE_700 = "#E86A33"   # 主色，按钮/主进度
ORANGE_500 = "#FF9558"   # 辅色，次级进度
ORANGE_300 = "#FFB88A"   # 浅橙，背景/悬停
ORANGE_100 = "#FFE8D6"   # 极浅，卡片背景
CREAM = "#FFFBF7"        # 页面底色

STATUS_COLORS = {
    "已完成": "#4CAF50",
    "进行中": ORANGE_700,
    "待办": "#9E9E9E",
    "逾期": "#F44336",
    "暂停": "#757575",
}

PRIORITY_COLORS = {
    "紧急重要": "#F44336",
    "重要不紧急": ORANGE_700,
    "紧急不重要": "#FF9800",
    "不紧急不重要": "#9E9E9E",
}

# =============================================================================
# 1. 数据模型（实体定义）
# =============================================================================

@dataclass
class Chapter:
    """课程章节：原子学习单元，支持完成状态与笔记。"""
    id: str
    title: str
    completed: bool = False
    notes: str = ""


@dataclass
class Course:
    """课程：大学生核心学习单元，内含章节列表与总进度。"""
    id: str
    name: str
    code: str = ""
    instructor: str = ""
    color: str = ORANGE_700
    chapters: List[Chapter] = field(default_factory=list)
    created_at: str = ""

    @property
    def progress(self) -> float:
        if not self.chapters:
            return 0.0
        return sum(1 for c in self.chapters if c.completed) / len(self.chapters) * 100


@dataclass
class Milestone:
    """里程碑：考试、项目截止、竞赛报名等关键节点。"""
    id: str
    goal_id: str = ""
    title: str = ""
    deadline: str = ""
    status: str = "待完成"      # 待完成 / 进行中 / 已完成 / 逾期
    priority: str = "中"       # 高 / 中 / 低
    description: str = ""
    created_at: str = ""


@dataclass
class Goal:
    """目标：学期级或年度级大方向，如"通过六级"、"完成科研立项"。"""
    id: str
    title: str
    description: str = ""
    category: str = "学业"     # 学业 / 技能 / 竞赛 / 职业
    status: str = "进行中"      # 进行中 / 已完成 / 暂停
    progress: float = 0.0      # 0-100，由里程碑或任务自动计算也可手动维护
    target_date: str = ""
    created_at: str = ""


@dataclass
class Task:
    """任务：最小可执行单元，支持关联课程与优先级矩阵。"""
    id: str
    title: str
    category: str = "课程"      # 课程 / 项目 / 竞赛 / 日常
    priority: str = "重要不紧急" # 紧急重要 / 重要不紧急 / 紧急不重要 / 不紧急不重要
    status: str = "待办"        # 待办 / 进行中 / 已完成
    due_date: str = ""         # YYYY-MM-DD
    course_id: str = ""        # 关联课程
    milestone_id: str = ""     # 关联里程碑
    estimated_minutes: int = 25  # 预计耗时（番茄钟思维）
    created_at: str = ""
    completed_at: str = ""


@dataclass
class FocusSession:
    """专注记录：一次番茄钟或自由学习时段。"""
    id: str
    task_id: str = ""
    task_title: str = ""       # 冗余存储，避免联表查询
    start_time: str = ""       # ISO 格式
    end_time: str = ""
    duration_minutes: int = 0
    notes: str = ""


@dataclass
class HabitLog:
    """习惯打卡记录：某一天的完成情况。"""
    date: str                   # YYYY-MM-DD
    completed: bool = True
    count: int = 1


@dataclass
class Habit:
    """习惯：周期性重复行为，如"背单词 30min"、"leetcode 1 题"。"""
    id: str
    name: str
    frequency: str = "每日"     # 每日 / 每周
    target_count: int = 1       # 每周/每日目标次数
    color: str = ORANGE_500
    logs: List[HabitLog] = field(default_factory=list)
    created_at: str = ""

    def weekly_stats(self, week_start: str) -> dict:
        """返回某周的完成率。"""
        start = datetime.strptime(week_start, "%Y-%m-%d").date()
        logs_in_week = [
            log for log in self.logs
            if start <= datetime.strptime(log.date, "%Y-%m-%d").date() < start + timedelta(days=7)
        ]
        if self.frequency == "每日":
            target = 7
        else:
            target = self.target_count
        completed = sum(1 for log in logs_in_week if log.completed)
        return {"completed": completed, "target": target, "rate": completed / target * 100 if target else 0}


@dataclass
class DailyLog:
    """每日日志：一天的学习复盘与状态记录。"""
    date: str                   # YYYY-MM-DD
    mood: int = 3               # 1-5
    energy: int = 3             # 1-5
    notes: str = ""
    tasks_completed: int = 0
    focus_minutes: int = 0


@dataclass
class ReviewNote:
    """复习笔记：为备考整理的系统化笔记，支持标签与艾宾浩斯复习。"""
    id: str
    course_id: str = ""
    title: str = ""
    content: str = ""
    tags: List[str] = field(default_factory=list)
    created_at: str = ""
    last_reviewed: str = ""
    review_count: int = 0


@dataclass
class KnowledgeSnippet:
    """知识碎片：快速记录的公式、概念、金句，类似闪卡。"""
    id: str
    title: str = ""
    content: str = ""
    source: str = ""           # 书籍 / 论文 / 课程 / 讲座
    tags: List[str] = field(default_factory=list)
    created_at: str = ""
    mastery_level: int = 0     # 0-5


# =============================================================================
# 2. JSON 持久化层（统一读写）
# =============================================================================

class JsonStore:
    """
    单一 JSON 文件存储所有实体。
    文件结构：{"courses": [...], "tasks": [...], ...}
    所有操作自动同步到磁盘，保证断电安全。
    """

    _ENTITY_MAP = {
        "courses": Course,
        "milestones": Milestone,
        "goals": Goal,
        "tasks": Task,
        "focus_sessions": FocusSession,
        "habits": Habit,
        "daily_logs": DailyLog,
        "review_notes": ReviewNote,
        "knowledge_snippets": KnowledgeSnippet,
    }

    def __init__(self, filepath: str = DATA_FILE):
        self.filepath = filepath
        self._ensure_dir()
        self._data: Dict[str, List[Any]] = self._load()

    def _ensure_dir(self):
        os.makedirs(os.path.dirname(self.filepath), exist_ok=True)

    def _load(self) -> Dict[str, List[Any]]:
        if not os.path.exists(self.filepath):
            return {key: [] for key in self._ENTITY_MAP}
        with open(self.filepath, "r", encoding="utf-8") as f:
            raw = json.load(f)
        # 将原始 dict 反序列化为 dataclass 实例
        result: Dict[str, List[Any]] = {}
        for key, cls in self._ENTITY_MAP.items():
            items = raw.get(key, [])
            # 对嵌套 dataclass（如 Chapter / HabitLog）需要递归处理
            result[key] = [self._dict_to_dataclass(item, cls) for item in items]
        return result

    def _save(self):
        # 将 dataclass 序列化为 dict
        raw: Dict[str, List[dict]] = {}
        for key, items in self._data.items():
            raw[key] = [self._dataclass_to_dict(item) for item in items]
        with open(self.filepath, "w", encoding="utf-8") as f:
            json.dump(raw, f, ensure_ascii=False, indent=2)

    @staticmethod
    def _dataclass_to_dict(obj: Any) -> dict:
        """递归地将 dataclass 实例转换为可 JSON 序列化的 dict。"""
        if is_dataclass(obj):
            result = {}
            for k, v in asdict(obj).items():
                result[k] = JsonStore._dataclass_to_dict(v)
            return result
        elif isinstance(v := obj, list):
            return [JsonStore._dataclass_to_dict(i) for i in v]
        elif isinstance(v := obj, dict):
            return {k: JsonStore._dataclass_to_dict(v2) for k, v2 in v.items()}
        else:
            return obj  # type: ignore[return-value]

    @staticmethod
    def _dict_to_dataclass(data: dict, cls: type) -> Any:
        """递归地将 dict 转换为 dataclass 实例，支持嵌套 dataclass。"""
        import typing

        if not is_dataclass(cls):
            return data

        # 用 get_type_hints 解析实际类型（处理 from __future__ import annotations 的情况）
        try:
            type_hints = typing.get_type_hints(cls)
        except Exception:
            type_hints = {f.name: f.type for f in cls.__dataclass_fields__.values()}  # type: ignore[arg-type]

        kwargs = {}
        for k, v in data.items():
            if k not in type_hints:
                kwargs[k] = v
                continue

            ft = type_hints[k]

            # 获取泛型的 origin 和参数，兼容 Python 3.9+ 的 list[X] 和 typing.List[X]
            origin = typing.get_origin(ft)
            args = typing.get_args(ft)

            if origin is not None and isinstance(v, list):
                # List[Chapter], List[HabitLog] 等嵌套列表
                elem_type = args[0] if args else None
                if elem_type is not None and is_dataclass(elem_type):
                    kwargs[k] = [JsonStore._dict_to_dataclass(i, elem_type) for i in v]
                else:
                    kwargs[k] = v
            elif origin is not None and isinstance(v, dict):
                # Optional[SomeDataclass] 等情况
                inner_type = args[0] if args else None
                if inner_type is not None and is_dataclass(inner_type):
                    kwargs[k] = JsonStore._dict_to_dataclass(v, inner_type)
                else:
                    kwargs[k] = v
            elif is_dataclass(ft) and isinstance(v, dict):
                # 直接嵌套的 dataclass（非泛型）
                kwargs[k] = JsonStore._dict_to_dataclass(v, ft)
            else:
                kwargs[k] = v
        return cls(**kwargs)

    # ---- 公共 CRUD 接口 ----

    def all(self, entity: str) -> List[Any]:
        return list(self._data.get(entity, []))

    def get(self, entity: str, id: str) -> Optional[Any]:
        for item in self._data.get(entity, []):
            if getattr(item, "id", None) == id:
                return item
        return None

    def add(self, entity: str, item: Any) -> None:
        self._data.setdefault(entity, []).append(item)
        self._save()

    def update(self, entity: str, id: str, **kwargs) -> bool:
        for item in self._data.get(entity, []):
            if getattr(item, "id", None) == id:
                for k, v in kwargs.items():
                    if hasattr(item, k):
                        setattr(item, k, v)
                self._save()
                return True
        return False

    def delete(self, entity: str, id: str) -> bool:
        items = self._data.get(entity, [])
        for idx, item in enumerate(items):
            if getattr(item, "id", None) == id:
                items.pop(idx)
                self._save()
                return True
        return False

    def replace(self, entity: str, items: List[Any]) -> None:
        self._data[entity] = items
        self._save()

    def backup(self, backup_path: str) -> None:
        """导出完整数据备份。"""
        self._save()
        import shutil
        shutil.copy2(self.filepath, backup_path)


# =============================================================================
# 3. Streamlit UI 工具函数
# =============================================================================

def orange_css() -> str:
    """
    注入全局橙色主题 CSS。
    通过覆盖 Streamlit 原生类名实现按钮、进度条、输入框的主题色统一。
    注意：Streamlit 版本升级后类名可能变化，需按需微调。
    """
    return f"""
    <style>
    /* 全局字体与间距 */
    html, body, [class*="css"] {{
        font-family: "Helvetica Neue", "PingFang SC", "Microsoft YaHei", sans-serif;
    }}

    /* 页面标题 */
    h1 {{
        color: {ORANGE_900} !important;
        font-weight: 700 !important;
        letter-spacing: -0.5px;
    }}
    h2 {{
        color: {ORANGE_700} !important;
        font-weight: 600 !important;
        margin-top: 1rem !important;
    }}
    h3 {{
        color: {ORANGE_700} !important;
        font-weight: 500 !important;
    }}

    /* 按钮主色 */
    .stButton>button {{
        background-color: {ORANGE_700} !important;
        color: white !important;
        border-radius: 8px !important;
        border: none !important;
        font-weight: 500 !important;
        transition: all 0.2s ease !important;
    }}
    .stButton>button:hover {{
        background-color: {ORANGE_500} !important;
        transform: translateY(-1px);
        box-shadow: 0 4px 12px rgba(232,106,51,0.3) !important;
    }}
    .stButton>button:active {{
        background-color: {ORANGE_900} !important;
    }}

    /* 次要按钮（使用 HTML 渲染时） */
    .btn-secondary {{
        background-color: {ORANGE_100} !important;
        color: {ORANGE_900} !important;
        border: 1px solid {ORANGE_300} !important;
    }}
    .btn-secondary:hover {{
        background-color: {ORANGE_300} !important;
    }}

    /* 进度条自定义 */
    .stProgress > div > div > div > div {{
        background-color: {ORANGE_700} !important;
    }}

    /* 侧边栏美化 */
    [data-testid="stSidebar"] {{
        background-color: {CREAM} !important;
    }}
    [data-testid="stSidebar"] .css-1d391kg {{
        padding-top: 1rem;
    }}

    /* 卡片容器 */
    .card {{
        background-color: white;
        border-radius: 12px;
        padding: 1rem 1.25rem;
        border: 1px solid {ORANGE_100};
        box-shadow: 0 1px 3px rgba(232,106,51,0.06);
        margin-bottom: 0.75rem;
    }}
    .card-hover:hover {{
        box-shadow: 0 4px 12px rgba(232,106,51,0.12);
        border-color: {ORANGE_300};
    }}

    /* metric 美化 */
    [data-testid="stMetricValue"] {{
        color: {ORANGE_700} !important;
        font-weight: 700 !important;
    }}
    [data-testid="stMetricDelta"] > div {{
        color: #4CAF50 !important;
    }}

    /* 标签选中态 */
    .stTabs [aria-selected="true"] {{
        color: {ORANGE_700} !important;
        border-bottom-color: {ORANGE_700} !important;
    }}

    /* selectbox / multiselect 选中 */
    .stMultiSelect [data-baseweb="tag"] {{
        background-color: {ORANGE_100} !important;
        color: {ORANGE_900} !important;
    }}

    /* 表格表头 */
    .stDataFrame th {{
        background-color: {ORANGE_100} !important;
        color: {ORANGE_900} !important;
        font-weight: 600 !important;
    }}

    /* 滑块 */
    .stSlider [data-testid="stThumbValue"] {{
        color: {ORANGE_700} !important;
    }}
    .stSlider [role="slider"] {{
        background-color: {ORANGE_700} !important;
    }}

    /* 成功/信息/警告消息条 */
    .stSuccess {{
        background-color: #E8F5E9 !important;
        border-left-color: #4CAF50 !important;
    }}
    .stInfo {{
        background-color: {ORANGE_100} !important;
        border-left-color: {ORANGE_700} !important;
    }}
    .stWarning {{
        background-color: #FFF3E0 !important;
        border-left-color: {ORANGE_500} !important;
    }}

    /* 手机端优化 */
    @media (max-width: 768px) {{
        .main .block-container {{
            padding-left: 1rem !important;
            padding-right: 1rem !important;
        }}
        h1 {{
            font-size: 1.5rem !important;
        }}
        h2 {{
            font-size: 1.25rem !important;
        }}
        .card {{
            padding: 0.75rem !important;
        }}
    }}
    </style>
    """


def inject_css():
    """在每个页面开头调用，注入主题样式。"""
    st.markdown(orange_css(), unsafe_allow_html=True)


def now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


def today_str() -> str:
    return datetime.now().strftime("%Y-%m-%d")


def uid() -> str:
    return str(uuid.uuid4())[:8]


def progress_bar_html(label: str, percent: float, color: str = ORANGE_700, height: int = 12) -> str:
    """
    生成自定义进度条 HTML，用于在卡片中嵌入可视化进度。
    Streamlit 原生 st.progress 样式单一，此函数提供更美观的替代。
    """
    bar_color = color if percent < 100 else "#4CAF50"
    return f"""
    <div style="margin-bottom: 4px;">
        <div style="display: flex; justify-content: space-between; font-size: 0.85rem; color: #555; margin-bottom: 2px;">
            <span>{label}</span>
            <span style="font-weight: 600; color: {bar_color};">{percent:.1f}%</span>
        </div>
        <div style="width: 100%; background-color: {ORANGE_100}; border-radius: {height//2}px; height: {height}px;">
            <div style="width: {min(percent, 100)}%; background-color: {bar_color}; height: 100%; 
                        border-radius: {height//2}px; transition: width 0.5s ease;"></div>
        </div>
    </div>
    """


def status_badge(status: str) -> str:
    color = STATUS_COLORS.get(status, ORANGE_700)
    return f'<span style="display:inline-block; background:{color}15; color:{color}; padding:2px 8px; border-radius:12px; font-size:0.75rem; font-weight:500;">{status}</span>'


def priority_badge(priority: str) -> str:
    color = PRIORITY_COLORS.get(priority, ORANGE_700)
    return f'<span style="display:inline-block; background:{color}15; color:{color}; padding:2px 8px; border-radius:12px; font-size:0.75rem; font-weight:500;">{priority}</span>'


def init_store() -> JsonStore:
    """初始化数据存储；使用 Streamlit session_state 保证单例。"""
    if "store" not in st.session_state:
        st.session_state.store = JsonStore(DATA_FILE)
    return st.session_state.store

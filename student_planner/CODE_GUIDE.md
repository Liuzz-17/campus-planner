# 📖 代码导读：设计思路与学习指南

> 本导读帮助你理解代码结构、设计决策和 Streamlit 技巧，便于你在阅读源码中提升 Python 工程能力。

---

## 一、项目架构总览

```
┌─────────────────────────────────────────────────────────────┐
│                     表现层 (Streamlit UI)                    │
│  ├─ app.py              仪表盘总览（主页）                    │
│  ├─ pages/*.py          7 个功能页面（多页面路由）            │
│  └─ utils.py::orange_css()  注入橙色主题 CSS                │
├─────────────────────────────────────────────────────────────┤
│                     业务层 (交互逻辑)                         │
│  ├─ 各 pages 文件内的表单处理、状态变更                       │
│  └─ st.session_state  页面间状态共享                         │
├─────────────────────────────────────────────────────────────┤
│                     数据层 (模型 + 持久化)                    │
│  ├─ utils.py::@dataclass 实体定义                            │
│  └─ utils.py::JsonStore    统一 JSON 读写                    │
└─────────────────────────────────────────────────────────────┘
```

**为什么选择这种分层？**
- Streamlit 应用天然是“脚本式”执行，没有传统 MVC 框架的复杂路由。
- 将**数据模型**和**持久化**集中放在 `utils.py`，各页面只负责 UI 和交互，避免重复代码。
- 单文件存储 JSON 保证了**原子性**：所有修改一次性写盘，不会部分损坏。

---

## 二、数据模型设计（@dataclass）

### 2.1 核心设计原则

1. **不可变 ID**：每个实体都有 `id: str`（UUID 截断），作为全局唯一标识。
2. **扁平关联**：用 `course_id`、`task_id` 等字符串做外键，不嵌套对象，避免循环引用。
3. **计算属性**：如 `Course.progress`，运行时根据 `chapters` 计算，不冗余存储，保证一致性。

### 2.2 实体关系图

```
Course ──1:N──► Chapter
  │
  │(course_id)
  ▼
Task ──N:1──► Course
  │
  │(milestone_id)
  ▼
Milestone ──N:1──► Goal (goal_id)

FocusSession ──N:1──► Task (task_id, 冗余存储 task_title)

Habit ──1:N──► HabitLog

DailyLog ──独立（按 date 主键）

ReviewNote ──N:1──► Course (course_id)

KnowledgeSnippet ──独立
```

### 2.3 为什么用 @dataclass 而非 Pydantic？

- **简单够用**：本应用无需校验、序列化、ORM 映射等高级功能。
- **标准库**：`dataclasses` 是 Python 3.7+ 标准库，零依赖。
- **学习友好**：代码更贴近 Python 原生，适合理解面向对象设计。

> 若未来需要复杂校验，可平滑迁移到 Pydantic：字段定义几乎不变，只需加类型约束和 `BaseModel`。

---

## 三、JSON 持久化层（JsonStore）

### 3.1 设计思路

```python
class JsonStore:
    # _ENTITY_MAP: 将 JSON key 映射到 dataclass，实现自动反序列化
    # _data: 内存中的实体仓库，所有操作先改内存再一次性写盘
    # _save(): 把 dataclass → dict → JSON 文本
    # _load(): 把 JSON 文本 → dict → dataclass
```

### 3.2 核心技巧：递归序列化/反序列化

```python
# 难点：Chapter 和 HabitLog 是嵌套 dataclass，不能直接 json.dumps()
# 解法：手写 _dataclass_to_dict 和 _dict_to_dataclass，递归处理

@staticmethod
def _dataclass_to_dict(obj: Any) -> dict:
    if is_dataclass(obj):
        return {k: _dataclass_to_dict(v) for k, v in asdict(obj).items()}
    elif isinstance(obj, list):
        return [_dataclass_to_dict(i) for i in obj]
    else:
        return obj
```

### 3.3 单例模式（通过 session_state）

```python
def init_store() -> JsonStore:
    if "store" not in st.session_state:
        st.session_state.store = JsonStore(DATA_FILE)
    return st.session_state.store
```

**原因**：Streamlit 每交互一次就重新执行整个脚本。如果用全局变量 `store = JsonStore()`，每次都会新建实例并重新读盘，浪费 I/O。放在 `st.session_state` 里，第一次初始化后持续复用。

---

## 四、Streamlit 组件选择理由

### 4.1 布局组件

| 组件 | 使用场景 | 不选其他方案的理由 |
|------|----------|-------------------|
| `st.columns` | 仪表盘统计卡片、任务左右布局 | `st.beta_columns` 已弃用；不用 Grid 因为 Streamlit 原生不支持 |
| `st.tabs` | 课程列表/新增、四象限/列表/新增 | 比 `st.radio` + `if` 更节省垂直空间 |
| `st.expander` | 快速添加表单、隐藏高级操作 | 手机端减少首屏信息量 |
| `st.container` | 任务卡片包裹 | 语义化分组，配合 CSS 实现卡片样式 |
| `st.metric` | 仪表盘顶部 5 个核心数字 | 自带 delta 指示器，一行搞定 |

### 4.2 输入组件

| 组件 | 使用场景 | 技巧 |
|------|----------|------|
| `st.form` | 新增课程/任务/笔记 | 避免每输入一个字段就触发 rerun |
| `st.data_editor` | 本应用未使用（简化设计） | 若需要批量编辑表格，可替换 `st.table` |
| `st.checkbox` | 章节完成状态切换 | 直接绑定 `chapter.completed` |
| `st.select_slider` | 四象限优先级选择 | 比 `st.radio` 更有“滑动”直觉 |

### 4.3 为什么用 `st.markdown(..., unsafe_allow_html=True)` 做卡片？

Streamlit 原生没有“卡片”组件。用 HTML + CSS 注入是最轻量的方案：
- 比自定义 Streamlit Component（需写 React）轻 100 倍
- 比 `st.container` + 反复调用原生组件更可控（间距、边框、阴影）
- 代价：CSS 类名可能随 Streamlit 版本变化（已在 README 中说明应对方法）

---

## 五、橙色主题实现原理

### 5.1 两层着色

1. **config.toml 层**：设置 Streamlit 原生组件的主题色（按钮、滑块、进度条）。
   ```toml
   [theme]
   primaryColor = "#E86A33"
   backgroundColor = "#FFFBF7"
   ```

2. **CSS 注入层**：通过 `st.markdown("<style>...</style>", unsafe_allow_html=True)` 覆盖细粒度样式（卡片、badge、metric、sidebar）。

### 5.2 响应式断点

```css
@media (max-width: 768px) {
    .main .block-container { padding-left: 1rem; padding-right: 1rem; }
    h1 { font-size: 1.5rem !important; }
}
```

Streamlit 页面容器 `.main .block-container` 是根内容区，收窄 padding 后手机端更紧凑。

---

## 六、关键交互流程的实现细节

### 6.1 课程章节进度条

**用户旅程**：新增《高等数学》→ 导入 10 章 → 勾选第 1 章完成 → 进度自动变 10%

**代码实现**（`pages/1_📚_课程.py`）:
```python
for ch in c.chapters:
    cb_key = f"ch_{c.id}_{ch.id}"
    new_val = st.checkbox(ch.title, value=ch.completed, key=cb_key)
    if new_val != ch.completed:
        ch.completed = new_val
        store.replace("courses", [cc if cc.id != c.id else c for cc in courses])
        st.rerun()
```

**注意**：Streamlit checkbox 会触发 rerun，所以修改后要立刻 `store.replace` + `st.rerun()` 才能看到进度条更新。

### 6.2 番茄钟计时器

**用户旅程**：选择任务 → 点击开始 → 大数字实时跳动 → 点击结束 → 自动保存专注记录

**代码实现**（`pages/4_⏱️_专注计时.py`）:
```python
if st.session_state.focus_running:
    elapsed = int((datetime.now() - st.session_state.focus_start).total_seconds())
    time.sleep(1)
    st.rerun()  # 每秒自刷新，更新计时器显示
```

**设计取舍**：Streamlit 不是实时应用框架，`time.sleep(1) + st.rerun()` 是妥协方案。精度约 1 秒，足够番茄钟场景。

### 6.3 四象限任务矩阵

**代码实现**（`pages/2_📝_任务.py`）:
```python
q1, q2 = st.columns(2)
q3, q4 = st.columns(2)
show_quadrant(q1, "🔴 紧急重要", "#F44336", [...])
show_quadrant(q2, "🟠 重要不紧急", ORANGE_700, [...])
```

**技巧**：四象限按“紧急重要 → 重要不紧急 → 紧急不重要 → 不紧急不重要”排列，符合视觉阅读习惯（左上最重要）。

---

## 七、从本代码可以学到什么

1. **dataclass + 手动序列化**：理解 Python 数据类与 JSON 的边界，何时需要递归转换。
2. **单例与状态管理**：Streamlit 的 session_state 是函数式 UI 中的“全局状态”解法。
3. **CSS-in-Python**：没有前端构建工具时，如何用最小成本实现主题化。
4. **防御性编程**：`replace` 而非 `update` 嵌套对象，避免引用共享导致的脏数据。
5. **渐进增强**：plotly 图表在无法安装时自动降级为表格，保证核心功能可用。

---

## 八、如果要扩展，建议方向

| 方向 | 改动点 | 难度 |
|------|--------|------|
| 艾宾浩斯复习提醒 | ReviewNote 增加 review_dates 列表，每日检查 | ⭐⭐ |
| 导出 PDF 学习报告 | 用 `fpdf` 或 `weasyprint` 将报告页打印为 PDF | ⭐⭐⭐ |
| 多用户隔离 | JsonStore 构造函数增加 `user_id` 参数，文件名带上用户 | ⭐ |
| 与 Notion/Obsidian 同步 | 在 JsonStore._save() 后调用 Webhook API | ⭐⭐⭐⭐ |
| 语音输入任务 | 用 `speech_recognition` 库 + st.audio_input | ⭐⭐⭐ |

---

> 祝你阅读愉快，代码即良师。

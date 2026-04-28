"""
app.py
======
主入口页面：学习仪表盘（Dashboard）。
用户打开应用首先看到当日概览、紧急任务、课程进度摘要，
支持快速打卡与专注启动，适合手机端一屏掌握全局。
"""

import streamlit as st
from datetime import datetime, timedelta

from utils import (
    inject_css,
    init_store,
    today_str,
    now_iso,
    uid,
    progress_bar_html,
    status_badge,
    priority_badge,
    ORANGE_700,
    ORANGE_500,
    ORANGE_100,
    CREAM,
    Course,
    Chapter,
    Task,
    Habit,
    HabitLog,
    Milestone,
    Goal,
    FocusSession,
    DailyLog,
)

# ---- 页面配置 ----
st.set_page_config(
    page_title="大学学习规划",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="collapsed",  # 手机端更友好
)
inject_css()

store = init_store()
today = today_str()

# ---- 侧边栏导航与快速操作 ----
with st.sidebar:
    st.markdown(f"""
    <div style="text-align:center; margin-bottom:1.5rem;">
        <div style="font-size:2.5rem; margin-bottom:0.3rem;">🎓</div>
        <div style="font-weight:700; font-size:1.1rem; color:{ORANGE_700};">大学学习规划</div>
        <div style="font-size:0.8rem; color:#888;">本地 · 离线 · 安全</div>
    </div>
    """, unsafe_allow_html=True)

    st.divider()
    st.markdown("**快速导航**")
    st.page_link("app.py", label="📊 仪表盘", icon="📊")
    st.page_link("pages/1_📚_课程.py", label="📚 课程管理", icon="📚")
    st.page_link("pages/2_📝_任务.py", label="📝 任务清单", icon="📝")
    st.page_link("pages/3_🎯_目标与里程碑.py", label="🎯 目标里程碑", icon="🎯")
    st.page_link("pages/4_⏱️_专注计时.py", label="⏱️ 专注计时", icon="⏱️")
    st.page_link("pages/5_🔥_习惯打卡.py", label="🔥 习惯打卡", icon="🔥")
    st.page_link("pages/6_🧠_知识库.py", label="🧠 知识库", icon="🧠")
    st.page_link("pages/7_📈_学习报告.py", label="📈 学习报告", icon="📈")

    st.divider()
    st.markdown("**今日状态**")
    # 今日日志快速录入
    logs = store.all("daily_logs")
    today_log = next((l for l in logs if l.date == today), None)
    if today_log:
        st.write(f" mood: {'😊'*today_log.mood}")
        st.write(f" energy: {'⚡'*today_log.energy}")
    else:
        st.caption("尚未记录今日日志")

# ---- 仪表盘主体 ----
st.title("📊 学习仪表盘")
st.caption(f"今天是 **{today}**，保持节奏，稳步前进。")

# 统计行
col1, col2, col3, col4, col5 = st.columns(5)

all_tasks = store.all("tasks")
todo_tasks = [t for t in all_tasks if t.status in ("待办", "进行中")]
done_today = [t for t in all_tasks if t.completed_at and t.completed_at.startswith(today)]

all_courses = store.all("courses")
courses_in_progress = [c for c in all_courses if c.progress < 100]

all_sessions = store.all("focus_sessions")
today_focus = [s for s in all_sessions if s.start_time.startswith(today)]
total_focus_min = sum(s.duration_minutes for s in today_focus)

all_habits = store.all("habits")
habits_today = sum(
    1 for h in all_habits
    for log in h.logs
    if log.date == today and log.completed
)

milestones = store.all("milestones")
upcoming_ms = [m for m in milestones if m.status == "待完成" and m.deadline >= today]
upcoming_ms.sort(key=lambda x: x.deadline)

with col1:
    st.metric("待办任务", len(todo_tasks), delta=f"{len(done_today)} 已完成")
with col2:
    st.metric("今日专注", f"{total_focus_min} min", delta=None)
with col3:
    st.metric("课程进度中", len(courses_in_progress), delta=None)
with col4:
    st.metric("习惯打卡", habits_today, delta=None)
with col5:
    urgent_ms = len([m for m in upcoming_ms if m.deadline <= (datetime.now()+timedelta(days=3)).strftime("%Y-%m-%d")])
    st.metric("临近里程碑", urgent_ms, delta=None)

st.divider()

# ---- 今日紧急区（手机端优先显示） ----
left, right = st.columns([1, 1])

with left:
    st.subheader("🚨 今日优先")
    urgent_tasks = [t for t in todo_tasks if t.priority in ("紧急重要", "重要不紧急")]
    urgent_tasks.sort(key=lambda x: (0 if x.priority == "紧急重要" else 1, x.due_date or "9999-12-31"))

    if not urgent_tasks:
        st.info("暂无高优先级任务，去添加一些吧！")
    else:
        for t in urgent_tasks[:5]:
            course_name = ""
            if t.course_id:
                c = store.get("courses", t.course_id)
                course_name = f" [{c.name}]" if c else ""
            with st.container():
                cols = st.columns([0.7, 0.15, 0.15])
                with cols[0]:
                    st.markdown(f"""
                    <div class="card">
                        <div style="font-weight:600; color:#333;">{t.title}{course_name}</div>
                        <div style="margin-top:4px;">{priority_badge(t.priority)} {status_badge(t.status)} <span style="color:#888; font-size:0.8rem;">截止: {t.due_date or '无'}</span></div>
                    </div>
                    """, unsafe_allow_html=True)
                with cols[1]:
                    if st.button("开始", key=f"start_{t.id}"):
                        store.update("tasks", t.id, status="进行中")
                        st.rerun()
                with cols[2]:
                    if st.button("完成", key=f"done_{t.id}"):
                        store.update("tasks", t.id, status="已完成", completed_at=now_iso())
                        # 同步更新每日日志的完成任务数
                        logs = store.all("daily_logs")
                        log = next((l for l in logs if l.date == today), None)
                        if log:
                            store.update("daily_logs", log.date, tasks_completed=log.tasks_completed+1)
                        st.rerun()

    # 快速添加任务
    with st.expander("➕ 快速添加任务"):
        with st.form("quick_task"):
            qt_title = st.text_input("任务名称", placeholder="例如：完成高数作业第3章")
            qt_priority = st.select_slider("优先级", options=["不紧急不重要", "紧急不重要", "重要不紧急", "紧急重要"], value="重要不紧急")
            qt_due = st.date_input("截止日期", datetime.now())
            qt_submitted = st.form_submit_button("添加")
        if qt_submitted and qt_title:
            store.add("tasks", Task(
                id=uid(), title=qt_title, priority=qt_priority, due_date=qt_due.strftime("%Y-%m-%d"),
                created_at=now_iso()
            ))
            st.success("任务已添加！")
            st.rerun()

with right:
    st.subheader("📅 临近里程碑")
    if not upcoming_ms[:5]:
        st.info("暂无临近里程碑")
    else:
        for m in upcoming_ms[:5]:
            delta_days = (datetime.strptime(m.deadline, "%Y-%m-%d").date() - datetime.now().date()).days
            urgency = "🔥" if delta_days <= 3 else "⏳" if delta_days <= 7 else "📌"
            st.markdown(f"""
            <div class="card">
                <div style="display:flex; justify-content:space-between; align-items:center;">
                    <span style="font-weight:600;">{urgency} {m.title}</span>
                    <span style="font-size:0.8rem; color:#888;">{m.deadline}（{delta_days}天后）</span>
                </div>
                <div style="margin-top:4px;">{priority_badge(m.priority)} {status_badge(m.status)}</div>
            </div>
            """, unsafe_allow_html=True)

    st.divider()
    st.subheader("📚 课程进度快照")
    for c in all_courses[:4]:
        st.markdown(progress_bar_html(c.name, c.progress, c.color), unsafe_allow_html=True)

st.divider()

# ---- 底部快速操作（手机端友好） ----
st.subheader("⚡ 快速操作")
quick_cols = st.columns(4)
with quick_cols[0]:
    if st.button("📝 记录日志", use_container_width=True):
        st.switch_page("pages/6_🧠_知识库.py")
with quick_cols[1]:
    if st.button("⏱️ 开始专注", use_container_width=True):
        st.switch_page("pages/4_⏱️_专注计时.py")
with quick_cols[2]:
    if st.button("🔥 打卡习惯", use_container_width=True):
        st.switch_page("pages/5_🔥_习惯打卡.py")
with quick_cols[3]:
    if st.button("📚 查看课程", use_container_width=True):
        st.switch_page("pages/1_📚_课程.py")

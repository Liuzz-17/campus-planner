"""
pages/4_⏱️_专注计时.py
=====================
专注计时器：番茄钟 + 自由计时模式。
记录每次专注时段，关联任务，支持暂停与手动结束。
手机端：大按钮、数字时钟风格显示。
"""

import streamlit as st
import time
from datetime import datetime

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils import (
    inject_css, init_store, uid, now_iso, today_str,
    ORANGE_700, ORANGE_500, ORANGE_100, CREAM,
    FocusSession
)

st.set_page_config(page_title="专注计时", page_icon="⏱️", layout="centered")
inject_css()

store = init_store()

st.title("⏱️ 专注计时")
st.caption("番茄工作法：25分钟专注 + 5分钟休息。选择任务，开始深度工作。")

# 初始化计时器状态
if "focus_running" not in st.session_state:
    st.session_state.focus_running = False
if "focus_start" not in st.session_state:
    st.session_state.focus_start = None
if "focus_mode" not in st.session_state:
    st.session_state.focus_mode = "pomodoro"  # pomodoro | free
if "focus_task_id" not in st.session_state:
    st.session_state.focus_task_id = ""
if "focus_task_title" not in st.session_state:
    st.session_state.focus_task_title = ""

# 任务选择
all_tasks = [t for t in store.all("tasks") if t.status in ("待办", "进行中")]
task_options = [("", "不关联任务")] + [(t.id, t.title) for t in all_tasks]
cols = st.columns([0.7, 0.3])
with cols[0]:
    selected_idx = st.selectbox(
        "关联任务",
        range(len(task_options)),
        format_func=lambda i: task_options[i][1],
        index=0,
    )
    selected_task_id = task_options[selected_idx][0]
    selected_task_title = task_options[selected_idx][1]
with cols[1]:
    mode = st.selectbox("模式", ["番茄钟 (25min)", "自由计时"])
    mode_key = "pomodoro" if "番茄" in mode else "free"

st.divider()

# 计时器显示区
timer_container = st.container()

# 控制按钮
btn_cols = st.columns(3)

with btn_cols[0]:
    if not st.session_state.focus_running:
        if st.button("▶️ 开始专注", use_container_width=True, type="primary"):
            st.session_state.focus_running = True
            st.session_state.focus_start = datetime.now()
            st.session_state.focus_mode = mode_key
            st.session_state.focus_task_id = selected_task_id
            st.session_state.focus_task_title = selected_task_title
            st.rerun()
    else:
        st.button("▶️ 已开始", use_container_width=True, disabled=True)

with btn_cols[1]:
    if st.session_state.focus_running:
        if st.button("⏹️ 结束", use_container_width=True):
            start = st.session_state.focus_start
            end = datetime.now()
            duration = int((end - start).total_seconds() / 60)
            if duration < 1:
                duration = 1
            store.add("focus_sessions", FocusSession(
                id=uid(),
                task_id=st.session_state.focus_task_id,
                task_title=st.session_state.focus_task_title,
                start_time=start.isoformat(timespec="seconds"),
                end_time=end.isoformat(timespec="seconds"),
                duration_minutes=duration,
            ))
            # 自动更新每日日志
            logs = store.all("daily_logs")
            log = next((l for l in logs if l.date == today_str()), None)
            if log:
                store.update("daily_logs", log.date, focus_minutes=log.focus_minutes + duration)
            else:
                from utils import DailyLog
                store.add("daily_logs", DailyLog(date=today_str(), focus_minutes=duration))
            st.session_state.focus_running = False
            st.session_state.focus_start = None
            st.success(f"专注结束！共 {duration} 分钟，已保存记录。")
            st.rerun()
    else:
        st.button("⏹️ 结束", use_container_width=True, disabled=True)

with btn_cols[2]:
    if st.session_state.focus_running:
        if st.button("❌ 放弃", use_container_width=True):
            st.session_state.focus_running = False
            st.session_state.focus_start = None
            st.rerun()
    else:
        st.button("❌ 放弃", use_container_width=True, disabled=True)

# 大计时器显示
with timer_container:
    if st.session_state.focus_running and st.session_state.focus_start:
        elapsed = int((datetime.now() - st.session_state.focus_start).total_seconds())
        mins, secs = divmod(elapsed, 60)
        timer_text = f"{mins:02d}:{secs:02d}"
        st.markdown(f"""
        <div style="text-align:center; margin: 2rem 0;">
            <div style="font-size: 4rem; font-weight: 700; color: {ORANGE_700}; letter-spacing: 4px; font-variant-numeric: tabular-nums;">
                {timer_text}
            </div>
            <div style="color: #888; margin-top: 0.5rem;">
                {"🍅 番茄钟进行中..." if st.session_state.focus_mode == "pomodoro" else "⏱️ 自由计时中..."}
            </div>
            <div style="color: #aaa; font-size: 0.85rem; margin-top: 0.3rem;">
                任务: {st.session_state.focus_task_title or "自由学习"}
            </div>
        </div>
        <hr>
        """, unsafe_allow_html=True)
    else:
        st.markdown(f"""
        <div style="text-align:center; margin: 2rem 0;">
            <div style="font-size: 4rem; font-weight: 700; color: #ddd; letter-spacing: 4px;">
                00:00
            </div>
            <div style="color: #aaa; margin-top: 0.5rem;">
                准备就绪，点击开始专注
            </div>
        </div>
        <hr>
        """, unsafe_allow_html=True)

# ---- 自动刷新（仅计时中） ----
if st.session_state.focus_running:
    time.sleep(1)
    st.rerun()

# ---- 历史记录 ----
st.subheader("📜 今日专注记录")
sessions = store.all("focus_sessions")
today_sessions = [s for s in sessions if s.start_time.startswith(today_str())]
if not today_sessions:
    st.info("今天还没有专注记录，开始你的第一个番茄钟吧！")
else:
    total = sum(s.duration_minutes for s in today_sessions)
    st.write(f"今日累计专注: **{total} 分钟** | 次数: {len(today_sessions)}")
    for s in today_sessions:
        st.markdown(f"""
        <div class="card" style="padding: 0.6rem 1rem; margin-bottom: 0.4rem;">
            <div style="display:flex; justify-content:space-between;">
                <span style="font-weight:500;">🍅 {s.task_title or "自由学习"}</span>
                <span style="color: {ORANGE_700}; font-weight:600;">{s.duration_minutes} min</span>
            </div>
            <div style="font-size:0.8rem; color:#888;">{s.start_time[11:16]} - {s.end_time[11:16] if s.end_time else '进行中'}</div>
        </div>
        """, unsafe_allow_html=True)
        if st.button("删除", key=f"del_sess_{s.id}"):
            store.delete("focus_sessions", s.id)
            st.rerun()

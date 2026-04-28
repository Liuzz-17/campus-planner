"""
pages/5_🔥_习惯打卡.py
=====================
习惯追踪：每日/每周习惯打卡，周视图热力条，支持补签。
手机端优化：大按钮一键打卡，上下滑动查看所有习惯。
"""

import streamlit as st
from datetime import datetime, timedelta

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils import (
    inject_css, init_store, uid, today_str, now_iso,
    ORANGE_700, ORANGE_500, ORANGE_300, ORANGE_100,
    Habit, HabitLog
)

st.set_page_config(page_title="习惯打卡", page_icon="🔥", layout="wide")
inject_css()

store = init_store()
today = today_str()

st.title("🔥 习惯打卡")
st.caption("微小的习惯，日积月累，终成巨变。")

# ---- 新增习惯 ----
with st.expander("➕ 新增习惯"):
    with st.form("add_habit"):
        col1, col2 = st.columns(2)
        with col1:
            h_name = st.text_input("习惯名称 *", placeholder="例如：背英语单词 30min")
            h_freq = st.selectbox("频率", ["每日", "每周"])
        with col2:
            h_target = st.number_input("目标次数", min_value=1, max_value=20, value=1)
            h_color = st.color_picker("标识色", ORANGE_500)
        if st.form_submit_button("✅ 保存") and h_name:
            store.add("habits", Habit(
                id=uid(), name=h_name, frequency=h_freq, target_count=int(h_target),
                color=h_color, created_at=now_iso()
            ))
            st.success("习惯已添加！")
            st.rerun()

# ---- 习惯列表与打卡 ----
habits = store.all("habits")
if not habits:
    st.info("暂无习惯，点击上方添加。建议从 1-3 个核心习惯开始。")
else:
    st.subheader(f"📅 今日打卡 ({today})")
    for h in habits:
        today_log = next((log for log in h.logs if log.date == today), None)
        is_done = today_log is not None and today_log.completed

        with st.container():
            cols = st.columns([0.6, 0.25, 0.15])
            with cols[0]:
                status_icon = "✅" if is_done else "⬜"
                status_text = "已完成" if is_done else "待打卡"
                st.markdown(f"""
                <div class="card" style="border-left: 4px solid {h.color};">
                    <div style="font-weight:700; font-size:1.05rem;">{status_icon} {h.name}</div>
                    <div style="font-size:0.8rem; color:#888; margin-top:2px;">
                        {h.frequency} · 目标 {h.target_count} 次 · <span style="color:{h.color}; font-weight:600;">{status_text}</span>
                    </div>
                </div>
                """, unsafe_allow_html=True)
            with cols[1]:
                # 周统计
                week_start = (datetime.strptime(today, "%Y-%m-%d").date() - timedelta(days=datetime.strptime(today, "%Y-%m-%d").weekday())).strftime("%Y-%m-%d")
                stats = h.weekly_stats(week_start)
                st.markdown(f"""
                <div style="font-size:0.8rem; color:#666; text-align:center;">
                    本周完成<br><span style="font-size:1.1rem; font-weight:700; color:{ORANGE_700};">{stats['completed']}/{stats['target']}</span>
                </div>
                """, unsafe_allow_html=True)
                # 本周热力条
                week_days = [(datetime.strptime(week_start, "%Y-%m-%d") + timedelta(days=i)).strftime("%Y-%m-%d") for i in range(7)]
                day_labels = ["一", "二", "三", "四", "五", "六", "日"]
                bars = []
                for i, d in enumerate(week_days):
                    log = next((log for log in h.logs if log.date == d), None)
                    done = log is not None and log.completed
                    color = h.color if done else "#E8E8E8"
                    bars.append(f'<div title="{d}" style="width:14%; height:20px; background:{color}; border-radius:4px; margin-right:2px; display:inline-block;"></div>')
                st.markdown(f'<div style="">{''.join(bars)}</div>', unsafe_allow_html=True)
                st.markdown(f'<div style="font-size:0.7rem; color:#aaa; display:flex; justify-content:space-between;"><span>一</span><span>二</span><span>三</span><span>四</span><span>五</span><span>六</span><span>日</span></div>', unsafe_allow_html=True)
            with cols[2]:
                if not is_done:
                    if st.button(f"🔥 打卡", key=f"habit_{h.id}", use_container_width=True):
                        h.logs.append(HabitLog(date=today, completed=True))
                        store.replace("habits", habits)
                        st.rerun()
                else:
                    if st.button(f"↩️ 撤销", key=f"undo_{h.id}", use_container_width=True):
                        h.logs = [log for log in h.logs if log.date != today]
                        store.replace("habits", habits)
                        st.rerun()
                if st.button("🗑️", key=f"del_habit_{h.id}", use_container_width=True):
                    store.delete("habits", h.id)
                    st.rerun()

    st.divider()
    st.subheader("📊 习惯统计")
    total_habits = len(habits)
    done_today = sum(1 for h in habits if any(log.date == today and log.completed for log in h.logs))
    c1, c2, c3 = st.columns(3)
    c1.metric("总习惯数", total_habits)
    c2.metric("今日完成", done_today)
    c3.metric("完成率", f"{done_today/total_habits*100:.0f}%" if total_habits else "0%")

"""
pages/7_📈_学习报告.py
=====================
数据可视化仪表盘：学习时长趋势、任务完成率、课程进度分布、习惯热力图。
使用 plotly 交互式图表，支持缩放与悬停查看详情。
"""

import streamlit as st
from datetime import datetime, timedelta
import pandas as pd

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils import (
    inject_css, init_store, today_str,
    ORANGE_700, ORANGE_500, ORANGE_300, ORANGE_100,
)

st.set_page_config(page_title="学习报告", page_icon="📈", layout="wide")
inject_css()

store = init_store()

st.title("📈 学习报告")
st.caption("用数据回顾你的成长轨迹，发现节奏，持续优化。")

# 准备数据
tasks = store.all("tasks")
courses = store.all("courses")
sessions = store.all("focus_sessions")
habits = store.all("habits")
logs = store.all("daily_logs")

# ---- 1. 概览指标 ----
st.subheader("📊 核心指标")
c1, c2, c3, c4 = st.columns(4)
with c1:
    total_tasks = len(tasks)
    done_tasks = len([t for t in tasks if t.status == "已完成"])
    st.metric("任务完成率", f"{done_tasks/total_tasks*100:.0f}%" if total_tasks else "0%", delta=f"{done_tasks}/{total_tasks}")
with c2:
    total_focus = sum(s.duration_minutes for s in sessions)
    st.metric("累计专注", f"{total_focus} min", delta=f"≈ {total_focus//60}h")
with c3:
    avg_course = sum(c.progress for c in courses) / len(courses) if courses else 0
    st.metric("平均课程进度", f"{avg_course:.1f}%")
with c4:
    total_habit_logs = sum(len(h.logs) for h in habits)
    st.metric("习惯打卡数", total_habit_logs)

st.divider()

# 图表需要 plotly
try:
    import plotly.express as px
    import plotly.graph_objects as go
    from plotly.subplots import make_subplots
    HAS_PLOTLY = True
except ImportError:
    HAS_PLOTLY = False
    st.warning("plotly 未安装，图表将以表格形式展示。请运行: pip install plotly")

if HAS_PLOTLY:
    # ---- 2. 专注时长趋势 ----
    st.subheader("⏱️ 专注时长趋势（最近14天）")
    date_range = [(datetime.strptime(today_str(), "%Y-%m-%d").date() - timedelta(days=i)).strftime("%Y-%m-%d") for i in range(13, -1, -1)]
    focus_data = []
    for d in date_range:
        minutes = sum(s.duration_minutes for s in sessions if s.start_time.startswith(d))
        focus_data.append({"date": d, "minutes": minutes})
    df_focus = pd.DataFrame(focus_data)
    fig1 = px.bar(df_focus, x="date", y="minutes", color_discrete_sequence=[ORANGE_700],
                  labels={"date": "日期", "minutes": "专注时长(分钟)"}, text="minutes")
    fig1.update_traces(textposition="outside")
    fig1.update_layout(height=350, margin=dict(l=20, r=20, t=40, b=20))
    st.plotly_chart(fig1, use_container_width=True)

    # ---- 3. 任务四象限分布 ----
    st.subheader("📝 任务优先级分布")
    priority_counts = {}
    for p in ["紧急重要", "重要不紧急", "紧急不重要", "不紧急不重要"]:
        priority_counts[p] = len([t for t in tasks if t.priority == p])
    df_prio = pd.DataFrame(list(priority_counts.items()), columns=["优先级", "数量"])
    colors = ["#F44336", ORANGE_700, "#FF9800", "#9E9E9E"]
    fig2 = px.pie(df_prio, names="优先级", values="数量", color_discrete_sequence=colors,
                  hole=0.4)
    fig2.update_layout(height=350, showlegend=True, margin=dict(l=20, r=20, t=40, b=20))
    st.plotly_chart(fig2, use_container_width=True)

    # ---- 4. 课程进度对比 ----
    st.subheader("📚 课程进度对比")
    if courses:
        df_course = pd.DataFrame([
            {"课程": c.name, "进度": c.progress, "已完成": sum(1 for ch in c.chapters if ch.completed), "总章节": len(c.chapters)}
            for c in courses
        ])
        fig3 = px.bar(df_course, x="课程", y="进度", color="进度", color_continuous_scale=[ORANGE_100, ORANGE_300, ORANGE_500, ORANGE_700],
                      text="进度", hover_data=["已完成", "总章节"])
        fig3.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
        fig3.update_layout(height=350, coloraxis_showscale=False, margin=dict(l=20, r=20, t=40, b=20))
        st.plotly_chart(fig3, use_container_width=True)
    else:
        st.info("暂无课程数据")

    # ---- 5. 习惯打卡热力图 ----
    st.subheader("🔥 习惯打卡热力图（最近4周）")
    if habits:
        habit_names = [h.name for h in habits]
        # 生成最近28天的日期
        dates = [(datetime.strptime(today_str(), "%Y-%m-%d").date() - timedelta(days=i)).strftime("%Y-%m-%d") for i in range(27, -1, -1)]
        heat_data = []
        for d in dates:
            row = {"date": d}
            for h in habits:
                log = next((log for log in h.logs if log.date == d), None)
                row[h.name] = 1 if log and log.completed else 0
            heat_data.append(row)
        df_heat = pd.DataFrame(heat_data)
        # 转置以便 habits 为 y 轴
        heat_matrix = df_heat.set_index("date").T
        fig4 = px.imshow(heat_matrix, color_continuous_scale=["#F5F5F5", ORANGE_700],
                         aspect="auto", labels=dict(x="日期", y="习惯", color="完成"))
        fig4.update_layout(height=300, margin=dict(l=20, r=20, t=20, b=20))
        st.plotly_chart(fig4, use_container_width=True)
    else:
        st.info("暂无习惯数据")

    # ---- 6. 精力与心情趋势 ----
    st.subheader("🧠 精力与心情趋势")
    if logs:
        df_logs = pd.DataFrame([
            {"date": l.date, "mood": l.mood, "energy": l.energy}
            for l in sorted(logs, key=lambda x: x.date)
        ])
        fig5 = go.Figure()
        fig5.add_trace(go.Scatter(x=df_logs["date"], y=df_logs["mood"], mode="lines+markers",
                                   name="心情", line=dict(color=ORANGE_700)))
        fig5.add_trace(go.Scatter(x=df_logs["date"], y=df_logs["energy"], mode="lines+markers",
                                   name="精力", line=dict(color=ORANGE_300), marker=dict(color=ORANGE_500)))
        fig5.update_layout(height=350, yaxis=dict(range=[0.5, 5.5], dtick=1),
                           margin=dict(l=20, r=20, t=40, b=20), legend=dict(orientation="h", yanchor="bottom", y=1.02))
        st.plotly_chart(fig5, use_container_width=True)
    else:
        st.info("暂无日志数据")

else:
    # 无 plotly 时的降级显示
    st.subheader("专注记录（最近7天）")
    for s in sorted(sessions, key=lambda x: x.start_time, reverse=True)[:10]:
        st.write(f"{s.start_time[:10]} - {s.task_title or '自由'}: {s.duration_minutes}min")

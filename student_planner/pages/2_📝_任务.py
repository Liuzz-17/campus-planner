"""
pages/2_📝_任务.py
=================
任务清单：完整的任务 CRUD，支持优先级矩阵视图（四象限）。
手机端优化：任务卡片纵向排列，按钮放大，支持快速状态切换。
"""

import streamlit as st
from datetime import datetime

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils import (
    inject_css, init_store, uid, today_str, now_iso,
    status_badge, priority_badge, ORANGE_700, ORANGE_500, ORANGE_100,
    Task
)

st.set_page_config(page_title="任务清单", page_icon="📝", layout="wide")
inject_css()

store = init_store()

st.title("📝 任务清单")
st.caption("用四象限法则管理你的待办，支持关联课程与里程碑。")

tab_matrix, tab_list, tab_add = st.tabs(["📊 四象限", "📋 列表视图", "➕ 新增任务"])

all_tasks = store.all("tasks")

# ---- 新增任务 ----
with tab_add:
    with st.form("add_task"):
        col1, col2 = st.columns(2)
        with col1:
            title = st.text_input("任务名称 *", placeholder="例如：完成实验报告")
            category = st.selectbox("类别", ["课程", "项目", "竞赛", "日常"])
        with col2:
            priority = st.select_slider(
                "优先级（四象限）",
                options=["不紧急不重要", "紧急不重要", "重要不紧急", "紧急重要"],
                value="重要不紧急",
            )
            due_date = st.date_input("截止日期", value=datetime.now())

        courses = store.all("courses")
        course_options = ["不关联"] + [c.name for c in courses]
        selected_course = st.selectbox("关联课程（可选）", course_options)
        course_id = next((c.id for c in courses if c.name == selected_course), "")

        est_min = st.slider("预计耗时（分钟）", 5, 180, 25, 5)
        notes = st.text_area("备注")
        submitted = st.form_submit_button("✅ 添加任务")

    if submitted:
        if not title:
            st.error("任务名称不能为空")
        else:
            store.add("tasks", Task(
                id=uid(), title=title, category=category, priority=priority,
                due_date=due_date.strftime("%Y-%m-%d"), course_id=course_id,
                estimated_minutes=est_min, created_at=now_iso()
            ))
            st.success("任务已添加！")
            st.rerun()

# ---- 四象限视图 ----
with tab_matrix:
    st.info("""
    **优先级矩阵说明**
    - 🔴 紧急重要：立刻做 | 🟠 重要不紧急：计划做
    - 🟡 紧急不重要：委托做 | ⚪ 不紧急不重要：少做
    """)
    q1, q2 = st.columns(2)
    q3, q4 = st.columns(2)

    def show_quadrant(col, title, color, tasks_list):
        with col:
            st.markdown(f"""
            <div style="background:{color}15; border-radius:12px; padding:0.75rem; border-top: 4px solid {color};">
                <div style="font-weight:700; color:{color}; margin-bottom:0.5rem;">{title}</div>
            """, unsafe_allow_html=True)
            for t in tasks_list:
                if t.status == "已完成":
                    continue
                course_tag = ""
                if t.course_id:
                    c = store.get("courses", t.course_id)
                    if c:
                        course_tag = f'<span style="font-size:0.75rem; color:#888;">[{c.name}]</span>'
                st.markdown(f"""
                <div class="card" style="padding:0.5rem; margin-bottom:0.4rem;">
                    <div style="font-weight:500; font-size:0.9rem;">{t.title}</div>
                    <div>{course_tag}</div>
                    <div style="display:flex; gap:4px; margin-top:4px;">
                        <span style="font-size:0.75rem; color:#888;">{t.due_date or '无截止'}</span>
                    </div>
                </div>
                """, unsafe_allow_html=True)
                c1, c2 = st.columns(2)
                with c1:
                    if st.button("完成", key=f"q_done_{t.id}", use_container_width=True):
                        store.update("tasks", t.id, status="已完成", completed_at=now_iso())
                        st.rerun()
                with c2:
                    if st.button("删除", key=f"q_del_{t.id}", use_container_width=True):
                        store.delete("tasks", t.id)
                        st.rerun()
            st.markdown("</div>", unsafe_allow_html=True)

    show_quadrant(q1, "🔴 紧急重要", "#F44336", [t for t in all_tasks if t.priority == "紧急重要"])
    show_quadrant(q2, "🟠 重要不紧急", ORANGE_700, [t for t in all_tasks if t.priority == "重要不紧急"])
    show_quadrant(q3, "🟡 紧急不重要", "#FF9800", [t for t in all_tasks if t.priority == "紧急不重要"])
    show_quadrant(q4, "⚪ 不紧急不重要", "#9E9E9E", [t for t in all_tasks if t.priority == "不紧急不重要"])

# ---- 列表视图 ----
with tab_list:
    filter_col1, filter_col2, filter_col3 = st.columns(3)
    with filter_col1:
        f_status = st.multiselect("状态", ["待办", "进行中", "已完成"], default=["待办", "进行中"])
    with filter_col2:
        f_category = st.multiselect("类别", ["课程", "项目", "竞赛", "日常"])
    with filter_col3:
        f_search = st.text_input("搜索")

    filtered = [t for t in all_tasks
                if (not f_status or t.status in f_status)
                and (not f_category or t.category in f_category)
                and (not f_search or f_search.lower() in t.title.lower())]
    filtered.sort(key=lambda x: (x.status != "进行中", x.status == "已完成", x.due_date or "9999-12-31"))

    if not filtered:
        st.info("没有符合条件的任务")
    else:
        for t in filtered:
            course_name = ""
            if t.course_id:
                c = store.get("courses", t.course_id)
                course_name = f" [{c.name}]" if c else ""
            with st.container():
                c1, c2, c3, c4 = st.columns([0.5, 0.2, 0.15, 0.15])
                with c1:
                    st.markdown(f"""
                    <div class="card">
                        <div style="font-weight:600;">{t.title}{course_name}</div>
                        <div style="margin-top:4px;">{priority_badge(t.priority)} {status_badge(t.status)} <span style="font-size:0.8rem; color:#888;">{t.due_date or '无截止'}</span></div>
                    </div>
                    """, unsafe_allow_html=True)
                with c2:
                    st.write(f"预计: {t.estimated_minutes}min")
                with c3:
                    if t.status == "待办" and st.button("开始", key=f"start_{t.id}", use_container_width=True):
                        store.update("tasks", t.id, status="进行中")
                        st.rerun()
                    elif t.status == "进行中" and st.button("完成", key=f"finish_{t.id}", use_container_width=True):
                        store.update("tasks", t.id, status="已完成", completed_at=now_iso())
                        st.rerun()
                with c4:
                    if st.button("删除", key=f"delete_{t.id}", use_container_width=True):
                        store.delete("tasks", t.id)
                        st.rerun()

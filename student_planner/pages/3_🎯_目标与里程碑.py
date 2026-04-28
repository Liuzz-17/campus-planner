"""
pages/3_🎯_目标与里程碑.py
=========================
目标（Goal）与里程碑（Milestone）管理。
目标为长期方向，里程碑为具体节点。支持自动从任务/课程计算目标进度。
"""

import streamlit as st
from datetime import datetime

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils import (
    inject_css, init_store, uid, today_str, now_iso,
    progress_bar_html, status_badge, priority_badge, ORANGE_700, ORANGE_500,
    Goal, Milestone
)

st.set_page_config(page_title="目标与里程碑", page_icon="🎯", layout="wide")
inject_css()

store = init_store()

st.title("🎯 目标与里程碑")
st.caption("设定学期大方向，拆解关键节点，追踪达成率。")

tab_goals, tab_milestones = st.tabs(["🎯 目标", "📅 里程碑"])

# ---- 目标管理 ----
with tab_goals:
    goals = store.all("goals")
    with st.expander("➕ 新增目标"):
        with st.form("add_goal"):
            col1, col2 = st.columns(2)
            with col1:
                g_title = st.text_input("目标名称 *", placeholder="例如：通过英语六级")
                g_cat = st.selectbox("类别", ["学业", "技能", "竞赛", "职业"])
            with col2:
                g_target = st.date_input("目标日期", datetime.now())
                g_status = st.selectbox("状态", ["进行中", "已完成", "暂停"])
            g_desc = st.text_area("描述")
            if st.form_submit_button("✅ 保存") and g_title:
                store.add("goals", Goal(
                    id=uid(), title=g_title, description=g_desc, category=g_cat,
                    status=g_status, target_date=g_target.strftime("%Y-%m-%d"),
                    created_at=now_iso()
                ))
                st.success("目标已添加！")
                st.rerun()

    if not goals:
        st.info("暂无目标，点击上方展开添加。")
    else:
        # 按类别分组展示
        cats = {g.category for g in goals}
        for cat in sorted(cats):
            st.markdown(f"**{cat}**")
            cat_goals = [g for g in goals if g.category == cat]
            cols = st.columns(min(len(cat_goals), 3))
            for idx, g in enumerate(cat_goals):
                with cols[idx % 3]:
                    st.markdown(f"""
                    <div class="card" style="border-top: 3px solid {ORANGE_700};">
                        <div style="font-weight:700; font-size:1rem;">{g.title}</div>
                        <div style="font-size:0.8rem; color:#888; margin-bottom:0.5rem;">{status_badge(g.status)} 截止: {g.target_date or '未定'}</div>
                        {progress_bar_html("进度", g.progress)}
                        <div style="font-size:0.8rem; color:#555; margin-top:0.5rem;">{g.description[:60]}{'...' if len(g.description)>60 else ''}</div>
                    </div>
                    """, unsafe_allow_html=True)
                    with st.popover("编辑"):
                        new_prog = st.slider("进度", 0, 100, int(g.progress), key=f"prog_{g.id}")
                        new_status = st.selectbox("状态", ["进行中", "已完成", "暂停"], index=["进行中", "已完成", "暂停"].index(g.status), key=f"st_{g.id}")
                        if st.button("更新", key=f"upd_{g.id}"):
                            store.update("goals", g.id, progress=new_prog, status=new_status)
                            st.rerun()
                        if st.button("删除", key=f"delg_{g.id}"):
                            store.delete("goals", g.id)
                            st.rerun()

# ---- 里程碑管理 ----
with tab_milestones:
    milestones = store.all("milestones")
    with st.expander("➕ 新增里程碑"):
        with st.form("add_ms"):
            col1, col2 = st.columns(2)
            with col1:
                m_title = st.text_input("里程碑名称 *", placeholder="期中考试")
                m_deadline = st.date_input("截止日期", datetime.now())
            with col2:
                m_priority = st.selectbox("优先级", ["高", "中", "低"])
                m_status = st.selectbox("状态", ["待完成", "进行中", "已完成", "逾期"])
            m_desc = st.text_area("描述/备注")
            if st.form_submit_button("✅ 保存") and m_title:
                store.add("milestones", Milestone(
                    id=uid(), title=m_title, deadline=m_deadline.strftime("%Y-%m-%d"),
                    priority=m_priority, status=m_status, description=m_desc,
                    created_at=now_iso()
                ))
                st.success("里程碑已添加！")
                st.rerun()

    if not milestones:
        st.info("暂无里程碑")
    else:
        # 时间线视图：按 deadline 排序
        sorted_ms = sorted(milestones, key=lambda x: x.deadline)
        for m in sorted_ms:
            delta = (datetime.strptime(m.deadline, "%Y-%m-%d").date() - datetime.now().date()).days
            urgency_color = "#F44336" if delta < 0 else ORANGE_700 if delta <= 7 else "#4CAF50" if delta > 30 else ORANGE_500
            st.markdown(f"""
            <div class="card" style="border-left: 4px solid {urgency_color};">
                <div style="display:flex; justify-content:space-between; align-items:center;">
                    <div>
                        <div style="font-weight:700; font-size:1rem;">{m.title}</div>
                        <div style="font-size:0.85rem; color:#666;">{priority_badge(m.priority)} {status_badge(m.status)}</div>
                    </div>
                    <div style="text-align:right;">
                        <div style="font-weight:600; color:{urgency_color};">{m.deadline}</div>
                        <div style="font-size:0.8rem; color:#888;">{"已逾期" if delta < 0 else f"还有 {delta} 天"}</div>
                    </div>
                </div>
                <div style="margin-top:0.5rem; font-size:0.85rem; color:#555;">{m.description}</div>
            </div>
            """, unsafe_allow_html=True)
            c1, c2, c3 = st.columns([0.3, 0.3, 0.4])
            with c1:
                new_s = st.selectbox("状态", ["待完成", "进行中", "已完成", "逾期"],
                                     index=["待完成", "进行中", "已完成", "逾期"].index(m.status),
                                     key=f"ms_status_{m.id}")
                if new_s != m.status:
                    store.update("milestones", m.id, status=new_s)
                    st.rerun()
            with c2:
                if st.button("删除", key=f"ms_del_{m.id}"):
                    store.delete("milestones", m.id)
                    st.rerun()

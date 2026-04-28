"""
pages/6_🧠_知识库.py
====================
复习笔记 + 知识碎片 + 每日日志 的合集页面。
- 复习笔记：系统化备考材料，支持课程关联与标签。
- 知识碎片：快速记录的公式/概念/金句，类似闪卡。
- 每日日志：一天的情绪与能量记录，任务完成数、专注时长。
"""

import streamlit as st
from datetime import datetime

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils import (
    inject_css, init_store, uid, today_str, now_iso,
    ORANGE_700, ORANGE_500, ORANGE_100,
    ReviewNote, KnowledgeSnippet, DailyLog, Course
)

st.set_page_config(page_title="知识库", page_icon="🧠", layout="wide")
inject_css()

store = init_store()
today = today_str()

st.title("🧠 知识库")
st.caption("记录、整理、复习。让知识沉淀为资产。")

tab_notes, tab_snippets, tab_logs = st.tabs(["📝 复习笔记", "💡 知识碎片", "📔 每日日志"])

# ---- 复习笔记 ----
with tab_notes:
    with st.expander("➕ 新建笔记"):
        with st.form("add_note"):
            col1, col2 = st.columns(2)
            courses = store.all("courses")
            with col1:
                n_title = st.text_input("标题 *", placeholder="例如：微积分中值定理总结")
                n_course = st.selectbox("关联课程", ["不关联"] + [c.name for c in courses])
            with col2:
                n_tags = st.text_input("标签（逗号分隔）", placeholder="公式, 重点, 易错")
            n_content = st.text_area("内容 *", height=200, placeholder="在此输入笔记内容...")
            if st.form_submit_button("✅ 保存") and n_title and n_content:
                course_id = next((c.id for c in courses if c.name == n_course), "")
                store.add("review_notes", ReviewNote(
                    id=uid(), course_id=course_id, title=n_title, content=n_content,
                    tags=[t.strip() for t in n_tags.split(",") if t.strip()],
                    created_at=now_iso()
                ))
                st.success("笔记已保存！")
                st.rerun()

    notes = store.all("review_notes")
    if not notes:
        st.info("暂无笔记，点击上方添加。")
    else:
        tag_filter = st.multiselect("按标签筛选", sorted({tag for n in notes for tag in n.tags}))
        filtered = [n for n in notes if not tag_filter or any(t in n.tags for t in tag_filter)]
        for n in filtered:
            course_name = ""
            if n.course_id:
                c = store.get("courses", n.course_id)
                course_name = f" [{c.name}]" if c else ""
            tags_html = " ".join([f'<span style="background:{ORANGE_100}; color:{ORANGE_700}; padding:2px 8px; border-radius:12px; font-size:0.75rem;">{t}</span>' for t in n.tags]) if n.tags else ""
            with st.container():
                st.markdown(f"""
                <div class="card">
                    <div style="font-weight:700; font-size:1rem;">{n.title}{course_name}</div>
                    <div style="margin-top:4px;">{tags_html}</div>
                    <div style="margin-top:8px; color:#444; line-height:1.6; white-space:pre-wrap;">{n.content}</div>
                    <div style="margin-top:8px; font-size:0.8rem; color:#aaa;">创建于 {n.created_at[:10]}</div>
                </div>
                """, unsafe_allow_html=True)
                c1, c2 = st.columns([0.2, 0.8])
                with c1:
                    if st.button("删除", key=f"del_note_{n.id}"):
                        store.delete("review_notes", n.id)
                        st.rerun()

# ---- 知识碎片 ----
with tab_snippets:
    with st.expander("➕ 新建碎片"):
        with st.form("add_snippet"):
            col1, col2 = st.columns(2)
            with col1:
                s_title = st.text_input("标题", placeholder="例如：泰勒展开通式")
                s_source = st.text_input("来源", placeholder="书籍/论文/课程名")
            with col2:
                s_tags = st.text_input("标签", placeholder="数学, 公式")
                s_mastery = st.slider("掌握程度", 0, 5, 0)
            s_content = st.text_area("内容 *", height=150, placeholder="核心概念、公式、金句...")
            if st.form_submit_button("✅ 保存") and s_content:
                store.add("knowledge_snippets", KnowledgeSnippet(
                    id=uid(), title=s_title, content=s_content, source=s_source,
                    tags=[t.strip() for t in s_tags.split(",") if t.strip()],
                    created_at=now_iso(), mastery_level=s_mastery
                ))
                st.success("碎片已保存！")
                st.rerun()

    snippets = store.all("knowledge_snippets")
    if not snippets:
        st.info("暂无知识碎片，遇到好内容随时记录。")
    else:
        cols_per_row = 2
        for i in range(0, len(snippets), cols_per_row):
            cols = st.columns(cols_per_row)
            for j in range(cols_per_row):
                idx = i + j
                if idx >= len(snippets):
                    break
                s = snippets[idx]
                with cols[j]:
                    mastery_stars = "⭐" * s.mastery_level + "☆" * (5 - s.mastery_level)
                    st.markdown(f"""
                    <div class="card" style="height: auto; min-height: 150px;">
                        <div style="font-weight:700; color:{ORANGE_700};">{s.title or "未命名碎片"}</div>
                        <div style="font-size:0.75rem; color:#888; margin-bottom:4px;">{s.source} {mastery_stars}</div>
                        <div style="font-size:0.9rem; color:#333; line-height:1.5;">{s.content[:120]}{'...' if len(s.content)>120 else ''}</div>
                    </div>
                    """, unsafe_allow_html=True)
                    with st.popover("编辑"):
                        new_content = st.text_area("内容", s.content, key=f"snip_content_{s.id}")
                        new_mastery = st.slider("掌握度", 0, 5, s.mastery_level, key=f"snip_mast_{s.id}")
                        if st.button("更新", key=f"snip_upd_{s.id}"):
                            store.update("knowledge_snippets", s.id, content=new_content, mastery_level=new_mastery)
                            st.rerun()
                        if st.button("删除", key=f"snip_del_{s.id}"):
                            store.delete("knowledge_snippets", s.id)
                            st.rerun()

# ---- 每日日志 ----
with tab_logs:
    st.subheader("📔 今日日志")
    logs = store.all("daily_logs")
    today_log = next((l for l in logs if l.date == today), None)

    with st.form("daily_log"):
        col1, col2 = st.columns(2)
        with col1:
            mood = st.slider("今日心情 😔 → 😄", 1, 5, today_log.mood if today_log else 3)
        with col2:
            energy = st.slider("今日精力 🔋", 1, 5, today_log.energy if today_log else 3)
        notes = st.text_area("今日复盘", value=today_log.notes if today_log else "", placeholder="今天学到了什么？有什么感想？", height=120)
        submitted = st.form_submit_button("✅ 保存日志")

    if submitted:
        if today_log:
            store.update("daily_logs", today, mood=mood, energy=energy, notes=notes)
        else:
            # 统计今日数据
            tasks_done = len([t for t in store.all("tasks") if t.completed_at and t.completed_at.startswith(today)])
            focus_min = sum(s.duration_minutes for s in store.all("focus_sessions") if s.start_time.startswith(today))
            store.add("daily_logs", DailyLog(
                date=today, mood=mood, energy=energy, notes=notes,
                tasks_completed=tasks_done, focus_minutes=focus_min
            ))
        st.success("日志已保存！")
        st.rerun()

    st.divider()
    st.subheader("📜 历史日志")
    sorted_logs = sorted(logs, key=lambda x: x.date, reverse=True)
    for log in sorted_logs[:7]:
        mood_icons = ["😫", "😟", "😐", "🙂", "😄"]
        energy_icons = ["🪫", "🔋", "🔋", "🔋", "🔋"]
        st.markdown(f"""
        <div class="card">
            <div style="display:flex; justify-content:space-between; align-items:center;">
                <span style="font-weight:700;">{log.date}</span>
                <span style="font-size:1.2rem;">{mood_icons[log.mood-1]} {energy_icons[log.energy-1]}</span>
            </div>
            <div style="font-size:0.85rem; color:#888; margin-top:4px;">完成任务: {log.tasks_completed} | 专注: {log.focus_minutes}min</div>
            <div style="margin-top:6px; color:#444; font-size:0.9rem;">{log.notes}</div>
        </div>
        """, unsafe_allow_html=True)

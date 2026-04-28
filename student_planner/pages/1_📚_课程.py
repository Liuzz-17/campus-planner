"""
pages/1_📚_课程.py
==================
课程管理：新增课程、导入章节、自定义进度条位置、设定期中考试里程碑。
核心交互：
  1. 课程 CRUD
  2. 章节批量导入（文本框粘贴，一行一章）
  3. 章节完成状态切换，自动计算课程总进度
  4. 为课程关联里程碑（期中/期末）
"""

import streamlit as st
from datetime import datetime

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils import (
    inject_css, init_store, uid, today_str, now_iso,
    progress_bar_html, status_badge, ORANGE_700, ORANGE_500, ORANGE_300, ORANGE_100,
    Course, Chapter, Milestone
)

st.set_page_config(page_title="课程管理", page_icon="📚", layout="wide")
inject_css()

store = init_store()

st.title("📚 课程管理")
st.caption("管理你的所有课程，追踪章节进度，为考试设立里程碑。")

# ---- 顶部操作栏 ----
tab_list, tab_add = st.tabs(["📖 我的课程", "➕ 新增课程"])

with tab_add:
    with st.form("add_course"):
        col1, col2 = st.columns(2)
        with col1:
            name = st.text_input("课程名称 *", placeholder="例如：高等数学")
            code = st.text_input("课程代码", placeholder="MATH-101")
        with col2:
            instructor = st.text_input("授课教师", placeholder="张教授")
            color = st.color_picker("主题色", ORANGE_700)
        st.markdown("**章节导入**（每行一章，支持批量粘贴）")
        chapters_raw = st.text_area(
            "章节列表",
            placeholder="第1章 函数与极限\n第2章 导数与微分\n第3章 微分中值定理...",
            height=150,
        )
        submitted = st.form_submit_button("✅ 创建课程")

    if submitted:
        if not name:
            st.error("课程名称不能为空")
        else:
            chapters = []
            if chapters_raw.strip():
                for line in chapters_raw.strip().splitlines():
                    line = line.strip()
                    if line:
                        chapters.append(Chapter(id=uid(), title=line))
            course = Course(
                id=uid(), name=name, code=code, instructor=instructor,
                color=color, chapters=chapters, created_at=now_iso()
            )
            store.add("courses", course)
            st.success(f"课程《{name}》已创建，共导入 {len(chapters)} 章！")
            st.rerun()

with tab_list:
    courses = store.all("courses")
    if not courses:
        st.info("暂无课程，去“新增课程”标签页添加吧。")
    else:
        # 筛选器
        filter_col1, filter_col2 = st.columns([0.3, 0.7])
        with filter_col1:
            search = st.text_input("🔍 搜索课程", placeholder="输入课程名...")
        filtered = [c for c in courses if not search or search.lower() in c.name.lower()]

        for c in filtered:
            with st.container():
                cols = st.columns([0.6, 0.25, 0.15])
                with cols[0]:
                    st.markdown(f"""
                    <div class="card" style="border-left: 4px solid {c.color};">
                        <div style="font-size:1.1rem; font-weight:700; color:{c.color};">{c.name}</div>
                        <div style="font-size:0.85rem; color:#666;">{c.code} {c.instructor}</div>
                        {progress_bar_html("总进度", c.progress, c.color)}
                        <div style="font-size:0.8rem; color:#888;">{len(c.chapters)} 章 | {sum(1 for ch in c.chapters if ch.completed)} 已完成</div>
                    </div>
                    """, unsafe_allow_html=True)
                with cols[1]:
                    st.markdown("**章节进度**")
                    # 用固定高度滚动区域展示所有章节，避免卡片过长
                    scroll_html = f"""
                    <style>
                    .chapter-scroll-{c.id} {{
                        max-height: 280px;
                        overflow-y: auto;
                        padding-right: 4px;
                    }}
                    .chapter-scroll-{c.id}::-webkit-scrollbar {{
                        width: 4px;
                    }}
                    .chapter-scroll-{c.id}::-webkit-scrollbar-thumb {{
                        background: {c.color}80;
                        border-radius: 4px;
                    }}
                    </style>
                    <div class="chapter-scroll-{c.id}">
                    """
                    st.markdown(scroll_html, unsafe_allow_html=True)
                    for ch in c.chapters:
                        cb_key = f"ch_{c.id}_{ch.id}"
                        new_val = st.checkbox(ch.title, value=ch.completed, key=cb_key)
                        if new_val != ch.completed:
                            ch.completed = new_val
                            # 回写课程（因为 chapter 是嵌套对象，需要整体替换）
                            store.replace("courses", [cc if cc.id != c.id else c for cc in courses])
                            st.rerun()
                    st.markdown("</div>", unsafe_allow_html=True)
                with cols[2]:
                    st.markdown("**操作**")
                    if st.button("🎯 设里程碑", key=f"ms_{c.id}"):
                        st.session_state[f"add_ms_{c.id}"] = True
                        st.rerun()
                    if st.button("📝 编辑章节", key=f"edit_{c.id}"):
                        st.session_state[f"edit_ch_{c.id}"] = True
                        st.rerun()
                    if st.button("🗑️ 删除", key=f"del_{c.id}"):
                        store.delete("courses", c.id)
                        st.rerun()

                # 设里程碑弹窗（用 expander 模拟）
                if st.session_state.get(f"add_ms_{c.id}"):
                    with st.expander(f"为《{c.name}》添加里程碑", expanded=True):
                        with st.form(f"ms_form_{c.id}"):
                            ms_title = st.text_input("里程碑名称", value="期中考试")
                            ms_deadline = st.date_input("日期", datetime.now())
                            ms_priority = st.selectbox("优先级", ["高", "中", "低"])
                            ms_desc = st.text_area("备注")
                            c1, c2 = st.columns(2)
                            with c1:
                                if st.form_submit_button("✅ 保存"):
                                    store.add("milestones", Milestone(
                                        id=uid(), goal_id="", title=f"【{c.name}】{ms_title}",
                                        deadline=ms_deadline.strftime("%Y-%m-%d"),
                                        priority=ms_priority, description=ms_desc,
                                        created_at=now_iso()
                                    ))
                                    del st.session_state[f"add_ms_{c.id}"]
                                    st.success("里程碑已添加！")
                                    st.rerun()
                            with c2:
                                if st.form_submit_button("❌ 取消"):
                                    del st.session_state[f"add_ms_{c.id}"]
                                    st.rerun()

                # 编辑章节弹窗
                if st.session_state.get(f"edit_ch_{c.id}"):
                    with st.expander(f"编辑《{c.name}》章节", expanded=True):
                        st.markdown("可在此追加新章节，每行一章：")
                        new_ch = st.text_area("追加章节", placeholder="第4章 不定积分\n第5章 定积分", key=f"newch_{c.id}")
                        c1, c2 = st.columns(2)
                        with c1:
                            if st.button("保存章节", key=f"savech_{c.id}"):
                                if new_ch.strip():
                                    for line in new_ch.strip().splitlines():
                                        line = line.strip()
                                        if line and not any(ch.title == line for ch in c.chapters):
                                            c.chapters.append(Chapter(id=uid(), title=line))
                                    store.replace("courses", [cc if cc.id != c.id else c for cc in courses])
                                    del st.session_state[f"edit_ch_{c.id}"]
                                    st.rerun()
                        with c2:
                            if st.button("取消", key=f"cancelch_{c.id}"):
                                del st.session_state[f"edit_ch_{c.id}"]
                                st.rerun()

            st.divider()

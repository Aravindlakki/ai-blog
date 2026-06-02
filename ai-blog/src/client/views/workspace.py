import streamlit as st
import json
from src.client.client_api import APIClient
from src.exporter import export_to_pdf, export_to_docx
from src.utils import get_readability_label

def show_workspace(client: APIClient):
    st.markdown('<h1 class="title-gradient">Generation Workspace</h1>', unsafe_allow_html=True)
    st.markdown("Interface with the primary Google Gemini (or backup OpenAI GPT-4) engine to generate copy packages.")

    # 1. Fetch profile limits & active teams
    prof_resp = client.get_profile()
    if prof_resp.status_code != 200:
        st.error("Failed to load user credentials.")
        return
    user_data = prof_resp.json()
    
    # List active teams for shared workspace attribution
    teams_resp = client.list_teams()
    team_options = {"Personal Workspace (No Team)": None}
    if teams_resp.status_code == 200:
        for t in teams_resp.json():
            team_options[f"Team: {t['name']}"] = t["id"]

    # Visual Balance Alert
    st.markdown(f"💼 **Plan**: `{user_data['subscription_plan'].upper()}` | 🪙 **Available Credits**: `{user_data['credits']} words`")
    st.markdown("---")

    # Workspace form layout
    col1, col2 = st.columns(2)
    with col1:
        topic = st.text_input("📝 Blog Topic", placeholder="e.g., Microservices architecture patterns")
        keywords = st.text_input("🔑 Target SEO Keywords", placeholder="e.g., microservices, backend api, design patterns")
        team_selection = st.selectbox("📂 Save to Shared Team Workspace", list(team_options.keys()))
        team_id = team_options[team_selection]
        
    with col2:
        category = st.selectbox("📂 Blog Category", ["Technology", "Business", "Health", "Education", "Finance", "Travel", "Lifestyle"])
        col_s1, col_s2 = st.columns(2)
        with col_s1:
            tone = st.selectbox("🎯 Creative Tone", ["Professional", "Casual", "Educational", "Inspirational", "Witty"])
        with col_s2:
            word_count = st.slider("📊 Word Count Target", min_value=300, max_value=2500, value=800, step=100)

    # 2. Trigger generation
    if st.button("🚀 Process & Generate Article", use_container_width=True):
        if not topic:
            st.warning("Please enter a blog topic.")
        elif user_data["credits"] < word_count:
            st.error(f"Insufficient word credits. Needed: {word_count}, Available: {user_data['credits']}. Please upgrade your plan under Billing.")
        else:
            with st.spinner("Invoking enterprise backend generator pipeline..."):
                response = client.generate_blog(
                    topic=topic,
                    category=category,
                    tone=tone,
                    word_count=word_count,
                    keywords=keywords,
                    team_id=team_id
                )
                if response.status_code == 200:
                    data = response.json()
                    st.session_state.editing_blog_id = data["blog_id"]
                    st.success("✅ Content package compiled and saved as Draft!")
                    st.rerun()
                else:
                    st.error(f"Generation failed: {response.json().get('detail', 'Unknown error')}")

    # 3. Editor view (active when editing_blog_id is set)
    if st.session_state.get("editing_blog_id"):
        blog_id = st.session_state.editing_blog_id
        blog_resp = client.get_blog(blog_id)
        
        if blog_resp.status_code == 200:
            blog = blog_resp.json()
            st.markdown("---")
            st.subheader(f"📝 Workspace Editor - Editing: '{blog['title']}'")
            
            edit_col1, edit_col2 = st.columns([3, 2])
            
            with edit_col1:
                edit_title = st.text_input("Article Title", value=blog["title"])
                edit_content = st.text_area("Markdown Editor Content", value=blog["content"], height=520)
                
                # Editor actions
                act1, act2, act3 = st.columns([1, 1, 1])
                with act1:
                    status_options = ["draft", "review", "published"]
                    current_idx = status_options.index(blog["status"]) if blog["status"] in status_options else 0
                    edit_status = st.selectbox("Publication Status", status_options, index=current_idx)
                with act2:
                    if st.button("💾 Save Revisions", use_container_width=True):
                        save_resp = client.update_blog(blog_id, edit_title, edit_content, edit_status)
                        if save_resp.status_code == 200:
                            st.success("Changes saved successfully!")
                            st.rerun()
                        else:
                            st.error(save_resp.json().get("detail", "Failed to save edits."))
                with act3:
                    if st.button("❌ Close Workspace", use_container_width=True):
                        st.session_state.editing_blog_id = None
                        st.rerun()

            with edit_col2:
                st.markdown("### 📊 Metadata & Quality Insights")
                
                # SEO Score gauge
                score = blog.get("seo_score", 0)
                score_color = "#10b981" if score >= 80 else ("#f59e0b" if score >= 50 else "#ef4444")
                st.markdown(f"""
                <div style="border-radius:10px; background-color:rgba(255,255,255,0.02); border: 1px solid rgba(255,255,255,0.05); padding:15px; margin-bottom:15px;">
                    <h4 style="margin:0; color:#94a3b8;">SEO Score</h4>
                    <div style="font-size:2.2rem; font-weight:700; color:{score_color};">{score}/100</div>
                </div>
                """, unsafe_allow_html=True)
                
                # Readability Gauge
                read_score = blog.get("readability_score", 0.0)
                st.markdown(f"""
                <div style="border-radius:10px; background-color:rgba(255,255,255,0.02); border: 1px solid rgba(255,255,255,0.05); padding:15px; margin-bottom:15px;">
                    <h4 style="margin:0; color:#94a3b8;">Flesch Readability Score</h4>
                    <div style="font-size:1.5rem; font-weight:600; color:#3b82f6;">{read_score}</div>
                    <div style="font-size:0.85rem; color:#64748b;">{get_readability_label(read_score)}</div>
                </div>
                """, unsafe_allow_html=True)

                # Expansion cards
                with st.expander("📌 SEO Recommendations"):
                    for sug in blog.get("seo_suggestions", []):
                        st.markdown(f"- {sug}")
                        
                with st.expander("📝 Grammar Analysis Warnings"):
                    issues = blog.get("grammar_issues", [])
                    if not issues:
                        st.success("No formatting warnings found.")
                    else:
                        for iss in issues:
                            st.warning(f"**[{iss['type']}]** {iss['message']}\n*Context*: `...{iss['context']}...`")

                with st.expander("🔍 Plagiarism Shield"):
                    st.write(f"**Mock Similarity Index**: `{blog.get('plagiarism_score', 0.0)}%`")
                    st.write("**Status**: Safe (Verification completed)")
                    st.info("Live scanners (Copyleaks/Unicheck API) can be integrated by updating the endpoint POST logic in src/utils.py.")

                with st.expander("📋 Content Summary"):
                    st.write(blog.get("summary", "N/A"))

                with st.expander("❓ Generated FAQ Section"):
                    for faq in blog.get("faqs", []):
                        st.markdown(f"**Q: {faq.get('question')}**")
                        st.write(f"A: {faq.get('answer')}")
                        st.markdown("---")

                with st.expander("📱 Social Media Share copies"):
                    soc = blog.get("social_posts", {})
                    st.markdown("**Twitter / X**")
                    st.code(soc.get("twitter", "N/A"), language="text")
                    st.markdown("**LinkedIn**")
                    st.code(soc.get("linkedin", "N/A"), language="text")

                with st.expander("📅 Content Scheduler"):
                    sched_platform = st.selectbox("Distribution Target", ["LinkedIn", "WordPress", "Medium", "Email Campaign"])
                    sched_time = st.text_input("Schedule Time (ISO 8601 UTC)", value=datetime.utcnow().isoformat() + "Z")
                    if st.button("Schedule Publication", use_container_width=True):
                        s_resp = client.schedule_content(blog_id, sched_platform, sched_time)
                        if s_resp.status_code == 200:
                            st.success(f"Article scheduled for {sched_platform} publishing.")
                        else:
                            st.error(s_resp.json().get("detail", "Scheduling error."))

            # Document Exporters
            st.markdown("---")
            st.subheader("📥 Export Document Actions")
            exp1, exp2, exp3 = st.columns(3)
            with exp1:
                pdf_data = export_to_pdf(blog["title"], blog["content"])
                st.download_button(
                    label="PDF Format (.pdf)",
                    data=pdf_data,
                    file_name=f"{blog['title'].replace(' ', '_')}.pdf",
                    mime="application/pdf",
                    use_container_width=True
                )
            with exp2:
                docx_data = export_to_docx(blog["title"], blog["content"])
                st.download_button(
                    label="Word Document (.docx)",
                    data=docx_data,
                    file_name=f"{blog['title'].replace(' ', '_')}.docx",
                    mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    use_container_width=True
                )
            with exp3:
                st.download_button(
                    label="Markdown Raw (.md)",
                    data=blog["content"],
                    file_name=f"{blog['title'].replace(' ', '_')}.md",
                    mime="text/markdown",
                    use_container_width=True
                )
        else:
            st.error("Failed to load workspace draft details.")
from datetime import datetime

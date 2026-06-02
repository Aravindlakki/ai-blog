import streamlit as st
from src.client.client_api import APIClient

def show_library(client: APIClient):
    st.markdown('<h1 class="title-gradient">Content Library</h1>', unsafe_allow_html=True)
    st.markdown("Search previous drafts, check version control histories, and recover earlier revisions.")

    # Search & Filters
    col1, col2, col3 = st.columns([2, 1, 1])
    with col1:
        search_query = st.text_input("🔍 Search drafts by title or keyword query")
    with col2:
        status_filter = st.selectbox("Status Filter", ["All", "draft", "review", "published"])
    with col3:
        cat_filter = st.selectbox("Category Filter", ["All", "Technology", "Business", "Health", "Education", "Finance", "Travel", "Lifestyle"])

    # Load list
    s_query = search_query if search_query else None
    s_filter = status_filter if status_filter != "All" else None
    c_filter = cat_filter if cat_filter != "All" else None
    
    response = client.list_blogs(category=c_filter, status=s_filter, search=s_query)
    if response.status_code != 200:
        st.error("Failed to retrieve library articles.")
        return
        
    blogs = response.json()
    if not blogs:
        st.info("No matching articles found in library.")
        return

    # Table/List iteration
    for blog in blogs:
        with st.container():
            st.markdown(f"### {blog['title']}")
            st.markdown(f"📂 **Category**: {blog['category']} | 🎯 **Tone**: {blog['tone']} | 📝 **Status**: `{blog['status'].upper()}` | 📊 **SEO**: `{blog['seo_score']}/100`")
            st.write(blog.get("summary", "No summary available."))
            
            # Action buttons
            act_col1, act_col2, act_col3, act_col4 = st.columns([1, 1, 2, 4])
            with act_col1:
                if st.button("✏️ Open Editor", key=f"lib_edit_{blog['id']}"):
                    st.session_state.editing_blog_id = blog["id"]
                    # Switch to generator view in app
                    st.session_state.active_tab = "Generator"
                    st.rerun()
            with act_col2:
                if st.button("🗑️ Delete", key=f"lib_del_{blog['id']}"):
                    del_resp = client.delete_blog(blog["id"])
                    if del_resp.status_code == 200:
                        st.success("Draft deleted.")
                        st.rerun()
                    else:
                        st.error("Failed to delete draft.")
            with act_col3:
                # Toggle revision logs
                show_revisions = st.checkbox("📋 Show Revisions", key=f"rev_toggle_{blog['id']}")
            
            # Revisions listing sub-section
            if show_revisions:
                st.markdown("#### 🕒 Version Control History Log")
                rev_resp = client.list_versions(blog["id"])
                if rev_resp.status_code == 200:
                    versions = rev_resp.json()
                    if not versions:
                        st.text("No revisions recorded.")
                    else:
                        for v in versions:
                            v_col1, v_col2 = st.columns([3, 1])
                            with v_col1:
                                st.text(f"Version {v['version_number']} - Preview: {v['content_preview']}")
                            with v_col2:
                                if st.button("🔄 Revert", key=f"rev_revert_{blog['id']}_{v['version_number']}"):
                                    revert_resp = client.revert_version(blog["id"], v["version_number"])
                                    if revert_resp.status_code == 200:
                                        st.success(f"Article reverted to version {v['version_number']}.")
                                        st.rerun()
                                    else:
                                        st.error("Failed to revert content.")
                else:
                    st.error("Failed to load revision logs.")
            st.markdown("---")

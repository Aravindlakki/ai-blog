import streamlit as st
import pandas as pd
from src.client.client_api import APIClient

def show_dashboard(client: APIClient):
    st.markdown('<h1 class="title-gradient">Enterprise Dashboard</h1>', unsafe_allow_html=True)
    st.markdown("Track content creation volume, average search optimization scores, and categories breakdown.")
    
    response = client.get_dashboard_analytics()
    if response.status_code != 200:
        st.error("Failed to load analytics metrics.")
        return
        
    stats = response.json()
    
    if stats.get("total_blogs", 0) == 0:
        st.info("👋 Welcome to AI Content Studio! Head over to the **Workspace Generator** to write your first post!")
        return

    # Metrics Row
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-header">Total Generated</div>
            <div class="metric-value">{stats['total_blogs']}</div>
        </div>
        """, unsafe_allow_html=True)
        
    with col2:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-header">Total Words Written</div>
            <div class="metric-value">{stats['total_words']}</div>
        </div>
        """, unsafe_allow_html=True)
        
    with col3:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-header">Avg. SEO Score</div>
            <div class="metric-value">{stats['avg_seo_score']}/100</div>
        </div>
        """, unsafe_allow_html=True)
        
    with col4:
        ratio = f"{stats['published_count']} / {stats['drafts_count']}"
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-header">Published / Drafts</div>
            <div class="metric-value">{ratio}</div>
        </div>
        """, unsafe_allow_html=True)

    # Charts Row
    st.markdown("---")
    chart_col1, chart_col2 = st.columns(2)
    
    with chart_col1:
        st.subheader("📁 Popular Categories")
        cats = stats.get("category_breakdown", [])
        if cats:
            df_cat = pd.DataFrame(cats)
            df_cat.columns = ["Category", "Count"]
            df_cat = df_cat.set_index("Category")
            st.bar_chart(df_cat)
        else:
            st.info("No category details available.")
            
    with chart_col2:
        st.subheader("📈 Content Generation Timeline")
        activity = stats.get("activity_timeline", [])
        if activity:
            df_act = pd.DataFrame(activity)
            df_act["date"] = pd.to_datetime(df_act["date"])
            df_act.columns = ["Date", "Count"]
            df_act = df_act.set_index("Date")
            st.line_chart(df_act)
        else:
            st.info("No generation logs found.")

    # Recent Articles Section
    st.subheader("🕒 Recent Operations Log")
    recent = stats.get("recent_operations", [])
    if recent:
        for r in recent:
            with st.expander(f"{r['title']} | {r['category'].upper()} - {r['status'].upper()}"):
                st.markdown(f"**Article ID**: `{r['id']}` | **SEO Score**: `{r['seo_score']}/100`")
                st.write(r.get("summary", "No summary generated."))
    else:
        st.info("No recent drafts logged.")

import streamlit as st
from src.client.client_api import APIClient
from src.client.views.dashboard import show_dashboard
from src.client.views.workspace import show_workspace
from src.client.views.library import show_library
from src.client.views.collaboration import show_collaboration
from src.client.views.billing import show_billing
from src.client.views.dev_settings import show_dev_settings
from src.utils import inject_custom_css
from src.config import Config

# Page Configuration
st.set_page_config(
    page_title="AI Content Studio - Enterprise SaaS",
    page_icon="✍️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom premium styling injection
inject_custom_css()

# Session State Setup
if "access_token" not in st.session_state:
    st.session_state.access_token = None
if "username" not in st.session_state:
    st.session_state.username = None
if "active_tab" not in st.session_state:
    st.session_state.active_tab = "Dashboard"
if "editing_blog_id" not in st.session_state:
    st.session_state.editing_blog_id = None
if "temp_api_key" not in st.session_state:
    st.session_state.temp_api_key = None

# API Client Instance
client = APIClient()

# Local key override check
api_key = Config.GOOGLE_API_KEY or st.session_state.temp_api_key
if api_key:
    Config.GOOGLE_API_KEY = api_key

# ----------------- Sidebar Portal Controller -----------------
with st.sidebar:
    st.markdown('<div class="title-gradient" style="font-size: 1.8rem; margin-bottom: 20px;">SaaS AI Studio</div>', unsafe_allow_html=True)
    
    if st.session_state.access_token:
        st.markdown(f"👤 **Active User**: `{st.session_state.username}`")
        st.markdown("---")
        
        # Navigation Options
        nav_map = {
            "📊 Dashboard": "Dashboard",
            "🚀 Workspace Generator": "Generator",
            "📂 Content Library": "Library",
            "👥 Team Collaboration": "Collaboration",
            "💳 Billing & Credits": "Billing",
            "⚙️ System Settings": "Settings"
        }
        
        # Determine index based on current active tab
        current_options = list(nav_map.keys())
        active_values = list(nav_map.values())
        default_idx = active_values.index(st.session_state.active_tab) if st.session_state.active_tab in active_values else 0
        
        choice = st.radio("SaaS Actions", current_options, index=default_idx)
        st.session_state.active_tab = nav_map[choice]
        
        st.markdown("---")
        
        # Logout action
        if st.button("Logout Session", use_container_width=True):
            st.session_state.access_token = None
            st.session_state.username = None
            st.session_state.editing_blog_id = None
            st.success("Log out successful.")
            st.rerun()
    else:
        st.markdown("🔒 **Authentication Required**")
        st.info("Please log in or register via the workspace portal to access enterprise AI features.")
        
        # Input API Key dynamically if missing in .env
        if not Config.GOOGLE_API_KEY:
            st.warning("⚠️ GOOGLE_API_KEY not found in environment configurations.")
            usr_api = st.text_input("Enter your Gemini API Key", type="password")
            if usr_api:
                st.session_state.temp_api_key = usr_api
                Config.GOOGLE_API_KEY = usr_api
                st.success("Session API Key configured.")
                st.rerun()

# ----------------- View Dispatcher -----------------

# GUEST VIEW: Login / Register panels
if not st.session_state.access_token:
    c_left, c_mid, c_right = st.columns([1, 2, 1])
    with c_mid:
        st.markdown("<h2 style='text-align: center;'>Portal Authentication</h2>", unsafe_allow_html=True)
        tab_login, tab_register = st.tabs(["🔑 Sign In", "📝 Create Account"])
        
        with tab_login:
            login_user = st.text_input("Username or Email Address", key="portal_login_usr")
            login_pass = st.text_input("Account Password", type="password", key="portal_login_pwd")
            
            if st.button("Sign In to Studio", use_container_width=True):
                resp = client.login(login_user, login_pass)
                if resp.status_code == 200:
                    data = resp.json()
                    st.session_state.access_token = data["access_token"]
                    st.session_state.username = data["user"]["username"]
                    st.success(f"Access granted! Welcome, {st.session_state.username}.")
                    st.rerun()
                else:
                    st.error("Authentication failed. Invalid login credentials.")
                    
        with tab_register:
            reg_user = st.text_input("Choose Username", key="portal_reg_usr")
            reg_email = st.text_input("Email Address", key="portal_reg_email")
            reg_pass = st.text_input("Choose Password", type="password", key="portal_reg_pwd")
            reg_pass_conf = st.text_input("Confirm Password", type="password", key="portal_reg_pwd_conf")
            
            if st.button("Register & Verify Account", use_container_width=True):
                if reg_pass != reg_pass_conf:
                    st.error("Passwords do not match!")
                elif len(reg_pass) < 6:
                    st.error("Password must be at least 6 characters long.")
                else:
                    reg_resp = client.register(reg_user, reg_email, reg_pass)
                    if reg_resp.status_code == 200:
                        st.success("Account created successfully! Click on the 'Sign In' tab to log in.")
                    else:
                        st.error(reg_resp.json().get("detail", "Registration failed."))

# AUTHENTICATED VIEWS: Routing based on choice
else:
    # Double-check connection to prevent empty outputs
    try:
        if st.session_state.active_tab == "Dashboard":
            show_dashboard(client)
        elif st.session_state.active_tab == "Generator":
            show_workspace(client)
        elif st.session_state.active_tab == "Library":
            show_library(client)
        elif st.session_state.active_tab == "Collaboration":
            show_collaboration(client)
        elif st.session_state.active_tab == "Billing":
            show_billing(client)
        elif st.session_state.active_tab == "Settings":
            show_dev_settings(client)
    except Exception as e:
        st.error(f"Failed to communicate with REST backend services: {str(e)}")
        st.info("Verify that your FastAPI server is running on port 8000 by executing: python run.py")
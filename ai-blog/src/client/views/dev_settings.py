import streamlit as st
import os
from src.client.client_api import APIClient

def show_dev_settings(client: APIClient):
    st.markdown('<h1 class="title-gradient">System Settings & Developer Console</h1>', unsafe_allow_html=True)
    st.markdown("Inspect backend microservice parameters, configuration settings, and stream application log buffers.")

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("⚙️ Backend Coordination Coordinates")
        st.write(f"**REST API Gateway**: `{client.base_url}`")
        st.write(f"**Local Log Level**: `INFO` (Synchronized via config)")
        
        # Test connection endpoint
        if st.button("🔌 Ping API Backend Service", use_container_width=True):
            try:
                # Call root
                resp = client.get("/")
                if resp.status_code == 200:
                    st.success(f"Connection OK: {resp.json().get('service')}")
                else:
                    st.error(f"Backend offline or returned status: {resp.status_code}")
            except Exception as e:
                st.error(f"Cannot reach FastAPI backend server: {str(e)}")

        st.subheader("🛡️ Enterprise Security Indicators")
        st.write("**Hashing**: `bcrypt (Salt + Rounds: 12)`")
        st.write("**Token Payload**: `JWT Encrypted (Algo: HS256)`")
        st.write("**Transport Link**: `HTTP/1.1 (JSON schema validation active)`")

    with col2:
        st.subheader("🕒 Live Service Logger stream (app.log)")
        if os.path.exists("app.log"):
            try:
                with open("app.log", "r", encoding="utf-8") as f:
                    lines = f.readlines()
                    last_lines = lines[-20:] # read last 20 lines
                    st.code("".join(last_lines), language="text")
            except Exception as e:
                st.error(f"Failed to read logs: {str(e)}")
        else:
            st.warning("Log file 'app.log' is not available yet. Trigger generation to populate logs.")

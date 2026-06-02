import streamlit as st
from src.client.client_api import APIClient

def show_collaboration(client: APIClient):
    st.markdown('<h1 class="title-gradient">Team Collaboration</h1>', unsafe_allow_html=True)
    st.markdown("Organize shared workspaces, invite contributors, and assign editing credentials.")

    col1, col2 = st.columns([1, 2])

    with col1:
        st.subheader("📁 Create Workspace Team")
        new_name = st.text_input("Team Name", placeholder="e.g., Marketing Squad")
        if st.button("Initialize Team", use_container_width=True):
            if not new_name:
                st.warning("Please enter a team name.")
            else:
                resp = client.create_team(new_name)
                if resp.status_code == 200:
                    st.success(f"Team '{new_name}' created successfully!")
                    st.rerun()
                else:
                    st.error(resp.json().get("detail", "Failed to create team."))

        st.subheader("👥 Your Active Teams")
        t_resp = client.list_teams()
        if t_resp.status_code != 200:
            st.error("Failed to load teams list.")
            return
            
        teams = t_resp.json()
        if not teams:
            st.info("You don't belong to any teams yet.")
            selected_team_id = None
        else:
            team_names = {t["name"]: t["id"] for t in teams}
            selection = st.radio("Select Active Team Workspace", list(team_names.keys()))
            selected_team_id = team_names[selection]

    with col2:
        if selected_team_id:
            team_resp = client.get_team(selected_team_id)
            if team_resp.status_code == 200:
                team_data = team_resp.json()
                st.subheader(f"💼 Workspace: '{team_data['name']}'")
                
                # Add members section
                st.markdown("### ➕ Invite Contributor")
                col_inv1, col_inv2 = st.columns(2)
                with col_inv1:
                    invite_usr = st.text_input("Username or Email", key="invite_usr_in")
                with col_inv2:
                    invite_role = st.selectbox("Role Permission", ["admin", "editor", "viewer"])
                    
                if st.button("Send Invite", use_container_width=True):
                    if not invite_usr:
                        st.warning("Please enter a username or email.")
                    else:
                        inv_resp = client.add_team_member(selected_team_id, invite_usr, invite_role)
                        if inv_resp.status_code == 200:
                            st.success(f"User {invite_usr} successfully added to team workspace!")
                            st.rerun()
                        else:
                            st.error(inv_resp.json().get("detail", "Invitation failed."))

                # Members list
                st.markdown("### 👥 Team Seat Breakdown")
                members = team_data.get("members", [])
                for m in members:
                    m_col1, m_col2, m_col3 = st.columns([2, 1, 1])
                    with m_col1:
                        st.write(f"👤 **{m['username']}** ({m['email']})")
                    with m_col2:
                        st.write(f"🔑 Role: `{m['role'].upper()}`")
                    with m_col3:
                        if st.button("Remove Member", key=f"rem_mem_{m['user_id']}"):
                            rem_resp = client.remove_team_member(selected_team_id, m["user_id"])
                            if rem_resp.status_code == 200:
                                st.success("Member removed.")
                                st.rerun()
                            else:
                                st.error("Failed to remove member.")
            else:
                st.error("Failed to load workspace detail.")

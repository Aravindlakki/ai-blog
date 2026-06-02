import streamlit as st
import pandas as pd
from src.client.client_api import APIClient

def show_billing(client: APIClient):
    st.markdown('<h1 class="title-gradient">Billing & Token Operations</h1>', unsafe_allow_html=True)
    st.markdown("Manage subscription tiers, purchase word credits via our Stripe simulator, and retrieve invoices.")

    # 1. Fetch Subscription status
    sub_resp = client.get_subscription()
    if sub_resp.status_code != 200:
        st.error("Failed to load billing information.")
        return
        
    sub_data = sub_resp.json()
    st.markdown(f"💼 **Current Tier**: `{sub_data['plan'].upper()}` | 🪙 **Available Balance**: `{sub_data['credits_remaining']} words`")
    st.markdown("---")

    # Subscription Cards
    st.subheader("Plan Tiers & Limitations")
    p_col1, p_col2, p_col3 = st.columns(3)
    
    with p_col1:
        st.markdown("""
        <div style="border-radius:10px; border:1px solid rgba(255,255,255,0.05); background-color:rgba(255,255,255,0.01); padding:20px; text-align:center;">
            <h3>Free Plan</h3>
            <h2>$0 <span style="font-size:1rem; color:#64748b;">/month</span></h2>
            <p>• 5 blog posts / month</p>
            <p>• 5,000 words allocation</p>
            <p>• 1 team workspace seat</p>
            <p style="color:#64748b; font-size:0.85rem;">Standard access</p>
        </div>
        """, unsafe_allow_html=True)
        if sub_data['plan'] == "free":
            st.button("Current Active Plan", disabled=True, key="cur_free", use_container_width=True)
            
    with p_col2:
        st.markdown("""
        <div style="border-radius:10px; border:2px solid #6366f1; background-color:rgba(99, 102, 241, 0.05); padding:20px; text-align:center;">
            <h3 style="color:#6366f1;">Pro Writer</h3>
            <h2>$29 <span style="font-size:1rem; color:#94a3b8;">/month</span></h2>
            <p>• Unlimited blog posts</p>
            <p>• 100,000 words initial</p>
            <p>• 5 team workspace seats</p>
            <p>• REST API tokens</p>
        </div>
        """, unsafe_allow_html=True)
        if sub_data['plan'] != "pro":
            if st.button("Upgrade to Pro", key="up_pro", use_container_width=True):
                st.session_state.checkout_plan = "pro"
                st.session_state.checkout_price = 29.00
                st.session_state.checkout_type = "subscription"
        else:
            st.button("Current Active Plan", disabled=True, key="cur_pro", use_container_width=True)
            
    with p_col3:
        st.markdown("""
        <div style="border-radius:10px; border:1px solid #8b5cf6; background-color:rgba(139, 92, 246, 0.05); padding:20px; text-align:center;">
            <h3 style="color:#8b5cf6;">Enterprise SaaS</h3>
            <h2>$99 <span style="font-size:1rem; color:#94a3b8;">/month</span></h2>
            <p>• Unlimited blog posts</p>
            <p>• 1,000,000 words allocation</p>
            <p>• Unlimited seat licenses</p>
            <p>• Dedicated priority support</p>
        </div>
        """, unsafe_allow_html=True)
        if sub_data['plan'] != "enterprise":
            if st.button("Upgrade to Enterprise", key="up_ent", use_container_width=True):
                st.session_state.checkout_plan = "enterprise"
                st.session_state.checkout_price = 99.00
                st.session_state.checkout_type = "subscription"
        else:
            st.button("Current Active Plan", disabled=True, key="cur_ent", use_container_width=True)

    st.markdown("---")

    # Layout: Checkout Simulator vs History lists
    checkout_col, log_col = st.columns(2)
    
    with checkout_col:
        # Checkout gateway view
        if "checkout_plan" in st.session_state and st.session_state.checkout_plan:
            st.subheader("💳 Stripe Simulated Checkout Portal")
            st.info(f"Checkout Item: Upgrade to **{st.session_state.checkout_plan.upper()}** — Total due: **${st.session_state.checkout_price}**")
            
            # Dummy credit card input
            cc_name = st.text_input("Cardholder Name", placeholder="John Doe")
            cc_number = st.text_input("Credit Card Number", placeholder="4111 2222 3333 4444")
            col_cc1, col_cc2 = st.columns(2)
            with col_cc1:
                cc_exp = st.text_input("Expiration", placeholder="MM/YY")
            with col_cc2:
                cc_cvv = st.text_input("CVV", type="password", placeholder="123")
                
            col_checkout_btn1, col_checkout_btn2 = st.columns(2)
            with col_checkout_btn1:
                if st.button(f"Pay ${st.session_state.checkout_price} via Stripe", use_container_width=True):
                    if not cc_name or not cc_number:
                        st.warning("Please fill out simulated card credentials.")
                    else:
                        with st.spinner("Processing gateway callback..."):
                            resp = client.upgrade_plan(st.session_state.checkout_plan)
                            if resp.status_code == 200:
                                st.success("🎉 Payment verified. Plan updated!")
                                del st.session_state.checkout_plan
                                st.rerun()
                            else:
                                st.error("Simulated transaction rejected.")
            with col_checkout_btn2:
                if st.button("Cancel Payment", use_container_width=True):
                    del st.session_state.checkout_plan
                    st.rerun()
        else:
            # Credit purchase form
            st.subheader("🪙 Purchase Additional Credits")
            st.markdown("Buy word credits directly at a rate of **$0.20 per 1,000 words**.")
            
            buy_amount = st.number_input("Word count credit to buy", min_value=10000, max_value=500000, value=50000, step=10000)
            cost_estimation = round((buy_amount / 1000) * 0.20, 2)
            st.write(f"Estimated Price: **${cost_estimation}**")
            
            if st.button("Open Purchase Portal", use_container_width=True):
                st.session_state.checkout_plan = f"{buy_amount} credits"
                st.session_state.checkout_price = cost_estimation
                # In backend we call credits purchase
                st.session_state.purchase_credits_flag = buy_amount
                
        # Purchase Credits trigger
        if "purchase_credits_flag" in st.session_state and "checkout_plan" in st.session_state:
            st.subheader("💳 Credit Card Checkout Portal")
            st.info(f"Simulating Stripe charge for **{st.session_state.checkout_plan}** — Total due: **${st.session_state.checkout_price}**")
            cc_name = st.text_input("Cardholder Name", key="cc_name_buy")
            cc_number = st.text_input("Card Number", key="cc_num_buy")
            
            buy_col1, buy_col2 = st.columns(2)
            with buy_col1:
                if st.button("Charge Card via Stripe", use_container_width=True):
                    if not cc_name or not cc_number:
                        st.warning("Please fill out simulated card fields.")
                    else:
                        with st.spinner("Processing purchase..."):
                            resp = client.purchase_credits(st.session_state.purchase_credits_flag)
                            if resp.status_code == 200:
                                st.success("Word credits loaded successfully!")
                                del st.session_state.purchase_credits_flag
                                del st.session_state.checkout_plan
                                st.rerun()
                            else:
                                st.error("Credit purchase failed.")
            with buy_col2:
                if st.button("Cancel Portal", use_container_width=True):
                    del st.session_state.purchase_credits_flag
                    del st.session_state.checkout_plan
                    st.rerun()

    with log_col:
        st.subheader("🧾 Invoice History")
        inv_resp = client.get_invoices()
        if inv_resp.status_code == 200:
            invoices = inv_resp.json()
            if not invoices:
                st.info("No invoices found.")
            else:
                df_inv = pd.DataFrame(invoices)
                df_inv.columns = ["Invoice ID", "Amount ($)", "Status", "Date"]
                st.dataframe(df_inv, use_container_width=True)
        else:
            st.error("Failed to load invoice listings.")

        st.subheader("🕒 Transactions Logs")
        tx_resp = client.get_transactions()
        if tx_resp.status_code == 200:
            txs = tx_resp.json()
            if not txs:
                st.info("No credit transactions recorded.")
            else:
                df_tx = pd.DataFrame(txs)
                # Keep critical logs
                df_tx.columns = ["TX ID", "Credits", "Type", "Reason", "Timestamp"]
                st.dataframe(df_tx, use_container_width=True)
        else:
            st.error("Failed to load transaction records.")

import streamlit as st
import db

# Configure the browser tab title
st.set_page_config(page_title="Blood Bank Registry — Step 5 Test")
st.title("Step 5: Live Connection Test")

# Check if the user is already logged in
if "user_email" not in st.session_state:
    st.subheader("Staff Login")
    # Using st.form ensures both Email and Password are sent together when submitted
    with st.form("login_form"):
        email = st.text_input("Email", placeholder="admin@bloodbank.com")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Log In")

    if submitted:
        ok, msg = db.login(email.strip(), password)
        if ok:
            st.success(msg)
            st.rerun()  # Refresh the page to show the logged-in test
        else:
            st.error(msg)
else:
    st.success(f"Logged in as: {st.session_state['user_email']}")

    # Test reading from Supabase with RLS enabled
    try:
        low_stock = db.get_low_stock()
        st.info(f"Supabase connected! Low-stock combinations detected: {len(low_stock)}")
    except Exception as e:
        st.error(f"Database read failed: {e}")

    if st.button("Log Out"):
        db.logout()
        st.rerun()

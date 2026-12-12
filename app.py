import base64
from pathlib import Path
import streamlit as st
import db

# Set the browser tab title, tab icon (our logo), and wide page layout
st.set_page_config(
    page_title="Blood Bank Registry",
    page_icon="assets/logo.png",
    layout="wide",
)


def load_logo_base64() -> str:
    """Read assets/logo.png and convert it to base64 text so HTML <img> can display it."""
    logo_path = Path(__file__).parent / "assets" / "logo.png"
    return base64.b64encode(logo_path.read_bytes()).decode("utf-8")


def render_login_screen() -> None:
    """Display the borderless login screen with live glowing ECG lines and no scrollbar."""
    logo_b64 = load_logo_base64()

    # Inject custom CSS and our background SVG:
    # 1. Remove Streamlit's top header and lock viewport height so there is NO scrollbar
    # 2. Hide Streamlit's built-in "Press Enter to submit form" hint inside text boxes
    # 3. Draw 3 full-screen ECG heartbeat tracks with glowing crimson pulses moving left-to-right
    st.markdown(
        """
        <style>
        /* Hide the default Streamlit top bar completely on the login screen */
        header[data-testid="stHeader"] { display: none; }

        /* Lock the page to the exact screen height so no vertical/horizontal scrollbar appears */
        html, body, [data-testid="stAppViewContainer"] {
            height: 100vh !important;
            overflow: hidden !important;
        }
        .block-container {
            padding-top: 2.2rem !important;
            padding-bottom: 0 !important;
        }

        /* Hide the "Press Enter to submit form" hint that Streamlit shows inside form inputs */
        div[data-testid="InputInstructions"] {
            display: none !important;
        }

        /* Fixed full-screen layer for the background heartbeat lines and bottom glow */
        .ecg-bg {
            position: fixed;
            inset: 0;
            width: 100vw;
            height: 100vh;
            pointer-events: none; /* Lets mouse clicks pass straight through to the form */
            z-index: 0;
            overflow: hidden;
        }
        /* Soft crimson horizon glow rising from the bottom edge of the screen */
        .horizon-glow {
            position: fixed;
            bottom: -90px;
            left: 0;
            right: 0;
            height: 320px;
            background: radial-gradient(ellipse at 50% 100%, rgba(244, 63, 94, 0.22), transparent 70%);
            pointer-events: none;
            z-index: 0;
        }

        /* Keep the login title and form sitting above the background SVG */
        [data-testid="stAppViewContainer"] > .main {
            position: relative;
            z-index: 1;
        }

        /* Gentle 3.2s breathing glow on the logo */
        @keyframes logoBreathe {
            0%, 100% { filter: drop-shadow(0 0 6px rgba(244, 63, 94, 0.25)); transform: scale(1); }
            50%      { filter: drop-shadow(0 0 16px rgba(244, 63, 94, 0.55)); transform: scale(1.025); }
        }
        .login-logo {
            animation: logoBreathe 3.2s ease-in-out infinite;
        }

        /* Keyframe animation that slides the glowing dash along the SVG path */
        @keyframes ecgSweep {
            0%   { stroke-dashoffset: 1400; }
            100% { stroke-dashoffset: -1400; }
        }

        /* Each pulse uses a slightly different speed and soft crimson glow */
        .ecg-pulse-1 {
            stroke-dasharray: 220 1180;
            animation: ecgSweep 5.2s linear infinite;
            filter: drop-shadow(0 0 8px rgba(244, 63, 94, 0.85));
        }
        .ecg-pulse-2 {
            stroke-dasharray: 260 1140;
            animation: ecgSweep 6.4s linear infinite;
            filter: drop-shadow(0 0 10px rgba(244, 63, 94, 0.9));
        }
        .ecg-pulse-3 {
            stroke-dasharray: 200 1200;
            animation: ecgSweep 4.8s linear infinite;
            filter: drop-shadow(0 0 8px rgba(244, 63, 94, 0.85));
        }

        /* Centered header block with a soft dark fade behind it for crisp text contrast */
        .login-header {
            text-align: center;
            padding: 8px 12px 14px 12px;
            background: radial-gradient(circle, rgba(24,24,27,0.92) 45%, rgba(24,24,27,0) 100%);
        }
        .login-title {
            font-size: 1.85rem;
            font-weight: 700;
            color: #FAFAFA;
            margin: 12px 0 6px 0;
            line-height: 1.25;
        }
        .login-sub {
            font-size: 0.95rem;
            color: #A1A1AA;
            line-height: 1.45;
            margin-bottom: 4px;
        }

        /* Style Email and Password boxes to match our flat, borderless dark look */
        div[data-testid="stTextInput"] input {
            background-color: #27272A !important;
            border: none !important;
            border-radius: 8px !important;
            padding: 0.65rem 0.85rem !important;
            text-align: center !important;
        }
        /* Offset the eye-icon width on Password (whether hidden or revealed) so text stays centered */
        div[data-baseweb="input"]:has(button) input {
            padding-left: 2.6rem !important;
        }
        /* Subtle crimson focus ring around whichever input box is active */
        div[data-baseweb="input"] {
            border: 1px solid transparent !important;
            border-radius: 8px !important;
            transition: border-color 0.2s ease, box-shadow 0.2s ease;
        }
        div[data-baseweb="input"]:focus-within {
            border-color: rgba(244, 63, 94, 0.65) !important;
            box-shadow: 0 0 14px rgba(244, 63, 94, 0.25) !important;
        }
        /* Soft crimson glow when hovering over the Sign In button */
        div[data-testid="stFormSubmitButton"] button {
            transition: box-shadow 0.2s ease;
        }
        div[data-testid="stFormSubmitButton"] button:hover {
            box-shadow: 0 0 22px rgba(244, 63, 94, 0.45) !important;
        }
        /* Two identical shake keyframes so alternating between them replays on every failed attempt */
        @keyframes shakeA {
            0%, 100% { transform: translateX(0); }
            20%      { transform: translateX(-10px); }
            40%      { transform: translateX(10px); }
            60%      { transform: translateX(-7px); }
            80%      { transform: translateX(7px); }
        }
        @keyframes shakeB {
            0%, 100% { transform: translateX(0); }
            20%      { transform: translateX(-10px); }
            40%      { transform: translateX(10px); }
            60%      { transform: translateX(-7px); }
            80%      { transform: translateX(7px); }
        }
        </style>

        <!-- Soft bottom crimson horizon glow + existing 3 glowing ECG heartbeat rows -->
        <div class="horizon-glow"></div>
        <div class="ecg-bg">
          <svg width="100%" height="100%" viewBox="0 0 1280 720" preserveAspectRatio="none" fill="none">
            <!-- Row 1 -->
            <polyline points="0,120 180,120 205,120 220,85 236,155 252,95 266,120 620,120 645,120 660,82 676,158 692,92 706,120 1050,120 1075,120 1090,85 1106,155 1122,95 1136,120 1280,120"
                      stroke="#F43F5E" stroke-opacity="0.08" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
            <polyline class="ecg-pulse-1"
                      points="0,120 180,120 205,120 220,85 236,155 252,95 266,120 620,120 645,120 660,82 676,158 692,92 706,120 1050,120 1075,120 1090,85 1106,155 1122,95 1136,120 1280,120"
                      stroke="#F43F5E" stroke-opacity="0.45" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>

            <!-- Row 2 -->
            <polyline points="0,360 110,360 135,360 152,315 170,405 188,330 204,360 520,360 545,360 562,315 580,405 598,330 614,360 960,360 985,360 1002,315 1020,405 1038,330 1054,360 1280,360"
                      stroke="#F43F5E" stroke-opacity="0.08" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>
            <polyline class="ecg-pulse-2"
                      points="0,360 110,360 135,360 152,315 170,405 188,330 204,360 520,360 545,360 562,315 580,405 598,330 614,360 960,360 985,360 1002,315 1020,405 1038,330 1054,360 1280,360"
                      stroke="#F43F5E" stroke-opacity="0.45" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"/>

            <!-- Row 3 -->
            <polyline points="0,600 260,600 285,600 300,565 316,635 332,575 346,600 740,600 765,600 780,565 796,635 812,575 826,600 1120,600 1145,600 1160,565 1176,635 1192,575 1206,600 1280,600"
                      stroke="#F43F5E" stroke-opacity="0.08" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
            <polyline class="ecg-pulse-3"
                      points="0,600 260,600 285,600 300,565 316,635 332,575 346,600 740,600 765,600 780,565 796,635 812,575 826,600 1120,600 1145,600 1160,565 1176,635 1192,575 1206,600 1280,600"
                      stroke="#F43F5E" stroke-opacity="0.45" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>
          </svg>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Use 3 columns to place the login block neatly in the center of the screen
    _, center, _ = st.columns([1.2, 1.1, 1.2])
    with center:
        # Render our centered logo, title, and subtitle
        st.markdown(
            f"""
            <div class="login-header">
                <img class="login-logo" src="data:image/png;base64,{logo_b64}" width="120" />
                <div class="login-title">Blood Bank Registry</div>
                <div class="login-sub">Sign in with your authorized credentials</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Borderless st.form guarantees Email and Password are sent together when submitted
        with st.form("login_form", border=False):
            email = st.text_input("Email", placeholder="admin@bloodbank.com")
            password = st.text_input("Password", type="password", placeholder="Enter your password")
            submitted = st.form_submit_button("Sign In", type="primary", use_container_width=True)

        # Verify credentials through db.login() when Sign In is clicked
        if submitted:
            # Fail instantly if boxes are empty instead of waiting on a network call
            if not email.strip() or not password:
                ok, msg = False, "Login failed: You must provide either an email and a password"
            else:
                # Show a clean loading spinner while Supabase verifies the credentials
                with st.spinner("Verifying credentials..."):
                    ok, msg = db.login(email.strip(), password)

            if ok:
                st.session_state.pop("fail_count", None)
                st.rerun()  # Reload page so the logged-in view appears immediately
            else:
                # Increment fail counter and alternate shakeA / shakeB so CSS replays every time
                count = st.session_state.get("fail_count", 0) + 1
                st.session_state["fail_count"] = count
                anim = "shakeA" if count % 2 == 1 else "shakeB"
                st.markdown(
                    f"<style>div[data-testid='stForm'] {{ animation: {anim} 0.18s linear; }}</style>",
                    unsafe_allow_html=True,
                )
                st.error(msg)


# ============================================================
# MAIN APP ENTRYPOINT
# ============================================================

# Show the login screen if no staff user is signed in yet
if "user_email" not in st.session_state:
    render_login_screen()
else:
    # Temporary logged-in screen until we build Phase 3 Step 2 (Dashboard)
    st.success(f"Logged in as: {st.session_state['user_email']}")
    if st.button("Log Out"):
        db.logout()
        st.rerun()

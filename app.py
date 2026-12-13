import base64
from datetime import date
import html
import io
from pathlib import Path
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components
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
                st.session_state["sync_cookie"] = True  # Save cookie once the Dashboard renders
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
# DASHBOARD & AUTHENTICATED APP (PHASE 3, STEP 2)
# ============================================================

def inject_app_styles() -> None:
    """Apply the minimalist luxury dark theme and auto-hide hover sidebar."""
    st.markdown(
        """
        <style>
        /* Hide Streamlit's top header, toolbar, footer & input hints */
        header[data-testid="stHeader"], [data-testid="stToolbar"], div[data-testid="InputInstructions"] {
            display: none !important;
            height: 0 !important;
        }
        #MainMenu, footer { visibility: hidden; }
        html, body, [data-testid="stAppViewContainer"], [data-testid="stMain"] {
            height: 100vh !important;
            overflow: hidden !important;
        }
        /* Remove empty vertical gaps from hidden <style> and 0px cookie blocks */
        div[data-testid="stElementContainer"]:has(style),
        div[data-testid="stElementContainer"]:has(iframe[height="0"]) {
            display: none !important;
        }
        [data-testid="stMainBlockContainer"], .block-container {
            max-width: 1240px !important;
            margin: 0 auto !important;
            padding: 6vh 2.2rem 2rem 2.2rem !important;
        }

        /* ---- AUTO-HIDE HOVER SIDEBAR ---- */
        /* Tucked to a sleek 54px strip by default; expands smoothly to 256px on hover */
        section[data-testid="stSidebar"] {
            background-color: #141417 !important;
            border-right: 1px solid #27272A !important;
            width: 54px !important;
            min-width: 54px !important;
            max-width: 54px !important;
            transition: width 0.24s ease, min-width 0.24s ease, max-width 0.24s ease !important;
            overflow: hidden !important;
        }
        /* Remove sidebar inner scrollbar completely */
        [data-testid="stSidebarContent"] {
            overflow: hidden !important;
            height: 100vh !important;
        }
        section[data-testid="stSidebar"]:hover {
            width: 256px !important;
            min-width: 256px !important;
            max-width: 256px !important;
        }
        /* Hide sidebar text/buttons cleanly while collapsed; reveal smoothly on hover */
        section[data-testid="stSidebar"] > div {
            opacity: 0;
            transition: opacity 0.18s ease;
            white-space: nowrap;
        }
        section[data-testid="stSidebar"]:hover > div {
            opacity: 1;
        }
        /* Subtle glowing crimson indicator strip on the left edge when collapsed */
        section[data-testid="stSidebar"]::after {
            content: "";
            position: absolute;
            top: 50%;
            right: 0;
            transform: translateY(-50%);
            width: 3px;
            height: 44px;
            border-radius: 4px 0 0 4px;
            background: #F43F5E;
            opacity: 0.75;
            transition: opacity 0.2s ease;
        }
        section[data-testid="stSidebar"]:hover::after {
            opacity: 0;
        }

        /* Hide Streamlit's built-in << collapse button since hover opens/closes the sidebar */
        [data-testid="stSidebarCollapseButton"] { display: none !important; }

        /* Sleek minimalist luxury card style ONLY for the sidebar Profile button */
        div:has(.profile-marker) + div[data-testid="stElementContainer"] button {
            background: linear-gradient(135deg, #1E1E24 0%, #17171B 100%) !important;
            border: 1px solid #2A2A32 !important;
            border-left: 2px solid #F43F5E !important;
            border-radius: 10px !important;
            padding: 0.65rem 0.9rem !important;
            color: #F4F4F5 !important;
            font-size: 0.82rem !important;
            font-weight: 500 !important;
            justify-content: space-between !important;
            margin-bottom: 6px !important;
            transition: all 0.2s ease !important;
        }
        div:has(.profile-marker) + div[data-testid="stElementContainer"] button:hover {
            background: #23232A !important;
            border-color: rgba(244, 63, 94, 0.55) !important;
            box-shadow: 0 4px 14px rgba(244, 63, 94, 0.12) !important;
        }

        /* Sidebar navigation buttons */
        section[data-testid="stSidebar"] div[data-testid="stButton"] button {
            width: 100%;
            justify-content: flex-start;
            background: transparent;
            border: 1px solid transparent;
            color: #A1A1AA;
            border-radius: 8px;
            padding: 0.5rem 0.75rem;
            font-size: 0.88rem;
            transition: all 0.18s ease;
        }
        section[data-testid="stSidebar"] div[data-testid="stButton"] button:hover {
            background: #27272A;
            color: #FAFAFA;
        }
        section[data-testid="stSidebar"] div[data-testid="stButton"] button[kind="primary"] {
            background: #27272A !important;
            color: #FAFAFA !important;
            border-left: 2px solid #F43F5E !important;
            font-weight: 600 !important;
        }

        /* ---- MINIMALIST LUXURY CARDS ---- */
        .dash-title { font-size: 1.55rem; font-weight: 600; color: #F43F5E; letter-spacing: -0.4px; margin: 0 0 14px 0; }

        .kpi-card {
            background: #1F1F23;
            border: 1px solid #2A2A30;
            border-radius: 12px;
            padding: 18px 20px;
            transition: border-color 0.2s ease, box-shadow 0.2s ease;
        }
        .kpi-card:hover {
            border-color: var(--kpi-color) !important;
            box-shadow: 0 0 18px color-mix(in srgb, var(--kpi-color) 26%, transparent) !important;
        }
        .kpi-top {
            display: flex;
            align-items: center;
            gap: 8px;
            font-size: 0.82rem;
            color: #A1A1AA;
            font-weight: 500;
            margin-bottom: 10px;
        }
        .kpi-dot { width: 7px; height: 7px; border-radius: 50%; display: inline-block; }
        .kpi-val { font-size: 2rem; font-weight: 600; color: #FAFAFA; letter-spacing: -0.5px; line-height: 1.1; }

        /* Smooth transitions across all buttons, inputs, dropdowns, and dialogs */
        @keyframes dialogPop {
            from { opacity: 0; transform: scale(0.97) translateY(6px); }
            to   { opacity: 1; transform: scale(1) translateY(0); }
        }
        div[data-testid="stDialog"],
        div[data-baseweb="modal"],
        div[data-baseweb="modal"] > div:first-child {
            background-color: rgba(0, 0, 0, 0.92) !important;
            backdrop-filter: blur(8px) !important;
            overflow: hidden !important;
        }
        div[role="dialog"] {
            margin-top: 7vh !important;
            background-color: #18181B !important;
            border: 1px solid #2A2A30 !important;
            border-radius: 14px !important;
            box-shadow: 0 24px 80px rgba(0, 0, 0, 0.9) !important;
            animation: dialogPop 0.2s ease-out !important;
        }
        div[data-baseweb="popover"], ul[role="listbox"] {
            background-color: #1F1F23 !important;
            border: 1px solid #2A2A30 !important;
            border-radius: 10px !important;
            animation: dialogPop 0.15s ease-out !important;
        }
        li[role="option"] {
            transition: background-color 0.15s ease !important;
        }
        li[role="option"]:hover {
            background-color: #27272A !important;
        }
        div[data-testid="stButton"] button,
        div[data-testid="stDownloadButton"] button,
        div[data-baseweb="select"] > div {
            transition: all 0.2s ease !important;
        }

        /* Profile page card */
        .profile-detail-card {
            background: #1F1F23;
            border: 1px solid #2A2A30;
            border-radius: 14px;
            padding: 26px 28px;
            max-width: 540px;
        }
        .profile-row {
            display: flex;
            justify-content: space-between;
            padding: 12px 0;
            border-bottom: 1px solid #26262C;
            font-size: 0.88rem;
        }
        .profile-row:last-child { border-bottom: none; }
        .profile-lbl { color: #71717A; }
        .profile-val { color: #FAFAFA; font-weight: 500; }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_sidebar() -> None:
    """Render the auto-hide left sidebar with navigation and the bottom profile card."""
    logo_b64 = load_logo_base64()
    st.session_state.setdefault("page", "Dashboard")
    current_page = st.session_state["page"]
    user_email = st.session_state.get("user_email", "staff@bloodbank.com")
    initial = user_email[0].upper() if user_email else "S"

    with st.sidebar:
        # Brand header with logo + full name "Blood Bank Registry"
        st.markdown(
            f"""
            <div style="display:flex;align-items:center;gap:10px;padding:4px 4px 22px 4px;">
                <img src="data:image/png;base64,{logo_b64}" width="30" />
                <span style="font-weight:600;font-size:0.95rem;color:#FAFAFA;">Blood Bank Registry</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Navigation menu items
        for page_name in ["Dashboard", "Donors & Stock", "Hospital Requests", "Audit Log"]:
            btn_type = "primary" if current_page == page_name else "secondary"
            if st.button(page_name, key=f"nav_{page_name}", type=btn_type, use_container_width=True):
                st.session_state["page"] = page_name
                st.rerun()

        # Spacer to push the profile card and Log Out to the bottom without causing a sidebar scrollbar
        st.markdown("<div style='height: 75px;'></div>", unsafe_allow_html=True)
        st.markdown("<hr style='border:none;border-top:1px solid #222227;margin:6px 0 10px 0;'/>", unsafe_allow_html=True)

        # Marker so CSS styles ONLY the Profile Card button below as a sleek luxury card
        st.markdown('<span class="profile-marker"></span>', unsafe_allow_html=True)
        short_email = user_email if len(user_email) <= 21 else user_email[:18] + "..."
        profile_type = "primary" if current_page == "Profile" else "secondary"
        if st.button(f"{short_email}  ›", key="nav_profile", type=profile_type, use_container_width=True):
            st.session_state["page"] = "Profile"
            st.rerun()

        # Log Out button
        if st.button("Log Out", key="nav_logout", use_container_width=True):
            db.logout()
            st.session_state.pop("page", None)
            st.session_state["clear_cookie"] = True
            st.rerun()


def render_table_card(
    title: str,
    headers: list[str],
    body_html: str,
    empty_msg: str,
    search_id: str | None = None,
    search_placeholder: str = "Search...",
    card_height: int = 402,
) -> None:
    """Shared minimalist transparent table card with optional 0ms live keystroke search."""
    th_html = "".join(f"<th>{html.escape(h)}</th>" for h in headers)
    tbody = body_html or f'<tr><td colspan="{len(headers)}" style="color:#71717A;">{html.escape(empty_msg)}</td></tr>'

    search_html = (
        f'<input id="{search_id}" class="search" type="text" autocomplete="off" '
        f'placeholder="{html.escape(search_placeholder)}" oninput="filterRows()" />'
        if search_id else ""
    )
    js_html = (
        f"""<script>
        function filterRows() {{
          const q = document.getElementById('{search_id}').value.trim().toLowerCase();
          const rows = document.getElementById('tb').rows;
          for (let i = 0; i < rows.length; i++) {{
            const txt = rows[i].innerText.toLowerCase();
            rows[i].style.display = (!q || txt.includes(q)) ? '' : 'none';
          }}
        }}
        </script>"""
        if search_id else ""
    )

    components.html(
        f"""
        <!DOCTYPE html>
        <html>
        <head>
        <style>
          * {{ box-sizing: border-box; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Inter, sans-serif; }}
          html, body {{ margin: 0; padding: 1px; background: #18181B; color: #FAFAFA; overflow: hidden; }}
          .card {{
            background: #18181B;
            border: 1px solid #2A2A30;
            border-radius: 12px;
            padding: 16px 20px;
            height: {card_height}px;
            display: flex;
            flex-direction: column;
          }}
          .head {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin-bottom: 12px;
            min-height: 36px;
          }}
          .title {{ font-size: 0.92rem; font-weight: 600; color: #FAFAFA; }}
          .search {{
            width: 36px;
            height: 36px;
            background-color: transparent;
            background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='15' height='15' viewBox='0 0 24 24' fill='none' stroke='%23E4E4E7' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Ccircle cx='11' cy='11' r='7.5'/%3E%3Cline x1='21' y1='21' x2='16.5' y2='16.5'/%3E%3C/svg%3E");
            background-repeat: no-repeat;
            background-position: center center;
            border: 1px solid #2E2E35;
            border-radius: 8px;
            color: #FAFAFA;
            font-size: 0.82rem;
            padding: 0;
            outline: none;
            cursor: pointer;
            transition: width 0.22s ease, border-color 0.2s ease;
          }}
          .search::placeholder {{ color: transparent; }}
          .search:focus, .search:not(:placeholder-shown) {{
            width: 215px;
            background-position: 11px center;
            padding: 0 10px 0 34px;
            border-color: rgba(244, 63, 94, 0.55);
            cursor: text;
          }}
          .search:focus::placeholder {{ color: #71717A; }}
          .search:-webkit-autofill {{
            -webkit-box-shadow: 0 0 0 100px #18181B inset !important;
            -webkit-text-fill-color: #FAFAFA !important;
          }}
          .scroll {{
            flex: 1;
            overflow-y: auto;
            border: 1px solid #2A2A30;
            border-radius: 6px;
          }}
          .scroll::-webkit-scrollbar {{ width: 5px; }}
          .scroll::-webkit-scrollbar-track {{ background: transparent; }}
          .scroll::-webkit-scrollbar-thumb {{ background: #3F3F46; border-radius: 999px; }}
          .scroll::-webkit-scrollbar-thumb:hover {{ background: #F43F5E; }}
          table {{ width: 100%; border-collapse: separate; border-spacing: 0; font-size: 0.85rem; }}
          th {{
            text-align: left; color: #71717A; font-weight: 500; padding: 9px 12px;
            border-bottom: 1px solid #2A2A30; font-size: 0.72rem;
            text-transform: uppercase; letter-spacing: 0.5px; background: transparent;
          }}
          td {{ padding: 10px 12px; border-bottom: 1px solid #26262C; color: #D4D4D8; }}
          tr:last-child td {{ border-bottom: none; }}
          .st-low {{ color: #FB7185; font-weight: 500; }}
          .st-ok  {{ color: #34D399; font-weight: 500; }}
          .st-amb {{ color: #FBBF24; font-weight: 500; }}
          .st-cyn {{ color: #22D3EE; font-weight: 500; }}
        </style>
        </head>
        <body>
          <div class="card">
            <div class="head">
              <div class="title">{html.escape(title)}</div>
              {search_html}
            </div>
            <div class="scroll">
              <table>
                <thead><tr>{th_html}</tr></thead>
                <tbody id="tb">{tbody}</tbody>
              </table>
            </div>
          </div>
          {js_html}
        </body>
        </html>
        """,
        height=card_height + 4,
    )


def render_dashboard() -> None:
    """Display the minimalist luxury Blood Bank Overview dashboard."""
    # Run expiry cleanup + initial Supabase fetch ONCE per session so filtering/clicks are instant (<10ms)
    if not st.session_state.get("dash_loaded"):
        db.expire_old_units()
        st.session_state["cached_units"] = db.get_blood_units()
        st.session_state["cached_requests"] = db.get_requests()
        st.session_state["dash_loaded"] = True

    today = date.today()
    today_str = today.isoformat()
    units = st.session_state["cached_units"]
    requests = st.session_state["cached_requests"]

    # Compute Available unexpired units, Expiring Soon, and Low Stock from memory (0ms)
    available_units = [u for u in units if u["status"] == "Available" and u["expires_on"] >= today_str]
    pending_orders = [r for r in requests if r["status"] in ("Pending", "Partial")]

    expiring = []
    counts: dict[tuple[str, str], int] = {}
    for u in available_units:
        # Count per (blood_group, component)
        key = (u["blood_group"], u["component"])
        counts[key] = counts.get(key, 0) + 1
        # Check if expiring within 2 days (Platelets) or 7 days (Red Cells / Plasma)
        days_left = (date.fromisoformat(u["expires_on"]) - today).days
        limit = 2 if u["component"] == "Platelets" else 7
        if 0 <= days_left <= limit:
            expiring.append({**u, "days_left": days_left})

    # Sort expiring units strictly soonest-first, then by unit ID
    expiring.sort(key=lambda x: (x["days_left"], x["id"]))

    low_stock_count = sum(
        1 for grp in db.BLOOD_GROUPS for comp in db.COMPONENTS if counts.get((grp, comp), 0) < 5
    )

    # Page header (clean title only, no Refresh button)
    st.markdown('<div class="dash-title">Registry Dashboard</div>', unsafe_allow_html=True)

    # Row 1: 4 clean KPI cards (each glows with its own channel color on hover)
    kpis = [
        ("Available Units", len(available_units), "#10B981"),
        ("Units Near Expiry", len(expiring), "#F59E0B"),
        ("Low Stock Alerts", low_stock_count, "#F43F5E"),
        ("Pending Hospital Orders", len(pending_orders), "#06B6D4"),
    ]
    cols = st.columns(4)
    for col, (label, value, color) in zip(cols, kpis):
        with col:
            st.markdown(
                f"""
                <div class="kpi-card" style="--kpi-color: {color};">
                    <div class="kpi-top"><span class="kpi-dot" style="background:{color};"></span>{label}</div>
                    <div class="kpi-val">{value}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.markdown("<div style='height: 20px;'></div>", unsafe_allow_html=True)

    # Row 2: Two clean panels — Blood Stock table (left) & Urgent Expiry Schedule (right)
    left_col, right_col = st.columns([1.35, 1])

    with left_col:
        rows_html = []
        for grp in db.BLOOD_GROUPS:
            for comp in db.COMPONENTS:
                qty = counts.get((grp, comp), 0)
                status_cls = "st-low" if qty < 5 else "st-ok"
                status_txt = "Low Stock" if qty < 5 else "Healthy"
                rows_html.append(
                    f"<tr><td><b>{html.escape(grp)}</b></td><td>{html.escape(comp)}</td>"
                    f"<td>{qty}</td><td class='{status_cls}'>{status_txt}</td></tr>"
                )
        render_table_card(
            title="Blood Stock",
            headers=["Blood Group", "Component", "Units", "Status"],
            body_html="".join(rows_html),
            empty_msg="No blood stock found.",
            search_id="q_stock",
            search_placeholder="Search group or component...",
        )

    with right_col:
        exp_rows = []
        for u in expiring:
            days = u["days_left"]
            day_label = "Today" if days == 0 else ("1 day" if days == 1 else f"{days} days")
            day_cls = "st-low" if days <= 2 else "st-amb"
            exp_rows.append(
                f"<tr><td>#{u['id']}</td><td><b>{html.escape(u['blood_group'])}</b></td>"
                f"<td>{html.escape(u['component'])}</td><td class='{day_cls}'>{day_label}</td></tr>"
            )
        render_table_card(
            title="Urgent Expiry Schedule",
            headers=["Unit", "Group", "Component", "Expires In"],
            body_html="".join(exp_rows),
            empty_msg="No units near expiry right now.",
        )


# ============================================================
# DONORS & STOCK PAGE (PHASE 3, STEP 3)
# ============================================================

@st.dialog("Register New Donor")
def donor_dialog() -> None:
    """Popup modal to register a new blood donor."""
    with st.form("register_donor_form", border=False):
        name = st.text_input("Full Name", placeholder="Aarav Sharma")
        phone = st.text_input("Phone Number", placeholder="9876543210")
        blood_group = st.selectbox("Blood Group", db.BLOOD_GROUPS)
        consent = st.checkbox("Donor consent signed")
        submitted = st.form_submit_button("Save Donor", type="primary", use_container_width=True)

    if submitted:
        if not name.strip() or not phone.strip():
            st.error("Please enter both name and phone number.")
            return
        db.add_donor(name, phone, blood_group, consent)
        st.session_state.pop("cached_donors", None)
        st.session_state["dash_loaded"] = False
        st.rerun()


@st.dialog("Log Donation & Create Blood Unit")
def donation_dialog(donors: list[dict]) -> None:
    """Popup modal to record a donation and automatically create a blood unit."""
    if not donors:
        st.warning("Register a donor first before logging a donation.")
        return

    options = {f"#{d['id']} — {d['name']} ({d['blood_group']})": d["id"] for d in donors}
    with st.form("log_donation_form", border=False):
        selected_label = st.selectbox("Select Donor", list(options.keys()))
        component = st.selectbox("Component", db.COMPONENTS)
        submitted = st.form_submit_button("Create Blood Unit", type="primary", use_container_width=True)

    if submitted:
        ok, msg = db.add_donation_and_unit(options[selected_label], component)
        if ok:
            st.session_state["dash_loaded"] = False
            st.rerun()
        else:
            st.error(msg)


def render_donors_and_stock() -> None:
    """Display the Donors & Stock workspace with popup forms and Excel export."""
    if "cached_donors" not in st.session_state:
        st.session_state["cached_donors"] = db.get_donors()
    if not st.session_state.get("dash_loaded"):
        db.expire_old_units()
        st.session_state["cached_units"] = db.get_blood_units()
        st.session_state["cached_requests"] = db.get_requests()
        st.session_state["dash_loaded"] = True

    donors = st.session_state["cached_donors"]
    units = st.session_state["cached_units"]

    hdr_col, b1_col, b2_col, b3_col = st.columns([2.6, 1.1, 1.1, 1.1])
    with hdr_col:
        st.markdown('<div class="dash-title" style="margin-bottom:0;">Donors &amp; Stock</div>', unsafe_allow_html=True)
    with b1_col:
        if st.button("+ Register Donor", type="primary", use_container_width=True):
            donor_dialog()
    with b2_col:
        if st.button("+ Log Donation", type="primary", use_container_width=True):
            donation_dialog(donors)
    with b3_col:
        excel_buf = io.BytesIO()
        df_export = pd.DataFrame(units) if units else pd.DataFrame(
            columns=["id", "donation_id", "blood_group", "component", "collected_on", "expires_on", "status", "request_id"]
        )
        df_export.to_excel(excel_buf, index=False, engine="openpyxl")
        st.download_button(
            "Download Excel",
            data=excel_buf.getvalue(),
            file_name=f"blood_stock_{date.today().isoformat()}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
        )

    st.markdown("<div style='height: 16px;'></div>", unsafe_allow_html=True)

    left_col, right_col = st.columns([1, 1.25])

    with left_col:
        donor_rows = []
        for d in donors:
            c_cls = "st-ok" if d["consent"] else "st-low"
            c_txt = "Signed" if d["consent"] else "Missing"
            donor_rows.append(
                f"<tr><td>#{d['id']}</td><td>{html.escape(d['name'])}</td>"
                f"<td>{html.escape(d['phone'])}</td><td><b>{html.escape(d['blood_group'])}</b></td>"
                f"<td class='{c_cls}'>{c_txt}</td></tr>"
            )
        render_table_card(
            title="Registered Donors",
            headers=["ID", "Name", "Phone", "Group", "Consent"],
            body_html="".join(donor_rows),
            empty_msg="No donors registered yet.",
            search_id="q_donors",
            search_placeholder="Search name, phone, or group...",
            card_height=505,
        )

    with right_col:
        unit_rows = []
        for u in units:
            st_cls = {
                "Available": "st-ok",
                "Reserved": "st-cyn",
                "Issued": "st-amb",
                "Expired": "st-low",
            }.get(u["status"], "")
            unit_rows.append(
                f"<tr><td>#{u['id']}</td><td><b>{html.escape(u['blood_group'])}</b></td>"
                f"<td>{html.escape(u['component'])}</td><td>{html.escape(u['expires_on'])}</td>"
                f"<td class='{st_cls}'>{html.escape(u['status'])}</td></tr>"
            )
        render_table_card(
            title="Blood Units Inventory",
            headers=["Unit", "Group", "Component", "Expires On", "Status"],
            body_html="".join(unit_rows),
            empty_msg="No blood units in inventory yet.",
            search_id="q_units",
            search_placeholder="Search unit, group, or status...",
            card_height=505,
        )


def render_profile() -> None:
    """Display the dedicated Staff Profile page for the currently logged-in user."""
    user_email = st.session_state.get("user_email", "—")
    user_id = st.session_state.get("user_id", "—")
    initial = user_email[0].upper() if user_email else "S"

    st.markdown(
        """
        <div class="dash-title">Staff Profile</div>
        <div class="dash-sub">Authenticated session &amp; account details</div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        f"""
        <div class="profile-detail-card">
            <div style="display:flex;align-items:center;gap:14px;margin-bottom:20px;">
                <div style="width:46px;height:46px;border-radius:50%;background:#27272A;color:#F43F5E;
                            display:flex;align-items:center;justify-content:center;font-weight:700;font-size:1.2rem;">
                    {html.escape(initial)}
                </div>
                <div>
                    <div style="font-size:1.05rem;font-weight:600;color:#FAFAFA;">{html.escape(user_email)}</div>
                    <div style="font-size:0.8rem;color:#71717A;">Authorized Blood Bank Staff</div>
                </div>
            </div>
            <div class="profile-row"><span class="profile-lbl">Email</span><span class="profile-val">{html.escape(user_email)}</span></div>
            <div class="profile-row"><span class="profile-lbl">Staff ID</span><span class="profile-val">{html.escape(str(user_id))}</span></div>
            <div class="profile-row"><span class="profile-lbl">Access Level</span><span class="profile-val">Authorized Staff</span></div>
            <div class="profile-row"><span class="profile-lbl">Session Security</span><span class="profile-val" style="color:#34D399;">Active (RLS Verified)</span></div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("<div style='height: 16px;'></div>", unsafe_allow_html=True)
    if st.button("Back to Dashboard"):
        st.session_state["page"] = "Dashboard"
        st.rerun()


# ============================================================
# MAIN APP ENTRYPOINT
# ============================================================

# If the user just clicked Log Out, expire the browser cookie so F5 stays logged out
if st.session_state.pop("clear_cookie", False):
    components.html(
        "<script>window.parent.document.cookie = 'bb_rt=; path=/; max-age=0; SameSite=Lax';</script>",
        height=0,
    )
# Otherwise, if the page was reloaded (F5), try restoring the session from the browser cookie
elif "user_email" not in st.session_state:
    saved_rt = st.context.cookies.get("bb_rt")
    if saved_rt and db.restore_session(saved_rt):
        st.session_state["sync_cookie"] = True

# Show the login screen if no staff user is signed in yet
if "user_email" not in st.session_state:
    render_login_screen()
else:
    inject_app_styles()
    render_sidebar()

    page = st.session_state.get("page", "Dashboard")
    if page == "Dashboard":
        render_dashboard()
    elif page == "Donors & Stock":
        render_donors_and_stock()
    elif page == "Profile":
        render_profile()
    else:
        st.markdown(f'<div class="dash-title">{html.escape(page)}</div>', unsafe_allow_html=True)
        st.info(f"{page} will be built in the next step!")

    # Write the cookie at the very bottom (after all content) so it never shifts the page top
    if st.session_state.pop("sync_cookie", False):
        rt = st.session_state.get("refresh_token", "")
        components.html(
            f"<script>window.parent.document.cookie = 'bb_rt={rt}; path=/; max-age=86400; SameSite=Lax';</script>",
            height=0,
        )

import base64
from datetime import date, datetime, timedelta, timezone
import html
import io
import json
from pathlib import Path
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components
import db

# Set the browser tab title, tab icon (our logo), and wide page layout
st.set_page_config(
    page_title="Blood Bank Registry",
    page_icon="assets/favicon.png",
    layout="wide",
)


def load_asset_base64(filename: str) -> str:
    """Read an image from assets/ and convert it to base64 text for inline HTML <img>."""
    return base64.b64encode((Path(__file__).parent / "assets" / filename).read_bytes()).decode("utf-8")


def load_logo_base64() -> str:
    """Read assets/logo.png and convert it to base64 text so HTML <img> can display it."""
    return load_asset_base64("logo.png")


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

    # Wrap login UI in st.empty() so it clears cleanly before st.rerun() with zero duplicate flash
    login_shell = st.empty()
    with login_shell.container():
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
                    login_shell.empty()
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

def inject_app_styles(current_page: str = "Dashboard") -> None:
    """Apply the minimalist luxury dark theme, auto-hide hover sidebar, and smooth page transitions."""
    anim_map = {
        "Dashboard": "pageInDashboard",
        "Donors & Stock": "pageInDonorsStock",
        "Hospital Requests": "pageInHospitalRequests",
        "Audit Log": "pageInAuditLog",
        "Analytics": "pageInAnalytics",
        "Profile": "pageInProfile",
    }
    page_anim = anim_map.get(current_page, "pageInDashboard")
    st.markdown(
        f"""
        <style>
        @keyframes pageInDashboard {{ from {{ opacity: 0; transform: translateY(8px); }} to {{ opacity: 1; transform: translateY(0); }} }}
        @keyframes pageInDonorsStock {{ from {{ opacity: 0; transform: translateY(8px); }} to {{ opacity: 1; transform: translateY(0); }} }}
        @keyframes pageInHospitalRequests {{ from {{ opacity: 0; transform: translateY(8px); }} to {{ opacity: 1; transform: translateY(0); }} }}
        @keyframes pageInAuditLog {{ from {{ opacity: 0; transform: translateY(8px); }} to {{ opacity: 1; transform: translateY(0); }} }}
        @keyframes pageInAnalytics {{ from {{ opacity: 0; transform: translateY(8px); }} to {{ opacity: 1; transform: translateY(0); }} }}
        @keyframes pageInProfile {{ from {{ opacity: 0; transform: translateY(8px); }} to {{ opacity: 1; transform: translateY(0); }} }}
        [data-testid="stMainBlockContainer"], .block-container {{
            animation: {page_anim} 0.24s cubic-bezier(0.22, 1, 0.36, 1);
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )
    st.markdown(
        """
        <style>
        /* Note: `!important` overrides Streamlit's built-in default styles so our dark theme stays locked in. */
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
            padding: 5vh 2.2rem 1.5rem 2.2rem !important;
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
        /* Remove sidebar inner scrollbar completely & pin bottom profile card via flex */
        [data-testid="stSidebarContent"] {
            overflow: hidden !important;
            height: 100vh !important;
        }
        section[data-testid="stSidebar"] [data-testid="stSidebarUserContent"],
        section[data-testid="stSidebar"] [data-testid="stSidebarUserContent"] > div,
        section[data-testid="stSidebar"] [data-testid="stVerticalBlock"] {
            height: 100% !important;
            display: flex !important;
            flex-direction: column !important;
            gap: 0.45rem !important;
        }
        section[data-testid="stSidebar"] div[data-testid="stElementContainer"]:has(.sb-spacer) {
            flex: 1 1 auto !important;
            min-height: 6px !important;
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
        /* Static Log Out button below Profile Card (soft crimson hover, no reveal glitch) */
        div:has(.logout-reveal-marker) + div[data-testid="stElementContainer"] button {
            background: #19191E !important;
            border: 1px solid #2A2A32 !important;
            border-radius: 8px !important;
            padding: 0.42rem 0.75rem !important;
            color: #A1A1AA !important;
            font-size: 0.80rem !important;
            font-weight: 500 !important;
            justify-content: center !important;
            transition: all 0.18s ease !important;
        }
        div:has(.logout-reveal-marker) + div[data-testid="stElementContainer"] button:hover {
            color: #FB7185 !important;
            border-color: rgba(244, 63, 94, 0.45) !important;
            background: rgba(244, 63, 94, 0.10) !important;
        }

        /* Sidebar navigation buttons + minimal SVG icon support */
        section[data-testid="stSidebar"] div[data-testid="stButton"] button {
            width: 100%;
            justify-content: flex-start;
            gap: 10px;
            background: transparent;
            border: 1px solid transparent;
            color: #A1A1AA;
            border-radius: 9px;
            padding: 0.42rem 0.78rem;
            min-height: 0 !important;
            font-size: 0.85rem;
            transition: all 0.18s ease;
        }
        section[data-testid="stSidebar"] div[data-testid="stButton"] button:hover {
            background: #222228;
            color: #FAFAFA;
        }
        section[data-testid="stSidebar"] div[data-testid="stButton"] button[kind="primary"] {
            background: linear-gradient(90deg, rgba(244, 63, 94, 0.14) 0%, rgba(244, 63, 94, 0.03) 100%) !important;
            border: 1px solid rgba(244, 63, 94, 0.24) !important;
            box-shadow: inset 3px 0 0 #F43F5E !important;
            color: #FAFAFA !important;
            font-weight: 600 !important;
        }
        div:has(.nav-ico) + div[data-testid="stElementContainer"] button::before {
            content: "";
            display: inline-block;
            width: 15px;
            height: 15px;
            flex-shrink: 0;
            background-color: currentColor;
            -webkit-mask-size: contain;
            mask-size: contain;
            -webkit-mask-repeat: no-repeat;
            mask-repeat: no-repeat;
            -webkit-mask-position: center;
            mask-position: center;
            opacity: 0.85;
        }
        div:has(.nav-ico) + div[data-testid="stElementContainer"] button[kind="primary"]::before {
            background-color: #F43F5E;
            opacity: 1;
        }
        div:has(.ico-dash) + div[data-testid="stElementContainer"] button::before {
            -webkit-mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Crect x='3' y='3' width='7' height='7' rx='1'/%3E%3Crect x='14' y='3' width='7' height='7' rx='1'/%3E%3Crect x='14' y='14' width='7' height='7' rx='1'/%3E%3Crect x='3' y='14' width='7' height='7' rx='1'/%3E%3C/svg%3E");
            mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Crect x='3' y='3' width='7' height='7' rx='1'/%3E%3Crect x='14' y='3' width='7' height='7' rx='1'/%3E%3Crect x='14' y='14' width='7' height='7' rx='1'/%3E%3Crect x='3' y='14' width='7' height='7' rx='1'/%3E%3C/svg%3E");
        }
        div:has(.ico-stock) + div[data-testid="stElementContainer"] button::before {
            -webkit-mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M12 2.69l5.66 5.66a8 8 0 1 1-11.31 0z'/%3E%3C/svg%3E");
            mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M12 2.69l5.66 5.66a8 8 0 1 1-11.31 0z'/%3E%3C/svg%3E");
        }
        div:has(.ico-req) + div[data-testid="stElementContainer"] button::before {
            -webkit-mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M22 12h-4l-3 9L9 3l-3 9H2'/%3E%3C/svg%3E");
            mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M22 12h-4l-3 9L9 3l-3 9H2'/%3E%3C/svg%3E");
        }
        div:has(.ico-audit) + div[data-testid="stElementContainer"] button::before {
            -webkit-mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z'/%3E%3Cpolyline points='14 2 14 8 20 8'/%3E%3Cline x1='16' y1='13' x2='8' y2='13'/%3E%3Cline x1='16' y1='17' x2='8' y2='17'/%3E%3C/svg%3E");
            mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z'/%3E%3Cpolyline points='14 2 14 8 20 8'/%3E%3Cline x1='16' y1='13' x2='8' y2='13'/%3E%3Cline x1='16' y1='17' x2='8' y2='17'/%3E%3C/svg%3E");
        }
        div:has(.ico-analytics) + div[data-testid="stElementContainer"] button::before {
            -webkit-mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cline x1='18' y1='20' x2='18' y2='10'/%3E%3Cline x1='12' y1='20' x2='12' y2='4'/%3E%3Cline x1='6' y1='20' x2='6' y2='14'/%3E%3C/svg%3E");
            mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cline x1='18' y1='20' x2='18' y2='10'/%3E%3Cline x1='12' y1='20' x2='12' y2='4'/%3E%3Cline x1='6' y1='20' x2='6' y2='14'/%3E%3C/svg%3E");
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
        /* Prevent Chrome autofill from turning any input box white */
        input:-webkit-autofill,
        input:-webkit-autofill:hover,
        input:-webkit-autofill:focus {
            -webkit-box-shadow: 0 0 0 100px #27272A inset !important;
            -webkit-text-fill-color: #FAFAFA !important;
        }

        /* Style ONLY the Fulfill Request container with fixed 225px height so alignment never shifts */
        .st-key-fulfill_card {
            background-color: #18181B !important;
            border: 1px solid #2A2A30 !important;
            border-radius: 12px !important;
            padding: 16px 20px !important;
            margin: 1px !important;
            height: 225px !important;
        }
        /* Keep toast container completely out of document flow so page NEVER shifts */
        div[data-testid="stElementContainer"]:has(.hb-toast) {
            position: fixed !important;
            top: 0 !important;
            left: 0 !important;
            width: 0 !important;
            height: 0 !important;
            margin: 0 !important;
            padding: 0 !important;
            overflow: visible !important;
        }
        /* Keep selectbox inside Fulfill Request clean and matching #1F1F23 */
        div[data-baseweb="select"] > div {
            background-color: #1F1F23 !important;
            border: 1px solid #2A2A30 !important;
            border-radius: 8px !important;
        }

        /* Minimalist floating top-center heartbeat notification pill */
        @keyframes hbToastA {
            0%   { opacity: 0; transform: translate(-50%, -10px); }
            10%  { opacity: 1; transform: translate(-50%, 0); }
            82%  { opacity: 1; transform: translate(-50%, 0); }
            100% { opacity: 0; transform: translate(-50%, -8px); pointer-events: none; }
        }
        @keyframes hbToastB {
            0%   { opacity: 0; transform: translate(-50%, -10px); }
            10%  { opacity: 1; transform: translate(-50%, 0); }
            82%  { opacity: 1; transform: translate(-50%, 0); }
            100% { opacity: 0; transform: translate(-50%, -8px); pointer-events: none; }
        }
        @keyframes hbLine {
            0%   { stroke-dashoffset: 60; }
            100% { stroke-dashoffset: -60; }
        }
        .hb-toast {
            position: fixed;
            top: 18px;
            left: 50%;
            transform: translateX(-50%);
            z-index: 9999;
            background: #18181B;
            border: 1px solid #2A2A30;
            border-radius: 999px;
            padding: 8px 18px 8px 14px;
            display: flex;
            align-items: center;
            gap: 10px;
            font-size: 0.82rem;
            font-weight: 500;
            color: #FAFAFA;
            box-shadow: 0 10px 30px rgba(0, 0, 0, 0.55), 0 0 16px rgba(244, 63, 94, 0.12);
            pointer-events: none;
        }
        .hb-toast-pulse {
            stroke-dasharray: 28 32;
            animation: hbLine 1.4s linear infinite;
            filter: drop-shadow(0 0 4px rgba(244, 63, 94, 0.8));
        }

        /* Profile page card rows */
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
        # Brand header with logo + full name "Blood Bank Registry" (nudged upward without shifting nav items)
        st.markdown(
            f"""
            <div style="display:flex;align-items:center;gap:10px;padding:2px 4px 14px 4px;position:relative;top:-24px;">
                <img src="data:image/png;base64,{logo_b64}" width="36" />
                <span style="font-weight:600;font-size:1.05rem;color:#FAFAFA;">Blood Bank Registry</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Navigation menu items with minimal SVG icons
        nav_items = [
            ("Dashboard", "ico-dash"),
            ("Donors & Stock", "ico-stock"),
            ("Hospital Requests", "ico-req"),
            ("Audit Log", "ico-audit"),
            ("Analytics", "ico-analytics"),
        ]
        for page_name, ico_cls in nav_items:
            st.markdown(f'<span class="nav-ico {ico_cls}"></span>', unsafe_allow_html=True)
            btn_type = "primary" if current_page == page_name else "secondary"
            if st.button(page_name, key=f"nav_{page_name}", type=btn_type, use_container_width=True):
                if page_name == "Audit Log":
                    st.session_state.pop("cached_audit", None)
                    st.session_state.pop("cached_staff_map", None)
                st.session_state["page"] = page_name
                st.rerun()

        # Flex spacer pins the profile card and Log Out cleanly to the bottom on any viewport
        st.markdown('<span class="sb-spacer"></span>', unsafe_allow_html=True)
        st.markdown("<hr style='border:none;border-top:1px solid #222227;margin:6px 0 10px 0;'/>", unsafe_allow_html=True)

        # Marker so CSS styles ONLY the Profile Card button below as a sleek luxury card
        st.markdown('<span class="profile-marker"></span>', unsafe_allow_html=True)
        short_email = user_email if len(user_email) <= 21 else user_email[:18] + "..."
        profile_type = "primary" if current_page == "Profile" else "secondary"
        if st.button(short_email, key="nav_profile", type=profile_type, use_container_width=True):
            st.session_state["page"] = "Profile"
            st.rerun()

        # Hover-revealed Log Out button (Variant C)
        st.markdown('<span class="logout-reveal-marker"></span>', unsafe_allow_html=True)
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
    filter_pills: list[tuple[str, str]] | None = None,
) -> None:
    """Shared minimalist transparent table card with optional 0ms live search and filter pills."""
    th_html = "".join(f"<th>{html.escape(h)}</th>" for h in headers)
    tbody = body_html or f'<tr><td colspan="{len(headers)}" style="color:#71717A;">{html.escape(empty_msg)}</td></tr>'

    # Optional quick-filter pills in the header (e.g. All / Stock / Requests / Cancelled)
    pills_html = ""
    if filter_pills:
        btns = "".join(
            f'<button class="fpill {"active" if idx == 0 else ""}" data-cat="{html.escape(cat)}" onclick="setCat(this)">{html.escape(lbl)}</button>'
            for idx, (lbl, cat) in enumerate(filter_pills)
        )
        pills_html = f'<div class="pills">{btns}</div>'

    # Build optional search input + client-side JS so filtering runs in 0ms without Streamlit reruns
    search_html = (
        f'<input id="{search_id}" class="search" type="text" autocomplete="off" '
        f'placeholder="{html.escape(search_placeholder)}" oninput="filterRows()" />'
        if search_id else ""
    )
    js_html = (
        f"""<script>
        let activeCat = 'all';
        function setCat(btn) {{
          document.querySelectorAll('.fpill').forEach(b => b.classList.remove('active'));
          btn.classList.add('active');
          activeCat = btn.getAttribute('data-cat');
          filterRows();
        }}
        function filterRows() {{
          const el = document.getElementById('{search_id}');
          const q = el ? el.value.trim().toLowerCase() : '';
          const rows = document.getElementById('tb').rows;
          for (let i = 0; i < rows.length; i++) {{
            const txt = rows[i].innerText.toLowerCase();
            const cat = rows[i].getAttribute('data-cat') || 'all';
            const matchText = !q || txt.includes(q);
            const matchCat = (activeCat === 'all') || (cat === activeCat);
            rows[i].style.display = (matchText && matchCat) ? '' : 'none';
          }}
        }}
        </script>"""
        if (search_id or filter_pills) else ""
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
            position: relative;
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin-bottom: 12px;
            min-height: 36px;
          }}
          .title {{ font-size: 0.92rem; font-weight: 600; color: #FAFAFA; white-space: nowrap; }}
          .head-right {{ display: flex; align-items: center; gap: 8px; min-width: 0; }}
          /* Fade out filter pills while the search bar expands inward so they never overlap */
          .pills {{ display: flex; gap: 5px; transition: opacity 0.16s ease; }}
          .head-right:has(.search:focus) .pills,
          .head-right:has(.search:not(:placeholder-shown)) .pills {{
            opacity: 0;
            pointer-events: none;
          }}
          .fpill {{
            background: transparent;
            border: 1px solid #2A2A30;
            border-radius: 999px;
            color: #A1A1AA;
            font-size: 0.72rem;
            padding: 3px 9px;
            cursor: pointer;
            white-space: nowrap;
            transition: all 0.18s ease;
          }}
          .fpill:hover {{ border-color: #3F3F46; color: #FAFAFA; }}
          .fpill.active {{ background: rgba(244, 63, 94, 0.16); border-color: #F43F5E; color: #FAFAFA; font-weight: 500; }}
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
            position: absolute;
            right: 0;
            top: 0;
            width: 220px;
            background-color: #18181B;
            background-position: 11px center;
            padding: 0 12px 0 34px;
            border-color: #F43F5E;
            box-shadow: -14px 0 18px #18181B;
            z-index: 20;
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
              <div class="head-right">{pills_html}{search_html}</div>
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
        1 for grp in db.BLOOD_GROUPS for comp in db.COMPONENTS if counts.get((grp, comp), 0) < 4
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

    # Keep the animation <style> in its own block because global CSS hides any container with :has(style)
    with left_col:
        rows_html = []
        for grp in db.BLOOD_GROUPS:
            for comp in db.COMPONENTS:
                qty = counts.get((grp, comp), 0)
                status_cls = "st-low" if qty < 4 else "st-ok"
                status_txt = "Low Stock" if qty < 4 else "Healthy"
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

def invalidate_caches() -> None:
    """Force Dashboard and Audit Log to refresh from Supabase after any data change."""
    st.session_state["dash_loaded"] = False
    st.session_state.pop("cached_audit", None)


def render_heartbeat_toast(session_key: str) -> None:
    """Render a floating top-center ECG heartbeat toast when a feedback message is queued."""
    if session_key in st.session_state:
        msg = html.escape(st.session_state.pop(session_key))
        # Alternate animation names (hbToastA / hbToastB) so consecutive actions always replay the toast
        tick = st.session_state.get("toast_tick", 0) + 1
        st.session_state["toast_tick"] = tick
        anim = "hbToastA" if tick % 2 == 1 else "hbToastB"
        st.markdown(
            f"""
            <div class="hb-toast" style="animation: {anim} 3.2s ease forwards;">
                <svg width="26" height="16" viewBox="0 0 36 18" fill="none">
                    <polyline points="0,9 9,9 13,9 16,2 20,16 24,5 27,9 36,9"
                              stroke="#F43F5E" stroke-opacity="0.25" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>
                    <polyline class="hb-toast-pulse" points="0,9 9,9 13,9 16,2 20,16 24,5 27,9 36,9"
                              stroke="#F43F5E" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
                </svg>
                <span>{msg}</span>
            </div>
            """,
            unsafe_allow_html=True,
        )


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
        donor = db.add_donor(name, phone, blood_group, consent)
        # Prepend straight into memory so we don't re-fetch the whole table from Supabase
        if "cached_donors" in st.session_state:
            st.session_state["cached_donors"].insert(0, donor)
        st.session_state.pop("cached_audit", None)
        st.session_state["stock_feedback"] = f"Registered donor {donor['name']} ({blood_group})."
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
            invalidate_caches()
            st.session_state["stock_feedback"] = msg
            st.rerun()
        else:
            st.error(msg)


@st.dialog("Clear Screening & Release Unit")
def quarantine_dialog(units: list[dict]) -> None:
    """Popup modal to promote a Quarantined blood unit to Available after lab screening."""
    # Filter to only bags still waiting in Quarantine
    q_units = [u for u in units if u["status"] == "Quarantined"]
    if not q_units:
        st.info("No blood units are currently in quarantine.")
        return

    options = {
        f"#{u['id']} — {u['blood_group']} {u['component']} (exp {u['expires_on']})": u["id"]
        for u in q_units
    }
    with st.form("clear_quarantine_form", border=False):
        selected_label = st.selectbox("Select Quarantined Unit", list(options.keys()))
        submitted = st.form_submit_button("Mark Screening Passed (Available)", type="primary", use_container_width=True)

    if submitted:
        # Calls atomic clear_quarantine() RPC; Postgres trigger automatically logs CLEAR_QUARANTINE
        ok, msg = db.clear_quarantine(options[selected_label])
        if ok:
            invalidate_caches()
            st.session_state["stock_feedback"] = msg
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

    hdr_col, b1_col, b2_col, b3_col, b4_col = st.columns([2.2, 1.05, 1.05, 1.15, 1.05])
    with hdr_col:
        st.markdown('<div class="dash-title" style="margin-bottom:0;">Donors &amp; Stock</div>', unsafe_allow_html=True)
    with b1_col:
        if st.button("+ Register Donor", type="primary", use_container_width=True):
            donor_dialog()
    with b2_col:
        if st.button("+ Log Donation", type="primary", use_container_width=True):
            donation_dialog(donors)
    with b3_col:
        if st.button("Clear Quarantine", use_container_width=True):
            quarantine_dialog(units)
    with b4_col:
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

    # Keep the animation <style> in its own block because global CSS hides any container with :has(style)
    with left_col:
        donor_rows = []
        for d in donors:
            c_cls = "st-ok" if d["consent"] else "st-low"
            c_txt = "Signed" if d["consent"] else "Missing"
            c_cat = "signed" if d["consent"] else "missing"
            donor_rows.append(
                f"<tr data-cat='{c_cat}'><td>#{d['id']}</td><td>{html.escape(d['name'])}</td>"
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
            card_height=500,
            filter_pills=[("All", "all"), ("Signed", "signed"), ("Missing", "missing")],
        )

    with right_col:
        unit_rows = []
        for u in units:
            st_cls = {
                "Quarantined": "st-amb",
                "Available": "st-ok",
                "Reserved": "st-cyn",
                "Issued": "st-amb",
                "Expired": "st-low",
            }.get(u["status"], "")
            st_cat = u["status"].lower()
            unit_rows.append(
                f"<tr data-cat='{html.escape(st_cat)}'><td>#{u['id']}</td><td><b>{html.escape(u['blood_group'])}</b></td>"
                f"<td>{html.escape(u['component'])}</td><td>{html.escape(u['expires_on'])}</td>"
                f"<td class='{st_cls}'>{html.escape(u['status'])}</td></tr>"
            )
        render_table_card(
            title="Blood Units",
            headers=["Unit", "Group", "Component", "Expires On", "Status"],
            body_html="".join(unit_rows),
            empty_msg="No blood units in inventory yet.",
            search_id="q_units",
            search_placeholder="Search unit, group, or status...",
            card_height=500,
            filter_pills=[
                ("All", "all"),
                ("Available", "available"),
                ("Quarantined", "quarantined"),
                ("Reserved", "reserved"),
                ("Issued", "issued"),
                ("Expired", "expired"),
            ],
        )

    render_heartbeat_toast("stock_feedback")


def _compute_stock_heatmap() -> dict[str, dict[str, int]]:
    """Return Available non-expired unit counts keyed by [blood_group][component]."""
    if not st.session_state.get("dash_loaded"):
        db.expire_old_units()
        st.session_state["cached_units"] = db.get_blood_units()
        st.session_state["cached_requests"] = db.get_requests()
        st.session_state["dash_loaded"] = True

    # Build an 8x3 lookup matrix of Available, non-expired bags (used by both Profile heatmap & Analytics)
    today_str = date.today().isoformat()
    units = st.session_state["cached_units"]
    grid = {grp: {comp: 0 for comp in db.COMPONENTS} for grp in db.BLOOD_GROUPS}
    for u in units:
        if u["status"] == "Available" and u["expires_on"] >= today_str:
            if u["blood_group"] in grid and u["component"] in grid[u["blood_group"]]:
                grid[u["blood_group"]][u["component"]] += 1
    return grid


def render_profile() -> None:
    """Display the balanced 2-column Staff Profile card and Live Stock Coverage Heatmap."""
    user_email = st.session_state.get("user_email", "—")
    user_id = st.session_state.get("user_id", "—")
    fav_b64 = load_asset_base64("favicon.png")
    role_lbl = "Admin" if "admin" in user_email.lower() else "Staff"
    short_id = f"{str(user_id)[:8]}...{str(user_id)[-4:]}" if len(str(user_id)) > 14 else str(user_id)

    heatmap_data = _compute_stock_heatmap()
    if "cached_audit" not in st.session_state:
        st.session_state["cached_audit"] = db.get_audit_log()
    my_actions = sum(1 for a in st.session_state["cached_audit"] if str(a.get("staff_id") or "") == str(user_id))

    st.markdown('<div class="dash-title">Profile</div>', unsafe_allow_html=True)

    left_col, right_col = st.columns([1, 1.35])

    # Keep the animation <style> in its own block because global CSS hides any container with :has(style)
    with left_col:
        st.markdown(
            """
            <style>
            @keyframes profileEcgSweep {
                0%   { stroke-dashoffset: 340; opacity: 0.45; }
                45%  { opacity: 1; }
                100% { stroke-dashoffset: 0; opacity: 0.45; }
            }
            .profile-ecg-line {
                stroke-dasharray: 90 250;
                animation: profileEcgSweep 2.6s linear infinite;
                filter: drop-shadow(0 0 6px rgba(244, 63, 94, 0.55));
            }
            </style>
            """,
            unsafe_allow_html=True,
        )
        st.markdown(
            f"""
            <div style="background:#1F1F23;border:1px solid #2A2A30;border-radius:12px;padding:24px 24px;
                        height:460px;display:flex;flex-direction:column;justify-content:space-between;">
                <div style="display:flex;align-items:center;gap:14px;padding-bottom:16px;border-bottom:1px solid #27272C;">
                    <div style="width:46px;height:46px;border-radius:50%;background:#18181B;
                                border:1px solid rgba(244,63,94,0.35);display:flex;align-items:center;
                                justify-content:center;flex-shrink:0;">
                        <img src="data:image/png;base64,{fav_b64}" width="26" style="display:block;" />
                    </div>
                    <div style="min-width:0;">
                        <div style="font-size:1.0rem;font-weight:600;color:#FAFAFA;word-break:break-all;">{html.escape(user_email)}</div>
                        <div style="font-size:0.78rem;color:#71717A;margin-top:2px;">{html.escape(role_lbl)}</div>
                    </div>
                </div>
                <div style="display:flex;flex-direction:column;align-items:center;justify-content:center;padding:6px 0;">
                    <svg viewBox="0 0 320 44" style="width:100%;height:42px;overflow:visible;">
                        <path d="M 0 24 L 82 24 L 94 24 L 104 16 L 112 24 L 124 24 L 132 34 L 144 4 L 156 38 L 164 24 L 176 24 L 186 18 L 196 24 L 320 24"
                              fill="none" stroke="rgba(244, 63, 94, 0.16)" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" />
                        <path class="profile-ecg-line"
                              d="M 0 24 L 82 24 L 94 24 L 104 16 L 112 24 L 124 24 L 132 34 L 144 4 L 156 38 L 164 24 L 176 24 L 186 18 L 196 24 L 320 24"
                              fill="none" stroke="#F43F5E" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" />
                    </svg>
                    <div style="font-size:0.84rem;color:#D4D4D8;font-style:italic;font-weight:500;letter-spacing:0.015em;margin-top:8px;text-align:center;">
                        &ldquo;<span style="color:#FBBF24;">Every unit tracked</span> is a <span style="color:#F43F5E;font-weight:600;">heartbeat</span> kept alive.&rdquo;
                    </div>
                </div>
                <div style="display:flex;flex-direction:column;gap:0;">
                    <div class="profile-row"><span class="profile-lbl">Email</span><span class="profile-val">{html.escape(user_email)}</span></div>
                    <div class="profile-row"><span class="profile-lbl">Staff ID</span><span class="profile-val" style="font-family:monospace;">{html.escape(short_id)}</span></div>
                    <div class="profile-row"><span class="profile-lbl">Access Level</span><span class="profile-val">{html.escape(role_lbl)}</span></div>
                    <div class="profile-row"><span class="profile-lbl">Actions Logged</span><span class="profile-val" style="color:#06B6D4;font-weight:600;">{my_actions}</span></div>
                    <div class="profile-row"><span class="profile-lbl">Session Security</span><span class="profile-val" style="color:#10B981;font-weight:600;">Active (RLS Verified)</span></div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with right_col:
        hm_json = json.dumps(heatmap_data)
        groups_json = json.dumps(db.BLOOD_GROUPS)
        comps_json = json.dumps(db.COMPONENTS)

        components.html(
            f"""
            <!DOCTYPE html>
            <html>
            <head>
            <style>
                * {{ box-sizing: border-box; margin: 0; padding: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }}
                html, body {{ background: #18181B; color: #E4E4E7; overflow: hidden; }}
                .card {{ background: #1F1F23; border: 1px solid #2A2A30; border-radius: 12px; padding: 20px 22px;
                         height: 460px; display: flex; flex-direction: column; justify-content: space-between; }}
                .hdr {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px; flex-wrap: wrap; gap: 8px; }}
                .title {{ font-size: 0.98rem; font-weight: 600; color: #FAFAFA; }}
                .legend {{ display: flex; gap: 12px; font-size: 0.72rem; color: #A1A1AA; }}
                .leg-item {{ display: flex; align-items: center; gap: 5px; }}
                .dot {{ width: 9px; height: 9px; border-radius: 3px; border: 1px solid; }}
                .grid-hdr, .grid-row {{ display: grid; grid-template-columns: 64px 1fr 1fr 1fr; gap: 10px; align-items: center; }}
                .grid-hdr {{ font-size: 0.69rem; color: #71717A; text-transform: uppercase; letter-spacing: 0.06em; padding-bottom: 6px; }}
                .grid-hdr div:not(:first-child) {{ text-align: center; }}
                .grid-row {{ margin-bottom: 7px; }}
                .grid-row:last-child {{ margin-bottom: 0; }}
                .grp-lbl {{ font-size: 0.82rem; font-weight: 600; color: #FAFAFA; padding-left: 2px; }}
                .cell {{ border-radius: 8px; padding: 9px 0; text-align: center; font-size: 0.84rem; font-weight: 600;
                         border: 1px solid; transition: transform 0.14s ease, box-shadow 0.14s ease; cursor: default; }}
                .cell:hover {{ transform: translateY(-2px); box-shadow: 0 6px 16px rgba(0,0,0,0.35); }}
                .c-low {{ background: rgba(244,63,94,0.14); border-color: rgba(244,63,94,0.42); color: #FB7185; }}
                .c-mid {{ background: rgba(245,158,11,0.14); border-color: rgba(245,158,11,0.42); color: #FBBF24; }}
                .c-ok  {{ background: rgba(16,185,129,0.14); border-color: rgba(16,185,129,0.42); color: #34D399; }}
                #tt {{ position: fixed; pointer-events: none; z-index: 50; opacity: 0; transform: translate(-50%, -115%);
                       background: rgba(20,20,23,0.96); border: 1px solid #2A2A32; border-radius: 8px; padding: 6px 10px;
                       font-size: 0.75rem; white-space: nowrap; transition: opacity 0.1s ease; }}
                #tt-t {{ font-weight: 600; color: #FAFAFA; }}
                #tt-s {{ color: #A1A1AA; margin-top: 2px; }}
            </style>
            </head>
            <body>
                <div id="tt"><div id="tt-t"></div><div id="tt-s"></div></div>
                <div class="card">
                    <div class="hdr">
                        <div class="title">Live Stock Coverage Heatmap</div>
                        <div class="legend">
                            <span class="leg-item"><span class="dot" style="background:rgba(244,63,94,0.25);border-color:#F43F5E;"></span>0–3 Low</span>
                            <span class="leg-item"><span class="dot" style="background:rgba(245,158,11,0.25);border-color:#F59E0B;"></span>4–5 Watch</span>
                            <span class="leg-item"><span class="dot" style="background:rgba(16,185,129,0.25);border-color:#10B981;"></span>6+ Healthy</span>
                        </div>
                    </div>
                    <div id="hm"></div>
                </div>
                <script>
                    const DATA = {hm_json};
                    const GROUPS = {groups_json};
                    const COMPS = {comps_json};
                    const tt = document.getElementById('tt');
                    function showTT(e, t, s) {{
                        document.getElementById('tt-t').textContent = t;
                        document.getElementById('tt-s').textContent = s;
                        tt.style.left = e.clientX + 'px';
                        tt.style.top = e.clientY + 'px';
                        tt.style.opacity = '1';
                    }}
                    function moveTT(e) {{ tt.style.left = e.clientX + 'px'; tt.style.top = e.clientY + 'px'; }}
                    function hideTT() {{ tt.style.opacity = '0'; }}
                    const hdr = '<div class="grid-hdr"><div>Group</div>' + COMPS.map(c => '<div>' + c + '</div>').join('') + '</div>';
                    const rows = GROUPS.map(g => {{
                        return '<div class="grid-row"><div class="grp-lbl">' + g + '</div>' + COMPS.map(c => {{
                            const q = DATA[g][c] || 0;
                            const cls = q < 4 ? 'c-low' : (q <= 5 ? 'c-mid' : 'c-ok');
                            const lbl = q < 4 ? 'Low Stock' : (q <= 5 ? 'Watch' : 'Healthy');
                            return `<div class="cell ${{cls}}" onmouseenter="showTT(event,'${{g}} · ${{c}}','${{q}} available bags · ${{lbl}}')" onmousemove="moveTT(event)" onmouseleave="hideTT()">${{q}}</div>`;
                        }}).join('') + '</div>';
                    }}).join('');
                    document.getElementById('hm').innerHTML = hdr + rows;
                </script>
            </body>
            </html>
            """,
            height=464,
            scrolling=False,
        )


def render_analytics() -> None:
    """Display the dedicated Blood Bank Analytics screen (Donut, Component Bars, Line Trend, Supply vs Demand)."""
    heatmap_data = _compute_stock_heatmap()
    units = st.session_state["cached_units"]
    requests = st.session_state["cached_requests"]
    today = date.today()
    today_str = today.isoformat()

    # Compute Supply vs. Open Demand & 7-Day Collection Trend in Python, then pass JSON to the client-side SVG/HTML charts
    st_counts = {"Available": 0, "Quarantined": 0, "Reserved": 0, "Issued": 0, "Expired": 0}
    comp_counts = {c: 0 for c in db.COMPONENTS}
    for u in units:
        st_name = u["status"]
        if st_name in st_counts:
            st_counts[st_name] += 1
        if st_name == "Available" and u["expires_on"] >= today_str and u["component"] in comp_counts:
            comp_counts[u["component"]] += 1

    status_colors = {
        "Available": "#10B981",
        "Quarantined": "#A855F7",
        "Reserved": "#06B6D4",
        "Issued": "#F59E0B",
        "Expired": "#F43F5E",
    }
    status_list = [{"label": k, "count": v, "color": status_colors[k]} for k, v in st_counts.items() if v > 0 or k == "Available"]

    comp_meta = [
        ("Red Cells", "#F43F5E", "linear-gradient(90deg, #BE123C, #F43F5E)"),
        ("Plasma", "#06B6D4", "linear-gradient(90deg, #0E7490, #06B6D4)"),
        ("Platelets", "#F59E0B", "linear-gradient(90deg, #B45309, #F59E0B)"),
    ]
    comp_list = [{"label": lbl, "count": comp_counts[lbl], "color": clr, "grad": grd} for lbl, clr, grd in comp_meta]

    # Open hospital demand by component & blood group
    demand_by_comp = {c: {g: 0 for g in db.BLOOD_GROUPS} for c in db.COMPONENTS}
    for r in requests:
        if r["status"] in ("Pending", "Partial", "Reserved"):
            c, g = r["component"], r["patient_group"]
            if c in demand_by_comp and g in demand_by_comp[c]:
                demand_by_comp[c][g] += int(r["quantity"] or 0)

    # 7-day collection trend (last 7 days up to today)
    day_counts = {}
    for u in units:
        d_str = str(u.get("collected_on") or "")[:10]
        if d_str:
            day_counts[d_str] = day_counts.get(d_str, 0) + 1
    trend_list = []
    for offset in range(6, -1, -1):
        d_obj = today - timedelta(days=offset)
        d_iso = d_obj.isoformat()
        trend_list.append({"day": d_obj.strftime("%b %d"), "short": d_obj.strftime("%d"), "count": day_counts.get(d_iso, 0)})

    st.markdown('<div class="dash-title">Blood Bank Analytics</div>', unsafe_allow_html=True)

    components.html(
        f"""
        <!DOCTYPE html>
        <html>
        <head>
        <style>
            * {{ box-sizing: border-box; margin: 0; padding: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }}
            html, body {{ background: #18181B; color: #E4E4E7; overflow: hidden; }}
            @keyframes barRise {{ from {{ transform: scaleY(0.15); opacity: 0.35; }} to {{ transform: scaleY(1); opacity: 1; }} }}
            .top-grid {{ display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 14px; margin-bottom: 14px; }}
            .card {{ background: #1F1F23; border: 1px solid #2A2A30; border-radius: 12px; padding: 15px 18px; }}
            .c-hdr {{ display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 10px; }}
            .c-title {{ font-size: 0.90rem; font-weight: 600; color: #FAFAFA; }}
            .badge {{ font-size: 0.74rem; font-weight: 600; }}
            .donut-wrap {{ display: flex; align-items: center; justify-content: space-around; gap: 10px; padding-top: 2px; }}
            .donut-box {{ position: relative; width: 118px; height: 118px; flex-shrink: 0; }}
            .donut-center {{ position: absolute; inset: 0; display: flex; flex-direction: column; align-items: center; justify-content: center; pointer-events: none; }}
            .dc-val {{ font-size: 1.2rem; font-weight: 700; color: #FAFAFA; }}
            .dc-lbl {{ font-size: 0.65rem; color: #71717A; }}
            .donut-seg {{ transition: stroke-width 0.16s ease, opacity 0.16s ease; cursor: pointer; }}
            .donut-seg:hover {{ stroke-width: 15; }}
            .leg-list {{ display: flex; flex-direction: column; gap: 5px; min-width: 112px; }}
            .leg-btn {{ display: flex; justify-content: space-between; align-items: center; background: transparent; border: none; color: #A1A1AA;
                        font-size: 0.75rem; padding: 3px 6px; border-radius: 6px; cursor: pointer; width: 100%; }}
            .leg-btn:hover, .leg-btn.act {{ background: #18181B; color: #FAFAFA; }}
            .leg-dot {{ width: 8px; height: 8px; border-radius: 50%; display: inline-block; margin-right: 6px; }}
            .hbar-row {{ padding: 6px 8px; border-radius: 8px; border: 1px solid transparent; cursor: pointer; transition: all 0.15s ease; margin-bottom: 4px; }}
            .hbar-row:hover {{ background: rgba(255,255,255,0.04); transform: translateX(2px); }}
            .hbar-row.act {{ border-color: rgba(244,63,94,0.4); background: rgba(244,63,94,0.06); }}
            .hbar-top {{ display: flex; justify-content: space-between; font-size: 0.75rem; margin-bottom: 5px; }}
            .hbar-track {{ width: 100%; height: 11px; border-radius: 6px; background: #18181B; padding: 2px; overflow: hidden; }}
            .hbar-fill {{ height: 100%; border-radius: 4px; transition: width 0.35s cubic-bezier(0.22,1,0.36,1), filter 0.15s ease; }}
            .hbar-row:hover .hbar-fill {{ filter: brightness(1.18); }}
            .pills {{ display: flex; gap: 6px; align-items: center; flex-wrap: wrap; }}
            .pill {{ background: transparent; border: 1px solid #2A2A32; color: #71717A; font-size: 0.72rem; font-weight: 500;
                     padding: 3px 10px; border-radius: 999px; cursor: pointer; transition: all 0.15s ease; }}
            .pill:hover {{ color: #FAFAFA; border-color: #3F3F46; }}
            .pill.act {{ border-color: #F43F5E; background: rgba(244,63,94,0.14); color: #FB7185; }}
            .chart-area {{ position: relative; padding-top: 10px; }}
            .grid-lines {{ position: absolute; left: 0; right: 0; top: 10px; bottom: 26px; display: flex; flex-direction: column; justify-content: space-between; pointer-events: none; }}
            .gl-row {{ display: flex; align-items: center; gap: 8px; }}
            .gl-num {{ width: 20px; text-align: right; font-size: 0.65rem; color: #71717A; }}
            .gl-line {{ flex: 1; border-top: 1px dashed rgba(42,42,48,0.85); }}
            .bars-grid {{ position: relative; z-index: 2; display: grid; grid-template-columns: repeat(8, 1fr); gap: 8px;
                          align-items: end; height: 175px; padding-left: 28px; border-bottom: 1px solid #2A2A30; }}
            .bar-col {{ display: flex; flex-direction: column; align-items: center; gap: 6px; padding: 6px 4px 4px 4px;
                        border-radius: 10px 10px 0 0; cursor: pointer; transition: all 0.16s ease; }}
            .bar-col:hover {{ background: rgba(255,255,255,0.035); transform: translateY(-2px); }}
            .bar-col.act {{ background: rgba(255,255,255,0.05); }}
            .bar-pair {{ display: flex; align-items: flex-end; gap: 7px; height: 140px; }}
            .bar-wrap {{ display: flex; flex-direction: column; align-items: center; gap: 3px; }}
            .bar-num {{ font-size: 0.68rem; font-weight: 600; }}
            .bar-fill {{ width: 20px; border-radius: 5px 5px 0 0; transform-origin: bottom; animation: barRise 0.36s cubic-bezier(0.22,1,0.36,1) backwards;
                         transition: height 0.3s ease, box-shadow 0.18s ease, transform 0.18s ease; }}
            .bar-sup {{ background: linear-gradient(180deg, #10B981 0%, #047857 100%); border-top: 1px solid rgba(110,231,183,0.6); }}
            .bar-dem {{ background: linear-gradient(180deg, #F43F5E 0%, #9F1239 100%); border-top: 1px solid rgba(253,164,175,0.6); }}
            .bar-col:hover .bar-sup {{ box-shadow: 0 0 16px rgba(16,185,129,0.45); transform: scaleX(1.08); }}
            .bar-col:hover .bar-dem {{ box-shadow: 0 0 16px rgba(244,63,94,0.48); transform: scaleX(1.08); }}
            .bar-grp {{ font-size: 0.76rem; font-weight: 600; color: #A1A1AA; padding-bottom: 2px; }}
            #tt {{ position: fixed; pointer-events: none; z-index: 50; opacity: 0; transform: translate(-50%, -118%);
                   background: rgba(20,20,23,0.96); border: 1px solid #2A2A32; border-radius: 8px; padding: 6px 10px;
                   font-size: 0.75rem; white-space: nowrap; transition: opacity 0.1s ease; }}
            #tt-t {{ font-weight: 600; color: #FAFAFA; }}
            #tt-s {{ color: #A1A1AA; margin-top: 2px; }}
        </style>
        </head>
        <body>
            <div id="tt"><div id="tt-t"></div><div id="tt-s"></div></div>
            <div class="top-grid">
                <div class="card">
                    <div class="c-hdr">
                        <div class="c-title">Inventory Status</div>
                    </div>
                    <div class="donut-wrap">
                        <div class="donut-box">
                            <svg id="donut-svg" viewBox="0 0 120 120" style="width:100%;height:100%;transform:rotate(-90deg);"></svg>
                            <div class="donut-center"><span id="dc-val" class="dc-val">0</span><span id="dc-lbl" class="dc-lbl">Total Bags</span></div>
                        </div>
                        <div id="st-leg" class="leg-list"></div>
                    </div>
                </div>
                <div class="card">
                    <div class="c-hdr">
                        <div class="c-title">Component Volume</div>
                        <span id="avail-badge" class="badge" style="color:#10B981;"></span>
                    </div>
                    <div id="comp-bars"></div>
                </div>
                <div class="card">
                    <div class="c-hdr">
                        <div class="c-title">7-Day Collection Trend</div>
                        <span id="peak-badge" class="badge" style="color:#F43F5E;"></span>
                    </div>
                    <svg id="line-svg" viewBox="0 0 320 118" style="width:100%;height:118px;overflow:visible;"></svg>
                </div>
            </div>

            <div class="card">
                <div class="c-hdr" style="margin-bottom:6px;">
                    <div class="c-title">Supply vs. Open Hospital Demand</div>
                    <div style="display:flex;align-items:center;gap:14px;flex-wrap:wrap;">
                        <div id="comp-pills" class="pills"></div>
                        <div style="display:flex;gap:10px;font-size:0.72rem;color:#A1A1AA;">
                            <span><span style="display:inline-block;width:9px;height:9px;border-radius:2px;background:#10B981;margin-right:5px;"></span>Supply</span>
                            <span><span style="display:inline-block;width:9px;height:9px;border-radius:2px;background:#F43F5E;margin-right:5px;"></span>Demand</span>
                        </div>
                    </div>
                </div>
                <div class="chart-area">
                    <div id="grid-lines" class="grid-lines"></div>
                    <div id="sd-chart" class="bars-grid"></div>
                </div>
            </div>

            <script>
                const GROUPS = {json.dumps(db.BLOOD_GROUPS)};
                const COMPS = {json.dumps(db.COMPONENTS)};
                const HEATMAP = {json.dumps(heatmap_data)};
                const DEMAND = {json.dumps(demand_by_comp)};
                const STATUS = {json.dumps(status_list)};
                const COMP_SHARE = {json.dumps(comp_list)};
                const TREND = {json.dumps(trend_list)};

                let selGroup = null;
                let selComp = 'All';
                let lockSt = null;
                const tt = document.getElementById('tt');

                function showTT(e, t, s) {{
                    document.getElementById('tt-t').textContent = t;
                    document.getElementById('tt-s').textContent = s;
                    tt.style.left = e.clientX + 'px';
                    tt.style.top = e.clientY + 'px';
                    tt.style.opacity = '1';
                }}
                function moveTT(e) {{ tt.style.left = e.clientX + 'px'; tt.style.top = e.clientY + 'px'; }}
                function hideTT() {{ tt.style.opacity = '0'; }}
                function toggleGrp(g) {{ selGroup = (selGroup === g ? null : g); renderAll(); }}
                function setComp(c) {{ selComp = c; renderAll(); }}

                function renderDonut() {{
                    const total = STATUS.reduce((s, d) => s + d.count, 0) || 1;
                    const r = 44, circ = 2 * Math.PI * r;
                    let off = 0;
                    document.getElementById('donut-svg').innerHTML = STATUS.map(d => {{
                        const len = (d.count / total) * circ;
                        const dim = lockSt && lockSt !== d.label;
                        const pct = Math.round((d.count / total) * 100);
                        const seg = `<circle cx="60" cy="60" r="${{r}}" fill="none" stroke="${{d.color}}" stroke-width="${{lockSt === d.label ? 15 : 12}}" opacity="${{dim ? 0.25 : 1}}" stroke-dasharray="${{len}} ${{circ - len}}" stroke-dashoffset="${{-off}}" class="donut-seg" onmouseenter="showTT(event,'${{d.label}}','${{d.count}} of ${{total}} bags (${{pct}}%)');document.getElementById('dc-val').textContent='${{d.count}}';document.getElementById('dc-lbl').textContent='${{d.label}}';" onmousemove="moveTT(event)" onmouseleave="hideTT();syncCenter(${{total}});" onclick="lockSt=(lockSt==='${{d.label}}'?null:'${{d.label}}');renderDonut();" />`;
                        off += len;
                        return seg;
                    }}).join('');
                    syncCenter(total);
                    document.getElementById('st-leg').innerHTML = STATUS.map(d => `<button class="leg-btn ${{lockSt === d.label ? 'act' : ''}}" onclick="lockSt=(lockSt==='${{d.label}}'?null:'${{d.label}}');renderDonut();"><span><span class="leg-dot" style="background:${{d.color}}"></span>${{d.label}}</span><b style="color:#FAFAFA;">${{d.count}}</b></button>`).join('');
                }}

                function syncCenter(total) {{
                    if (lockSt) {{
                        const f = STATUS.find(s => s.label === lockSt);
                        if (f) {{ document.getElementById('dc-val').textContent = f.count; document.getElementById('dc-lbl').textContent = f.label; return; }}
                    }}
                    document.getElementById('dc-val').textContent = total;
                    document.getElementById('dc-lbl').textContent = 'Total Bags';
                }}

                function renderCompBars() {{
                    const availTotal = COMP_SHARE.reduce((s, c) => s + c.count, 0);
                    document.getElementById('avail-badge').textContent = availTotal + ' Available';
                    const maxC = Math.max(...COMP_SHARE.map(c => c.count), 1);
                    document.getElementById('comp-bars').innerHTML = COMP_SHARE.map(c => {{
                        const pct = availTotal ? Math.round((c.count / availTotal) * 100) : 0;
                        const w = Math.round((c.count / maxC) * 100);
                        const act = selComp === c.label;
                        const dim = selComp !== 'All' && !act;
                        return `<div class="hbar-row ${{act ? 'act' : ''}}" style="opacity:${{dim ? 0.38 : 1}};" onclick="setComp('${{act ? 'All' : c.label}}')" onmouseenter="showTT(event,'${{c.label}}','${{c.count}} available (${{pct}}% of stock)')" onmousemove="moveTT(event)" onmouseleave="hideTT()"><div class="hbar-top"><span>${{c.label}}</span><span style="color:${{c.color}};font-weight:600;">${{c.count}} <span style="color:#71717A;font-weight:400;">(${{pct}}%)</span></span></div><div class="hbar-track"><div class="hbar-fill" style="width:${{w}}%;background:${{c.grad}};"></div></div></div>`;
                    }}).join('');
                }}

                function renderLine() {{
                    const maxC = Math.max(...TREND.map(d => d.count), 5);
                    const peak = Math.max(...TREND.map(d => d.count));
                    document.getElementById('peak-badge').textContent = 'Peak ' + peak + '/day';
                    const w = 320, h = 114, pL = 14, pR = 14, pT = 12, pB = 22, pw = w - pL - pR, ph = h - pT - pB;
                    const pts = TREND.map((d, i) => ({{ ...d, x: pL + (i / (TREND.length - 1)) * pw, y: pT + ph - (d.count / maxC) * ph }}));
                    const lPath = pts.map((p, i) => (i === 0 ? 'M ' : 'L ') + p.x.toFixed(1) + ' ' + p.y.toFixed(1)).join(' ');
                    const aPath = lPath + ` L ${{pts[pts.length-1].x.toFixed(1)}} ${{pT+ph}} L ${{pts[0].x.toFixed(1)}} ${{pT+ph}} Z`;
                    document.getElementById('line-svg').innerHTML = `
                        <defs><linearGradient id="laGrad" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#F43F5E" stop-opacity="0.34"/><stop offset="100%" stop-color="#F43F5E" stop-opacity="0"/></linearGradient></defs>
                        <line x1="${{pL}}" y1="${{pT+ph}}" x2="${{w-pR}}" y2="${{pT+ph}}" stroke="#2A2A30" stroke-width="1"/>
                        <path d="${{aPath}}" fill="url(#laGrad)"/>
                        <path d="${{lPath}}" fill="none" stroke="#F43F5E" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>
                        ${{pts.map(p => `<g style="cursor:pointer;" onmouseenter="showTT(event,'${{p.day}}','${{p.count}} units collected')" onmousemove="moveTT(event)" onmouseleave="hideTT()"><circle cx="${{p.x}}" cy="${{p.y}}" r="10" fill="transparent"/><circle cx="${{p.x}}" cy="${{p.y}}" r="4" fill="#18181B" stroke="#F43F5E" stroke-width="2"/><text x="${{p.x}}" y="${{h-4}}" text-anchor="middle" fill="#71717A" font-size="10">${{p.short}}</text></g>`).join('')}}
                    `;
                }}

                function renderBars() {{
                    document.getElementById('comp-pills').innerHTML = ['All', ...COMPS].map(c => `<button class="pill ${{selComp === c ? 'act' : ''}}" onclick="setComp('${{c}}')">${{c}}</button>`).join('');
                    const rows = GROUPS.map(g => {{
                        const sup = selComp === 'All' ? Object.values(HEATMAP[g]).reduce((a, b) => a + b, 0) : (HEATMAP[g][selComp] || 0);
                        const dem = selComp === 'All' ? COMPS.reduce((s, c) => s + (DEMAND[c][g] || 0), 0) : (DEMAND[selComp][g] || 0);
                        return {{ g, sup, dem }};
                    }});
                    const maxV = Math.max(4, ...rows.map(r => Math.max(r.sup, r.dem)));
                    const step = Math.ceil(maxV / 3);
                    const topT = step * 3;
                    document.getElementById('grid-lines').innerHTML = [topT, step*2, step, 0].map(v => `<div class="gl-row"><span class="gl-num">${{v}}</span><div class="gl-line"></div></div>`).join('');
                    document.getElementById('sd-chart').innerHTML = rows.map((r, i) => {{
                        const sH = r.sup === 0 ? 3 : Math.max(8, Math.round((r.sup / topT) * 116));
                        const dH = r.dem === 0 ? 3 : Math.max(8, Math.round((r.dem / topT) * 116));
                        const dim = selGroup && selGroup !== r.g;
                        const act = selGroup === r.g;
                        const net = r.sup - r.dem;
                        const gap = net >= 0 ? '+' + net + ' surplus' : net + ' deficit';
                        return `<div class="bar-col ${{act ? 'act' : ''}}" style="opacity:${{dim ? 0.28 : 1}};" onclick="toggleGrp('${{r.g}}')" onmouseenter="showTT(event,'${{r.g}} (${{selComp}})','Supply: ${{r.sup}} · Demand: ${{r.dem}} (${{gap}})')" onmousemove="moveTT(event)" onmouseleave="hideTT()"><div class="bar-pair"><div class="bar-wrap"><span class="bar-num" style="color:#34D399;">${{r.sup}}</span><div class="bar-fill bar-sup" style="height:${{sH}}px;animation-delay:${{i*28}}ms;"></div></div><div class="bar-wrap"><span class="bar-num" style="color:#FB7185;">${{r.dem}}</span><div class="bar-fill bar-dem" style="height:${{dH}}px;animation-delay:${{i*28+35}}ms;"></div></div></div><div class="bar-grp" style="color:${{act ? '#F43F5E' : '#A1A1AA'}};">${{r.g}}</div></div>`;
                    }}).join('');
                }}

                function renderAll() {{ renderDonut(); renderCompBars(); renderLine(); renderBars(); }}
                renderAll();
            </script>
        </body>
        </html>
        """,
        height=540,
        scrolling=False,
    )

    st.markdown("<div style='height: 16px;'></div>", unsafe_allow_html=True)
    if st.button("Back to Dashboard"):
        st.session_state["page"] = "Dashboard"
        st.rerun()


# ============================================================
# HOSPITAL REQUESTS & AUDIT LOG (PHASE 3, STEP 4)
# ============================================================

@st.dialog("New Hospital Request")
def request_dialog() -> None:
    """Popup modal to create a new hospital blood request."""
    with st.form("new_request_form", border=False):
        hospital = st.text_input("Hospital Name", placeholder="City General Hospital")
        patient_group = st.selectbox("Patient Blood Group", db.BLOOD_GROUPS)
        component = st.selectbox("Component", db.COMPONENTS)
        quantity = st.number_input("Quantity (Units)", min_value=1, max_value=50, value=1, step=1)
        urgency = st.selectbox("Urgency", ["Normal", "Critical"])
        submitted = st.form_submit_button("Create Request", type="primary", use_container_width=True)

    if submitted:
        if not hospital.strip():
            st.error("Please enter a hospital name.")
            return
        req = db.create_request(hospital, patient_group, component, int(quantity), urgency)
        # Prepend straight into memory (0ms) instead of re-fetching blood_units & requests
        if "cached_requests" in st.session_state:
            st.session_state["cached_requests"].insert(0, req)
        st.session_state.pop("cached_audit", None)
        st.session_state["req_feedback"] = f"Created request #{req['id']} for {hospital.strip()}."
        st.rerun()


def render_hospital_requests() -> None:
    """Display Hospital Requests queue and FEFO Auto-Reserve / Issue / Cancel actions."""
    if not st.session_state.get("dash_loaded"):
        db.expire_old_units()
        st.session_state["cached_units"] = db.get_blood_units()
        st.session_state["cached_requests"] = db.get_requests()
        st.session_state["dash_loaded"] = True
    if "cached_rules" not in st.session_state:
        st.session_state["cached_rules"] = db.get_compatibility_rules()

    requests = st.session_state["cached_requests"]
    units = st.session_state["cached_units"]
    rules = st.session_state["cached_rules"]

    # Top row: heading on left, + New Request popup button on right
    hdr_col, btn_col = st.columns([4.2, 1.1])
    with hdr_col:
        st.markdown('<div class="dash-title" style="margin-bottom:0;">Hospital Requests</div>', unsafe_allow_html=True)
    with btn_col:
        if st.button("+ New Request", type="primary", use_container_width=True):
            request_dialog()

    st.markdown("<div style='height: 14px;'></div>", unsafe_allow_html=True)

    # Left: Requests Queue table | Right: Fulfill Request + Compatible Stock Ready
    left_col, right_col = st.columns([1.55, 1])

    # Keep the animation <style> in its own block because global CSS hides any container with :has(style)
    with left_col:
        req_rows = []
        for r in requests:
            urg_cls = "st-low" if r["urgency"] == "Critical" else ""
            st_cls = {
                "Pending": "st-amb",
                "Partial": "st-cyn",
                "Reserved": "st-cyn",
                "Issued": "st-ok",
                "Cancelled": "st-low",
            }.get(r["status"], "")
            req_rows.append(
                f"<tr><td>#{r['id']}</td><td>{html.escape(r['hospital'])}</td>"
                f"<td><b>{html.escape(r['patient_group'])}</b></td><td>{html.escape(r['component'])}</td>"
                f"<td>{r['quantity']}</td><td class='{urg_cls}'>{html.escape(r['urgency'])}</td>"
                f"<td class='{st_cls}'>{html.escape(r['status'])}</td></tr>"
            )
        render_table_card(
            title="Requests Queue",
            headers=["ID", "Hospital", "Group", "Component", "Qty", "Urgency", "Status"],
            body_html="".join(req_rows),
            empty_msg="No hospital requests yet.",
            search_id="q_requests",
            search_placeholder="Search hospital, group, or status...",
            card_height=475,
        )

    with right_col:
        open_reqs = [r for r in requests if r["status"] in ("Pending", "Partial", "Reserved")]
        compat_rows = []

        # Unified minimalist Fulfill Request card (key="fulfill_card" gives exact #2A2A30 border & 12px radius)
        with st.container(key="fulfill_card"):
            st.markdown(
                """
                <div style="font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Inter,sans-serif;font-size:14.7px;font-weight:600;color:#FAFAFA;margin:2px 0 4px 0;">Fulfill Request</div>
                """,
                unsafe_allow_html=True,
            )

            if not open_reqs:
                st.markdown(
                    '<div style="color:#71717A;font-size:0.84rem;padding:18px 0;text-align:center;">'
                    'No open requests to process right now.</div>',
                    unsafe_allow_html=True,
                )
            else:
                req_map = {
                    f"#{r['id']} — {r['hospital']} ({r['quantity']}x {r['patient_group']} {r['component']})": r
                    for r in open_reqs
                }
                chosen_label = st.selectbox("Open Request", list(req_map.keys()), key="fulfill_select", label_visibility="collapsed")
                chosen = req_map[chosen_label]
                held_count = sum(1 for u in units if u.get("request_id") == chosen["id"] and u["status"] == "Reserved")

                res_color = "#10B981" if held_count >= chosen["quantity"] else "#F59E0B"
                st_color = "#06B6D4"
                urg_color = "#F43F5E" if chosen["urgency"] == "Critical" else "#10B981"
                st.markdown(
                    f"""
                    <div style="display:flex;justify-content:space-between;font-size:0.8rem;
                                background:#1F1F23;border:1px solid #2A2A30;border-radius:8px;
                                padding:9px 12px;margin:4px 0 12px 0;">
                        <span style="display:flex;align-items:center;gap:6px;color:#A1A1AA;">
                            <span class="kpi-dot" style="background:{res_color};"></span>
                            Reserved: <b style="color:#FAFAFA;">{held_count}/{chosen['quantity']}</b>
                        </span>
                        <span style="display:flex;align-items:center;gap:6px;color:#A1A1AA;">
                            <span class="kpi-dot" style="background:{st_color};"></span>
                            <b style="color:#FAFAFA;">{html.escape(chosen['status'])}</b>
                        </span>
                        <span style="display:flex;align-items:center;gap:6px;color:#A1A1AA;">
                            <span class="kpi-dot" style="background:{urg_color};"></span>
                            <b style="color:{urg_color};">{html.escape(chosen['urgency'])}</b>
                        </span>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                b1, b2, b3 = st.columns(3)
                with b1:
                    # Calls Postgres reserve_units() RPC (atomic FEFO + FOR UPDATE SKIP LOCKED)
                    if st.button("Auto-Reserve", type="primary", use_container_width=True, disabled=(chosen["status"] == "Reserved")):
                        count = db.reserve_for_request(chosen["id"])
                        if count > 0:
                            invalidate_caches()
                            st.session_state["req_feedback"] = f"Reserved {count} unit(s) for #{chosen['id']}!"
                        else:
                            # Nothing changed in the DB, so keep cached tables instant
                            st.session_state["req_feedback"] = "No compatible units available."
                        st.rerun()
                with b2:
                    if st.button("Issue", use_container_width=True, disabled=(held_count == 0)):
                        db.issue_request(chosen["id"])
                        invalidate_caches()
                        st.session_state["req_feedback"] = f"Issued {held_count} unit(s) for #{chosen['id']}!"
                        st.rerun()
                with b3:
                    if st.button("Cancel", use_container_width=True):
                        db.cancel_request(chosen["id"])
                        invalidate_caches()
                        st.session_state["req_feedback"] = f"Request #{chosen['id']} cancelled."
                        st.rerun()

                # Compute compatible Available unexpired units for the selected request
                today_str = date.today().isoformat()
                valid_donors = {
                    rule["donor_group"]
                    for rule in rules
                    if rule["component"] == chosen["component"] and rule["recipient_group"] == chosen["patient_group"]
                }
                matches = sorted(
                    [
                        u for u in units
                        if u["status"] == "Available"
                        and u["expires_on"] >= today_str
                        and u["component"] == chosen["component"]
                        and u["blood_group"] in valid_donors
                    ],
                    key=lambda x: x["expires_on"],
                )
                for m in matches:
                    compat_rows.append(
                        f"<tr><td>#{m['id']}</td><td><b>{html.escape(m['blood_group'])}</b></td>"
                        f"<td class='st-ok'>{html.escape(m['expires_on'])}</td></tr>"
                    )

        render_table_card(
            title=f"Compatible Stock Ready ({len(compat_rows)})" if open_reqs else "Compatible Stock Ready",
            headers=["Unit", "Group", "Expires On"],
            body_html="".join(compat_rows),
            empty_msg="No compatible units currently available." if open_reqs else "Select an open request above.",
            card_height=234,
        )

    # Render floating heartbeat toast at the very bottom (takes 0px layout space)
    render_heartbeat_toast("req_feedback")


def format_local_time(iso_str: str) -> str:
    """Convert Supabase UTC timestamp to local IST (+05:30) readable format."""
    try:
        dt = datetime.fromisoformat(str(iso_str).replace("Z", "+00:00"))
        ist = dt.astimezone(timezone(timedelta(hours=5, minutes=30)))
        return ist.strftime("%Y-%m-%d %I:%M %p")
    except Exception:
        return str(iso_str)[:16].replace("T", " ")


def format_audit_entry(entry: dict, staff_map: dict[str, str]) -> tuple[str, str, str, str, str]:
    """Turn raw audit_log JSON into human-readable (label, css_class, category, details_text, staff_label)."""
    action = entry.get("action", "")
    d = entry.get("details") or {}

    mapping = {
        "ADD_DONOR":        ("Registered Donor",   "st-ok",  "stock",     f"Blood group {d.get('blood_group', '')}".strip()),
        "ADD_UNIT":         ("Added Blood Unit",   "st-amb", "stock",     f"{d.get('blood_group', '')} {d.get('component', '')}".strip()),
        "CLEAR_QUARANTINE": ("Cleared Quarantine", "st-ok",  "stock",     f"{d.get('blood_group', '')} {d.get('component', '')}".strip()),
        "CREATE_REQUEST":   ("New Request",        "st-cyn", "requests",  f"{d.get('hospital', '')} ({d.get('quantity', '')} units)".strip()),
        "RESERVE_UNITS":  ("Reserved Units",     "st-cyn", "requests",  f"{d.get('reserved_count', 0)} unit(s) reserved"),
        "ISSUE_UNITS":    ("Issued Units",       "st-ok",  "requests",  "Dispatched to hospital"),
        "CANCEL_REQUEST": ("Cancelled Request",  "st-low", "cancelled", "Released reserved units"),
    }
    label, cls, cat, detail_txt = mapping.get(action, (action, "", "all", str(d) if d else "—"))

    # Resolve staff UUID to email via staff_map (populated on login/restore_session)
    staff_id = entry.get("staff_id")
    if staff_id and staff_id in staff_map:
        staff_label = staff_map[staff_id]
    elif staff_id and staff_id == st.session_state.get("user_id"):
        staff_label = st.session_state.get("user_email", "You")
    elif staff_id:
        staff_label = f"Staff ({str(staff_id)[:6]})"
    else:
        staff_label = "System"

    return label, cls, cat, detail_txt, staff_label


def render_audit_log() -> None:
    """Display the polished Audit Log page with human-readable actions, pills, and Excel export."""
    if "cached_audit" not in st.session_state:
        st.session_state["cached_audit"] = db.get_audit_log()
    if "cached_staff_map" not in st.session_state:
        st.session_state["cached_staff_map"] = db.get_staff_map()

    logs = st.session_state["cached_audit"]
    staff_map = st.session_state["cached_staff_map"]

    # Top row: heading on left, 1-click Export Audit button on right
    hdr_col, exp_col = st.columns([4.2, 1.1])
    with hdr_col:
        st.markdown('<div class="dash-title" style="margin-bottom:0;">Audit Log</div>', unsafe_allow_html=True)

    export_rows = []
    log_rows = []
    for entry in logs:
        label, act_cls, cat, detail_txt, staff_label = format_audit_entry(entry, staff_map)
        ts = format_local_time(entry.get("created_at", ""))
        rec = f"{entry.get('record_type', '')} #{entry.get('record_id', '')}"

        export_rows.append({
            "Time": ts,
            "Action": label,
            "Record": rec,
            "Details": detail_txt,
            "Staff": staff_label,
        })
        log_rows.append(
            f"<tr data-cat='{cat}'><td>{html.escape(ts)}</td><td class='{act_cls}'>{html.escape(label)}</td>"
            f"<td>{html.escape(rec)}</td><td>{html.escape(detail_txt)}</td>"
            f"<td style='color:#A1A1AA;'>{html.escape(staff_label)}</td></tr>"
        )

    with exp_col:
        excel_buf = io.BytesIO()
        df_audit = pd.DataFrame(export_rows) if export_rows else pd.DataFrame(
            columns=["Time", "Action", "Record", "Details", "Staff"]
        )
        df_audit.to_excel(excel_buf, index=False, engine="openpyxl")
        st.download_button(
            "Export Audit",
            data=excel_buf.getvalue(),
            file_name=f"audit_log_{date.today().isoformat()}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
        )

    st.markdown("<div style='height: 14px;'></div>", unsafe_allow_html=True)

    render_table_card(
        title="System Activity Trail",
        headers=["Time", "Action", "Record", "Details", "Staff"],
        body_html="".join(log_rows),
        empty_msg="No audit events recorded yet.",
        search_id="q_audit",
        search_placeholder="Search action, record, or details...",
        card_height=475,
        filter_pills=[("All", "all"), ("Stock", "stock"), ("Requests", "requests"), ("Cancelled", "cancelled")],
    )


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
    page = st.session_state.get("page", "Dashboard")
    inject_app_styles(page)
    render_sidebar()

    if page == "Dashboard":
        render_dashboard()
    elif page == "Donors & Stock":
        render_donors_and_stock()
    elif page == "Hospital Requests":
        render_hospital_requests()
    elif page == "Audit Log":
        render_audit_log()
    elif page == "Analytics":
        render_analytics()
    elif page == "Profile":
        render_profile()

    # Write the cookie at the very bottom (after all content) so it never shifts the page top
    if st.session_state.pop("sync_cookie", False):
        rt = st.session_state.get("refresh_token", "")
        components.html(
            f"<script>window.parent.document.cookie = 'bb_rt={rt}; path=/; max-age=86400; SameSite=Lax';</script>",
            height=0,
        )

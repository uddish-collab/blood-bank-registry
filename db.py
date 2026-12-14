from datetime import date
import streamlit as st
from supabase import create_client, Client

# All 8 standard blood groups and 3 blood components supported by this blood bank
BLOOD_GROUPS = ["O-", "O+", "A-", "A+", "B-", "B+", "AB-", "AB+"]
COMPONENTS = ["Red Cells", "Plasma", "Platelets"]

# How many days each component stays safe to use after collection
SHELF_LIFE_DAYS = {
    "Red Cells": 42,
    "Platelets": 5,
    "Plasma": 365,
}


# ============================================================
# STEP 2: CONNECTION & AUTHENTICATION
# ============================================================

def get_client() -> Client:
    """Reuse a single Supabase client per session to avoid slow repeated auth setup."""
    if "sb_client" not in st.session_state:
        url = st.secrets["SUPABASE_URL"]
        key = st.secrets["SUPABASE_KEY"]
        client = create_client(url, key)
        if "access_token" in st.session_state and "refresh_token" in st.session_state:
            client.auth.set_session(
                st.session_state["access_token"],
                st.session_state["refresh_token"],
            )
        st.session_state["sb_client"] = client

    return st.session_state["sb_client"]


def login(email: str, password: str) -> tuple[bool, str]:
    """Sign in a staff member using Supabase Auth and save their session."""
    try:
        st.session_state.pop("sb_client", None)
        client = get_client()
        # Ask Supabase Auth to verify the email and password
        response = client.auth.sign_in_with_password(
            {"email": email, "password": password}
        )

        # Store the login tokens and user details in Streamlit's session_state
        # so the user stays logged in across page clicks
        st.session_state["access_token"] = response.session.access_token
        st.session_state["refresh_token"] = response.session.refresh_token
        st.session_state["user_email"] = response.user.email
        st.session_state["user_id"] = response.user.id

        # Auto-register/sync this user in the staff table so Audit Log shows everyone's email
        client.table("staff").upsert({
            "id": response.user.id,
            "email": response.user.email,
            "full_name": response.user.email.split("@")[0].title(),
        }).execute()
        return True, "Login successful!"
    except Exception as e:
        # Remove " or phone number" so the error matches our email-only login form
        clean_err = str(e).replace(" or phone number", "")
        return False, f"Login failed: {clean_err}"


def logout() -> None:
    """Clear the saved login tokens from Streamlit's memory."""
    # Remove each login key safely (None avoids an error if a key is missing)
    for key in ["access_token", "refresh_token", "user_email", "user_id", "sb_client"]:
        st.session_state.pop(key, None)


def restore_session(refresh_token: str) -> bool:
    """Restore a logged-in session from a saved browser cookie after page reload (F5)."""
    try:
        client = get_client()
        response = client.auth.refresh_session(refresh_token)
        if response and response.session and response.user:
            st.session_state["access_token"] = response.session.access_token
            st.session_state["refresh_token"] = response.session.refresh_token
            st.session_state["user_email"] = response.user.email
            st.session_state["user_id"] = response.user.id
            client.table("staff").upsert({
                "id": response.user.id,
                "email": response.user.email,
                "full_name": response.user.email.split("@")[0].title(),
            }).execute()
            return True
    except Exception:
        pass
    return False


# ============================================================
# STEP 3: READ & ALERT FUNCTIONS
# ============================================================

def expire_old_units() -> None:
    """Mark any Available/Reserved bag past its expiry date as Expired."""
    # Convert today's date to 'YYYY-MM-DD' text so Supabase can compare it
    today = date.today().isoformat()
    client = get_client()
    # Find bags whose status is Available or Reserved AND expires_on < today,
    # then change their status to Expired
    client.table("blood_units").update({"status": "Expired"}).in_(
        "status", ["Available", "Reserved"]
    ).lt("expires_on", today).execute()


def get_blood_units() -> list[dict]:
    """Return all blood bags, sorted by soonest expiry date first."""
    client = get_client()
    # .order("expires_on") sorts oldest/soonest-expiring bags at the top (FEFO)
    # .execute() actually sends the query; .data holds the list of rows
    res = client.table("blood_units").select("*").order("expires_on").execute()
    return res.data


def get_donors() -> list[dict]:
    """Return all registered donors, newest first."""
    client = get_client()
    res = client.table("donors").select("*").order("id", desc=True).execute()
    return res.data


def get_requests() -> list[dict]:
    """Return all hospital requests, newest first."""
    client = get_client()
    res = client.table("requests").select("*").order("created_at", desc=True).execute()
    return res.data


def get_audit_log() -> list[dict]:
    """Return the latest 50 audit log entries, newest first."""
    client = get_client()
    res = client.table("audit_log").select("*").order("created_at", desc=True).limit(50).execute()
    return res.data


def get_compatibility_rules() -> list[dict]:
    """Return all 71 blood compatibility rules."""
    client = get_client()
    res = client.table("compatibility_rules").select("*").execute()
    return res.data


def get_staff_map() -> dict[str, str]:
    """Return a dictionary mapping staff UUID -> staff email for Audit Log display."""
    client = get_client()
    res = client.table("staff").select("id, email").execute()
    return {row["id"]: row["email"] for row in res.data}


# ============================================================
# STEP 4: WRITE & ACTION FUNCTIONS
# ============================================================

def _extract_rpc_error(exc: Exception) -> str:
    """Extract a clean, human-readable message from a Supabase/PostgREST RPC error."""
    msg = getattr(exc, "message", None)
    return str(msg) if msg else str(exc)


def add_donor(name: str, phone: str, blood_group: str, consent: bool) -> dict:
    """Register a new donor (Postgres trigger automatically logs ADD_DONOR via auth.uid())."""
    client = get_client()
    row = {
        "name": name.strip(),   # Remove accidental leading/trailing whitespace
        "phone": phone.strip(),
        "blood_group": blood_group,
        "consent": consent,
        # Only store consent_date when the donor actually signed consent
        "consent_date": date.today().isoformat() if consent else None,
    }
    res = client.table("donors").insert(row).execute()
    # Supabase trigger trg_audit_donors automatically records ADD_DONOR using auth.uid()
    return res.data[0]


def add_donation_and_unit(donor_id: int, component: str) -> tuple[bool, str]:
    """Call atomic log_donation() RPC (enforces consent + 90-day cooldown + Quarantined status)."""
    client = get_client()
    try:
        # Single atomic Postgres transaction: checks consent, 90-day cooldown, inserts donation + Quarantined unit
        res = client.rpc("log_donation", {"p_donor_id": donor_id, "p_component": component}).execute()
        info = res.data or {}
        return True, (
            f"Logged {info.get('blood_group', '')} {component} unit #{info.get('unit_id', '')} "
            f"as Quarantined (expires {info.get('expires_on', '')})."
        )
    except Exception as exc:
        # Surface Postgres RAISE EXCEPTION messages (e.g. missing consent or 90-day cooldown) cleanly to UI
        return False, _extract_rpc_error(exc)


def clear_quarantine(unit_id: int) -> tuple[bool, str]:
    """Call atomic clear_quarantine() RPC to promote a Quarantined bag to Available."""
    client = get_client()
    try:
        # Locks the unit row and promotes Quarantined -> Available; trigger logs CLEAR_QUARANTINE
        client.rpc("clear_quarantine", {"p_unit_id": unit_id}).execute()
        return True, f"Unit #{unit_id} cleared quarantine and is now Available."
    except Exception as exc:
        return False, _extract_rpc_error(exc)


def create_request(hospital: str, patient_group: str, component: str, quantity: int, urgency: str) -> dict:
    """Create a new hospital blood request (Postgres trigger automatically logs CREATE_REQUEST)."""
    client = get_client()
    res = client.table("requests").insert({
        "hospital": hospital.strip(),
        "patient_group": patient_group,
        "component": component,
        "quantity": quantity,
        "urgency": urgency,
        "status": "Pending",
    }).execute()
    return res.data[0]


def reserve_for_request(request_id: int) -> int:
    """Call atomic reserve_units() RPC (locks requests row + FEFO blood_units SKIP LOCKED)."""
    client = get_client()
    # Postgres locks the request row (FOR UPDATE) and compatible Available bags (SKIP LOCKED) in one transaction
    res = client.rpc("reserve_units", {"p_request_id": request_id}).execute()
    return int(res.data or 0)


def issue_request(request_id: int) -> None:
    """Call atomic issue_request() RPC to mark Reserved bags and request as Issued."""
    client = get_client()
    # Atomically marks Reserved units -> Issued and request -> Issued; trigger logs ISSUE_UNITS
    client.rpc("issue_request", {"p_request_id": request_id}).execute()


def cancel_request(request_id: int) -> None:
    """Call atomic cancel_request() RPC to release unexpired Reserved bags and cancel request."""
    client = get_client()
    # Atomically releases unexpired Reserved bags -> Available and marks request Cancelled; trigger logs CANCEL_REQUEST
    client.rpc("cancel_request", {"p_request_id": request_id}).execute()

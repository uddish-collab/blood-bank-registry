from datetime import date, timedelta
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


def get_expiring_soon() -> list[dict]:
    """Return Available bags expiring within 2 days (Platelets) or 7 days (others)."""
    today = date.today()
    units = get_blood_units()
    expiring = []

    for unit in units:
        # Only warn about bags that are still sitting on the shelf as Available
        if unit["status"] != "Available":
            continue

        # Convert the 'YYYY-MM-DD' string from the database back into a Python date
        exp_date = date.fromisoformat(unit["expires_on"])
        days_left = (exp_date - today).days

        # Platelets expire in 5 days total, so we warn 2 days ahead; others 7 days ahead
        limit = 2 if unit["component"] == "Platelets" else 7
        if 0 <= days_left <= limit:
            unit["days_left"] = days_left
            expiring.append(unit)

    return expiring


def get_low_stock(threshold: int = 5) -> list[dict]:
    """Return (blood_group, component) pairs that have fewer than 5 Available bags."""
    today = date.today().isoformat()
    units = get_blood_units()

    # Count only bags that are Available and have not expired yet
    counts = {}
    for u in units:
        if u["status"] == "Available" and u["expires_on"] >= today:
            key = (u["blood_group"], u["component"])
            # counts.get(key, 0) returns 0 the first time we see a pair, then adds 1
            counts[key] = counts.get(key, 0) + 1

    # Loop through all 24 possible combinations (8 blood groups x 3 components)
    # so even pairs with 0 bags show up as low stock
    low = []
    for group in BLOOD_GROUPS:
        for comp in COMPONENTS:
            qty = counts.get((group, comp), 0)
            if qty < threshold:
                low.append({"blood_group": group, "component": comp, "available": qty})

    return low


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

def log_action(action: str, record_type: str, record_id: int, details: dict | None = None) -> None:
    """Save one entry to audit_log showing who did what."""
    client = get_client()
    # Record the logged-in user's ID, what action they took, which table/row changed, and extra info
    client.table("audit_log").insert({
        "staff_id": st.session_state.get("user_id"),
        "action": action,
        "record_type": record_type,
        "record_id": record_id,
        "details": details or {},
    }).execute()


def add_donor(name: str, phone: str, blood_group: str, consent: bool) -> dict:
    """Register a new donor and record their consent date if given."""
    client = get_client()
    row = {
        "name": name.strip(),   # .strip() removes accidental leading/trailing spaces
        "phone": phone.strip(),
        "blood_group": blood_group,
        "consent": consent,
        # Only save today's date if the donor actually gave consent
        "consent_date": date.today().isoformat() if consent else None,
    }
    res = client.table("donors").insert(row).execute()
    # Supabase returns a list of inserted rows; [0] grabs the newly created donor
    donor = res.data[0]
    log_action("ADD_DONOR", "donors", donor["id"], {"blood_group": blood_group})
    return donor


def add_donation_and_unit(donor_id: int, component: str) -> tuple[bool, str]:
    """Log a donation and create its blood bag (only if donor gave consent)."""
    client = get_client()
    # Fetch the donor first so we can check their consent and blood group
    donor_res = client.table("donors").select("*").eq("id", donor_id).execute()
    if not donor_res.data:
        return False, "Donor not found."

    donor = donor_res.data[0]
    # Business rule: a donation cannot be recorded without donor consent
    if not donor["consent"]:
        return False, "Cannot record donation without donor consent."

    today = date.today()
    # 1. Insert the donation visit into the donations table
    don_res = client.table("donations").insert({
        "donor_id": donor_id,
        "donation_date": today.isoformat(),
    }).execute()
    donation_id = don_res.data[0]["id"]

    # 2. Calculate the expiry date using the component's shelf life, then create the bag
    expires = today + timedelta(days=SHELF_LIFE_DAYS[component])
    unit_res = client.table("blood_units").insert({
        "donation_id": donation_id,
        "blood_group": donor["blood_group"],
        "component": component,
        "collected_on": today.isoformat(),
        "expires_on": expires.isoformat(),
        "status": "Available",
    }).execute()

    unit_id = unit_res.data[0]["id"]
    log_action("ADD_UNIT", "blood_units", unit_id, {"component": component, "blood_group": donor["blood_group"]})
    return True, f"Added {donor['blood_group']} {component} bag (expires {expires.isoformat()})."


def create_request(hospital: str, patient_group: str, component: str, quantity: int, urgency: str) -> dict:
    """Create a new hospital blood request."""
    client = get_client()
    res = client.table("requests").insert({
        "hospital": hospital.strip(),
        "patient_group": patient_group,
        "component": component,
        "quantity": quantity,
        "urgency": urgency,
        "status": "Pending",
    }).execute()
    req = res.data[0]
    log_action("CREATE_REQUEST", "requests", req["id"], {"hospital": hospital, "quantity": quantity})
    return req


def reserve_for_request(request_id: int) -> int:
    """Call our Postgres reserve_units() function to safely lock & reserve bags."""
    client = get_client()
    # .rpc() calls the SQL function we created in Supabase (Phase 1)
    # That SQL function handles locking, FEFO ordering, and audit logging atomically
    res = client.rpc("reserve_units", {"p_request_id": request_id}).execute()
    # Return how many bags were reserved (or 0 if none were available)
    return int(res.data or 0)


def issue_request(request_id: int) -> None:
    """Mark all Reserved bags for this request as Issued to the hospital."""
    client = get_client()
    # Step 1: Change all Reserved bags linked to this request to Issued
    client.table("blood_units").update({"status": "Issued"}).eq(
        "request_id", request_id
    ).eq("status", "Reserved").execute()

    # Step 2: Mark the hospital request itself as Issued
    client.table("requests").update({"status": "Issued"}).eq("id", request_id).execute()
    log_action("ISSUE_UNITS", "requests", request_id)


def cancel_request(request_id: int) -> None:
    """Cancel a request and release any Reserved (unexpired) bags back to Available."""
    today = date.today().isoformat()
    client = get_client()

    # Only release bags that are Reserved AND still unexpired (.gte = greater than or equal to today).
    # We never touch Issued bags (already sent to the hospital) or expired bags.
    client.table("blood_units").update({
        "status": "Available",
        "request_id": None,
    }).eq("request_id", request_id).eq("status", "Reserved").gte("expires_on", today).execute()

    # Mark the request as Cancelled and log the action
    client.table("requests").update({"status": "Cancelled"}).eq("id", request_id).execute()
    log_action("CANCEL_REQUEST", "requests", request_id)

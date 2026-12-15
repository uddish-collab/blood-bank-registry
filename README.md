<div align="center">
  <img src="assets/logo.png" alt="Blood Bank Registry Logo" width="112" />
  <h1>Blood Bank Stock &amp; Donor Coordination Registry</h1>
  <p>
    <strong>Clinical-Grade Inventory Control, Donor Coordination &amp; Atomic FEFO Allocation Prototype</strong>
  </p>
  <p>
    <img src="https://img.shields.io/badge/Python-3.12+-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python" />
    <img src="https://img.shields.io/badge/Streamlit-Clinical%20UI-F43F5E?style=flat-square&logo=streamlit&logoColor=white" alt="Streamlit" />
    <img src="https://img.shields.io/badge/Supabase-Auth%20%26%20RLS-3ECF8E?style=flat-square&logo=supabase&logoColor=white" alt="Supabase" />
    <img src="https://img.shields.io/badge/PostgreSQL-FEFO%20RPC-4169E1?style=flat-square&logo=postgresql&logoColor=white" alt="PostgreSQL" />
  </p>
</div>

---

<div align="center">
  <a href="https://blood-bank-registry.streamlit.app">
    <img src="assets/nezuko_link.svg" alt="Live Prototype — blood-bank-registry.streamlit.app" width="600" />
  </a>
</div>

## Overview

Hospital blood banks operate under strict biological shelf lives and emergency demand where manual logs cause expired inventory, double-booked stock, and audit gaps. **Blood Bank Stock & Donor Coordination Registry** is a clinical operations prototype built to prevent wastage, eliminate concurrent allocation races, and enforce full donor-to-patient traceability.

| Operational Challenge | Engineering Solution |
| :--- | :--- |
| **Preventable Expiry** (`Platelets` expire in 5 days) | Strict **First-Expired, First-Out (FEFO)** allocation, auto-expiry sweeps, and urgent expiry alerts. |
| **Concurrent Double-Booking** | Atomic PostgreSQL RPCs (`FOR UPDATE` / `SKIP LOCKED`) prevent two sessions from reserving the same unit. |
| **Transfusion Compatibility Risk** | Built-in **71-rule ABO/Rh compatibility matrix** across all 8 blood groups and 3 components. |
| **Screening & Compliance Gaps** | Mandatory **Quarantine** gate, **90-day donor cooldown** trigger, and **append-only `audit_log`**. |

---

## Key Capabilities

- **Quarantine Screening Gate:** New donations enter `Quarantined` via `log_donation()` and cannot be reserved until cleared to `Available` through `clear_quarantine()`.
- **90-Day Donor Cooldown & Consent:** A `BEFORE INSERT` PostgreSQL trigger (`enforce_donor_cooldown`) blocks repeat donations within 90 days; consent is enforced before collection.
- **Atomic Lifecycle RPCs:** `log_donation()`, `clear_quarantine()`, `reserve_units()`, `issue_request()`, and `cancel_request()` execute inside `SECURITY INVOKER` transactions with row-level locks.
- **Tamper-Proof Audit Trail:** PostgreSQL triggers (`fn_audit_changes`) automatically record every change using `auth.uid()`, with `UPDATE` and `DELETE` revoked from app roles.
- **Clinical Workspace & Exports:** `0ms` client-side table filtering, interactive SVG analytics, IST (`+05:30`) compliance logs, and one-click `.xlsx` exports.

---

## System Architecture

<div align="center">
  <img src="assets/architecture.svg" alt="Blood Bank Registry System Architecture" width="760" />
</div>

> **How Auto-Reserve Works:** Locks the hospital order → picks compatible, soonest-expiring `Available` units → marks them `Reserved` → records the action automatically.

---

## Database Schema

<div align="center">
  <img src="assets/schema.svg" alt="Blood Bank Registry PostgreSQL Schema" width="760" />
</div>

<details>
<summary><strong>View all 7 tables &amp; column specifications</strong></summary>

#### `donors`
| Column | Type | Constraints / Notes |
| :--- | :--- | :--- |
| `id` | `bigint` | **PK** |
| `name` | `text` | Donor full name |
| `phone` | `text` | Contact number |
| `blood_group` | `text` | ABO/Rh group (`O-` to `AB+`) |
| `consent` | `boolean` | Must be `true` before `log_donation()` |
| `consent_date` | `date` | Date consent was signed |

#### `donations`
| Column | Type | Constraints / Notes |
| :--- | :--- | :--- |
| `id` | `bigint` | **PK** |
| `donor_id` | `bigint` | **FK** → `donors(id)`; `trg_enforce_donor_cooldown` blocks `< 90` days |
| `donation_date` | `date` | Collection date |

#### `blood_units`
| Column | Type | Constraints / Notes |
| :--- | :--- | :--- |
| `id` | `bigint` | **PK** |
| `donation_id` | `bigint` | **FK** → `donations(id)` |
| `blood_group` | `text` | Donor blood group |
| `component` | `text` | `Red Cells` (`+42d`), `Platelets` (`+5d`), or `Plasma` (`+365d`) |
| `collected_on` | `date` | Collection date |
| `expires_on` | `date` | Deterministic expiry date |
| `status` | `text` | `CHECK` in `Quarantined`, `Available`, `Reserved`, `Issued`, `Expired` |
| `request_id` | `bigint` | **FK** (nullable) → `requests(id)` |

#### `requests`
| Column | Type | Constraints / Notes |
| :--- | :--- | :--- |
| `id` | `bigint` | **PK** |
| `hospital` | `text` | Requesting hospital |
| `patient_group` | `text` | Recipient blood group |
| `component` | `text` | Requested component |
| `quantity` | `integer` | Units required |
| `urgency` | `text` | `Normal` or `Critical` |
| `status` | `text` | `Pending`, `Partial`, `Reserved`, `Issued`, or `Cancelled` |
| `created_at` | `timestamptz` | Creation timestamp |

#### `compatibility_rules`
| Column | Type | Constraints / Notes |
| :--- | :--- | :--- |
| `donor_group` | `text` | Compatible donor blood group |
| `recipient_group` | `text` | Target patient blood group (`71` clinically valid rules) |
| `component` | `text` | `Red Cells`, `Platelets`, or `Plasma` |

#### `staff`
| Column | Type | Constraints / Notes |
| :--- | :--- | :--- |
| `id` | `uuid` | **PK** (matches `auth.uid()`) |
| `email` | `text` | Staff email synced on login |
| `full_name` | `text` | Display name for audit attribution |

#### `audit_log`
| Column | Type | Constraints / Notes |
| :--- | :--- | :--- |
| `id` | `bigint` | **PK** |
| `staff_id` | `uuid` | **FK** → `staff(id)` via `auth.uid()` |
| `action` | `text` | `ADD_DONOR`, `ADD_UNIT`, `CLEAR_QUARANTINE`, `RESERVE_UNITS`, etc. |
| `record_type` | `text` | Target table name |
| `record_id` | `bigint` | Target row ID |
| `details` | `jsonb` | Structured event metadata |
| `created_at` | `timestamptz` | Event timestamp (`UPDATE` & `DELETE` revoked) |

</details>

---

## Tech Stack

| Layer | Technologies |
| :--- | :--- |
| **Frontend** | Python 3.12+, Streamlit, Inline SVG & JS |
| **Backend & Database** | Supabase Auth, PostgreSQL, PL/pgSQL |
| **Exports** | `pandas`, `openpyxl` (`.xlsx`) |

---

## Application Screens

| Screen | Purpose |
| :--- | :--- |
| **Registry Dashboard** | Live KPIs, instant-search blood stock table, and urgent expiry schedule |
| **Donors & Stock** | `+ Register Donor`, `+ Log Donation`, `Clear Quarantine` screening, and `.xlsx` export |
| **Hospital Requests** | Prioritized requests queue, compatible stock preview, and `Auto-Reserve` / `Issue` / `Cancel` |
| **Audit Log** | IST (`+05:30`) compliance trail with staff attribution and `.xlsx` export |
| **Analytics** | Inventory status donut, component volume, 7-day trend, and supply vs. demand |

---

## Project Structure

```text
blood-bank-registry/
├── app.py                   # Streamlit clinical UI, custom theme, charts, and workflows
├── db.py                    # Supabase client, session sync, and atomic RPC wrappers
├── requirements.txt         # Runtime Python dependencies
├── .streamlit/
│   └── config.toml          # Global Streamlit dark theme (#18181B / #F43F5E)
└── assets/
    ├── logo.png             # Brand ECG infinity mark
    ├── favicon.png          # Browser favicon & profile avatar
    ├── nezuko_link.svg      # Animated live-prototype link card
    ├── architecture.svg     # System architecture diagram
    ├── schema.svg           # PostgreSQL relational schema diagram
    └── heartbeat.svg        # Animated footer ECG divider
```

---

<div align="center">
  <img src="assets/heartbeat.svg" alt="Every unit tracked is a heartbeat kept alive." width="420" />
</div>

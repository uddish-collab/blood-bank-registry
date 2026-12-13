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

Hospital blood banks operate under unforgiving biological timelines and life-critical demand. Manual spreadsheets and disconnected logs fail under pressure, leading to expired units, double-booked stock during emergencies, and untraceable handoffs.

**Blood Bank Stock & Donor Coordination Registry** is a working clinical operations prototype engineered to eliminate wastage, prevent concurrent allocation races, and enforce complete donor-to-patient traceability inside a minimalist, high-contrast dark interface.

| Operational Challenge | Prototype Solution |
| :--- | :--- |
| **Preventable Expiry Wastage** (`Platelets` expire in **5 days**) | Strict **First-Expired, First-Out (FEFO)** sorting, automated expiry sweeps, and **2-day / 7-day** urgent alerts. |
| **Concurrent Double-Allocation** during emergency surges | Atomic PostgreSQL RPC (`reserve_units`) using **`FOR UPDATE SKIP LOCKED`** row-level locking. |
| **Incompatible Transfusion Risk** across ABO/Rh groups | Built-in **71-rule compatibility matrix** across all 8 blood groups and 3 components. |
| **Consent & Audit Compliance Gaps** | Hard consent gate before donation logging + immutable, staff-attributed **IST (`+05:30`)** audit trail. |

---

## System Architecture

```mermaid
flowchart LR
    UI["Streamlit Clinical UI\n(app.py)"] -->|HTTPS + JWT| Auth["Supabase Auth\n(Staff Session & RLS)"]
    UI -->|Typed Queries| Py["Backend Data Layer\n(db.py)"]
    Py -->|SELECT / INSERT / UPDATE| DB[("Supabase PostgreSQL\n7 Relational Tables")]
    Py -->|"RPC: reserve_units(p_request_id)"| RPC["Atomic FEFO Allocator\n(FOR UPDATE SKIP LOCKED)"]
    RPC --> DB
    DB --> Audit["Immutable Audit Trail\n(audit_log + staff sync)"]
```

### Atomic FEFO Fulfillment Flow

```mermaid
sequenceDiagram
    participant Staff as Authenticated Staff
    participant App as Streamlit UI (app.py)
    participant DB as Postgres RPC (reserve_units)
    participant Audit as Audit Log

    Staff->>App: Click "Auto-Reserve" on Open Request
    App->>DB: Call reserve_units(p_request_id)
    DB->>DB: Match 71 compatibility_rules + Available unexpired bags
    DB->>DB: Lock soonest-expiring bags (FEFO + FOR UPDATE SKIP LOCKED)
    DB->>DB: Update blood_units -> Reserved & requests -> Reserved/Partial
    DB->>Audit: Insert atomic RESERVE_UNITS record with staff_id
    DB-->>App: Return reserved bag count
    App-->>Staff: Show ECG heartbeat toast & refresh live tables
```

---

## Technology Stack

| Layer | Technology | Role in Prototype |
| :--- | :--- | :--- |
| **Frontend & UI** | **Python, Streamlit** | Multi-screen clinical workspace, modal dialogs, and session-cached state management. |
| **Visualizations & Styling** | **Custom CSS, `components.html`, SVG/JS** | Dark-luxury `#18181B` / `#F43F5E` theme, `0ms` client-side table search/filtering, interactive donut, line, bar, and heatmap charts. |
| **Backend & Auth** | **Supabase Auth & PostgREST** | Staff authentication, JWT session persistence across reloads, and Row-Level Security (`TO authenticated`). |
| **Database & Concurrency** | **Supabase PostgreSQL & PL/pgSQL** | Relational schema (`7` tables), `71` compatibility rules, and atomic `reserve_units()` FEFO RPC (`FOR UPDATE SKIP LOCKED`). |
| **Reporting & Exports** | **`pandas`, `openpyxl`** | One-click `.xlsx` workbook generation for blood inventory and compliance audit logs. |

---

## Core Engineering Highlights

### 1. Concurrency-Safe FEFO Allocation (`reserve_units`)
- Matches open hospital requests against **`compatibility_rules`** (`71` clinically valid `(donor_group, patient_group, component)` rules).
- Selects only `Available`, non-expired bags (`expires_on >= CURRENT_DATE`) ordered by **soonest `expires_on` first**.
- Executes with **`FOR UPDATE SKIP LOCKED`** inside PostgreSQL so concurrent staff sessions never block or reserve the same physical unit twice.

### 2. Clinical Safety & Shelf-Life Guardrails
- **Signed Consent Enforcement:** `add_donation_and_unit()` blocks blood bag creation unless `donors.consent = true`.
- **Deterministic Expiry Calculation:** Automatically assigns shelf life on collection (`Red Cells`: **+42 days**, `Platelets`: **+5 days**, `Plasma`: **+365 days**) and marks overdue stock `Expired` on load.
- **Threshold Monitoring:** Flags **Units Near Expiry** (`≤ 2d` Platelets, `≤ 7d` others) and **Low Stock Alerts** (`< 4` available bags across all `24` group/component pairs).

### 3. Security, RLS & Staff Attribution
- **Row-Level Security:** Every table enforces `TO authenticated` policies; `reserve_units()` runs as `SECURITY INVOKER`.
- **Staff Directory Sync:** `login()` and `restore_session()` upsert the user's UUID and email into `staff` so `audit_log` always displays the exact staff email behind every action.

---

## Application Modules

| Screen | Purpose & Capabilities |
| :--- | :--- |
| **Login** | Borderless dark authentication screen with animated SVG ECG lines, cookie-backed session restore, and shake validation feedback. |
| **Registry Dashboard** | 4 hover-glow KPI cards (`Available Units`, `Units Near Expiry`, `Low Stock Alerts`, `Pending Hospital Orders`), `0ms`-searchable **Blood Stock** table, and **Urgent Expiry Schedule**. |
| **Donors & Stock** | Modal forms (**+ Register Donor**, **+ Log Donation**), status/consent filter pills, floating heartbeat toast confirmations, and `.xlsx` inventory export. |
| **Hospital Requests** | Prioritized **Requests Queue**, **+ New Request** modal, **Compatible Stock Ready** FEFO preview, and one-click **Auto-Reserve**, **Issue**, and **Cancel** actions. |
| **Audit Log** | Human-readable compliance trail with IST (`+05:30`) timestamps, staff email resolution, category pills (`All / Stock / Requests / Cancelled`), live search, and `.xlsx` export. |
| **Analytics** | Interactive **Inventory Status** donut ring, **Component Volume** bars, **7-Day Collection Trend** SVG line graph, and component-sliced **Supply vs. Open Hospital Demand** bar graph. |
| **Profile** | Compact staff session card with animated ECG heartbeat quote paired with an interactive `8 × 3` **Live Stock Coverage Heatmap** (`0–3 Low`, `4–5 Watch`, `6+ Healthy`). |

---

## Database Schema

| Table | Purpose | Key Columns |
| :--- | :--- | :--- |
| `staff` | Authorized staff directory | `id` (UUID), `email`, `full_name` |
| `donors` | Registered blood donors | `id`, `name`, `phone`, `blood_group`, `consent`, `consent_date` |
| `donations` | Donation visit log | `id`, `donor_id` (FK), `donation_date` |
| `blood_units` | Physical blood bag inventory | `id`, `donation_id` (FK), `blood_group`, `component`, `collected_on`, `expires_on`, `status`, `request_id` |
| `requests` | Hospital blood orders | `id`, `hospital`, `patient_group`, `component`, `quantity`, `urgency`, `status`, `created_at` |
| `compatibility_rules` | ABO/Rh transfusion matrix | `71` valid `(donor_group, patient_group, component)` rules |
| `audit_log` | Immutable compliance trail | `id`, `staff_id`, `action`, `record_type`, `record_id`, `details` (JSONB), `created_at` |

---

## Repository Layout

```text
blood-bank-registry/
├── app.py                   # Streamlit UI, custom dark theme, interactive charts, and clinical workflows
├── db.py                    # Supabase client, auth/session sync, FEFO RPC wrapper, and DB operations
├── requirements.txt         # Runtime Python dependencies
├── .streamlit/
│   └── config.toml          # Global Streamlit dark-luxury theme (#18181B / #F43F5E)
└── assets/
    ├── logo.png             # Brand ECG infinity mark
    └── favicon.png          # Liquid blood-drop browser favicon & profile avatar
```

---

## Design System & Color Semantics

| Token / Hex | Surface / Semantic Role |
| :--- | :--- |
| `#18181B` | Primary matte obsidian canvas & iframe background |
| `#1F1F23` | Elevated KPI, chart, and table card surfaces (`#2A2A30` hairline borders) |
| `#F43F5E` | Brand crimson accent, **Low Stock / Critical / Expired** alerts, and active indicators |
| `#10B981` | **Available / Healthy / Signed** stock & supply bar indicators |
| `#F59E0B` | **Units Near Expiry / Watch / Issued** warning states |
| `#06B6D4` | **Pending Orders / Reserved / Plasma** operational highlights |

---

<div align="center">
  <img src="assets/heartbeat.svg" alt="Every unit tracked is a heartbeat kept alive." width="420" />
</div>


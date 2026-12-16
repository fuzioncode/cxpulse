# ⚡ CxPulse

Mobile-friendly commissioning checklist dashboard for **SAI** and **CPG** field teams. Extracts active **Level 1, Level 2, and Level 3** checklists (`Not Started` and `In Progress`) directly from an authenticated Android Work Profile browser session without requiring CxAlloy API tokens.

## How It Works
1. **Work Profile Auth:** Log into `tq.cxalloy.com` inside your Android Work Profile browser (Edge or Chrome for Work).
2. **Bookmarklet Sync:** Run the **CxPulse Sync** bookmarklet on the Checklists view to extract active SAI/CPG rows and pass them to `cxpulse.streamlit.app` via URL payload (with automatic clipboard fallback for large projects).
3. **One-Tap Asset Jump:** Tap **Open Asset ↗** on any checklist row to jump directly back into the exact CxAlloy checklist or asset page inside your authenticated Work browser.
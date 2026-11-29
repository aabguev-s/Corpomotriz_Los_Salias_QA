# Grafana QA Metrics & Governance Hub (ISO/IEC 25010)

Grafana sits in the **Gobernanza y Reportes** layer of the QA ecosystem. It acts as a unified, interactive visualization layer so the QA metrics leader can manage **IEEE 1061 / PAC tables** (Google Sheets), **IEEE 1044 defects** (Jira Cloud `ADLCDSQ`), **static quality metrics** (SonarQube Cloud), and **test execution trends** (Allure / GitHub Actions) in one place—instead of juggling raw spreadsheets and separate portals.

---

## 1. Quickstart (Zero-Config Demo Mode)

You can launch **Grafana alone** (fastest for QA demos) or the **full stack**:

```bash
# Option A: Start only Grafana (seconds)
docker compose up grafana

# Option B: Start MySQL + Backend + Frontend + Grafana
docker compose up --build
```

Open **<http://localhost:3000>** and sign in with:
- **Username:** `admin`
- **Password:** `admin`

Grafana automatically loads the home dashboard **`QA Governance & ISO/IEC 25010 (Editable Demo)`** under the **`QA - ISO 25010`** folder. It uses inline demo data (`QA-Demo-Inline`) so every chart, gauge, and IEEE 1061 table works immediately without API keys.

---

## 2. Editing Dashboards Live (for Demonstrations)

Both provisioned dashboards have `editable: true` and `allowUiUpdates: true`:

1. Click the **`⋮` (panel menu) -> `Edit`** on any panel (e.g., *Matriz de Métricas IEEE 1061*).
2. You can:
   - Edit table rows directly in the inline JSON editor during a demo.
   - Change thresholds, colors, or visualization types (Table, Bar Chart, Stat, Gauge).
   - Switch the panel's **Data source** dropdown from `QA-Demo-Inline` to `Google-Sheets-QA`, `Jira-Cloud`, `SonarQube-Cloud`, or `Allure-Reports`.
3. Click **`Apply`** and **`Save dashboard`** (changes persist in the `grafana_data` Docker volume, and you can export the JSON via **Share -> Export -> Save to file** to commit updates back into `grafana/dashboards/`).

---

## 3. Connecting Live Ecosystem Data Sources

Copy `.env.example` to `.env` (already ignored by Git) and fill in the credentials you want to activate, then restart Grafana (`docker compose up -d --force-recreate grafana`):

```bash
cp .env.example .env
```

### A. SonarQube Cloud & Allure Reports (Works Out of the Box for Public Projects)
Open **`Dashboards -> QA - ISO 25010 -> QA Live Integrations (Jira · SonarQube · Allure · Google Sheets)`**:
- **SonarQube Cloud** queries `https://sonarcloud.io/api/measures/component?component=aabguev-s_Corpomotriz_Los_Salias_QA` automatically. *(If your SonarCloud project is private, open **Connections -> Data sources -> SonarQube-Cloud**, switch Auth to **Basic Auth**, and paste your `SONAR_TOKEN` as Username with an empty password.)*
- **Allure Reports** queries `https://aabguev-s.github.io/Corpomotriz_Los_Salias_QA/widgets/summary.json`.

### B. Jira Cloud (`ADLCDSQ`) — Pulling Issues into Grafana (100% Free)
Grafana's official Jira plugin requires a paid Enterprise license, so this setup uses the free, open-source **Infinity Data Source** (`yesoreyeram-infinity-datasource`) against **Jira Cloud REST API v3**:
1. Create a Jira API token at <https://id.atlassian.com/manage-profile/security/api-tokens>.
2. In `.env`, set:
   ```env
   JIRA_BASE_URL=https://your-team.atlassian.net
   JIRA_USER_EMAIL=you@domain.com
   JIRA_API_TOKEN=ATATT3x...
   ```
3. Restart Grafana (`docker compose up -d --force-recreate grafana`).
4. In **`QA Live Integrations`**, set the top variable **`Jira Base URL`** to your site URL and **`Jira Project Key`** to `ADLCDSQ`. The Jira table will populate live via `/rest/api/3/search/jql`.

### C. Google Sheets — QA Metrics Leader's IEEE 1061 / PAC Tables
1. In **Google Cloud Console**, enable the **Google Sheets API** and create an **API Key** (for link-shared sheets) or a **Service Account JSON** (for private sheets).
2. Set `GOOGLE_SHEETS_API_KEY` in `.env` (or upload the Service Account JSON directly in Grafana under **Connections -> Data sources -> Google-Sheets-QA**).
3. Copy the **Spreadsheet ID** from the Google Sheets URL:
   `https://docs.google.com/spreadsheets/d/<SPREADSHEET_ID>/edit`
4. Paste it into the **`Google Sheet ID (IEEE 1061)`** variable at the top of **`QA Live Integrations`** and edit the panel's `Range` (e.g., `Metricas_IEEE_1061!A1:G30`).

---

## 4. Integrating Grafana *Back Into* the Jira Cloud Ecosystem

Local `http://localhost:3000` is great for development and live demos, but **Jira Cloud** cannot link to `localhost` for remote teammates. To integrate Grafana directly into Jira Cloud:

1. **Create a free Grafana Cloud account** at <https://grafana.com/products/cloud/> (Free Forever tier includes hosted Grafana, Infinity plugin, and Google Sheets plugin).
2. **Install the same two free plugins** in Grafana Cloud (**Administration -> Plugins**):
   - `Infinity` (`yesoreyeram-infinity-datasource`)
   - `Google Sheets` (`grafana-googlesheets-datasource`)
3. **Import our exact dashboards** in 1 click (**Dashboards -> New -> Import** -> upload `grafana/dashboards/qa-governance-demo-editable.json` and `grafana/dashboards/qa-live-integrations.json`).
4. **Link Grafana inside Jira Cloud (`ADLCDSQ`)**:
   - **Project Sidebar Shortcut:** In Jira Cloud -> **Project settings -> Project shortcuts -> Add shortcut**, paste your Grafana Cloud dashboard URL (e.g., *QA Metrics Dashboard (Grafana)*) so the whole team accesses it from Jira's left menu.
   - **Jira Issue Web Links / Smart Links:** Paste any Grafana Cloud dashboard or panel URL directly into a Jira issue description, comment, or Web Link (just like `.github/scripts/notify-jira.py` does for Allure Reports).
   - **Optional:** Install the **Grafana for Jira** app from the Atlassian Marketplace to embed live Grafana panels directly inside Jira issues/dashboards.

---

## 5. File Structure

```text
grafana/
├── provisioning/
│   ├── datasources/
│   │   └── datasources.yml               # Auto-provisioned Infinity, Google Sheets, and MySQL datasources
│   └── dashboards/
│       └── dashboards.yml                # Auto-loads dashboards with allowUiUpdates: true
└── dashboards/
    ├── qa-governance-demo-editable.json  # Ready-to-demo editable ISO 25010 / IEEE 1061 / 1044 dashboard
    └── qa-live-integrations.json         # Pre-wired to live SonarQube, Allure, Jira Cloud & Google Sheets
```

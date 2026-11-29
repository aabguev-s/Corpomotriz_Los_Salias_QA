# Allure Reports & Jira Cloud Integration

The CI/CD workflow ([.github/workflows/ci.yml](./.github/workflows/ci.yml)) automatically aggregates **backend** (JUnit 5 + Testcontainers) and **frontend** (Angular / Karma / Jasmine) results into a unified **Allure Report**, publishes it with historical trend charts to **GitHub Pages**, and syncs results to **Jira Cloud** via REST API v3.

---

## 1. Enabling GitHub Pages (One-Time Setup)

1. Push the workflow to `main` (or trigger it manually via **Actions -> CI/CD - Tests & Quality Gate -> Run workflow**). The `allure-report` job will automatically create and push the `gh-pages` branch.
2. In your GitHub repository, open **Settings -> Pages**.
3. Under **Build and deployment**:
   - **Source:** `Deploy from a branch`
   - **Branch:** `gh-pages` / `/ (root)` -> **Save**.
4. Your Allure dashboard (with historical pass/fail trends, categories, suites, and timelines) will be hosted at:
   `https://<owner>.github.io/<repo>/`

> On pull requests, the full report is still generated and attached as the `allure-html-report` workflow artifact without overwriting `main`'s live dashboard.

---

## 2. Connecting Jira Cloud (100% Free via REST API)

1. Generate a personal Jira API token at <https://id.atlassian.com/manage-profile/security/api-tokens>.
2. In GitHub, go to **Settings -> Secrets and variables -> Actions -> New repository secret** and add:

| Secret Name | Required | Example Value | Description |
| :--- | :---: | :--- | :--- |
| `JIRA_BASE_URL` | Yes | `https://your-team.atlassian.net` | Base URL of your Jira Cloud site |
| `JIRA_USER_EMAIL` | Yes | `you@domain.com` | Email of the Atlassian account that owns the API token |
| `JIRA_API_TOKEN` | Yes | `ATATT3xFfGF0...` | API token created in step 1 |
| `JIRA_DEFAULT_ISSUE` | Optional | `QA-1` | Fallback Jira issue key updated when no issue key appears in the branch/PR/commit |

### How Issue Keys Are Detected

[.github/scripts/notify-jira.py](./.github/scripts/notify-jira.py) automatically looks for Jira keys (such as `QA-12` or `CLS-45`) in:
1. The manual `jira_issue` input when triggering `workflow_dispatch`
2. Pull Request title
3. Branch name (e.g., `feature/QA-12-fix-auth`)
4. Head commit message (e.g., `fix(auth): QA-12 hash passwords with bcrypt`)
5. `JIRA_DEFAULT_ISSUE` secret (if none of the above contain a key)

For every matched Jira issue, CI automatically:
- Attaches/updates a **Web Link** (`Allure Test Report`) on the Jira issue pointing directly to the Allure report.
- Posts a **formatted QA summary comment** (Total, Passed, Failed, Broken, Skipped, Pass Rate %, and direct links to Allure + the GitHub Actions run).

> If the Jira secrets are not configured yet, the step logs a notice and exits cleanly without failing the workflow.

---

## 3. Generating the Allure Report Locally

After running backend (`mvn test` in `backend/`) and frontend (`npm run test:ci` in `frontend/`) tests:

```bash
mkdir -p allure-results
cp -r backend/target/allure-results/* allure-results/
cp frontend/test-results/junit/frontend-junit.xml allure-results/
cp .github/allure/categories.json allure-results/
npx allure-commandline@2.32.0 generate allure-results --clean -o allure-report
npx allure-commandline@2.32.0 open allure-report
```

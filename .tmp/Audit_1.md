# Medical Operations and Process Governance Middle Platform API Service Static Audit

## 1. Verdict
- Overall conclusion: **Fail**

## 2. Scope and Static Verification Boundary
- Reviewed: repository structure, docs, config/manifests, FastAPI entry points, route registration, dependencies, auth/authorization, service layer, ORM models, Alembic migration, middleware, logging points, and test artifacts. Evidence includes `repo/app/main.py:33`, `repo/app/api/router.py:21`, `repo/alembic/versions/d26ae1927b0b_initial_schema.py:21`, `repo/run_tests.sh:1`.
- Not reviewed: runtime behavior, deployed environment, PostgreSQL behavior, APScheduler execution timing, Docker/container execution, file-system side effects, and actual HTTPS termination.
- Intentionally not executed: app startup, tests, Docker, migrations, shell test script, or external services, per static-only boundary.
- Manual verification required for: real startup viability, actual DB migration success, scheduler job execution, background export completion, actual file deduplication behavior on disk, HTTPS deployment, and any runtime timing/race-condition outcomes.

## 3. Repository / Requirement Mapping Summary
- Prompt goal: a FastAPI middle-platform API for hospital operations with org isolation, four-tier roles, identity/auth, analytics/reporting/export, approval workflows, governance/versioning/rollback, backups/retries, encrypted sensitive data, desensitized responses, immutable audit logs, attachment controls, and risk-controlled login.
- Main mapped implementation areas: auth and lockout in `repo/app/api/v1/auth.py:21` and `repo/app/services/auth_service.py:40`; org/role models and guards in `repo/app/models/organization.py:13`, `repo/app/models/role.py:14`, `repo/app/dependencies.py:45`; approvals/tasks in `repo/app/api/v1/approvals.py:29`, `repo/app/services/approval_service.py:62`, `repo/app/services/task_service.py:32`; analytics/export/governance in `repo/app/services/metric_service.py:13`, `repo/app/services/export_service.py:21`, `repo/app/services/data_governance_service.py:88`; audit/desensitization in `repo/app/middleware/audit_middleware.py:23`, `repo/app/middleware/desensitize.py:23`.
- Main static outcome: the repo has a credible multi-module skeleton and schema, but core requirement fit is only partial because authorization semantics, object-level isolation, idempotency semantics, analytics scope, rollback semantics, HTTPS enforcement, documentation, and tests are materially incomplete.

## 4. Section-by-section Review

### 4.1 Documentation and Static Verifiability
- **1.1 Documentation and static verifiability**
  - Conclusion: **Fail**
  - Rationale: startup artifacts exist, but the primary docs are placeholders and there is no README with run/test/config guidance; Docker config also disagrees with application config variable names.
  - Evidence: `docs/design.md:1`, `docs/api-spec.md:1`, `repo/entrypoint.sh:4`, `repo/Dockerfile:23`, `repo/docker-compose.yml:24`, `repo/app/config.py:11`
  - Manual verification note: runtime startup may still be possible, but cannot be proven statically from the delivered documentation.

### 4.2 Prompt Deviation
- **1.2 Whether the delivered project materially deviates from the Prompt**
  - Conclusion: **Partial Pass**
  - Rationale: the implementation is centered on the requested platform domains and uses FastAPI/SQLAlchemy/PostgreSQL-oriented structure, but several core prompt semantics are weakened: permission-by-resource-operation is defined but not enforced, analytics/export only operate on metric snapshots, workflow branching/parallel semantics are simplified, rollback does not restore business data, and HTTPS-only is not enforced.
  - Evidence: `repo/app/main.py:33`, `repo/app/dependencies.py:112`, `repo/app/services/metric_service.py:81`, `repo/app/services/export_service.py:58`, `repo/app/services/task_service.py:95`, `repo/app/services/data_governance_service.py:182`

### 4.3 Delivery Completeness
- **2.1 Core functional requirements coverage**
  - Conclusion: **Partial Pass**
  - Rationale: identity, orgs, roles, workflows, tasks, attachments, metrics, exports, governance, data dictionary, notifications, and audit endpoints exist; however multiple explicit requirements are only partially implemented or missing in substance.
  - Evidence: `repo/app/api/router.py:23`, `repo/app/api/v1/auth.py:21`, `repo/app/api/v1/organizations.py:20`, `repo/app/api/v1/approvals.py:84`, `repo/app/api/v1/metrics.py:26`, `repo/app/api/v1/exports.py:30`, `repo/app/api/v1/data_governance.py:24`
  - Manual verification note: end-to-end behavior still requires runtime verification.
- **2.2 End-to-end deliverable vs partial/demo**
  - Conclusion: **Partial Pass**
  - Rationale: the repository is a full service-shaped codebase with models, migrations, routers, and deployment artifacts, but it still resembles an incomplete product due to placeholder docs, no real automated test suite, and several business flows implemented as narrow approximations.
  - Evidence: `repo/app/main.py:33`, `repo/alembic/versions/d26ae1927b0b_initial_schema.py:21`, `repo/run_tests.sh:1`, `docs/design.md:3`

### 4.4 Engineering and Architecture Quality
- **3.1 Structure and module decomposition**
  - Conclusion: **Pass**
  - Rationale: code is split reasonably across routers, services, models, schemas, middleware, and utilities rather than collapsed into a single file.
  - Evidence: `repo/app/api/router.py:7`, `repo/app/services/auth_service.py:1`, `repo/app/models/approval.py:1`, `repo/app/middleware/audit_middleware.py:1`
- **3.2 Maintainability and extensibility**
  - Conclusion: **Partial Pass**
  - Rationale: the project leaves room for extension through service/model separation, but maintainability is undermined by unused permission infrastructure, config inconsistencies, placeholder docs, and business rules encoded in simplistic linear logic.
  - Evidence: `repo/app/dependencies.py:112`, `repo/app/services/task_service.py:104`, `repo/docker-compose.yml:24`, `docs/api-spec.md:3`

### 4.5 Engineering Details and Professionalism
- **4.1 Error handling, logging, validation, API design**
  - Conclusion: **Partial Pass**
  - Rationale: there is basic validation and HTTP exception handling, logging categories exist, and key constraints are modeled; however logs expose password reset tokens, logout revocation is incomplete, non-GET responses are not desensitized, and several authorization paths are under-protected.
  - Evidence: `repo/app/schemas/auth.py:9`, `repo/app/services/auth_service.py:48`, `repo/app/services/auth_service.py:183`, `repo/app/middleware/desensitize.py:27`, `repo/app/dependencies.py:19`
- **4.2 Product/service realism**
  - Conclusion: **Partial Pass**
  - Rationale: the codebase resembles a real service more than a single-file demo, but missing docs/tests and weakened security/compliance semantics keep it below a production-like standard.
  - Evidence: `repo/app/main.py:33`, `repo/alembic/versions/d26ae1927b0b_initial_schema.py:21`, `repo/run_tests.sh:1`, `docs/design.md:3`

### 4.6 Prompt Understanding and Requirement Fit
- **5.1 Business-goal accuracy and semantic fit**
  - Conclusion: **Fail**
  - Rationale: the repository understands the requested domains, but several key prompt semantics are misinterpreted or not fulfilled: permission semantics are not actually enforced, duplicate approval submission semantics are not truly “within 24 hours,” analytics/search/export scope is much narrower than appointments/patients/doctors/expenses, attachment authorization lacks business ownership checks, rollback only versions metadata, and HTTPS-only is absent.
  - Evidence: `repo/app/dependencies.py:112`, `repo/app/services/approval_service.py:57`, `repo/app/services/metric_service.py:81`, `repo/app/services/export_service.py:58`, `repo/app/services/attachment_service.py:63`, `repo/app/main.py:44`

### 4.7 Aesthetics
- **6.1 Frontend-only/full-stack aesthetics**
  - Conclusion: **Not Applicable**
  - Rationale: repository is backend-only FastAPI service; no frontend/UI layer was delivered.
  - Evidence: `repo/app/main.py:33`

## 5. Issues / Suggestions (Severity-Rated)

### Blocker
- **Title:** Resource-operation permission model is defined but not enforced on business endpoints
  - Conclusion: **Fail**
  - Evidence: `repo/app/dependencies.py:112`, `repo/app/api/v1/metrics.py:29`, `repo/app/api/v1/exports.py:34`, `repo/app/api/v1/approvals.py:87`, `repo/app/api/v1/tasks.py:19`
  - Impact: the prompt requires permissions controlled by resource domains and operational semantics, but the implementation mostly grants access to any authenticated org member or coarse role tier; severe unauthorized access can remain despite the presence of `Permission` records.
  - Minimum actionable fix: apply `RequirePermission` or equivalent checks to each protected route/service operation and align permissions with resource domain plus operation semantics.
- **Title:** Approval idempotency does not satisfy “same business number within 24 hours”
  - Conclusion: **Fail**
  - Evidence: `repo/app/services/approval_service.py:57`, `repo/app/services/approval_service.py:64`, `repo/app/services/approval_service.py:67`
  - Impact: idempotency key is based on `business_number + current date`, so duplicate submissions across midnight but within 24 hours can produce a new key; there is also no database uniqueness guarantee for concurrent duplicate submissions.
  - Minimum actionable fix: derive idempotency from business number plus a true rolling 24-hour window check, and add a database uniqueness or locking strategy that prevents races.

### High
- **Title:** Object-level and tenant isolation are incomplete for approval and governance data
  - Conclusion: **Fail**
  - Evidence: `repo/app/api/v1/approvals.py:105`, `repo/app/services/approval_service.py:136`, `repo/app/api/v1/data_governance.py:75`, `repo/app/services/data_governance_service.py:133`
  - Impact: any org member can list/read all approval instances in the org, and batch import details are fetched by `batch_id` without org verification, creating a cross-tenant or cross-object exposure path if IDs are known.
  - Minimum actionable fix: enforce per-object authorization in service layer, scope import details by org via join/back-reference validation, and restrict approval visibility to authorized applicant/reviewer/auditor/admin roles.
- **Title:** Sensitive response desensitization is bypassed on non-GET endpoints
  - Conclusion: **Fail**
  - Evidence: `repo/app/middleware/desensitize.py:27`, `repo/app/api/v1/users.py:24`, `repo/app/services/user_service.py:54`
  - Impact: the prompt requires role-based desensitization in responses, but `PUT /users/me` returns decrypted phone and ID data before masking because middleware exits for non-GET requests.
  - Minimum actionable fix: move masking to schema/response construction or apply middleware consistently to all JSON responses that can contain sensitive fields.
- **Title:** Sensitive contact information is not fully encrypted at rest
  - Conclusion: **Fail**
  - Evidence: `repo/app/models/user.py:18`, `repo/app/services/auth_service.py:61`, `repo/app/services/user_service.py:77`
  - Impact: prompt requires encrypted storage for ID numbers and contact information; phone and ID are encrypted, but email is stored plaintext.
  - Minimum actionable fix: encrypt email or document and implement a narrower interpretation of “contact information” if only phone is intended.
- **Title:** Attachment access validates org only, not business ownership
  - Conclusion: **Fail**
  - Evidence: `repo/app/api/v1/attachments.py:42`, `repo/app/services/attachment_service.py:63`, `repo/app/services/attachment_service.py:72`
  - Impact: unauthorized users in the same org can read or enumerate attachments because download/list only filter by org and optional instance, not by business ownership or task/instance relationship.
  - Minimum actionable fix: check the current user’s ownership/assignment/business entitlement before download and listing, and scope attachment listing to authorized instance access.
- **Title:** HTTPS-only transport requirement is not enforced
  - Conclusion: **Fail**
  - Evidence: `repo/app/main.py:44`, `repo/docker-compose.yml:19`
  - Impact: the prompt explicitly requires HTTPS-only transmission, but the app exposes plain HTTP on port 8000 and no redirect/TLS enforcement is present in the application layer or compose stack.
  - Minimum actionable fix: add HTTPS redirect/proxy requirements in deployment docs and config, or include middleware/reverse-proxy configuration that enforces TLS.
- **Title:** Workflow engine only partially implements conditional branching and parallel signing semantics
  - Conclusion: **Fail**
  - Evidence: `repo/app/schemas/approval.py:16`, `repo/app/schemas/approval.py:20`, `repo/app/services/task_service.py:95`, `repo/app/services/task_service.py:108`
  - Impact: `required_approvals` is modeled but ignored; step completion is always unanimous; branching is limited to skipping a single next step based on a simple expression rather than general conditional routing.
  - Minimum actionable fix: implement explicit branch graph/routing semantics and honor `required_approvals` for joint/parallel signing behavior.
- **Title:** Analytics/search/export scope is materially narrower than the prompt
  - Conclusion: **Fail**
  - Evidence: `repo/app/services/metric_service.py:81`, `repo/app/services/export_service.py:58`, `repo/app/models/metric.py:15`
  - Impact: prompt asks for multi-criteria searches and exports across appointments, patients, doctors, and expenses, but implementation searches and exports only `MetricSnapshot` records.
  - Minimum actionable fix: add domain models/repositories for those entities or clearly constrain the product scope and adjust the prompt fit claims.
- **Title:** Logout revocation is incomplete for access tokens
  - Conclusion: **Fail**
  - Evidence: `repo/app/api/v1/auth.py:36`, `repo/app/services/auth_service.py:165`, `repo/app/dependencies.py:24`
  - Impact: logout blacklists the presented token in memory, but `get_current_user` never checks the blacklist for access tokens, so logged-out access tokens still authenticate until expiry.
  - Minimum actionable fix: enforce blacklist checks during access-token authentication and persist revocation state beyond process memory if logout must be meaningful.

### Medium
- **Title:** Password reset tokens are written to logs
  - Conclusion: **Fail**
  - Evidence: `repo/app/services/auth_service.py:183`
  - Impact: sensitive recovery material is exposed in application logs, creating a direct credential-reset leakage path.
  - Minimum actionable fix: remove token logging or gate it behind an explicit debug-only mechanism that is disabled by default.
- **Title:** Login lockout does not implement “5 consecutive failures”
  - Conclusion: **Fail**
  - Evidence: `repo/app/services/auth_service.py:77`, `repo/app/services/auth_service.py:137`
  - Impact: lockout counts failures in the window regardless of successful logins, which is stricter than the prompt and can incorrectly lock users after non-consecutive failures.
  - Minimum actionable fix: reset the relevant failure streak after successful authentication or model consecutive-failure state explicitly.
- **Title:** Data rollback only creates new version records; it does not restore business entities
  - Conclusion: **Fail**
  - Evidence: `repo/app/services/data_governance_service.py:182`, `repo/app/services/data_governance_service.py:193`
  - Impact: prompt calls for versioning/snapshots/rollbacks, but rollback only appends a new `DataVersion` from old snapshot data and does not apply changes back to domain tables.
  - Minimum actionable fix: connect rollback to actual governed entity persistence or clearly scope versioning to metadata-only snapshots.
- **Title:** Delivery documentation and configuration are inconsistent
  - Conclusion: **Fail**
  - Evidence: `docs/design.md:3`, `docs/api-spec.md:3`, `repo/docker-compose.yml:27`, `repo/app/config.py:20`, `repo/docker-compose.yml:28`, `repo/app/config.py:44`
  - Impact: reviewers lack reliable static instructions, and compose environment variables (`ENCRYPTION_KEY`, `FILE_STORAGE_PATH`) do not match the app’s expected settings (`AES_KEY`, `STORAGE_DIR`).
  - Minimum actionable fix: add a real README and align all manifests/examples with the actual config keys.
- **Title:** Automated test coverage is effectively absent
  - Conclusion: **Fail**
  - Evidence: `repo/run_tests.sh:1`, `docs/api-spec.md:3`
  - Impact: there are no unit tests or Python API/integration tests; the only test artifact is a shell script intended for runtime execution against a live service, leaving core security and failure paths unverified statically.
  - Minimum actionable fix: add real unit and API tests under a test framework such as `pytest`, covering auth, authorization, tenant isolation, object authorization, idempotency, and validation failures.

### Low
- **Title:** `run_tests.sh` is not integrated with a test framework and depends on runtime side effects
  - Conclusion: **Partial Fail**
  - Evidence: `repo/run_tests.sh:3`, `repo/run_tests.sh:54`
  - Impact: even aside from missing automated tests, the shell script is brittle, external-process based, and not discoverable through standard Python test tooling.
  - Minimum actionable fix: migrate these checks into framework-managed tests and keep the shell script only as optional smoke tooling.

## 6. Security Review Summary
- **Authentication entry points**
  - Conclusion: **Partial Pass**
  - Evidence: `repo/app/api/v1/auth.py:21`, `repo/app/services/auth_service.py:114`, `repo/app/security.py:38`
  - Reasoning: register/login/reset flows exist, password strength and JWT creation are implemented, and lockout logic is present; however logout revocation is incomplete and password reset tokens are logged.
- **Route-level authorization**
  - Conclusion: **Fail**
  - Evidence: `repo/app/dependencies.py:112`, `repo/app/api/v1/metrics.py:29`, `repo/app/api/v1/exports.py:34`
  - Reasoning: route protection is mostly auth-only or tier-only; resource-operation permission enforcement is not wired in.
- **Object-level authorization**
  - Conclusion: **Fail**
  - Evidence: `repo/app/services/approval_service.py:127`, `repo/app/services/attachment_service.py:63`, `repo/app/services/data_governance_service.py:133`
  - Reasoning: services often verify only org membership or org ID, not whether the caller owns or is entitled to the specific object.
- **Function-level authorization**
  - Conclusion: **Partial Pass**
  - Evidence: `repo/app/api/v1/roles.py:25`, `repo/app/api/v1/audit.py:28`, `repo/app/api/v1/data_governance.py:27`
  - Reasoning: some admin/auditor/reviewer-only functions are protected with `RequireRole`, but fine-grained permissions are missing.
- **Tenant / user data isolation**
  - Conclusion: **Partial Pass**
  - Evidence: `repo/app/dependencies.py:45`, `repo/app/services/export_service.py:40`, `repo/app/services/approval_service.py:138`
  - Reasoning: many services scope by `org_id`, which is good baseline isolation, but some detail queries omit org validation and object-level data overexposure remains.
- **Admin / internal / debug protection**
  - Conclusion: **Partial Pass**
  - Evidence: `repo/app/api/v1/audit.py:19`, `repo/app/api/v1/roles.py:22`, `repo/app/main.py:59`
  - Reasoning: sensitive admin functions use role gates, and no obvious debug endpoints were found; `/health` and OpenAPI remain public, which is common but should be deployment-reviewed.

## 7. Tests and Logging Review
- **Unit tests**
  - Conclusion: **Fail**
  - Evidence: no `tests/`, `test_*.py`, `pytest.ini`, or `conftest.py` were found in the repository scan; only `repo/run_tests.sh:1` exists.
- **API / integration tests**
  - Conclusion: **Partial Pass**
  - Evidence: `repo/run_tests.sh:1`, `repo/run_tests.sh:56`, `repo/run_tests.sh:68`, `repo/run_tests.sh:343`
  - Reasoning: a shell-based smoke script exists for runtime API probing, but it is not a framework-backed test suite and cannot provide strong static assurance.
- **Logging categories / observability**
  - Conclusion: **Partial Pass**
  - Evidence: `repo/app/main.py:16`, `repo/app/services/auth_service.py:26`, `repo/app/services/export_service.py:18`, `repo/app/utils/scheduler.py:21`, `repo/app/middleware/audit_middleware.py:17`
  - Reasoning: logging is present in auth, export, scheduler, middleware, and app startup, and audit logs are persisted for mutating requests.
- **Sensitive-data leakage risk in logs / responses**
  - Conclusion: **Fail**
  - Evidence: `repo/app/services/auth_service.py:185`, `repo/app/middleware/desensitize.py:27`, `repo/app/services/user_service.py:59`
  - Reasoning: password reset tokens are logged, and non-GET sensitive responses can bypass masking.

## 8. Test Coverage Assessment (Static Audit)

### 8.1 Test Overview
- Unit tests present: **No**
- API / integration tests present: **Only a shell smoke script**
- Test framework(s): **None identified for Python tests**
- Test entry points: `repo/run_tests.sh:1`
- Documentation provides test commands: **Partially** via script header, not via README/docs
- Evidence: `repo/run_tests.sh:3`, `docs/api-spec.md:3`

### 8.2 Coverage Mapping Table
| Requirement / Risk Point | Mapped Test Case(s) | Key Assertion / Fixture / Mock | Coverage Assessment | Gap | Minimum Test Addition |
|---|---|---|---|---|---|
| Health endpoint exists | `repo/run_tests.sh:56` | `assert_status "GET /health" 200` at `repo/run_tests.sh:56` | basically covered | Runtime-only smoke, no framework test | Add API test for `/health` in `pytest` client |
| Registration happy path and duplicate username | `repo/run_tests.sh:68`, `repo/run_tests.sh:75` | `201` and `409` status assertions | basically covered | No DB fixture isolation, no schema-level assertions beyond status/message | Add unit/API tests for username uniqueness and password rules |
| Weak password validation | `repo/run_tests.sh:81` | Expects `422` | basically covered | Only one invalid case, no direct validator/unit coverage | Add schema and service tests for boundary values |
| Login happy path | `repo/run_tests.sh:92` | `assert_status "POST /auth/login" 200` | basically covered | No assertions on token contents, revocation, inactive user, or lockout semantics | Add auth tests for token type, invalid creds, inactive user |
| Lockout after repeated failures | No mapped test found | None | missing | Critical risk control is untested | Add API tests for 5 consecutive failures within 10 minutes and reset after success |
| Org creation / join flows | `repo/run_tests.sh:135` | `201` status on org creation | insufficient | No tenant-isolation or duplicate-join negative coverage | Add tests for join conflicts and org membership enforcement |
| Role creation / permission assignment | `repo/run_tests.sh:172`, `repo/run_tests.sh:178` | `201` assertions | insufficient | No unauthorized/403 coverage and no proof that permissions affect access | Add tests that denied roles/users receive `403` |
| Workflow creation and approval submission | `repo/run_tests.sh:192`, `repo/run_tests.sh:208` | `201` assertions | insufficient | No duplicate-submission/idempotency, branching, or parallel-sign coverage | Add service/API tests for 24h idempotency, required approvals, condition routing |
| Export task creation | `repo/run_tests.sh:302` | `201` assertion | insufficient | No coverage of whitelist enforcement, desensitization, traceability, or download auth | Add tests for masked export output and org/object authorization |
| Data governance rule creation | `repo/run_tests.sh:316` | `201` assertion | insufficient | No import validation, row-level errors, rollback, or lineage tests | Add tests for missing/duplicate/range errors and rollback behavior |
| Audit log listing | `repo/run_tests.sh:343` | `200` assertion | insufficient | No role restriction coverage, no audit immutability checks | Add tests for admin/auditor allowed and general user denied |
| Logout behavior | `repo/run_tests.sh:352` | `200` assertion | insufficient | No post-logout access denial test; current code would likely still allow access | Add test that access token is rejected after logout |
| Authentication 401 / authorization 403 / object-level 404 | No meaningful mapped tests found | None | missing | Severe defects could remain undetected | Add negative-path API tests across all protected routes |
| Tenant isolation and object ownership | No meaningful mapped tests found | None | missing | Critical security boundary untested | Add cross-org and cross-object access-denial tests |

### 8.3 Security Coverage Audit
- **Authentication**
  - Conclusion: **Insufficient**
  - Evidence: `repo/run_tests.sh:92`, `repo/run_tests.sh:352`
  - Reasoning: only happy-path login/logout are probed; lockout, invalid refresh, inactive user, and post-logout denial are untested.
- **Route authorization**
  - Conclusion: **Missing**
  - Evidence: no test lines asserting `403` for role/permission denial were found in `repo/run_tests.sh`
  - Reasoning: the most important authorization risk is not exercised.
- **Object-level authorization**
  - Conclusion: **Missing**
  - Evidence: no test lines cover unauthorized approval, attachment, export, or governance object reads
  - Reasoning: severe cross-object leaks could remain while existing tests still pass.
- **Tenant / data isolation**
  - Conclusion: **Missing**
  - Evidence: no cross-org test cases were found
  - Reasoning: org scoping is central to the prompt, but unverified by tests.
- **Admin / internal protection**
  - Conclusion: **Missing**
  - Evidence: `repo/run_tests.sh:343` exercises audit log listing only as the happy-path user
  - Reasoning: script does not prove that non-admin/non-auditor users are denied.

### 8.4 Final Coverage Judgment
- **Fail**
- Major risks covered: only a thin set of runtime smoke checks for health, a few happy paths, and a few conflict statuses.
- Major risks not covered: permission enforcement, 401/403/404 negative paths, object-level authorization, tenant isolation, approval idempotency, workflow branching/parallel semantics, logout revocation, lockout semantics, rollback, desensitization, and sensitive log exposure.
- Because of those gaps, severe security and business-rule defects could remain while the current tests still pass.

## 9. Final Notes
- The repository is structurally service-like and aligned to the requested domain at a high level.
- The main blockers are not stylistic; they are requirement-fit and security-boundary defects directly tied to the prompt.
- Claims about runtime success, deployment readiness, background jobs, and real HTTPS behavior remain **Cannot Confirm Statistically**.

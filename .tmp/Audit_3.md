# Medical Operations and Process Governance Middle Platform API Service Static Audit

## 1. Verdict
- Overall conclusion: **Partial Pass**

## 2. Scope and Static Verification Boundary
- Reviewed: repository structure, README/config/migrations, FastAPI entry points and route registration, auth/authorization dependencies, models/services/routes for identity, organizations, roles, approvals, tasks, attachments, metrics, exports, data governance, audit, notifications, and pytest-based tests.
- Not reviewed: runtime behavior against a live PostgreSQL service, Docker/container startup, APScheduler execution timing, file I/O on a running instance, HTTPS termination, browser/OpenAPI interaction.
- Intentionally not executed: application server, pytest, Docker, migrations, shell smoke tests, background jobs, database commands.
- Manual verification required for: actual startup flow, PostgreSQL migration/runtime compatibility, HTTPS deployment behavior, scheduler/backup execution, and any behavior only claimed by tests but not executed here.

## 3. Repository / Requirement Mapping Summary
- Prompt core goal: a FastAPI middle-platform API for hospital operations admins, reviewers, general users, and auditors, with org-level isolation, four-tier RBAC, analytics/reporting/export, approval workflows, governance/versioning, and security/compliance controls.
- Main implementation areas mapped: `app/main.py`, `app/api/router.py`, `app/dependencies.py`, `app/security.py`, domain routes under `app/api/v1/`, services under `app/services/`, ORM models under `app/models/`, migration `alembic/versions/d26ae1927b0b_initial_schema.py`, and tests under `tests/`.
- Overall fit: the codebase is centered on the prompt and has a real service structure, but several prompt-critical requirements are only partially implemented behind complete-looking APIs.

## 4. Section-by-section Review

### 4.1 Documentation and static verifiability
- **1.1 Documentation and static verifiability**
  - Conclusion: **Partial Pass**
  - Rationale: README provides setup, env vars, API overview, and test commands, and these align with the visible FastAPI entry points and project structure. However, local startup instructions reference `.env.example`, which is not present in the repository, and the docs/smoke test expect plain HTTP while the app and Compose enable HTTPS redirect by default without visible TLS termination config.
  - Evidence: `repo/README.md:32-50`, `repo/README.md:52-66`, `repo/README.md:152-163`, `repo/app/main.py:56-62`, `repo/app/config.py:47-50`, `repo/docker-compose.yml:19-37`, `repo/run_tests.sh:4-10`
  - Manual verification note: HTTPS startup behavior and local accessibility require runtime verification.
- **1.2 Material deviation from prompt**
  - Conclusion: **Partial Pass**
  - Rationale: The implementation is clearly centered on the requested business domains and actors, but parts of export, analytics filtering, rollback semantics, and workflow role-based routing do not fully meet the prompt’s operational requirements.
  - Evidence: `repo/app/main.py:35-40`, `repo/app/api/router.py:21-36`, `repo/app/services/export_service.py:20-25`, `repo/app/services/export_service.py:79-99`, `repo/app/services/metric_service.py:81-103`, `repo/app/services/data_governance_service.py:187-210`

### 4.2 Delivery completeness
- **2.1 Core prompt requirements coverage**
  - Conclusion: **Partial Pass**
  - Rationale: Identity, org creation/join, tenant scoping, role/permission models, approvals/tasks, attachments, metrics, exports, governance, audit, notifications, encryption, and lockout are all implemented at least in part. Gaps remain in 24-hour idempotency correctness, advanced analytics filters, export dataset handling, true rollback behavior, and reliable role-based workflow routing.
  - Evidence: `repo/app/api/router.py:23-36`, `repo/app/models/approval.py:65-96`, `repo/app/services/approval_service.py:57-94`, `repo/app/services/metric_service.py:81-103`, `repo/app/services/export_service.py:70-115`, `repo/app/services/data_governance_service.py:187-210`
- **2.2 End-to-end deliverable vs partial/demo**
  - Conclusion: **Pass**
  - Rationale: The repo contains a full FastAPI service layout, migrations, schemas, services, tests, Docker assets, and documentation rather than a code fragment or single-file demo.
  - Evidence: `repo/README.md:165-186`, `repo/app/main.py:34-68`, `repo/alembic/versions/d26ae1927b0b_initial_schema.py:21-431`, `repo/tests/conftest.py:69-116`

### 4.3 Engineering and architecture quality
- **3.1 Structure and decomposition**
  - Conclusion: **Pass**
  - Rationale: The repository is decomposed reasonably by API layer, services, models, schemas, middleware, and utilities. Responsibilities are separated clearly for the scale of the task.
  - Evidence: `repo/README.md:165-186`, `repo/app/api/router.py:7-36`
- **3.2 Maintainability and extensibility**
  - Conclusion: **Partial Pass**
  - Rationale: The code is maintainable overall, but some core behaviors are hard-coded narrowly behind generic APIs, especially exports always reading metrics data and analytics search ignoring most declared filter semantics.
  - Evidence: `repo/app/services/export_service.py:20-25`, `repo/app/services/export_service.py:79-99`, `repo/app/schemas/metric.py:64-79`, `repo/app/services/metric_service.py:81-103`

### 4.4 Engineering details and professionalism
- **4.1 Error handling, logging, validation, API design**
  - Conclusion: **Partial Pass**
  - Rationale: The code includes HTTP exceptions, password validation, upload validation, audit middleware, scheduler logging, and explicit permission dependencies. Weak points include inconsistent enum handling in permission/workflow logic, incomplete export/report/search semantics, and rollback behavior that records metadata without restoring domain data.
  - Evidence: `repo/app/security.py:14-19`, `repo/app/dependencies.py:119-170`, `repo/app/utils/file_utils.py:27-40`, `repo/app/middleware/audit_middleware.py:23-35`, `repo/app/services/task_service.py:119-169`, `repo/app/services/data_governance_service.py:187-210`
- **4.2 Real product/service shape**
  - Conclusion: **Pass**
  - Rationale: Static evidence shows a real service shape with persistence, migration, middleware, background jobs, route catalog, and automated tests.
  - Evidence: `repo/app/main.py:24-68`, `repo/app/database.py:10-32`, `repo/alembic/versions/d26ae1927b0b_initial_schema.py:21-431`, `repo/tests/test_auth.py:9-243`

### 4.5 Prompt understanding and requirement fit
- **5.1 Business-goal and constraint fit**
  - Conclusion: **Partial Pass**
  - Rationale: The repository understands the requested domains and constraints well at the model/API level, but several semantics from the prompt are weakened in implementation: 24-hour duplicate submission handling conflicts with schema uniqueness, advanced search is not actually advanced, export types are not processed by type, and rollback does not restore entity state.
  - Evidence: `repo/app/models/approval.py:79-96`, `repo/app/services/approval_service.py:57-76`, `repo/app/schemas/metric.py:64-79`, `repo/app/services/metric_service.py:81-103`, `repo/app/services/export_service.py:20-25`, `repo/app/services/export_service.py:79-99`, `repo/app/services/data_governance_service.py:187-210`

### 4.6 Aesthetics
- **6.1 Frontend-only / full-stack visual quality**
  - Conclusion: **Not Applicable**
  - Rationale: This repository is backend API service code only; no frontend UI implementation was present in the reviewed scope.
  - Evidence: `repo/README.md:5-14`, `repo/app/main.py:34-68`

## 5. Issues / Suggestions (Severity-Rated)

### Blocker
- **Severity:** Blocker
- **Title:** Approval idempotency schema contradicts the required 24-hour duplicate-submission window
- **Conclusion:** Fail
- **Evidence:** `repo/app/services/approval_service.py:57-76`, `repo/app/models/approval.py:79-96`, `repo/alembic/versions/d26ae1927b0b_initial_schema.py:281-303`
- **Impact:** The service generates one stable `idempotency_key` per `business_number`, but the database enforces uniqueness on `(org_id, idempotency_key)` forever. After 24 hours, the service logic intends to create a new instance, yet the unique constraint would still block insertion. This breaks a prompt-critical rule.
- **Minimum actionable fix:** Make the persistence rule match the 24-hour requirement, for example by storing a submission-window discriminator in the key or replacing the permanent unique constraint with a query/lock strategy that enforces uniqueness only within the allowed window.

### High
- **Severity:** High
- **Title:** Enum/string mismatches can break admin permission bypass and route approval tasks to the applicant
- **Conclusion:** Fail
- **Evidence:** `repo/app/dependencies.py:155-166`, `repo/app/services/approval_service.py:104-111`, `repo/app/models/role.py:14-26`, `repo/alembic/versions/d26ae1927b0b_initial_schema.py:254-269`
- **Impact:** Role tier comparisons use raw lowercase strings (`"administrator"` and workflow `assignee_role`) against an Enum-backed column. Static schema evidence shows enum labels are stored as `ADMINISTRATOR/REVIEWER/...`. This can cause admin bypass to fail and workflow steps with `assignee_role` to resolve no reviewers, triggering fallback assignment to `instance.applicant_id`.
- **Minimum actionable fix:** Compare against `RoleTier.ADMINISTRATOR` / `RoleTier.<tier>` consistently, and validate/normalize workflow step role values before querying.

- **Severity:** High
- **Title:** Export domain only processes metric snapshots regardless of declared export type
- **Conclusion:** Fail
- **Evidence:** `repo/app/services/export_service.py:20-25`, `repo/app/services/export_service.py:70-99`, `repo/app/api/v1/exports.py:30-42`
- **Impact:** The API advertises generic export tasks with whitelists and supports `metrics`, `approvals`, and `audit_logs` field policies, but execution always queries `MetricSnapshot`. Approval/audit exports would not return type-correct data, materially weakening the export domain requirement.
- **Minimum actionable fix:** Branch export execution by `task.export_type` and query/serialize the matching domain model with type-specific filtering and desensitization.

- **Severity:** High
- **Title:** Data rollback records a new version but does not restore any business entity state
- **Conclusion:** Fail
- **Evidence:** `repo/app/api/v1/data_governance.py:101-112`, `repo/app/services/data_governance_service.py:187-210`
- **Impact:** The prompt requires versioning/snapshots/rollbacks. Current rollback only creates another `DataVersion` and lineage record from prior snapshot data; it does not apply the snapshot back to the target entity. Users could see a “rollback” succeed while live data remains unchanged.
- **Minimum actionable fix:** Implement entity-type-specific restoration logic that writes snapshot data back to the source entity transactionally, then record the new version and lineage entry.

### Medium
- **Severity:** Medium
- **Title:** Multi-criteria search does not implement most advertised advanced filters
- **Conclusion:** Fail
- **Evidence:** `repo/app/schemas/metric.py:64-79`, `repo/app/api/v1/metrics.py:93-103`, `repo/app/services/metric_service.py:81-103`
- **Impact:** The prompt explicitly requires advanced filtering over appointments/patients/doctors/expenses. The schema exposes keyword, status, department, specialization, category, amount, and sort fields, but service logic only applies `search_type`, `date_from`, and `date_to`.
- **Minimum actionable fix:** Implement the declared filter and sort semantics against the underlying search dataset, or narrow the API contract/documentation to match the actual supported behavior.

- **Severity:** Medium
- **Title:** Startup and test documentation are internally inconsistent around environment setup and HTTPS
- **Conclusion:** Partial Fail
- **Evidence:** `repo/README.md:22-30`, `repo/README.md:42-49`, `repo/app/main.py:56-59`, `repo/docker-compose.yml:24-30`, `repo/run_tests.sh:4-10`
- **Impact:** README instructs copying `.env.example` even though the repo ships `.env`, and both README and smoke tests target `http://localhost:8000` while Compose enables `ENFORCE_HTTPS=true` without visible TLS termination. That weakens the hard-gate requirement for clear, statically consistent verification instructions.
- **Minimum actionable fix:** Provide a real `.env.example` or update the README to use the included `.env`, and document either TLS termination or a local-development `ENFORCE_HTTPS=false` path consistent with Compose and test scripts.

- **Severity:** Medium
- **Title:** Retry-compensation scheduler does not execute failed task logic
- **Conclusion:** Partial Fail
- **Evidence:** `repo/app/utils/scheduler.py:152-178`
- **Impact:** The prompt requires task scheduling failure compensation with up to 3 retries. The current retry loop increments counters and marks tasks complete without dispatching any real task handler based on `task_type`, so compensation is only a status transition scaffold.
- **Minimum actionable fix:** Add task-type dispatch/execution in `retry_failed_tasks`, keep failures in `FAILED/RETRYING` appropriately, and persist retry outcomes per execution attempt.

### Low
- **Severity:** Low
- **Title:** Export task responses expose internal file system paths
- **Conclusion:** Partial Fail
- **Evidence:** `repo/app/schemas/export_task.py:19-33`, `repo/app/services/export_service.py:107-110`
- **Impact:** Returning `file_path` leaks server-side storage paths to API consumers. This is not directly forbidden by the prompt, but it is unnecessary operational detail in a security-sensitive service.
- **Minimum actionable fix:** Replace raw file paths in API responses with download URLs or opaque file identifiers.

## 6. Security Review Summary
- **Authentication entry points:** **Pass**. Registration/login/logout/token refresh/password recovery/reset are implemented with password validation, JWT checking, and login-attempt tracking. Evidence: `repo/app/api/v1/auth.py:21-67`, `repo/app/services/auth_service.py:40-222`, `repo/app/security.py:14-72`
- **Route-level authorization:** **Partial Pass**. Most org-scoped business routes use `RequireRole` or `RequirePermission`, but admin bypass contains an enum/string mismatch that can invalidate intended access semantics. Evidence: `repo/app/api/v1/metrics.py:26-99`, `repo/app/api/v1/exports.py:30-80`, `repo/app/dependencies.py:119-170`
- **Object-level authorization:** **Partial Pass**. Approval detail access and attachment reads include object-level checks, but workflow assignee-role mismatch can undermine who becomes a legitimate participant. Evidence: `repo/app/services/approval_service.py:130-159`, `repo/app/services/attachment_service.py:88-145`, `repo/app/services/approval_service.py:104-111`
- **Function-level authorization:** **Pass**. Sensitive operations such as role assignment, workflow creation, audit-log queries, and rollback are guarded by role/permission dependencies. Evidence: `repo/app/api/v1/roles.py:22-79`, `repo/app/api/v1/approvals.py:29-39`, `repo/app/api/v1/audit.py:19-58`, `repo/app/api/v1/data_governance.py:101-112`
- **Tenant / user data isolation:** **Pass**. `get_org_id` enforces membership, and most queries filter by `org_id`; attachment and approval services also scope access by org and participant. Evidence: `repo/app/dependencies.py:52-75`, `repo/app/services/approval_service.py:136-159`, `repo/app/services/attachment_service.py:88-145`
- **Admin / internal / debug protection:** **Pass**. No exposed debug/internal route set was found beyond unauthenticated `/health`; audit endpoints are admin/auditor only. Evidence: `repo/app/main.py:65-68`, `repo/app/api/v1/audit.py:19-58`, `repo/app/api/router.py:23-36`

## 7. Tests and Logging Review
- **Unit tests:** **Cannot Confirm Statistically**. The suite is primarily API-level tests through `TestClient`; there are no clearly separated unit-test modules for service-layer business rules. Evidence: `repo/tests/conftest.py:88-116`, `repo/tests/test_auth.py:9-243`
- **API / integration tests:** **Partial Pass**. Tests exist for auth, permission checks, tenant isolation, approval idempotency, and response masking, but there is no visible coverage for attachments ownership rules, export execution by type, audit endpoints, governance rollback/lineage, workflow branching, or scheduler behavior. Evidence: `repo/tests/test_auth.py:9-243`, `repo/tests/test_permissions.py:10-85`, `repo/tests/test_tenant_isolation.py:14-76`, `repo/tests/test_approvals.py:10-83`, `repo/tests/test_desensitization.py:11-71`
- **Logging categories / observability:** **Pass**. Logging is present in app startup, auth flows, middleware, export processing, and scheduler jobs with module-level loggers rather than ad hoc prints. Evidence: `repo/app/main.py:17-31`, `repo/app/services/auth_service.py:26`, `repo/app/middleware/audit_middleware.py:17-18`, `repo/app/services/export_service.py:18`, `repo/app/utils/scheduler.py:21`
- **Sensitive-data leakage risk in logs / responses:** **Partial Pass**. Password reset tokens are intentionally not logged, and audit middleware avoids request-body capture, but export task responses expose internal file paths and the offline password-recovery endpoint returns reset tokens by design. Evidence: `repo/app/services/auth_service.py:180-200`, `repo/app/middleware/audit_middleware.py:77-82`, `repo/app/schemas/export_task.py:28`, `repo/app/api/v1/auth.py:57-66`

## 8. Test Coverage Assessment (Static Audit)

### 8.1 Test Overview
- Unit/API tests exist under `repo/tests/` using `pytest` and `fastapi.testclient.TestClient`. Evidence: `repo/tests/conftest.py:18-23`, `repo/tests/conftest.py:88-116`
- Test entry points are documented in README and `run_tests.sh`, though only the pytest suite is statically relevant here. Evidence: `repo/README.md:152-163`, `repo/run_tests.sh:3-6`
- Test environment uses SQLite with JSONB adaptation and dependency overrides, so PostgreSQL-specific runtime behavior is not statically covered by executed evidence here. Evidence: `repo/tests/conftest.py:9-16`, `repo/tests/conftest.py:24-27`, `repo/tests/conftest.py:45-56`

### 8.2 Coverage Mapping Table
| Requirement / Risk Point | Mapped Test Case(s) | Key Assertion / Fixture / Mock | Coverage Assessment | Gap | Minimum Test Addition |
|---|---|---|---|---|---|
| Registration + password rules | `repo/tests/test_auth.py:10-40` | 201/409/422 assertions; schema validators in `repo/app/schemas/auth.py:9-27` | basically covered | No explicit service-layer test for password reset weak-password branch | Add API test for weak `new_password` on `/password-reset` |
| Login, logout, refresh, lockout | `repo/tests/test_auth.py:43-243` | 200/401/429 assertions and blacklist check at `repo/tests/test_auth.py:165-180` | sufficient | Lockout duration expiry is untested | Add time-controlled test for unlock after configured window |
| Unauthenticated 401/403 boundaries | `repo/tests/test_permissions.py:69-85` | Missing/invalid token assertions | basically covered | Missing coverage across admin/audit-only endpoints | Add unauthenticated/invalid-token tests for audit, exports download, approvals detail |
| Tenant/org isolation | `repo/tests/test_tenant_isolation.py:14-76` | Cross-org requests return 403 | basically covered | No attachment/export/audit cross-org coverage | Add org-crossing tests for attachments, export detail/download, audit log detail |
| Permission checks on routes | `repo/tests/test_permissions.py:10-66` | 403 without permission and intended admin bypass | basically covered | No test proves reviewer/auditor semantics; admin bypass may be wrong due enum mismatch | Add tests asserting admin/reviewer/auditor behavior on guarded routes against real enum values |
| Approval duplicate submission idempotency | `repo/tests/test_approvals.py:10-83` | Duplicate business number returns same `id` | insufficient | No test covers >24h resubmission; schema-level uniqueness conflict is not detected | Add time-shifted test for same `business_number` after 24h and verify a new instance can be created |
| Workflow branching / parallel signing / comments / final write-back | None visible beyond idempotency test | N/A | missing | Core prompt workflow semantics untested | Add API tests for conditional skip, `required_approvals`, reject path, and `result_data` updates |
| Attachment authorization and ownership | None visible | N/A | missing | No tests for uploader/participant/privileged-role download rules | Add API tests for allowed and forbidden attachment reads/listing across users/orgs |
| Export whitelist + desensitization + traceability | Permission-only coverage at `repo/tests/test_permissions.py:25-30` | Only create-permission denial is checked | missing | No test for file generation, field whitelist enforcement, type-specific exports, masking, task records | Add service/API tests for metrics export success, invalid field rejection, approval/audit export behavior, and download authorization |
| Analytics dashboard/report/search | `repo/tests/test_permissions.py:13-23` | Only dashboard permission gate is tested | insufficient | No assertions on returned KPI/report/search semantics or advanced filters | Add tests for dashboard snapshots, report execution, and advanced search filters/sorting |
| Governance import validation / batch detail / rollback / lineage | Permission-only coverage at `repo/tests/test_permissions.py:40-66` | Only route access gate checked | missing | No tests for missing/duplicate/range errors, batch detail write-back, rollback, lineage | Add API tests for batch errors, version history, rollback side effects, and lineage records |
| Response desensitization | `repo/tests/test_desensitization.py:11-71` | Masked fields and unmasked-role config assertions | basically covered | No assertion for auditor/admin actual response unmasking; no non-JSON boundary test | Add tests for admin/auditor viewing unmasked responses and file download bypass |

### 8.3 Security Coverage Audit
- **Authentication:** **Basically covered.** Auth happy paths and several failure paths are present in `repo/tests/test_auth.py:43-243`, but runtime token persistence beyond in-memory blacklist is not covered.
- **Route authorization:** **Insufficient.** Tests exist for permission denial and intended admin bypass in `repo/tests/test_permissions.py:10-66`, but the static enum mismatch means these tests are not enough to rule out severe defects without execution.
- **Object-level authorization:** **Missing.** No visible tests cover approval detail participant scoping or attachment ownership rules despite those being core security controls. Evidence: absence of such cases in `repo/tests/test_approvals.py:10-83` and `repo/tests/test_permissions.py:10-85`.
- **Tenant / data isolation:** **Basically covered.** Cross-org membership denial is tested at a coarse level in `repo/tests/test_tenant_isolation.py:54-76`, but not across all sensitive domains.
- **Admin / internal protection:** **Insufficient.** There is no visible test coverage for admin/auditor-only audit endpoints or for the unauthenticated `/health` exposure boundary.

### 8.4 Final Coverage Judgment
- **Partial Pass**
- Major risks covered: auth happy/failure flows, login lockout, token revocation, basic permission denial, coarse tenant isolation, and response masking.
- Major risks not covered or insufficiently covered: 24-hour idempotency beyond the current DB constraint, object-level authorization for approvals/attachments, export correctness, rollback semantics, workflow branching/parallel signing, audit endpoint protection, and advanced search semantics.
- Because of those gaps, the current tests could still all pass while severe prompt-critical defects remain in workflow routing, exports, rollback, and security boundaries.

## 9. Final Notes
- This audit is evidence-based and static-only. No runtime success claims are made for FastAPI startup, PostgreSQL behavior, Docker/HTTPS behavior, scheduler execution, or shell smoke tests.
- The repository is materially aligned with the prompt and has a credible product structure, but it should not be considered fully compliant until the blocker/high issues above are addressed and the missing security/domain tests are added.

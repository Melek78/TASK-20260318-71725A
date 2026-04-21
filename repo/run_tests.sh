#!/bin/bash
# ============================================================================
# Medical Operations Platform — End-to-End API Smoke Tests
# NOTE: The primary test suite uses pytest. Run: python -m pytest tests/ -v
# This script provides supplementary runtime smoke tests against a live service.
# Requires: containers running via `docker compose up -d --build`
# ============================================================================

set -e
BASE="http://localhost:8000"
RUN_ID=$(date +%s)
USERNAME="tuser_${RUN_ID}"
ORGNAME="Hospital_${RUN_ID}"
ORGCODE="H${RUN_ID}"
PASS=0
FAIL=0
TOTAL=0

green() { echo -e "\033[32m✓ $1\033[0m"; }
red()   { echo -e "\033[31m✗ $1\033[0m"; }

assert_status() {
    local label="$1" expected="$2" actual="$3"
    TOTAL=$((TOTAL + 1))
    if [ "$expected" = "$actual" ]; then
        green "$label (HTTP $actual)"
        PASS=$((PASS + 1))
    else
        red "$label — expected $expected, got $actual"
        FAIL=$((FAIL + 1))
    fi
}

assert_json_field() {
    local label="$1" body="$2" field="$3" expected="$4"
    TOTAL=$((TOTAL + 1))
    actual=$(echo "$body" | python3 -c "import sys,json; print(json.load(sys.stdin).get('$field',''))" 2>/dev/null)
    if [ "$actual" = "$expected" ]; then
        green "$label ($field=$actual)"
        PASS=$((PASS + 1))
    else
        red "$label — $field: expected '$expected', got '$actual'"
        FAIL=$((FAIL + 1))
    fi
}

echo "============================================================"
echo "  Medical Operations Platform — API Test Suite"
echo "============================================================"
echo ""

# ------------------------------------------------------------------
# 1. Health Check
# ------------------------------------------------------------------
echo "--- 1. Health Check ---"
HTTP=$(curl -s -o /tmp/test_body -w "%{http_code}" $BASE/health)
BODY=$(cat /tmp/test_body)
assert_status "GET /health" 200 "$HTTP"
assert_json_field "Health status" "$BODY" "status" "healthy"

# ------------------------------------------------------------------
# 2. Auth: Register
# ------------------------------------------------------------------
echo ""
echo "--- 2. Auth: Register ---"
HTTP=$(curl -s -o /tmp/test_body -w "%{http_code}" -X POST $BASE/api/v1/auth/register \
    -H "Content-Type: application/json" \
    -d "{\"username\":\"$USERNAME\",\"password\":\"Test1234\",\"email\":\"${USERNAME}@hospital.com\",\"full_name\":\"Test User\"}")
BODY=$(cat /tmp/test_body)
assert_status "POST /auth/register" 201 "$HTTP"
assert_json_field "Register message" "$BODY" "message" "User registered successfully"

# Duplicate register should fail
HTTP=$(curl -s -o /tmp/test_body -w "%{http_code}" -X POST $BASE/api/v1/auth/register \
    -H "Content-Type: application/json" \
    -d "{\"username\":\"$USERNAME\",\"password\":\"Test1234\",\"email\":\"${USERNAME}@hospital.com\",\"full_name\":\"Test User\"}")
assert_status "Duplicate register rejected" 409 "$HTTP"

# Weak password should fail
HTTP=$(curl -s -o /tmp/test_body -w "%{http_code}" -X POST $BASE/api/v1/auth/register \
    -H "Content-Type: application/json" \
    -d '{"username":"testuser2","password":"weak","email":"t2@hospital.com","full_name":"Weak Pass"}')
assert_status "Weak password rejected" 422 "$HTTP"

# ------------------------------------------------------------------
# 3. Auth: Login
# ------------------------------------------------------------------
echo ""
echo "--- 3. Auth: Login ---"
HTTP=$(curl -s -o /tmp/test_body -w "%{http_code}" -X POST $BASE/api/v1/auth/login \
    -H "Content-Type: application/json" \
    -d "{\"username\":\"$USERNAME\",\"password\":\"Test1234\"}")
BODY=$(cat /tmp/test_body)
assert_status "POST /auth/login" 200 "$HTTP"
TOKEN=$(echo "$BODY" | python3 -c "import sys,json; print(json.load(sys.stdin)['access_token'])")
REFRESH=$(echo "$BODY" | python3 -c "import sys,json; print(json.load(sys.stdin)['refresh_token'])")
assert_json_field "Token type" "$BODY" "token_type" "bearer"
TOTAL=$((TOTAL + 1))
if [ -n "$TOKEN" ]; then green "Access token received"; PASS=$((PASS + 1)); else red "No access token"; FAIL=$((FAIL + 1)); fi

# Wrong password
HTTP=$(curl -s -o /tmp/test_body -w "%{http_code}" -X POST $BASE/api/v1/auth/login \
    -H "Content-Type: application/json" \
    -d "{\"username\":\"$USERNAME\",\"password\":\"WrongPass1\"}")
assert_status "Wrong password rejected" 401 "$HTTP"

# ------------------------------------------------------------------
# 4. Auth: Token Refresh
# ------------------------------------------------------------------
echo ""
echo "--- 4. Auth: Token Refresh ---"
HTTP=$(curl -s -o /tmp/test_body -w "%{http_code}" -X POST $BASE/api/v1/auth/token/refresh \
    -H "Content-Type: application/json" \
    -d "{\"refresh_token\":\"$REFRESH\"}")
BODY=$(cat /tmp/test_body)
assert_status "POST /auth/token/refresh" 200 "$HTTP"

# ------------------------------------------------------------------
# 5. Auth: Password Recovery
# ------------------------------------------------------------------
echo ""
echo "--- 5. Auth: Password Recovery ---"
HTTP=$(curl -s -o /tmp/test_body -w "%{http_code}" -X POST $BASE/api/v1/auth/password-recovery \
    -H "Content-Type: application/json" \
    -d "{\"username\":\"$USERNAME\"}")
assert_status "POST /auth/password-recovery" 200 "$HTTP"

# ------------------------------------------------------------------
# 6. Organization: Create & Join
# ------------------------------------------------------------------
echo ""
echo "--- 6. Organizations ---"
HTTP=$(curl -s -o /tmp/test_body -w "%{http_code}" -X POST $BASE/api/v1/organizations \
    -H "Content-Type: application/json" -H "Authorization: Bearer $TOKEN" \
    -d "{\"name\":\"$ORGNAME\",\"code\":\"$ORGCODE\",\"description\":\"Main facility\"}")
BODY=$(cat /tmp/test_body)
assert_status "POST /organizations (create)" 201 "$HTTP"
ORG_ID=$(echo "$BODY" | python3 -c "import sys,json; print(json.load(sys.stdin)['id'])")
assert_json_field "Org name" "$BODY" "name" "$ORGNAME"

# List orgs
HTTP=$(curl -s -o /tmp/test_body -w "%{http_code}" $BASE/api/v1/organizations \
    -H "Authorization: Bearer $TOKEN")
assert_status "GET /organizations (list)" 200 "$HTTP"

# Re-login to get updated token with org context
TOKEN=$(curl -s -X POST $BASE/api/v1/auth/login -H "Content-Type: application/json" \
    -d "{\"username\":\"$USERNAME\",\"password\":\"Test1234\"}" | python3 -c "import sys,json; print(json.load(sys.stdin)['access_token'])")

# ------------------------------------------------------------------
# 7. User Profile
# ------------------------------------------------------------------
echo ""
echo "--- 7. User Profile ---"
HTTP=$(curl -s -o /tmp/test_body -w "%{http_code}" $BASE/api/v1/users/me \
    -H "Authorization: Bearer $TOKEN" -H "X-Organization-Id: $ORG_ID")
BODY=$(cat /tmp/test_body)
assert_status "GET /users/me" 200 "$HTTP"
assert_json_field "Username" "$BODY" "username" "$USERNAME"

# ------------------------------------------------------------------
# 8. Roles & Permissions
# ------------------------------------------------------------------
echo ""
echo "--- 8. Roles & Permissions ---"
HTTP=$(curl -s -o /tmp/test_body -w "%{http_code}" $BASE/api/v1/roles \
    -H "Authorization: Bearer $TOKEN" -H "X-Organization-Id: $ORG_ID")
assert_status "GET /roles (list)" 200 "$HTTP"

HTTP=$(curl -s -o /tmp/test_body -w "%{http_code}" -X POST $BASE/api/v1/roles \
    -H "Content-Type: application/json" -H "Authorization: Bearer $TOKEN" -H "X-Organization-Id: $ORG_ID" \
    -d '{"name":"Department Reviewer","tier":"reviewer","description":"Reviews department requests"}')
BODY=$(cat /tmp/test_body)
assert_status "POST /roles (create)" 201 "$HTTP"

ROLE_ID=$(echo "$BODY" | python3 -c "import sys,json; print(json.load(sys.stdin)['id'])")
HTTP=$(curl -s -o /tmp/test_body -w "%{http_code}" -X POST "$BASE/api/v1/roles/$ROLE_ID/permissions" \
    -H "Content-Type: application/json" -H "Authorization: Bearer $TOKEN" -H "X-Organization-Id: $ORG_ID" \
    -d '{"resource_domain":"approvals","operation":"read"}')
assert_status "POST /roles/{id}/permissions" 201 "$HTTP"

# ------------------------------------------------------------------
# 9. Workflow Definitions
# ------------------------------------------------------------------
echo ""
echo "--- 9. Workflow Definitions ---"
USER_ID=$(curl -s $BASE/api/v1/users/me -H "Authorization: Bearer $TOKEN" -H "X-Organization-Id: $ORG_ID" \
    | python3 -c "import sys,json; print(json.load(sys.stdin)['id'])")

HTTP=$(curl -s -o /tmp/test_body -w "%{http_code}" -X POST $BASE/api/v1/workflows \
    -H "Content-Type: application/json" -H "Authorization: Bearer $TOKEN" -H "X-Organization-Id: $ORG_ID" \
    -d "{\"name\":\"Leave Request\",\"description\":\"Employee leave workflow\",\"workflow_type\":\"resource_application\",\"steps\":[{\"name\":\"Manager\",\"step_type\":\"sequential\",\"assignee_ids\":[$USER_ID]},{\"name\":\"HR\",\"step_type\":\"sequential\",\"assignee_ids\":[$USER_ID]}]}")
BODY=$(cat /tmp/test_body)
assert_status "POST /workflows (create)" 201 "$HTTP"
WF_ID=$(echo "$BODY" | python3 -c "import sys,json; print(json.load(sys.stdin)['id'])")

HTTP=$(curl -s -o /tmp/test_body -w "%{http_code}" $BASE/api/v1/workflows \
    -H "Authorization: Bearer $TOKEN" -H "X-Organization-Id: $ORG_ID")
assert_status "GET /workflows (list)" 200 "$HTTP"

# ------------------------------------------------------------------
# 10. Approval Instance (with Idempotency)
# ------------------------------------------------------------------
echo ""
echo "--- 10. Approval Instances ---"
HTTP=$(curl -s -o /tmp/test_body -w "%{http_code}" -X POST $BASE/api/v1/approvals \
    -H "Content-Type: application/json" -H "Authorization: Bearer $TOKEN" -H "X-Organization-Id: $ORG_ID" \
    -d "{\"definition_id\":$WF_ID,\"business_number\":\"LEAVE-${RUN_ID}\",\"form_data\":{\"employee\":\"Alice\",\"days\":3}}")
BODY=$(cat /tmp/test_body)
assert_status "POST /approvals (submit)" 201 "$HTTP"
INST_ID=$(echo "$BODY" | python3 -c "import sys,json; print(json.load(sys.stdin)['id'])")

# Idempotency: same business_number returns 201 (same instance)
HTTP=$(curl -s -o /tmp/test_body -w "%{http_code}" -X POST $BASE/api/v1/approvals \
    -H "Content-Type: application/json" -H "Authorization: Bearer $TOKEN" -H "X-Organization-Id: $ORG_ID" \
    -d "{\"definition_id\":$WF_ID,\"business_number\":\"LEAVE-${RUN_ID}\",\"form_data\":{\"employee\":\"Alice\",\"days\":3}}")
assert_status "Idempotent re-submit" 201 "$HTTP"

# List
HTTP=$(curl -s -o /tmp/test_body -w "%{http_code}" "$BASE/api/v1/approvals?page=1&page_size=10" \
    -H "Authorization: Bearer $TOKEN" -H "X-Organization-Id: $ORG_ID")
assert_status "GET /approvals (list)" 200 "$HTTP"

# ------------------------------------------------------------------
# 11. Task Approve → Workflow Advancement
# ------------------------------------------------------------------
echo ""
echo "--- 11. Tasks: Approve & Advance ---"
HTTP=$(curl -s -o /tmp/test_body -w "%{http_code}" $BASE/api/v1/tasks/pending \
    -H "Authorization: Bearer $TOKEN" -H "X-Organization-Id: $ORG_ID")
BODY=$(cat /tmp/test_body)
assert_status "GET /tasks/pending" 200 "$HTTP"
TASK_ID=$(echo "$BODY" | python3 -c "import sys,json; tasks=json.load(sys.stdin); print(tasks[0]['id'] if tasks else '')" 2>/dev/null)

if [ -n "$TASK_ID" ]; then
    HTTP=$(curl -s -o /tmp/test_body -w "%{http_code}" -X POST "$BASE/api/v1/tasks/$TASK_ID/approve" \
        -H "Content-Type: application/json" -H "Authorization: Bearer $TOKEN" -H "X-Organization-Id: $ORG_ID" \
        -d '{"comment":"Looks good"}')
    assert_status "POST /tasks/{id}/approve (step 1)" 200 "$HTTP"

    # Second step task should now be pending
    BODY2=$(curl -s $BASE/api/v1/tasks/pending -H "Authorization: Bearer $TOKEN" -H "X-Organization-Id: $ORG_ID")
    TASK_ID2=$(echo "$BODY2" | python3 -c "import sys,json; tasks=json.load(sys.stdin); print(tasks[0]['id'] if tasks else '')" 2>/dev/null)
    if [ -n "$TASK_ID2" ]; then
        green "Workflow advanced to step 2 (task $TASK_ID2 pending)"
        PASS=$((PASS + 1)); TOTAL=$((TOTAL + 1))

        HTTP=$(curl -s -o /tmp/test_body -w "%{http_code}" -X POST "$BASE/api/v1/tasks/$TASK_ID2/approve" \
            -H "Content-Type: application/json" -H "Authorization: Bearer $TOKEN" -H "X-Organization-Id: $ORG_ID" \
            -d '{"comment":"Final approval"}')
        assert_status "POST /tasks/{id}/approve (step 2 — completes workflow)" 200 "$HTTP"
    fi
fi

# Audit trail
HTTP=$(curl -s -o /tmp/test_body -w "%{http_code}" "$BASE/api/v1/approvals/$INST_ID/trail" \
    -H "Authorization: Bearer $TOKEN" -H "X-Organization-Id: $ORG_ID")
assert_status "GET /approvals/{id}/trail" 200 "$HTTP"

# ------------------------------------------------------------------
# 12. Notifications
# ------------------------------------------------------------------
echo ""
echo "--- 12. Notifications ---"
HTTP=$(curl -s -o /tmp/test_body -w "%{http_code}" "$BASE/api/v1/notifications?page_size=10" \
    -H "Authorization: Bearer $TOKEN" -H "X-Organization-Id: $ORG_ID")
assert_status "GET /notifications" 200 "$HTTP"

HTTP=$(curl -s -o /tmp/test_body -w "%{http_code}" -X PUT "$BASE/api/v1/notifications/read-all" \
    -H "Authorization: Bearer $TOKEN" -H "X-Organization-Id: $ORG_ID")
assert_status "PUT /notifications/read-all" 200 "$HTTP"

# ------------------------------------------------------------------
# 13. Metrics Dashboard
# ------------------------------------------------------------------
echo ""
echo "--- 13. Metrics ---"
HTTP=$(curl -s -o /tmp/test_body -w "%{http_code}" $BASE/api/v1/metrics/dashboard \
    -H "Authorization: Bearer $TOKEN" -H "X-Organization-Id: $ORG_ID")
assert_status "GET /metrics/dashboard" 200 "$HTTP"

HTTP=$(curl -s -o /tmp/test_body -w "%{http_code}" "$BASE/api/v1/metrics/snapshots?page=1" \
    -H "Authorization: Bearer $TOKEN" -H "X-Organization-Id: $ORG_ID")
assert_status "GET /metrics/snapshots" 200 "$HTTP"

HTTP=$(curl -s -o /tmp/test_body -w "%{http_code}" -X POST $BASE/api/v1/metrics/reports \
    -H "Content-Type: application/json" -H "Authorization: Bearer $TOKEN" -H "X-Organization-Id: $ORG_ID" \
    -d '{"name":"Monthly Report","metric_types":["activity","attendance_anomaly"],"description":"Monthly KPIs"}')
assert_status "POST /metrics/reports (create)" 201 "$HTTP"

HTTP=$(curl -s -o /tmp/test_body -w "%{http_code}" $BASE/api/v1/metrics/reports \
    -H "Authorization: Bearer $TOKEN" -H "X-Organization-Id: $ORG_ID")
assert_status "GET /metrics/reports (list)" 200 "$HTTP"

# ------------------------------------------------------------------
# 14. Exports
# ------------------------------------------------------------------
echo ""
echo "--- 14. Exports ---"
HTTP=$(curl -s -o /tmp/test_body -w "%{http_code}" -X POST $BASE/api/v1/exports \
    -H "Content-Type: application/json" -H "Authorization: Bearer $TOKEN" -H "X-Organization-Id: $ORG_ID" \
    -d '{"export_type":"metrics","field_whitelist":["id","metric_type","snapshot_date"],"filters":{},"desensitization_policy":{}}')
BODY=$(cat /tmp/test_body)
assert_status "POST /exports (create async)" 201 "$HTTP"

HTTP=$(curl -s -o /tmp/test_body -w "%{http_code}" "$BASE/api/v1/exports?page=1" \
    -H "Authorization: Bearer $TOKEN" -H "X-Organization-Id: $ORG_ID")
assert_status "GET /exports (list)" 200 "$HTTP"

# ------------------------------------------------------------------
# 15. Data Governance
# ------------------------------------------------------------------
echo ""
echo "--- 15. Data Governance ---"
HTTP=$(curl -s -o /tmp/test_body -w "%{http_code}" -X POST $BASE/api/v1/governance/rules \
    -H "Content-Type: application/json" -H "Authorization: Bearer $TOKEN" -H "X-Organization-Id: $ORG_ID" \
    -d '{"entity_type":"patient","field_name":"name","rule_type":"required","rule_config":{}}')
assert_status "POST /governance/rules (create)" 201 "$HTTP"

HTTP=$(curl -s -o /tmp/test_body -w "%{http_code}" "$BASE/api/v1/governance/rules?entity_type=patient" \
    -H "Authorization: Bearer $TOKEN" -H "X-Organization-Id: $ORG_ID")
assert_status "GET /governance/rules (list)" 200 "$HTTP"

# ------------------------------------------------------------------
# 16. Data Dictionary
# ------------------------------------------------------------------
echo ""
echo "--- 16. Data Dictionary ---"
HTTP=$(curl -s -o /tmp/test_body -w "%{http_code}" -X POST $BASE/api/v1/data-dict \
    -H "Content-Type: application/json" -H "Authorization: Bearer $TOKEN" -H "X-Organization-Id: $ORG_ID" \
    -d '{"category":"department","code":"SURG","label":"Surgery","description":"Surgery department","sort_order":1}')
assert_status "POST /data-dict (create)" 201 "$HTTP"

HTTP=$(curl -s -o /tmp/test_body -w "%{http_code}" "$BASE/api/v1/data-dict?category=department" \
    -H "Authorization: Bearer $TOKEN" -H "X-Organization-Id: $ORG_ID")
assert_status "GET /data-dict (list)" 200 "$HTTP"

# ------------------------------------------------------------------
# 17. Audit Logs
# ------------------------------------------------------------------
echo ""
echo "--- 17. Audit Logs ---"
HTTP=$(curl -s -o /tmp/test_body -w "%{http_code}" "$BASE/api/v1/audit/logs?page=1&page_size=5" \
    -H "Authorization: Bearer $TOKEN" -H "X-Organization-Id: $ORG_ID")
assert_status "GET /audit/logs" 200 "$HTTP"

# ------------------------------------------------------------------
# 18. Auth: Logout
# ------------------------------------------------------------------
echo ""
echo "--- 18. Auth: Logout ---"
HTTP=$(curl -s -o /tmp/test_body -w "%{http_code}" -X POST $BASE/api/v1/auth/logout \
    -H "Authorization: Bearer $TOKEN")
assert_status "POST /auth/logout" 200 "$HTTP"

# ------------------------------------------------------------------
# 19. OpenAPI Spec
# ------------------------------------------------------------------
echo ""
echo "--- 19. OpenAPI Spec ---"
HTTP=$(curl -s -o /tmp/test_body -w "%{http_code}" $BASE/openapi.json)
assert_status "GET /openapi.json" 200 "$HTTP"
ENDPOINTS=$(cat /tmp/test_body | python3 -c "import sys,json; d=json.load(sys.stdin); print(sum(len(v) for v in d['paths'].values()))")
TOTAL=$((TOTAL + 1))
if [ "$ENDPOINTS" -gt 40 ]; then
    green "OpenAPI has $ENDPOINTS endpoints"
    PASS=$((PASS + 1))
else
    red "OpenAPI only has $ENDPOINTS endpoints"
    FAIL=$((FAIL + 1))
fi

# ------------------------------------------------------------------
# Summary
# ------------------------------------------------------------------
echo ""
echo "============================================================"
echo "  RESULTS: $PASS passed / $FAIL failed / $TOTAL total"
echo "============================================================"
if [ "$FAIL" -gt 0 ]; then exit 1; fi

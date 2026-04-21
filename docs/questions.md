# Business Logic Questions Log

1. [Username Scope]
   - **Question**: Should usernames be globally unique across all organizations or unique within each organization?
   - **My Understanding**: The prompt states usernames must be unique but does not specify scope.
   - **Solution**: Assumed global uniqueness across the system.

2. [Organization Creation Ownership]
   - **Question**: Does the user who creates an organization automatically become its administrator?
   - **My Understanding**: The prompt allows users to create organizations but does not define initial role assignment.
   - **Solution**: Assigned creator as administrator by default.

3. [Multi-Organization Membership]
   - **Question**: Can a user belong to multiple organizations simultaneously?
   - **My Understanding**: The prompt allows joining organizations but does not restrict membership count.
   - **Solution**: Allowed multi-organization membership with scoped data isolation per org.

4. [Role Scope Across Organizations]
   - **Question**: Are roles assigned globally to a user or per organization?
   - **My Understanding**: Since data is isolated per organization, roles should likely be scoped per organization.
   - **Solution**: Implemented role assignments per organization.

5. [Permission Granularity]
   - **Question**: How granular should resource domain permissions be (e.g., field-level vs endpoint-level)?
   - **My Understanding**: The prompt mentions resource domains and operational semantics but not granularity.
   - **Solution**: Implemented endpoint-level RBAC with action-based permissions.

6. [Metric Freshness]
   - **Question**: Are operational metrics real-time, near real-time, or batch-updated snapshots?
   - **My Understanding**: The prompt mentions snapshots but not update frequency.
   - **Solution**: Implemented periodic snapshot-based aggregation.

7. [Attendance Anomaly Definition]
   - **Question**: What constitutes an attendance anomaly?
   - **My Understanding**: The prompt lists the metric but does not define rules.
   - **Solution**: Left configurable via rule engine/data dictionary.

8. [Work Order SLA Breach Criteria]
   - **Question**: How is SLA breach determined (absolute time vs business hours)?
   - **My Understanding**: Only a default SLA is provided.
   - **Solution**: Used absolute time comparison for SLA evaluation.

9. [Export Data Volume Limits]
   - **Question**: Is there a maximum size or row limit for export tasks?
   - **My Understanding**: Not specified in the prompt.
   - **Solution**: No strict limit enforced; relied on async export handling.

10. [Desensitization Rules Source]
    - **Question**: Are desensitization rules static or configurable per organization/role?
    - **My Understanding**: The prompt requires desensitization but does not define rule source.
    - **Solution**: Implemented role-based configurable masking policies.

11. [Export Approval Requirement]
    - **Question**: Do export actions require approval workflows or are they directly executable?
    - **My Understanding**: Not specified.
    - **Solution**: Allowed direct export with audit logging only.

12. [Workflow Definition Storage]
    - **Question**: Are workflow definitions static or dynamically configurable by administrators?
    - **My Understanding**: The prompt mentions definitions but not mutability.
    - **Solution**: Implemented dynamic, database-driven workflow definitions.

13. [Parallel Approval Completion Rule]
    - **Question**: In parallel approvals, is unanimous approval required or is majority sufficient?
    - **My Understanding**: Not specified.
    - **Solution**: Required unanimous approval for completion.

14. [SLA Timeout Handling]
    - **Question**: What happens when SLA (48 hours) is exceeded?
    - **My Understanding**: Only mentions time limit and reminders.
    - **Solution**: Marked tasks as overdue and triggered escalation notification.

15. [Reminder Frequency]
    - **Question**: How often should reminders be sent before SLA expiry?
    - **My Understanding**: Not defined in the prompt.
    - **Solution**: Implemented periodic reminders (configurable interval).

16. [Attachment Storage Location]
    - **Question**: Should attachments be stored in database or file system/object storage?
    - **My Understanding**: Only metadata is explicitly mentioned.
    - **Solution**: Stored files in local storage with metadata in database.

17. [Idempotency Conflict Resolution]
    - **Question**: If duplicate submission payloads differ but share the same business number, which result should be returned?
    - **My Understanding**: Prompt enforces idempotency but not conflict resolution.
    - **Solution**: Returned first processed result and ignored subsequent payload differences.

18. [Data Validation Severity]
    - **Question**: Should validation errors block import or allow partial success?
    - **My Understanding**: Errors must be written back but behavior not specified.
    - **Solution**: Allowed partial success with detailed error reporting.

19. [Data Rollback Scope]
    - **Question**: Does rollback apply to full dataset snapshots or individual records?
    - **My Understanding**: Not specified.
    - **Solution**: Implemented snapshot-level rollback.

20. [Lineage Granularity]
    - **Question**: Should lineage tracking be at table-level, record-level, or field-level?
    - **My Understanding**: Only lineage tracing is mentioned.
    - **Solution**: Implemented record-level lineage tracking.

21. [Backup Storage Location]
    - **Question**: Where should backups be stored in an offline environment?
    - **My Understanding**: Prompt specifies backups but not storage medium.
    - **Solution**: Stored backups on local disk with rotation policy.

22. [Retry Strategy Timing]
    - **Question**: What delay strategy should be used between retries (immediate, fixed delay, exponential)?
    - **My Understanding**: Only max retries (3) is defined.
    - **Solution**: Implemented fixed delay retry strategy.

23. [Encryption Method]
    - **Question**: Should sensitive data encryption be reversible (for display) or one-way?
    - **My Understanding**: Data must be desensitized and encrypted, implying reversible encryption.
    - **Solution**: Used reversible encryption with masking at response level.

24. [Audit Log Immutability Enforcement]
    - **Question**: How should immutability of logs be enforced (application-level vs database-level)?
    - **My Understanding**: Not specified.
    - **Solution**: Enforced append-only logs at application level.

25. [File Fingerprint Algorithm]
    - **Question**: Which hashing algorithm should be used for file deduplication?
    - **My Understanding**: Not specified.
    - **Solution**: Used SHA-256 for fingerprinting.

26. [Attachment Access Scope]
    - **Question**: If a user has access to a workflow, do they automatically have access to its attachments?
    - **My Understanding**: Prompt requires ownership validation but not inheritance rules.
    - **Solution**: Enforced both workflow access and ownership validation.

27. [Abnormal Login Reset Window]
    - **Question**: After lockout expires, are failure counts reset or partially retained?
    - **My Understanding**: Not specified.
    - **Solution**: Reset failure count after lockout period ends.

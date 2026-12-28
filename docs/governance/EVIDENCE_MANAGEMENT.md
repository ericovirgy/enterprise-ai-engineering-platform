# Evidence Management

## Overview

The Evidence Management module provides a register for tracking governance-related
evidence records. Each evidence record is traceable to AI systems, risks, and
controls, and supports integrity verification through SHA-256 digests.

### Evidence Record Structure

| Field | Type | Description |
|---|---|---|
| `evidence_id` | VARCHAR(50) | Unique evidence identifier (primary key) |
| `title` | VARCHAR(200) | Evidence title |
| `description` | TEXT | Free-form description |
| `evidence_type` | VARCHAR(50) | Type of evidence |
| `source` | TEXT | Source URI or internal reference |
| `source_uri` | TEXT | External source URI |
| `sha256_digest` | VARCHAR(64) | SHA-256 hash of uploaded file (64 hex characters) |
| `file_path` | TEXT | Path to stored evidence file |
| `ai_system_id` | INTEGER | Foreign key to `ai_systems` (optional) |
| `risk_id` | INTEGER | Foreign key to `risks` (optional) |
| `control_id` | INTEGER | Foreign key to `controls` (optional) |
| `created_at` | TIMESTAMP | Creation timestamp |
| `review_date` | TIMESTAMP | Evidence review date |
| `expiration_date` | TIMESTAMP | Evidence expiration date where relevant |
| `evidence_owner` | VARCHAR(100) | Evidence owner name or ID |
| `verification_status` | VARCHAR(30) | Verification state: pending, verified, expired |
| `associated_test_run_id` | VARCHAR(50) | Test run or execution ID |

### Evidence Types

| Evidence Type | Description |
|---|---|
| `architecture_document` | System architecture documentation |
| `threat_model` | Documented threat model |
| `security_test` | Security test result or report |
| `evaluation_report` | RAG evaluation or performance report |
| `audit_record` | Audit log entry or event |
| `configuration` | System configuration record |
| `design_decision` | Documented design decision |
| `operational_test` | Operational test results |
| `policy` | Policy document |
| `approval` | Approval record |

### Integrity and Access Controls

#### SHA-256 Digest Validation

- All uploaded evidence must have a SHA-256 digest (64 hex characters)
- Digest is computed on the file content at upload time
- Digest is stored in `sha256_digest` field
- Digest verification on download ensures file integrity
- Missing or invalid digest triggers validation warning

#### Tenant Isolation

- All evidence records are tenant-isolated through `ai_system_id` foreign key
- Evidence can be associated with a specific AI system, risk, or control
- Cross-tenant evidence access is denied by default
- Tenant assignment derived from authenticated user session

#### Role-Based Access

- Evidence creation requires appropriate role (governance management)
- Evidence viewing respects tenant boundaries
- Evidence modification/deletion requires ownership or admin role
- No unprivileged user can assign privileged roles to evidence

#### File Safety

- No secrets in uploaded or displayed metadata
- No arbitrary filesystem path access beyond designated evidence directory
- File path must be within the evidence storage directory
- MIME type validation on upload (configurable)

#### Evidence Ownership

- Each evidence record has an `evidence_owner`
- Owner is typically the user who created the record
- Owner can modify or delete their own evidence
- Admin can reassign ownership
- Ownership recorded in every audit event

### Evidence API Endpoints

| Endpoint | Method | Description |
|---|---|---|
| `/api/v1/governance/evidence` | `POST` | Create a new evidence record |
| `/api/v1/governance/evidence` | `GET` | List evidence (filterable by ai_system_id, risk_id, control_id, type, verification_status) |
| `/api/v1/governance/evidence/{evidence_id}` | `GET` | Get evidence by ID with tenant isolation |
| `/api/v1/governance/evidence/{evidence_id}` | `PATCH` | Update evidence (title, description, status, owner) |
| `/api/v1/governance/evidence/{evidence_id}` | `DELETE` | Soft-delete: set verification_status to `expired` (never physically delete) |

### Evidence Lifecycle

1. **Creation**: Evidence record created with `verification_status = pending`
2. **Review**: Designated owner reviews evidence; status changes to `verified` or `expired`
3. **Expiration**: If `expiration_date` passes, status automatically becomes `expired`
4. **Archival**: Expired evidence retained for audit history; marked as such
5. **Deletion**: Never hard-delete; soft-delete via status change only

### Evidence Dashboard Metrics

The governance dashboard reports:

- **Total evidence records**: Count of all evidence entries
- **Pending verification**: Evidence with `verification_status = pending`
- **Verified evidence**: Evidence with `verification_status = verified`
- **Expired evidence**: Evidence past `expiration_date`
- **Missing evidence**: Per risk/control — evidence that should exist but doesn't
- **Evidence by type**: Distribution across evidence_type values

All metrics are calculated from stored records, not invented.

### Usage Notes

- Evidence records are never permanently deleted; soft-delete only
- SHA-256 digests ensure file integrity; missing digest = unverified
- Tenant isolation enforced on all evidence queries
- Evidence can be linked to AI systems, risks, and controls simultaneously
- Review dates and expiration dates are optional; not all evidence expires
- Ownership tracking enables accountability without requiring a second audit framework
- Associated test run IDs link evidence to specific execution contexts

---
*Evidence management is part of the Enterprise AI Platform AI Security &
Governance Center. Evidence records track governance actions and supporting
documents; they do not constitute external audit completion or certification.*
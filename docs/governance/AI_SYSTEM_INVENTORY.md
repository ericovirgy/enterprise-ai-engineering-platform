# AI System Inventory

## Overview

The AI System Inventory provides a registry of AI systems operating within the
Enterprise AI Platform. Each entry is tenant-isolated and supports lifecycle
tracking, ownership assignment, and technical property documentation.

### Identity Fields

| Field | Type | Description |
|---|---|---|
| `id` | INTEGER | Primary key |
| `system_identifier` | VARCHAR(100) | Unique identifier within tenant (used in API calls) |
| `name` | VARCHAR(200) | Display name of the AI system |
| `description` | TEXT | Free-form description |
| `version` | VARCHAR(50) | Model/software version |
| `owner` | VARCHAR(100) | System owner name or ID |
| `business_unit` | VARCHAR(100) | Business unit responsible |
| `tenant_id` | INTEGER | Foreign key to `tenants` table |
| `lifecycle_status` | VARCHAR(30) | State: prototype, development, production, deprecated |
| `created_at` | TIMESTAMP | Creation timestamp |
| `updated_at` | TIMESTAMP | Last update timestamp |

### Technical Properties

- **AI Type**: Not stored explicitly; inferred from system configuration
- **Model/Provider**: Referenced via `version` field and external configuration
- **Embedding Model**: When applicable, noted in description or linked evidence
- **Agent/Workflow References**: Referenced via `evidence` records
- **Data Sources**: Documented in system description or linked evidence
- **External Integrations**: Referenced via `evidence` records
- **Tools Available**: Referenced via control mappings
- **Human Oversight Arrangements**: Documented in risk assessments
- **Autonomy Level**: Captured in risk register (excessive autonomy risk)

### Governance Fields

- **Assigned Owner**: `owner` field
- **Risk Assessment Status**: Linked via `risks` table
- **Security Assessment Status**: Linked via `controls` table
- **Applicable Frameworks**: Mapped via `controls` table
- **Last Review Date**: Computed from risk `review_date` and screening `date`
- **Next Review Date**: Computed from risk `review_date` and screening `date`
- **Linked Evidence**: Via `evidence.evid` system_id foreign key

### Distinction States

The inventory distinguishes three categories of systems:

| State | Description |
|---|---|
| **Synthetic Demo System** | Clearly labelled demonstration record; not a real production system |
| **Internal Prototype** | System in development; lifecycle_status = `prototype` or `development` |
| **Production System** | System deployed and operational; lifecycle_status = `production` |

### Synthetic Demo Examples

The following three systems are provided as synthetic demo data:

1. **Telecom Incident and Knowledge Assistant**
   - `system_identifier`: `telecom_assistant`
   - `name`: `Telecom Incident and Knowledge Assistant`
   - `business_unit`: `Telecommunications`
   - `lifecycle_status`: `production`
   - **Purpose**: AI assistant for incident reporting and knowledge management

2. **Banking Policy and Compliance Assistant**
   - `system_identifier`: `banking_compliance_assistant`
   - `name`: `Banking Policy and Compliance Assistant`
   - `business_unit`: `Banking`
   - `lifecycle_status`: `production`
   - **Purpose**: AI assistant for policy compliance and regulatory adherence

3. **Industrial Maintenance Knowledge Assistant**
   - `system_identifier`: `industrial_knowledge_assistant`
   - `name`: `Industrial Maintenance Knowledge Assistant`
   - `business_unit`: `Industrial Manufacturing`
   - `lifecycle_status`: `development`
   - **Purpose**: AI assistant for maintenance documentation and troubleshooting

### API Endpoints

| Endpoint | Method | Description |
|---|---|---|
| `/api/v1/governance/ai-systems` | `POST` | Register a new AI system |
| `/api/v1/governance/ai-systems` | `GET` | List AI systems (tenant-isolated) |
| `/api/v1/governance/ai-systems/{id}` | `GET` | Get AI system by ID with tenant isolation |

### Usage Notes

- All AI systems are tenant-isolated; cross-tenant access is denied by default
- The `system_identifier` must be unique within a tenant
- Lifecycle states follow: `prototype` → `development` → `production` → `deprecated`
- Synthetic demo data is explicitly labelled; does not imply real production systems
- Owners and business units are free-form text; no external validation
- Tenant assignment is derived from the authenticated user's session

### Risk Scoring Methodology

Inherent risk = likelihood × impact, where both scores range from 1–5:

| Likelihood | Meaning |
|---|---|
| 1 | Rare |
| 2 | Unlikely |
| 3 | Possible |
| 4 | Likely |
| 5 | Almost Certain |

| Impact | Meaning |
|---|---|
| 1 | Insignificant |
| 2 | Minor |
| 3 | Moderate |
| 4 | Major |
| 5 | Catastrophic |

Residual risk follows the same calculation using residual likelihood and impact scores
after treatment decisions have been applied.

---
*This is synthetic demo data for the Enterprise AI Platform governance module.
All AI systems, risks, and controls are demonstration records only.*
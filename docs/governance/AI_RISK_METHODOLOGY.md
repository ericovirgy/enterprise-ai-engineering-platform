# AI Risk Register — Methodology

## Overview

The AI Risk Register provides a structured mechanism for identifying, assessing,
treating, and tracking risks associated with AI systems in the Enterprise AI
Platform. All risk data is tenant-isolated and enforced through the
authentication/authorization model.

### Risk Scoring Methodology

#### Likelihood and Impact Scale

Risks are scored on a 1–5 scale for both likelihood and impact:

| Score | Likelihood | Impact |
|---|---|---|
| 1 | Rare / Insignificant | Will probably never occur; negligible impact |
| 2 | Unlikely / Minor | Could occur but unlikely; limited impact |
| 3 | Possible / Moderate | Might occur at some point; moderate impact |
| 4 | Likely / Major | Will probably occur; significant impact |
| 5 | Almost Certain / Catastrophic | Will definitely occur; severe impact |

#### Inherent Risk Calculation

**Inherent risk** = likelihood × impact

- Range: 1–25
- Higher scores indicate greater inherent risk
- Used before any mitigation is applied

**Example**: likelihood=3 (Possible) × impact=4 (Major) = inherent_risk=12

#### Residual Risk Calculation

**Residual risk** = residual_likelihood × residual_impact

- Computed after treatment decisions have been applied
- Default values of 1 are used if no residual values are specified
- Range: 1–25

**Treatment effects**:
- **Mitigate**: Typically reduces likelihood or impact
- **Avoid**: Eliminates the risk entirely (residual = 0 or not applicable)
- **Transfer**: Transfers likelihood/impact to third party
- **Accept**: Residual risk acknowledged and documented

#### Risk Treatment Decisions

| Decision | Description |
|---|---|
| `mitigate` | Apply controls to reduce likelihood/impact |
| `avoid` | Eliminate the activity causing the risk |
| `transfer` | Shift risk to third party (insurance, etc.) |
| `accept` | Acknowledge risk; no controls implemented |

Risk acceptance must identify an accountable owner and documented justification.

### Risk Categories

| Category | Description |
|---|---|
| `confidentiality` | Unauthorized disclosure of information |
| `integrity` | Unauthorized modification of data or system behavior |
| `availability` | Denial of service; system unavailable when needed |
| `privacy` | Improper handling of personal data |
| `prompt_injection` | Malicious prompts influencing model behavior |
| `data_poisoning` | Corrupted training data affecting model output |
| `unauthorized_tool_execution` | System using tools beyond authorized scope |
| `excessive_autonomy` | Agent acting beyond authorized autonomy level |
| `hallucination` | Model generating false or misleading information |
| `retrieval_failures` | Failed or incomplete document retrieval |
| `model_provider_failure` | Embedding or generation model unavailable |
| `bias_discrimination` | Systematic unfair treatment of groups |
| `lack_transparency` | Inability to explain system decisions |
| `human_oversight` | Insufficient human control over system actions |
| `third_party_dependency` | Risk from external provider failures |
| `data_governance` | Poor data quality, provenance, or retention issues |
| `regulatory_applicability` | Uncertainty about legal requirements |
| `model_lifecycle_drift` | Model performance degradation over time |

### Risk Status States

| Status | Meaning |
|---|---|
| `active` | Risk is currently being managed |
| `closed` | Risk has been resolved or treatment completed |
| `escalated` | Risk has been moved to higher governance level |

### API Endpoints

| Endpoint | Method | Description |
|---|---|---|
| `/api/v1/governance/risks` | `POST` | Register a new risk |
| `/api/v1/governance/risks` | `GET` | List risks (tenant-isolated, filterable by system/category/status) |
| `/api/v1/governance/risks/{id}` | `GET` | Get risk by ID with system and tenant isolation |
| `/api/v1/governance/risks/{id}` | `PATCH` | Update risk (status, treatment, scores) |
| `/api/v1/governance/risks/{id}/soft-delete` | `PATCH` | Soft-delete by setting status to `closed` |

### Important Notes

- **Inherent vs Residual**: The `inherent_risk` field is calculated as
  `likelihood × impact`. The `residual_risk` field is calculated as
  `residual_likelihood × residual_impact`. If residual values are not set,
  defaults of 1 are used.
- **Treatment Authorization**: The `treatment_decision` field must be one of:
  `mitigate`, `avoid`, `transfer`, `accept`. Acceptance requires a `risk_owner`
  and justification.
- **Tenant Isolation**: All risk queries enforce tenant boundaries through the
  authenticated user's tenant context. Cross-tenant risk access is denied by
  default.
- **Scoring is Deterministic**: Given the same likelihood and impact scores, the
  inherent risk calculation will always produce the same result. However, the
  scores themselves are subjective assessments, not statistically predictive.
- **Evidence Linkage**: Each risk may have `supporting_evidence_id` referencing
  the `evidence` table, but this is optional and does not create automatic
  implementation status.

### Demo Data Risk Scoring

The three synthetic demo systems include the following risks:

| System | Risk ID | Category | Likelihood | Impact | Inherent Risk | Treatment |
|---|---|---|---|---|---|---|
| Telecom | risk_001 | confidentiality | 3 | 4 | 12 | mitigate |
| Telecom | risk_002 | prompt_injection | 2 | 5 | 10 | mitigate |
| Banking | risk_003 | regulatory_applicability | 3 | 5 | 15 | mitigate |
| Industrial | risk_004 | excessive_autonomy | 2 | 4 | 8 | mitigate |

These scores demonstrate the deterministic calculation methodology and vary
across categories to show risk diversification.
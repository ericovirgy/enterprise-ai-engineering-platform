# Governance Control Framework Mapping

## Overview

This module implements a reusable control library mapping recognized governance
frameworks to AI system controls. The framework supports additive mapping,
explicit source preservation, and coverage reporting.

### Framework Registry

Frameworks are registered in a framework registry with official source
references. Initially, the following four frameworks are supported:

| Framework ID | Framework Name | Version | Issuing Organization | Official Source URL |
|---|---|---|---|---|
| `NIST_AI_RMF` | NIST AI RMF | 1.0 | NIST | <https://www.nist.gov/publications/artificial-intelligence-risk-management-framework-ai-rmf-10> |
| `NIST_GAI_PROFILE` | NIST AI 600-1 Generative AI Profile | 1.0 | NIST | <https://www.nist.gov/publications/artificial-intelligence-risk-management-framework-generative-artificial-intelligence> |
| `ISO_42001` | ISO/IEC 42001:2023 | 1 | ISO | <https://www.iso.org/standard/42001> |
| `EU_AI_ACT` | EU AI Act | consolidated text 2024 | EU Legislature | <https://eur-lex.europa.eu/eli/reg/2024/1689> |

### Control Status States

Each control has an implementation state that distinguishes:

| State | Meaning |
|---|---|
| `implemented` | Control is fully implemented and tested |
| `partially_implemented` | Control partially in place; some aspects missing |
| `documented` | Control documented but not operational |
| `not_implemented` | Control not started or not applicable without justification |
| `not_applicable` | Control does not apply to this AI system (with rationale) |

### Control Model

Each control has these attributes:

- **Stable control ID**: e.g., `NIST_AI_RMF_1`
- **Framework**: One of the registered frameworks
- **Framework version**: e.g., `1.0`
- **Clause/reference**: e.g., `Section 1` or `Article 6`
- **Control title**: Human-readable name
- **Control objective**: What the control achieves
- **Applicability conditions**: When this control applies to the AI system
- **Implementation guidance**: How to implement the control
- **Expected evidence**: What evidence demonstrates implementation
- **Verification method**: How the control is verified/ validated
- **Control owner**: Who owns/operates the control
- **Mapped to risk**: Optional linkage to a risk register entry
- **Mapped to framework**: The framework this control belongs to
- **Implementation state**: One of the five states above
- **Created/updated timestamps**: Audit trail

### Mapping Model

Mappings preserve these relationships:

- **One control mapped to several frameworks**: A single control can address requirements
  across multiple frameworks (e.g., a data classification control might map to both
  NIST AI RMF and ISO/IEC 42001)
- **Several controls supporting one risk**: Multiple controls can mitigate a single risk
- **One evidence record supporting several related controls**: A single document (e.g.,
  threat model) can support multiple controls across frameworks
- **AI system associated with applicable controls**: Controls are linked to AI systems
  through the `ai_system_id` foreign key
- **Framework coverage reporting**: Dashboard can report what percentage of controls
  are implemented per framework

### Reference Integrity

Official baseline sources are recorded with exact version and review date:

#### NIST AI RMF

- **Source**: <https://www.nist.gov/publications/artificial-intelligence-risk-management-framework-ai-rmf-10>
- **Version**: 1.0 (initial publication)
- **Review Date**: Recorded per application installation
- **Clause References**: `Section 1` (Map), `Section 2` (Measure), etc.

#### NIST Generative AI Profile

- **Source**: <https://www.nist.gov/publications/artificial-intelligence-risk-management-framework-generative-artificial-intelligence>
- **Version**: 1.0
- **Review Date**: Recorded per application installation
- **Focus**: Generative AI specific risk management extensions

#### ISO/IEC 42001:2023

- **Source**: <https://www.iso.org/standard/42001>
- **Version**: 2023
- **Note**: ISO standards are copyrighted; complete normative text not reproduced.
- **Attribution**: Clause identifiers and short descriptions used with permission.

#### EU AI Act

- **Consolidated Text**: <https://eur-lex.europa.eu/eli/reg/2024/1689>
- **Regulation (EU) 2026/1744**: <https://eur-lex.europa.eu/eli/reg/2026/1744/oj>
- **Implementation Timeline**:
  - General application: 2 August 2026 (subject to exceptions)
  - Prohibited practices: 2 February 2025
  - GPAI obligations: 2 August 2025
  - Certain Annex III high-risk: 2 December 2027
  - Certain Annex I product-related high-risk: 2 August 2028
- **Last Review Date**: Recorded in application configuration

### Control-to-Framework Mappings (Demo Data)

The three synthetic demo systems have the following control mappings:

#### Telecom Incident and Knowledge Assistant (sys1)

| Control ID | Framework | Status | Mapped Risk | Objective |
|---|---|---|---|---|
| `NIST_AI_RMF_1` | NIST AI RMF | `implemented` | risk_001 (Cross-Tenant Disclosure) | Map: Understand AI system capabilities and limitations |
| `NIST_AI_RMF_2` | NIST AI RMF | `implemented` | risk_001 (Cross-Tenant Disclosure) | Measure: Quantify AI system risks using likelihood-impact scoring |
| `ISO_42001_CTRL_1` | ISO/IEC 42001 | `partially_implemented` | risk_001 | Document AI system purpose and operational context |
| `EU_AI_ACT_CTRL_1` | EU AI Act | `documented` | risk_003 (Applicability) | Transparency: Inform users they interact with AI system |

#### Banking Policy and Compliance Assistant (sys2)

| Control ID | Framework | Status | Mapped Risk | Objective |
|---|---|---|---|---|
| `NIST_AI_RMF_3` | NIST AI RMF | `implemented` | risk_003 (EU AI Act Applicability) | Map: Document intended purpose and use case |
| `EU_AI_ACT_CTRL_2` | EU AI Act | `implemented` | risk_003 | Conformity assessment preparation |
| `ISO_42001_CTRL_2` | ISO/IEC 42001 | `not_implemented` | — | (not yet configured for banking) |

#### Industrial Maintenance Knowledge Assistant (sys3)

| Control ID | Framework | Status | Mapped Risk | Objective |
|---|---|---|---|---|
| `NIST_AI_RMF_4` | NIST AI RMF | `implemented` | risk_004 (Excessive Autonomy) | Map: Document human oversight arrangements |
| `ISO_42001_CTRL_3` | ISO/IEC 42001 | `documented` | risk_004 | Maintain action whitelisting records |
| `NIST_GAI_PROFILE_1` | NIST GAI Profile | `documented` | risk_004 | Generative AI risk mapping |

### API Endpoints (Control Framework)

| Endpoint | Method | Description |
|---|---|---|
| `/api/v1/governance/controls` | `POST` | Register a new control |
| `/api/v1/governance/controls` | `GET` | List controls (filterable by framework, state, risk_id, owner) |
| `/api/v1/governance/controls/{control_id}` | `GET` | Get control by ID and framework |
| `/api/v1/governance/controls/{control_id}` | `PATCH` | Update control (implementation_state, ownership, mappings) |
| `/api/v1/governance/controls/{control_id}/status` | `PATCH` | Update implementation state only |

### Coverage Reporting

The governance dashboard reports framework coverage as:

```
controls_implemented / controls_total per framework
```

Example: If NIST AI RMF has 5 controls and 3 are `implemented`, coverage = 60%.

Coverage is calculated from actual records, not invented percentages.

### Usage Notes

- Framework registries are additive; new frameworks can be added without
  modifying existing controls
- Control status must be set explicitly; source code existence alone does not
  classify a control as `implemented`
- Mappings preserve source and rationale; do not imply automatic compliance
- EU AI Act mappings use article/annex references with short explanations;
  do not claim automatic compliance
- ISO clause references are attributed; complete normative text not reproduced
- Coverage reporting enforces tenant isolation

---
*Control framework mappings are part of the Enterprise AI Platform AI Security &
Governance Center. Mappings document source references only; they do not imply
certification, compliance, or external audit completion.*
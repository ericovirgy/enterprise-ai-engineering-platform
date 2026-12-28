# EU AI Act Applicability Screening

## Overview

This module implements a structured preliminary screening tool designed to help
users record relevant facts and identify obligations requiring analysis under
the EU AI Act. The tool is **not** a legal determination, certification, or
automated compliance engine.

### Screening Inputs

Users collect the following facts during screening:

| Input Field | Description |
|---|---|
| `provider_role` | Provider / deployer / importer / distributor role where known |
| `intended_purpose` | Intended purpose of the AI system |
| `sector` | Industry sector (e.g., telecommunications, banking, industrial) |
| `deployment_context` | Deployment context (e.g., internal customer service, monitoring, automation) |
| `affected_persons` | Affected persons or groups |
| `decisions_about_natural_persons` | Whether the system makes decisions about natural persons |
| `human_oversight_exists` | Whether human oversight exists |
| `uses_general_purpose_ai` | Whether the system uses a general-purpose AI model |
| `uses_prohibited_practices` | Whether prohibited-practice indicators require review |
| `transparency_obligations` | Transparency obligations that may be relevant |
| `answers` | User-provided answers to screening questions (free-form) |
| `potentially_relevant_provisions` | User-identified potentially relevant AI Act provisions |
| `risk_or_classification_indicators` | Risk or classification indicators identified |
| `unanswered_questions` | Questions that could not be answered |
| `review_requirements` | Outstanding review requirements |
| `legal_reference_version` | Version of the AI Act legislation referenced |
| `reviewer` | Screening reviewer name |
| `outcome` | Screening outcome (one of four statuses) |

### Screening Outputs

The screening produces the following outputs:

| Output Field | Description |
|---|---|
| `screening_identifier` | Unique screening ID within the associated AI system |
| `assessed_ai_system` | The AI system being screened |
| `answers` and `evidence` | User-provided answers and supporting evidence |
| `potentially_relevant_provisions` | Potentially relevant AI Act provisions identified |
| `risk_or_classification_indicators` | Risk or classification indicators |
| `unanswered_questions` | Questions that could not be answered |
| `review_requirements` | Outstanding review requirements |
| `reviewer` | Screening reviewer |
| `date` | Screening date |
| `legal_reference_version` | Version of the AI Act legislation |
| `outcome` | One of four statuses (see below) |

### Possible Screening Statuses

| Status Key | Description |
|---|---|
| `requires_review` | Insufficient information to determine applicability; requires expert review |
| `potentially_applicable` | System indicators suggest EU AI Act may apply; detailed analysis required |
| `no_indicator_identified` | No indicators identified that suggest EU AI Act applicability |
| `insufficient_information` | Insufficient facts recorded to make any determination |

### Important Limitations

- **Not a legal determination**: The screening tool identifies potential obligations
  but does not constitute legal advice or compliance conclusions
- **Not automated compliance**: No automatic compliance determination is generated
- **Not a certification**: The output cannot be used as certification of compliance
- **Requires sufficient facts**: Without sufficient recorded facts, the outcome will
  be `requires_review` or `insufficient_information`
- **No low-risk/high-risk labeling**: The tool does not output "low-risk" or
  "high-risk" designations without documented legal mapping
- **Legislation version dependency**: Outcomes depend on the `legal_reference_version`
  recorded; legislation changes require re-screening

### Current Legal Context (as of 27 December 2026)

The EU AI Act implementation timeline includes:

| Date | Obligation |
|---|---|
| 2 February 2025 | Prohibited practices and AI literacy obligations apply |
| 2 August 2025 | GPAI governance and obligations apply |
| 2 August 2026 | General application of the AI Act (subject to exceptions) |
| 2 December 2027 | Certain Annex III high-risk obligations apply |
| 2 August 2028 | Certain Annex I product-related high-risk obligations apply |

The known implementation timeline includes exceptions and delayed applicability for
specific Annex III high-risk categories and Annex I product-related high-risk
categories. **All dates should be verified against the official consolidated
legislation.**

### Screening Example: Telecom Assistant

| Field | Value |
|---|---|
| `screening_identifier` | `screening_001` |
| `provider_role` | `deployer` |
| `intended_purpose` | `Incident reporting and knowledge management` |
| `sector` | `Telecommunications` |
| `deployment_context` | `Internal customer service operation` |
| `affected_persons` | `Customer service agents, telecommunications customers` |
| `decisions_about_natural_persons` | `True` |
| `human_oversight_exists` | `True` |
| `uses_general_purpose_ai` | `False` |
| `uses_prohibited_practices` | `False` |
| `transparency_obligations` | `Users must be informed they are interacting with an AI system` |
| `answers` | `{purpose: incident_reporting, affected_groups: customers, agents, decision_natural_persons: yes}` |
| `potentially_relevant_provisions` | `['Article 6', 'Article 13']` |
| `risk_or_classification_indicators` | `['high-risk', 'deployer']` |
| `unanswered_questions` | `Exact boundary of "human oversight" in RAG context` |
| `review_requirements` | `{next_review: 2027-03-01, required_actions: [update human oversight policy]}` |
| `reviewer` | `Compliance Officer` |
| `legal_reference_version` | `2024/1689` |
| `outcome` | `requires_review` |

### API Endpoints (EU AI Act Screening)

| Endpoint | Method | Description |
|---|---|---|
| `/api/v1/governance/ai-act-screenings` | `POST` | Create a new EU AI Act screening |
| `/api/v1/governance/ai-act-screenings` | `GET` | List screenings (filterable by ai_system_id, outcome) |
| `/api/v1/governance/ai-act-screenings/{screening_id}` | `GET` | Get screening by ID with tenant isolation |
| `/api/v1/governance/ai-act-screenings/{screening_id}` | `PATCH` | Update screening |

### Dashboard Integration

The governance dashboard reports screening metrics:

- **Total screenings**: Count of all AI Act screenings
- **By outcome**: Distribution across the four outcome statuses
- **Requires review**: Count of screenings needing expert attention
- **By AI system**: Which systems have been screened and which haven't
- **Unanswered questions**: Aggregate count of across all screenings

All metrics are calculated from actual records.

### Usage Notes

- Screenings are tenant-isolated; each AI system has its own screening record
- The `outcome` field is derived from the recorded facts; it is not auto-generated
- If key facts are unrecorded, the outcome will be `requires_review`
- Legal reference version should be kept current; re-screen when legislation changes
- The tool does not generate a "compliant" or "non-compliant" conclusion
- Screenings support regulatory awareness but do not replace legal review
- All outcomes are documented with reviewer and date for accountability

---
*EU AI Act screening is part of the Enterprise AI Platform AI Security &
Governance Center. The screening tool is a preliminary aid; it does not constitute
legal determination, certification, or compliance conclusion. Legislation dates
and provisions must be verified against the official consolidated AI Act.*
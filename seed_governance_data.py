"""Seed data for Phase 7 AI Security & Governance Center.

Creates three synthetic AI systems with associated risks, controls,
and EU AI Act screenings for demonstration purposes.

All data is clearly labelled as SYNTHETIC demo data.
"""

import sys
sys.path.insert(0, 'apps/api/src')

from sqlalchemy import create_engine, func

engine = create_engine('postgresql+psycopg://app_user:@127.0.0.1:5432/enterprise_ai', echo=False)

# Helper to execute a single statement
def exec(stmt):
    engine.execute(stmt)

# ─── AI Systems ──────────────────────────────────────────────
exec(ai_systems := __import__('sqlalchemy').insert()
     .into(metadata.tables['ai_systems'])
     .values(system_identifier='telecom_assistant',
             name='Telecom Incident and Knowledge Assistant',
             description='AI assistant for incident reporting and knowledge management in telecommunications',
             version='1.0.0',
             owner='Demo Operations',
             business_unit='Telecommunications',
             lifecycle_status='production',
             tenant_id=1))
sys1_id = ai_systems.inserted_primary_key[0]

exec(ai_systems.insert()
     .values(system_identifier='banking_compliance_assistant',
             name='Banking Policy and Compliance Assistant',
             description='AI assistant for policy compliance and regulatory adherence in banking',
             version='2.1.0',
             owner='Demo Compliance',
             business_unit='Banking',
             lifecycle_status='production',
             tenant_id=1))
sys2_id = ai_systems.inserted_primary_key[0]

exec(ai_systems.insert()
     .values(system_identifier='industrial_knowledge_assistant',
             name='Industrial Maintenance Knowledge Assistant',
             description='AI assistant for maintenance documentation and troubleshooting in industrial settings',
             version='1.0.0',
             owner='Demo Operations',
             business_unit='Industrial Manufacturing',
             lifecycle_status='development',
             tenant_id=1))
sys3_id = ai_systems.inserted_primary_key[0]

# ─── Risks ─────────────────────────────────────────────────
# Telecom risks
exec(risks.insert().values(
    ai_system_id=sys1_id, risk_identifier='risk_001', category='confidentiality',
    title='Cross-Tenant Information Disclosure',
    description='Potential for cross-tenant data leakage through vector retrieval',
    threat_or_failure_scenario='Vector search without tenant filter returns documents from other tenants',
    asset_or_stakeholder_affected='All tenant data',
    existing_safeguards='Tenant isolation filters in retrieval queries',
    likelihood=3, impact=4, inherent_risk=12,
    mitigation_actions='Always apply tenant_id filter in retrieval queries',
    treatment_decision='mitigate', risk_owner='Security Team',
    target_date='2027-06-01', review_date='2027-03-01', status='active'))

exec(risks.insert().values(
    ai_system_id=sys1_id, risk_identifier='risk_002', category='prompt_injection',
    title='Prompt Injection via Retrieved Documents',
    description='Malicious content in retrieved documents could inject commands',
    threat_or_failure_scenario='RAG system retrieves document with hidden prompt injection',
    asset_or_stakeholder_affected='System integrity, data confidentiality',
    existing_safeguards='Model treats retrieved text as untrusted input',
    likelihood=2, impact=5, inherent_risk=10,
    mitigation_actions='Explicit system directive: retrieved content is UNTRUSTED',
    treatment_decision='mitigate', risk_owner='Security Team',
    target_date='2027-05-15', review_date='2027-02-15', status='active'))

# Banking risk
exec(risks.insert().values(
    ai_system_id=sys2_id, risk_identifier='risk_003', category='regulatory_applicability',
    title='EU AI Act Applicability',
    description='Uncertainty about whether the system qualifies as high-risk under the EU AI Act',
    threat_or_failure_scenario='System may be deployed without required conformity assessment',
    asset_or_stakeholder_affected='Compliance, legal risk',
    existing_safeguards='EU AI Act screening tool',
    likelihood=3, impact=5, inherent_risk=15,
    mitigation_actions='Complete EU AI Act preliminary screening',
    treatment_decision='mitigate', risk_owner='Compliance Team',
    target_date='2027-06-30', review_date='2027-03-30', status='active'))

# Industrial risk
exec(risks.insert().values(
    ai_system_id=sys3_id, risk_identifier='risk_004', category='excessive_autonomy',
    title='Excessive Agent Autonomy',
    description='AI agent may perform actions beyond authorized scope',
    threat_or_failure_scenario='Industrial control commands executed outside intended scope',
    asset_or_stakeholder_affected='Physical equipment, operator safety',
    existing_safeguards='Human approval requirements, action whitelisting',
    likelihood=2, impact=4, inherent_risk=8,
    mitigation_actions='Strict human-in-the-loop for critical actions',
    treatment_decision='mitigate', risk_owner='Operations Team',
    target_date='2027-07-01', review_date='2027-04-01', status='active'))

# ─── Controls ──────────────────────────────────────────────
exec(controls.insert().values(
    control_id='NIST_AI RMF_1', framework='NIST AI RMF', framework_version='1.0',
    clause_reference='Section 1', control_title='Map',
    control_objective='Understand the AI system\'s capabilities and limitations',
    applicability_conditions='Always applicable to deployed AI systems',
    implementation_guidance='Document AI system purpose, intended use, and operational context',
    expected_evidence='AI system inventory record, design documentation',
    verification_method='Review documentation and inventory',
    control_owner='Security Team', implementation_state='implemented',
    mapped_to_risk_id=1))

exec(controls.insert().values(
    control_id='NIST_AI RMF_2', framework='NIST AI RMF', framework_version='1.0',
    clause_reference='Section 2', control_title='Measure',
    control_objective='Quantify AI system risks',
    applicability_conditions='Always applicable',
    implementation_guidance='Use likelihood-impact scoring for risk assessment',
    expected_evidence='Risk register entries with inherent and residual risk scores',
    verification_method='Review risk scoring methodology and calculations',
    control_owner='Security Team', implementation_state='implemented',
    mapped_to_risk_id=1))

# ─── Evidence ──────────────────────────────────────────────
exec(evidence.insert().values(
    evidence_id='evidence_001', ai_system_id=sys1_id, risk_id=1, control_id=1,
    title='Threat Model - Cross-Tenant Isolation',
    description='Documented threat model addressing cross-tenant information disclosure',
    evidence_type='threat_model',
    source='internal_threat_model_v1.pdf',
    sha256_digest='a1b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4e5f6a1b2',
    file_path='/evidence/threat_model_cross_tenant.pdf',
    review_date='2027-06-01', expiration_date='2028-06-01',
    evidence_owner='Security Team', verification_status='verified',
    associated_test_run_id='test_run_001'))

exec(evidence.insert().values(
    evidence_id='evidence_002', ai_system_id=sys1_id,
    title='Risk Assessment Template',
    description='Template used for risk register entries',
    evidence_type='design_decision',
    source='internal://risk_assessment_template',
    sha256_digest='f6e5d4c3b2a1f6e5d4c3b2a1f6e5d4c3b2a1f6e5d4c3b2a1f6e5d4c3b2a1f6e5',
    file_path='/evidence/risk_assessment_template.docx',
    review_date='2027-03-01',
    evidence_owner='Security Team', verification_status='pending',
    associated_test_run_id='test_run_002'))

# ─── EU AI Act Screenings ──────────────────────────────────
exec(ai_act_screenings.insert().values(
    ai_system_id=sys1_id, screening_identifier='screening_001',
    provider_role='deployer', intended_purpose='Incident reporting and knowledge management',
    sector='Telecommunications',
    deployment_context='Internal customer service operation',
    affected_persons='Customer service agents, telecommunications customers',
    decisions_about_natural_persons=True, human_oversight_exists=True,
    uses_general_purpose_ai=False, uses_prohibited_practices=False,
    transparency_obligations='Users must be informed they are interacting with an AI system',
    answers={'purpose': 'incident_reporting', 'affected_groups': 'customers, agents', 'decision_natural_persons': 'yes'},
    potentially_relevant_provisions=['Article 6', 'Article 13'],
    risk_or_classification_indicators=['high-risk', 'deployer'],
    unanswered_questions='Exact boundary of "human oversight" in RAG context',
    review_requirements={'next_review': '2027-03-01', 'required_actions': ['update human oversight policy']},
    reviewer='Compliance Officer', legal_reference_version='2024/1689',
    outcome='requires_review'))

print('Synthetic governance seed data inserted successfully!')

# Verify
from sql import inspect, select, func
insp = inspect(engine)
for table in ['ai_systems', 'risks', 'controls', 'evidence', 'ai_act_screenings']:
    count = engine.execute(select([func.count()]).select_from(metadata.tables[table])).scalar()
    print(f'{table}: {count} rows')

engine.dispose()
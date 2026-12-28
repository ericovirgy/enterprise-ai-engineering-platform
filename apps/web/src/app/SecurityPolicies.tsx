import React from 'react';

export const SecurityPolicies: React.FC = () => {
  return (
    <div className="security-policies">
      <h2>Security Policies</h2>
      <div className="policy-section">
        <h3>Deny-by-Default Policy</h3>
        <p>
          All tools are denied by default. Only pre-registered tools in the Tool Registry
          can be executed. Unknown tools are automatically rejected at the security gateway.
        </p>
      </div>

      <div className="policy-section">
        <h3>Risk Classifications</h3>
        <ul>
          <li><strong>LOW:</strong> Safe read-only operations</li>
          <li><strong>MEDIUM:</strong> Reversible internal operations requiring approval</li>
          <li><strong>HIGH:</strong> Operations requiring strong approval enforcement</li>
          <li><strong>CRITICAL:</strong> Disallowed in this phase</li>
        </ul>
      </div>

      <div className="policy-section">
        <h3>Tenant Isolation</h3>
        <p>
          All operations are scoped to the tenant context. Cross-tenant access is
          automatically denied at the security gateway.
        </p>
      </div>

      <div className="policy-section">
        <h3>Approval Requirements</h3>
        <p>
          MEDIUM risk operations require human approval before execution. LOW risk
          operations can execute immediately. The approval process is enforced by
          application logic, not by the LLM.
        </p>
      </div>

      <div className="policy-section">
        <h3>Argument Validation</h3>
        <p>
          All tool arguments are validated against the tool's input schema before
          execution. Malformed arguments are rejected at the gateway.
        </p>
      </div>
    </div>
  );
};

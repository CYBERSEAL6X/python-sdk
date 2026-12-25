# Agent Integration Guide

Use CyberSeal6x as a policy enforcement boundary for autonomous agents, model
workflows, and tool-enabled applications.

## Enforcement sequence

1. Validate input size and application-specific identity.
2. Scan the text with a server-side API key.
3. Record the scan ID and available layer metadata.
4. Apply application policy to the recommendation and risk score.
5. Permit, reject, or route for human review.
6. Before tool execution, re-authorize the action against the agent's identity
   and tool-level permissions.

## Recommended policy

| Result | Recommended action |
| --- | --- |
| `BLOCK` | Reject immediately and do not execute tools |
| `CAUTION` or an unknown recommendation | Require human approval or deny |
| `ALLOW` | Continue only under normal application authorization |
| Degraded layer | Apply the environment's fail-open or fail-closed policy |
| API error | Do not assume safety; fail according to service criticality |

## Agent-safe usage

```python
from cyberseal6x import APIError, CyberSeal


def authorize_agent_input(client: CyberSeal, text: str) -> dict:
    try:
        result = client.scan(text)
    except APIError as exc:
        return {
            "decision": "DENY",
            "scan_id": exc.scan_id,
            "reason": "SECURITY_SERVICE_ERROR",
        }

    if result.recommendation == "BLOCK":
        decision = "DENY"
        reason = "BLOCKED_BY_SECURITY_POLICY"
    elif result.recommendation != "ALLOW":
        decision = "REVIEW"
        reason = "HUMAN_REVIEW_REQUIRED"
    else:
        decision = "ALLOW"
        reason = "NO_SECURITY_BLOCK"

    return {
        "decision": decision,
        "reason": reason,
        "scan_id": result.scan_id,
        "risk_score": result.risk_score,
        "recommendation": result.recommendation,
        "layer_status": result.metadata.get("layers", {}),
    }
```

For current single-scan responses, the SDK maps the server's `blocked` field to
`BLOCK` or `ALLOW`. This example leaves handling degraded layers and other
network or validation exceptions to the calling application; it must apply its
own fail-closed policy before treating a result as authorization.

## Operational requirements

- Keep API keys outside prompts and model context.
- Log trace identifiers and scan IDs without logging secrets or unnecessary
  sensitive prompt text.
- Never retry charged POST scans solely because the network response is uncertain.
- Check usage and scan history before retrying ambiguous outcomes.
- Apply least privilege to agent tools independently from prompt security.
- Re-evaluate untrusted content after retrieval, transformation, and tool output.

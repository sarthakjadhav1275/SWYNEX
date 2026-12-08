// SWYNEX Task 1: Lead Routing Workflow - Ultracode Orchestration Script
// This script implements a comprehensive workflow for lead routing with adversarial verification

export const meta = {
  name: 'lead-routing-workflow',
  description: 'Comprehensive lead routing workflow with adversarial verification',
  phases: [
    { title: 'Analyze', detail: 'Understand the data and requirements' },
    { title: 'Design', detail: 'Create initial routing rules' },
    { title: 'Verify', detail: 'Adversarially verify the routing logic' },
    { title: 'Optimize', detail: 'Refine based on verification results' },
    { title: 'Document', detail: 'Create final documentation' }
  ]
}

// Define schemas for structured output
const ROUTING_RULES_SCHEMA = {
  type: 'object',
  properties: {
    routing_classes: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          segment: { type: 'string' },
          owner: { type: 'string' },
          responsibilities: { type: 'string' }
        },
        required: ['segment', 'owner', 'responsibilities']
      }
    },
    routing_states: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          status: { type: 'string' },
          attempt: { type: 'number' },
          state: { type: 'string' },
          action: { type: 'string' },
          owner_action: { type: 'string' }
        },
        required: ['status', 'attempt', 'state', 'action', 'owner_action']
      }
    },
    validation_rules: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          field: { type: 'string' },
          rule: { type: 'string' },
          error_message: { type: 'string' }
        },
        required: ['field', 'rule', 'error_message']
      }
    }
  },
  required: ['routing_classes', 'routing_states', 'validation_rules']
}

const VERIFICATION_SCHEMA = {
  type: 'object',
  properties: {
    is_correct: { type: 'boolean' },
    issues: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          issue: { type: 'string' },
          severity: { type: 'string', enum: ['low', 'medium', 'high'] },
          suggested_fix: { type: 'string' }
        },
        required: ['issue', 'severity', 'suggested_fix']
      }
    }
  },
  required: ['is_correct', 'issues']
}

// Main workflow function
async function main() {
  // Phase 1: Analyze
  phase('Analyze')

  // Understand the data and requirements
  const analysis = await agent(
    'Analyze the practice-data.csv and data-dictionary.csv to understand the data structure and requirements for lead routing',
    {
      label: 'Data Analysis',
      schema: {
        type: 'object',
        properties: {
          segments: { type: 'array', items: { type: 'string' } },
          statuses: { type: 'array', items: { type: 'string' } },
          attempts: { type: 'array', items: { type: 'number' } },
          key_fields: { type: 'array', items: { type: 'string' } },
          requirements: { type: 'array', items: { type: 'string' } }
        },
        required: ['segments', 'statuses', 'attempts', 'key_fields', 'requirements']
      }
    }
  )

  // Phase 2: Design
  phase('Design')

  // Create initial routing rules
  const initialRules = await agent(
    `Based on the analysis, create comprehensive routing rules for lead routing.
    Segments: ${JSON.stringify(analysis.segments)}
    Statuses: ${JSON.stringify(analysis.statuses)}
    Attempts: ${JSON.stringify(analysis.attempts)}
    Key fields: ${JSON.stringify(analysis.key_fields)}
    Requirements: ${JSON.stringify(analysis.requirements)}`,
    {
      label: 'Initial Rules Design',
      schema: ROUTING_RULES_SCHEMA
    }
  )

  // Phase 3: Verify
  phase('Verify')

  // Adversarial verification with multiple reviewers
  const verification = await parallel(
    Array.from({ length: 3 }, (_, i) => () =>
      agent(
        `Act as a critical reviewer. Verify the following routing rules for completeness, correctness, and adherence to requirements.
        Rules: ${JSON.stringify(initialRules)}
        Analysis: ${JSON.stringify(analysis)}
        Focus on potential issues, edge cases, and missing coverage.`,
        {
          label: `Verification ${i + 1}`,
          schema: VERIFICATION_SCHEMA
        }
      )
    )
  )

  // Synthesize verification results
  const verifiedRules = await agent(
    `Synthesize the verification results and refine the routing rules.
    Initial rules: ${JSON.stringify(initialRules)}
    Verification results: ${JSON.stringify(verification.filter(Boolean))}`,
    {
      label: 'Rules Synthesis',
      schema: ROUTING_RULES_SCHEMA
    }
  )

  // Phase 4: Optimize
  phase('Optimize')

  // Multi-modal optimization
  const optimization = await parallel([
    () => agent(
      `Optimize the routing rules for performance and clarity.
      Current rules: ${JSON.stringify(verifiedRules)}`,
      { label: 'Performance Optimization' }
    ),
    () => agent(
      `Ensure the routing rules cover all edge cases and requirements.
      Current rules: ${JSON.stringify(verifiedRules)}
      Analysis: ${JSON.stringify(analysis)}`,
      { label: 'Completeness Check' }
    ),
    () => agent(
      `Review the routing rules for consistency and logical flow.
      Current rules: ${JSON.stringify(verifiedRules)}`,
      { label: 'Consistency Review' }
    )
  ])

  // Final optimization
  const optimizedRules = await agent(
    `Combine the optimization results and finalize the routing rules.
    Verified rules: ${JSON.stringify(verifiedRules)}
    Optimization results: ${JSON.stringify(optimization.filter(Boolean))}`,
    {
      label: 'Final Optimization',
      schema: ROUTING_RULES_SCHEMA
    }
  )

  // Phase 5: Document
  phase('Document')

  // Create final documentation
  const documentation = await agent(
    `Create comprehensive documentation for the lead routing workflow.
    Routing rules: ${JSON.stringify(optimizedRules)}
    Analysis: ${JSON.stringify(analysis)}
    Verification results: ${JSON.stringify(verification.filter(Boolean))}`,
    {
      label: 'Documentation Creation',
      schema: {
        type: 'object',
        properties: {
          workflow_map: { type: 'string' },
          routing_classes: { type: 'string' },
          routing_states: { type: 'string' },
          validation_rules: { type: 'string' },
          implementation_notes: { type: 'string' }
        },
        required: ['workflow_map', 'routing_classes', 'routing_states', 'validation_rules', 'implementation_notes']
      }
    }
  )

  return documentation
}

// Run the workflow
await main()
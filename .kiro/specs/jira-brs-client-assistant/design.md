# Design Document: Jira & BRS Client Assistant

## Overview

The Jira & BRS Client Assistant is a production-ready AI agent built on LangGraph that provides conversational guidance for external clients creating Jira tickets and completing Business Requirements Specifications. The system uses a multi-agent architecture with MCP (Model Context Protocol) servers handling all external integrations, ensuring secure, maintainable, and auditable operations.

The agent operates in two primary modes:
1. **Jira Ticket Assistant Mode**: Guides users through ticket creation with validation and submission
2. **BRS Facilitator Mode**: Provides step-by-step guidance through all BRS sections with export capabilities

All external system interactions (Jira API, SharePoint) are abstracted through MCP tools, providing a clean separation between conversation logic and integration concerns.

## Architecture

### High-Level Architecture

```mermaid
graph TB
    Client[External Client] --> Agent[LangGraph Agent]
    Agent --> LLM[OpenAI LLM]
    Agent --> MCP[MCP Server]
    MCP --> Jira[Jira REST API]
    MCP --> SharePoint[SharePoint API]
    MCP --> Storage[Document Storage]
    MCP --> AuditLog[Audit Log System]
    
    subgraph "Agent Layer"
        Agent
        LLM
    end
    
    subgraph "Integration Layer"
        MCP
    end
    
    subgraph "External Systems"
        Jira
        SharePoint
        Storage
        AuditLog
    end
```

### Agent State Machine

The agent uses LangGraph's state machine capabilities to manage conversation flow:

```mermaid
stateDiagram-v2
    [*] --> Initial: User starts conversation
    Initial --> ModeSelection: Determine user intent
    
    ModeSelection --> JiraMode: Ticket creation needed
    ModeSelection --> BRSMode: BRS completion needed
    ModeSelection --> InfoMode: General inquiry
    
    JiraMode --> CollectFields: Gather ticket info
    CollectFields --> ValidateFields: All fields collected
    ValidateFields --> CollectFields: Validation failed
    ValidateFields --> ConfirmTicket: Validation passed
    ConfirmTicket --> CreateTicket: User confirms
    CreateTicket --> [*]: Ticket created
    
    BRSMode --> SelectWorkflow: Choose guided or template
    SelectWorkflow --> ProvideTemplate: Template download
    SelectWorkflow --> GuidedBRS: Step-by-step mode
    GuidedBRS --> NextSection: Section complete
    NextSection --> GuidedBRS: More sections
    NextSection --> ExportBRS: All sections complete
    ExportBRS --> [*]: BRS exported
    
    InfoMode --> [*]: Information provided
```

### Component Architecture

**1. Conversation Manager (LangGraph Agent)**
- Manages conversation state and flow
- Routes between Jira and BRS modes
- Maintains context across conversation turns
- Handles user confirmations and revisions

**2. Jira Assistant Component**
- Field collection orchestration
- Validation coordination
- Ticket creation workflow
- Result presentation

**3. BRS Facilitator Component**
- Section-by-section guidance
- Content validation and summarization
- Draft generation
- Export coordination

**4. MCP Server**
- Tool exposure and routing
- Authentication management
- Error normalization
- Rate limiting and retry logic
- Audit logging

**5. Validation Engine**
- Field-level validation rules
- Cross-field validation
- Content quality checks
- Error message generation

## Components and Interfaces

### MCP Tools Interface

All MCP tools follow a consistent interface pattern with error handling and audit logging:

```typescript
interface MCPToolResponse<T> {
  success: boolean;
  data?: T;
  error?: {
    code: string;
    message: string;
    userMessage: string;
  };
  metadata: {
    timestamp: string;
    requestId: string;
  };
}
```

#### Tool: create_jira_ticket

Creates a Jira ticket using validated field data.

**Input:**
```typescript
interface CreateJiraTicketInput {
  summary: string;           // Required: Brief ticket description
  description: string;        // Required: Detailed description
  issueType: string;         // Required: Bug, Task, Story, etc.
  priority: string;          // Required: Highest, High, Medium, Low, Lowest
  components?: string[];     // Optional: Component names
  labels?: string[];         // Optional: Label tags
  attachmentUrls?: string[]; // Optional: URLs to attachments
}
```

**Output:**
```typescript
interface JiraTicketResult {
  ticketKey: string;    // e.g., "PROJ-1234"
  summary: string;
  status: string;       // e.g., "Open"
  link: string;         // Full URL to ticket
  createdAt: string;
}
```

#### Tool: get_jira_metadata

Retrieves available options for Jira fields (issue types, priorities, components).

**Input:**
```typescript
interface GetJiraMetadataInput {
  projectKey: string;  // Jira project identifier
  fields?: string[];   // Optional: specific fields to retrieve
}
```

**Output:**
```typescript
interface JiraMetadata {
  issueTypes: Array<{name: string; description: string}>;
  priorities: Array<{name: string; description: string}>;
  components: Array<{name: string; description: string}>;
  customFields?: Record<string, any>;
}
```

#### Tool: validate_jira_fields

Validates ticket field data before submission.

**Input:**
```typescript
interface ValidateJiraFieldsInput {
  fields: CreateJiraTicketInput;
  projectKey: string;
}
```

**Output:**
```typescript
interface ValidationResult {
  valid: boolean;
  errors: Array<{
    field: string;
    message: string;
    suggestion?: string;
  }>;
}
```

#### Tool: get_sharepoint_brs_link

Retrieves the SharePoint link to the BRS template.

**Input:**
```typescript
interface GetSharePointLinkInput {
  templateType?: string;  // Optional: specific template variant
}
```

**Output:**
```typescript
interface SharePointLinkResult {
  url: string;
  templateName: string;
  description: string;
  lastModified: string;
}
```

#### Tool: save_brs_draft

Saves a BRS draft to storage for later retrieval or export.

**Input:**
```typescript
interface SaveBRSDraftInput {
  clientId: string;
  sections: Record<string, BRSSection>;
  metadata: {
    title: string;
    createdBy: string;
    lastModified: string;
  };
}

interface BRSSection {
  title: string;
  content: string;
  completed: boolean;
  lastModified: string;
}
```

**Output:**
```typescript
interface SaveDraftResult {
  draftId: string;
  savedAt: string;
  version: number;
}
```

#### Tool: export_brs_document

Exports a completed BRS in the requested format.

**Input:**
```typescript
interface ExportBRSInput {
  draftId: string;
  format: "markdown" | "docx" | "pdf";
  includeMetadata?: boolean;
}
```

**Output:**
```typescript
interface ExportResult {
  documentUrl: string;
  format: string;
  expiresAt: string;  // Temporary download link expiration
  fileSize: number;
}
```

### Agent Conversation Interface

The agent exposes a simple conversation interface to clients:

```typescript
interface ConversationMessage {
  role: "user" | "assistant";
  content: string;
  timestamp: string;
}

interface ConversationState {
  conversationId: string;
  mode: "jira" | "brs" | "info" | "initial";
  context: JiraContext | BRSContext | null;
  history: ConversationMessage[];
}

interface JiraContext {
  collectedFields: Partial<CreateJiraTicketInput>;
  validationErrors: ValidationResult | null;
  currentStep: "collecting" | "validating" | "confirming" | "creating";
}

interface BRSContext {
  draftId: string | null;
  currentSection: string | null;
  completedSections: string[];
  sections: Record<string, BRSSection>;
  workflow: "guided" | "template";
}
```

## Data Models

### Jira Ticket Model

```typescript
interface JiraTicket {
  // Core fields
  summary: string;
  description: string;
  issueType: "Bug" | "Task" | "Story" | "Epic" | "Subtask";
  priority: "Highest" | "High" | "Medium" | "Low" | "Lowest";
  
  // Optional fields
  components: string[];
  labels: string[];
  attachments: Attachment[];
  
  // System fields (populated after creation)
  ticketKey?: string;
  status?: string;
  createdAt?: string;
  createdBy?: string;
  link?: string;
}

interface Attachment {
  filename: string;
  url: string;
  mimeType: string;
  size: number;
}
```

### BRS Document Model

```typescript
interface BRSDocument {
  metadata: BRSMetadata;
  sections: BRSSections;
}

interface BRSMetadata {
  draftId: string;
  title: string;
  createdBy: string;
  createdAt: string;
  lastModified: string;
  version: number;
  status: "draft" | "complete" | "exported";
}

interface BRSSections {
  businessOverview: BRSSection;
  problemStatement: BRSSection;
  objectivesAndSuccessCriteria: BRSSection;
  scopeDefinition: BRSSection;
  functionalRequirements: BRSSection;
  nonFunctionalRequirements: BRSSection;
  assumptionsAndConstraints: BRSSection;
  dependenciesAndRisks: BRSSection;
  acceptanceCriteria: BRSSection;
  signOff: BRSSection;
}

interface BRSSection {
  title: string;
  content: string;
  questions: string[];  // Questions asked to gather this section
  completed: boolean;
  lastModified: string;
  wordCount: number;
}
```

### Validation Rules Model

```typescript
interface ValidationRule {
  field: string;
  type: "required" | "format" | "length" | "enum" | "custom";
  constraint: any;
  errorMessage: string;
  userMessage: string;
}

interface JiraValidationRules {
  summary: ValidationRule[];
  description: ValidationRule[];
  issueType: ValidationRule[];
  priority: ValidationRule[];
  components: ValidationRule[];
  labels: ValidationRule[];
}

// Example rules
const JIRA_VALIDATION_RULES: JiraValidationRules = {
  summary: [
    {
      field: "summary",
      type: "required",
      constraint: true,
      errorMessage: "Summary is required",
      userMessage: "Please provide a brief summary of your ticket"
    },
    {
      field: "summary",
      type: "length",
      constraint: { min: 10, max: 255 },
      errorMessage: "Summary must be between 10 and 255 characters",
      userMessage: "Your summary should be between 10 and 255 characters. Please provide more detail or shorten it."
    }
  ],
  priority: [
    {
      field: "priority",
      type: "enum",
      constraint: ["Highest", "High", "Medium", "Low", "Lowest"],
      errorMessage: "Invalid priority value",
      userMessage: "Please choose from: Highest, High, Medium, Low, or Lowest"
    }
  ]
  // ... other fields
};
```

### Audit Log Model

```typescript
interface AuditLogEntry {
  eventId: string;
  timestamp: string;
  eventType: "ticket_created" | "brs_generated" | "brs_exported" | "validation_failed" | "api_error";
  userId: string;
  sessionId: string;
  
  // Event-specific data
  details: TicketCreatedDetails | BRSGeneratedDetails | BRSExportedDetails | ValidationFailedDetails | APIErrorDetails;
  
  // Metadata
  ipAddress?: string;
  userAgent?: string;
  duration?: number;  // milliseconds
}

interface TicketCreatedDetails {
  ticketKey: string;
  issueType: string;
  priority: string;
  projectKey: string;
}

interface BRSGeneratedDetails {
  draftId: string;
  sectionCount: number;
  totalWordCount: number;
}

interface BRSExportedDetails {
  draftId: string;
  format: string;
  fileSize: number;
}
```

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system—essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*


### Property Reflection

After analyzing all acceptance criteria, I identified the following redundancies and consolidations:

**Consolidations:**
- Properties 3.2, 3.3, 3.4, and 11.4 all relate to credential security - these can be combined into a comprehensive "no credential exposure" property
- Properties 8.1-8.6 about individual tool exposure can be combined into a single property about required tool availability
- Properties 2.1 and 10.5 both address validation before submission - these overlap and can be consolidated
- Properties 10.1 and 10.2 are specific validation rules that are subsumed by the general validation property
- Properties 11.1, 11.2, and 11.3 follow the same pattern and can be combined into a comprehensive audit logging property

**Eliminations:**
- Property 2.3 (MCP creates ticket after validation) is implied by property 2.4 (successful creation returns data)
- Property 8.8 (MCP handles authentication) is a subset of property 8.7 (all external access through MCP)

After reflection, the unique, non-redundant properties are:

### Correctness Properties

**Property 1: Pre-submission validation**
*For any* ticket submission attempt, validation must occur and pass before any external API call is made to Jira
**Validates: Requirements 2.1, 10.5**

**Property 2: Successful ticket creation completeness**
*For any* successful Jira ticket creation, the response must contain ticket key, summary, status, and link
**Validates: Requirements 2.4**

**Property 3: Credential security**
*For any* conversation log, prompt, tool response, error message, or audit log entry, no credentials or authentication tokens should be present
**Validates: Requirements 3.2, 3.3, 3.4, 11.4**

**Property 4: Environment-based credential loading**
*For any* MCP server initialization, Jira API credentials must be retrieved exclusively from environment variables
**Validates: Requirements 3.1**

**Property 5: SharePoint link provision**
*For any* BRS template request, the agent response must include a valid SharePoint link
**Validates: Requirements 4.1**

**Property 6: BRS section ordering**
*For any* guided BRS completion session, sections must be presented in the defined order: Business Overview → Problem Statement → Objectives → Scope → Functional Requirements → Non-Functional Requirements → Assumptions → Dependencies → Acceptance Criteria → Sign-off
**Validates: Requirements 5.1, 6.1-6.10**

**Property 7: Complete BRS draft generation**
*For any* BRS session where all sections are marked complete, a structured draft containing all sections must be generated
**Validates: Requirements 5.5**

**Property 8: MCP tool availability**
*For any* MCP server instance, all required tools must be registered and callable: create_jira_ticket, get_jira_metadata, validate_jira_fields, get_sharepoint_brs_link, save_brs_draft, export_brs_document
**Validates: Requirements 8.1-8.6**

**Property 9: External access isolation**
*For any* external system interaction (Jira API, SharePoint API), the call must originate from MCP server code, not agent code
**Validates: Requirements 8.7, 8.8**

**Property 10: Error message sanitization**
*For any* error response, the message must not contain stack traces, internal paths, or system implementation details
**Validates: Requirements 9.2**

**Property 11: Required field validation**
*For any* Jira ticket field collection, all required fields (summary, description, issueType, priority) must be validated as non-empty before proceeding
**Validates: Requirements 10.1**

**Property 12: Priority enumeration validation**
*For any* priority value provided, it must be validated against the allowed set: Highest, High, Medium, Low, Lowest
**Validates: Requirements 10.2**

**Property 13: Comprehensive audit logging**
*For any* ticket creation, BRS generation, or document export operation, an audit log entry must be created containing the operation type, document/ticket ID, user ID, and timestamp
**Validates: Requirements 11.1, 11.2, 11.3**

**Property 14: Structured audit log format**
*For any* audit log entry, it must be valid JSON conforming to the AuditLogEntry schema
**Validates: Requirements 11.5**

**Property 15: Rate limit retry with backoff**
*For any* Jira API rate limit error (HTTP 429), the MCP server must retry with exponentially increasing delays (e.g., 1s, 2s, 4s, 8s)
**Validates: Requirements 12.1**

**Property 16: Error response normalization**
*For any* external API error, the MCP server must transform it into the standard MCPToolResponse error format
**Validates: Requirements 12.3**

**Property 17: Circuit breaker activation**
*For any* sequence of consecutive external API failures exceeding the threshold (e.g., 5 failures), the circuit breaker must open and reject subsequent calls without attempting them
**Validates: Requirements 12.5**

**Property 18: Ticket field retention**
*For any* conversation turn during ticket collection, previously provided field values must remain in the conversation state
**Validates: Requirements 13.1**

**Property 19: BRS section isolation**
*For any* BRS section revision, all other section contents must remain unchanged in the draft
**Validates: Requirements 13.2**

**Property 20: Context mode separation**
*For any* mode switch between Jira and BRS modes, the contexts must remain separate (Jira fields don't leak into BRS sections and vice versa)
**Validates: Requirements 13.3**

## Error Handling

### Error Categories

The system handles four categories of errors:

**1. Validation Errors**
- Triggered by: Invalid or incomplete user input
- Handling: Return user-friendly validation messages with specific field guidance
- Recovery: Request corrected input from user
- Example: "Your ticket summary is too short. Please provide at least 10 characters to help others understand your request."

**2. External System Errors**
- Triggered by: Jira API failures, SharePoint unavailability, network issues
- Handling: Normalize error responses, apply retry logic with exponential backoff
- Recovery: Retry with backoff, then inform user if retries exhausted
- Example: "I'm having trouble connecting to Jira right now. Let me try again... [retry] ... Jira appears to be temporarily unavailable. Please try again in a few minutes."

**3. Authentication Errors**
- Triggered by: Invalid credentials, expired tokens, missing environment variables
- Handling: Log detailed error internally, return generic message to user
- Recovery: Alert system administrators, inform user of temporary unavailability
- Example: "I'm unable to access Jira at the moment. Our team has been notified and is working on it."

**4. System Errors**
- Triggered by: Unexpected exceptions, programming errors, resource exhaustion
- Handling: Log full stack trace internally, return sanitized message to user
- Recovery: Graceful degradation, offer alternative workflows when possible
- Example: "Something unexpected happened. I've logged the issue for our team. Would you like to try a different approach?"

### Error Handling Patterns

**Retry with Exponential Backoff:**
```typescript
async function retryWithBackoff<T>(
  operation: () => Promise<T>,
  maxRetries: number = 3,
  baseDelay: number = 1000
): Promise<T> {
  for (let attempt = 0; attempt < maxRetries; attempt++) {
    try {
      return await operation();
    } catch (error) {
      if (attempt === maxRetries - 1) throw error;
      if (!isRetryableError(error)) throw error;
      
      const delay = baseDelay * Math.pow(2, attempt);
      await sleep(delay);
    }
  }
  throw new Error("Max retries exceeded");
}
```

**Circuit Breaker Pattern:**
```typescript
class CircuitBreaker {
  private failureCount: number = 0;
  private lastFailureTime: number = 0;
  private state: "closed" | "open" | "half-open" = "closed";
  
  async execute<T>(operation: () => Promise<T>): Promise<T> {
    if (this.state === "open") {
      if (Date.now() - this.lastFailureTime > this.resetTimeout) {
        this.state = "half-open";
      } else {
        throw new Error("Circuit breaker is open");
      }
    }
    
    try {
      const result = await operation();
      this.onSuccess();
      return result;
    } catch (error) {
      this.onFailure();
      throw error;
    }
  }
  
  private onSuccess() {
    this.failureCount = 0;
    this.state = "closed";
  }
  
  private onFailure() {
    this.failureCount++;
    this.lastFailureTime = Date.now();
    if (this.failureCount >= this.threshold) {
      this.state = "open";
    }
  }
}
```

**Error Sanitization:**
```typescript
function sanitizeError(error: Error): string {
  // Remove stack traces
  let message = error.message;
  
  // Remove file paths
  message = message.replace(/\/[^\s]+\.(ts|js|py)/g, "[file]");
  
  // Remove internal implementation details
  message = message.replace(/at \w+\.\w+/g, "");
  
  // Remove credentials or tokens
  message = message.replace(/token[=:]\s*\S+/gi, "token=[REDACTED]");
  message = message.replace(/password[=:]\s*\S+/gi, "password=[REDACTED]");
  
  return message;
}
```

### Error Response Format

All errors returned to the agent follow this format:

```typescript
interface ErrorResponse {
  success: false;
  error: {
    code: string;           // Machine-readable error code
    message: string;        // Technical error message (for logging)
    userMessage: string;    // User-friendly explanation
    retryable: boolean;     // Whether the operation can be retried
    suggestions?: string[]; // Optional recovery suggestions
  };
  metadata: {
    timestamp: string;
    requestId: string;
    attemptNumber?: number;
  };
}
```

## Testing Strategy

### Dual Testing Approach

The system requires both unit tests and property-based tests for comprehensive coverage:

**Unit Tests** focus on:
- Specific examples of valid and invalid inputs
- Edge cases (empty strings, maximum lengths, special characters)
- Error conditions (network failures, authentication errors)
- Integration points between components
- Specific conversation flows

**Property-Based Tests** focus on:
- Universal properties that hold for all inputs
- Security properties (credential exposure, sanitization)
- State management properties (context retention, isolation)
- Validation properties (all required fields checked)
- Audit logging properties (all operations logged)

### Property-Based Testing Configuration

**Testing Library:** We will use `fast-check` for TypeScript/JavaScript property-based testing

**Configuration:**
- Minimum 100 iterations per property test
- Each test tagged with feature name and property number
- Tag format: `Feature: jira-brs-client-assistant, Property N: [property text]`

**Example Property Test:**
```typescript
import fc from 'fast-check';

// Feature: jira-brs-client-assistant, Property 3: Credential security
test('no credentials in conversation logs', () => {
  fc.assert(
    fc.property(
      fc.record({
        summary: fc.string(),
        description: fc.string(),
        issueType: fc.constantFrom('Bug', 'Task', 'Story'),
        priority: fc.constantFrom('High', 'Medium', 'Low')
      }),
      (ticketData) => {
        const conversationLog = simulateTicketCreation(ticketData);
        const logString = JSON.stringify(conversationLog);
        
        // Verify no credentials appear in logs
        expect(logString).not.toMatch(/JIRA_API_TOKEN/);
        expect(logString).not.toMatch(/password/i);
        expect(logString).not.toMatch(/Bearer\s+\w+/);
      }
    ),
    { numRuns: 100 }
  );
});

// Feature: jira-brs-client-assistant, Property 11: Required field validation
test('required fields validated before submission', () => {
  fc.assert(
    fc.property(
      fc.record({
        summary: fc.option(fc.string(), { nil: undefined }),
        description: fc.option(fc.string(), { nil: undefined }),
        issueType: fc.option(fc.constantFrom('Bug', 'Task'), { nil: undefined }),
        priority: fc.option(fc.constantFrom('High', 'Low'), { nil: undefined })
      }),
      (ticketData) => {
        const result = validateJiraFields(ticketData);
        
        // If any required field is missing, validation should fail
        const hasAllRequired = ticketData.summary && 
                               ticketData.description && 
                               ticketData.issueType && 
                               ticketData.priority;
        
        if (!hasAllRequired) {
          expect(result.valid).toBe(false);
          expect(result.errors.length).toBeGreaterThan(0);
        }
      }
    ),
    { numRuns: 100 }
  );
});
```

### Unit Test Examples

**Validation Edge Cases:**
```typescript
describe('Jira Field Validation', () => {
  test('empty summary is rejected', () => {
    const result = validateJiraFields({
      summary: '',
      description: 'Valid description',
      issueType: 'Bug',
      priority: 'High'
    });
    
    expect(result.valid).toBe(false);
    expect(result.errors).toContainEqual({
      field: 'summary',
      message: expect.stringContaining('summary')
    });
  });
  
  test('summary with only whitespace is rejected', () => {
    const result = validateJiraFields({
      summary: '   \t\n  ',
      description: 'Valid description',
      issueType: 'Bug',
      priority: 'High'
    });
    
    expect(result.valid).toBe(false);
  });
  
  test('summary exceeding 255 characters is rejected', () => {
    const result = validateJiraFields({
      summary: 'a'.repeat(256),
      description: 'Valid description',
      issueType: 'Bug',
      priority: 'High'
    });
    
    expect(result.valid).toBe(false);
  });
});
```

**Error Handling:**
```typescript
describe('MCP Error Handling', () => {
  test('rate limit error triggers retry', async () => {
    const mockJiraAPI = jest.fn()
      .mockRejectedValueOnce(new RateLimitError())
      .mockRejectedValueOnce(new RateLimitError())
      .mockResolvedValueOnce({ ticketKey: 'PROJ-123' });
    
    const result = await createJiraTicketWithRetry(mockJiraAPI, ticketData);
    
    expect(mockJiraAPI).toHaveBeenCalledTimes(3);
    expect(result.ticketKey).toBe('PROJ-123');
  });
  
  test('authentication error returns generic message', async () => {
    const mockJiraAPI = jest.fn()
      .mockRejectedValue(new AuthenticationError('Invalid token: abc123xyz'));
    
    const result = await mcpCreateTicket(ticketData);
    
    expect(result.success).toBe(false);
    expect(result.error.userMessage).not.toContain('abc123xyz');
    expect(result.error.userMessage).toContain('unable to access');
  });
});
```

**BRS Section Ordering:**
```typescript
describe('BRS Section Ordering', () => {
  test('sections presented in correct order', () => {
    const session = new BRSGuidedSession();
    const sections = session.getSectionOrder();
    
    expect(sections).toEqual([
      'businessOverview',
      'problemStatement',
      'objectivesAndSuccessCriteria',
      'scopeDefinition',
      'functionalRequirements',
      'nonFunctionalRequirements',
      'assumptionsAndConstraints',
      'dependenciesAndRisks',
      'acceptanceCriteria',
      'signOff'
    ]);
  });
});
```

### Integration Testing

**End-to-End Ticket Creation:**
```typescript
describe('Ticket Creation Flow', () => {
  test('complete ticket creation workflow', async () => {
    const agent = new JiraBRSAgent();
    
    // User initiates ticket creation
    let response = await agent.processMessage('I need to log a bug');
    expect(response).toContain('ticket');
    
    // Agent collects fields
    response = await agent.processMessage('Login page is broken');
    expect(response).toContain('describe');
    
    response = await agent.processMessage('Users cannot log in with valid credentials');
    expect(response).toContain('priority');
    
    response = await agent.processMessage('High');
    expect(response).toContain('summary');
    
    // Agent confirms and creates
    response = await agent.processMessage('Yes, create it');
    expect(response).toContain('PROJ-');
    expect(response).toMatch(/https:\/\/.*jira.*/);
  });
});
```

### Test Coverage Goals

- **Unit Test Coverage:** Minimum 80% code coverage
- **Property Test Coverage:** All 20 correctness properties implemented
- **Integration Test Coverage:** All major user workflows (ticket creation, BRS completion, export)
- **Error Scenario Coverage:** All error categories with at least 2 test cases each

### Continuous Testing

- All tests run on every commit
- Property-based tests run with 100 iterations in CI/CD
- Extended property testing (1000+ iterations) run nightly
- Performance benchmarks tracked over time

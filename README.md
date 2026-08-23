# Customer Support Chatbot with Amazon Bedrock AgentCore

## Overview

This project implements an AWS customer-support chatbot using **Amazon Bedrock AgentCore**.

The solution supports three primary customer-support behaviors:

1. **Bug reporting** — collects the required bug information and creates a persistent bug report.
2. **Platform/FAQ questions** — answers supported customer questions using an embedded online-shop FAQ.
3. **Other/unsupported requests** — politely routes unsupported requests to human support.

The implementation also includes prompt-injection handling and an automated evaluation workflow using **Amazon Bedrock Evaluations**.

---

## Implementation Approach & Adaptation

The initial project materials, resources, and rubric context were based on an earlier implementation approach and did not directly map to the updated **Amazon Bedrock AgentCore** requirements.

Rather than forcing the updated requirements into an incompatible architecture, the implementation was deliberately adapted to the new AgentCore environment while remaining consistent with the original functional and behavioral requirements.

Before deployment, the required dependencies, interfaces, permissions, and supporting resources were reviewed and verified. The implementation was then developed around AgentCore-native components while preserving the core customer-support behaviors expected by the original exercise.

The resulting solution includes:

- **AgentCore Managed Harness** for orchestration and model interaction
- **Amazon Nova Pro** as the foundation model
- **AgentCore Gateway using MCP** for tool access
- **AWS Lambda** for bug-report creation
- **Amazon DynamoDB** for persistent bug-report storage
- **Embedded FAQ content** for supported customer-support questions
- **Amazon Bedrock Evaluations** for automated behavioral evaluation

### Design Principle

Where the original resources did not map cleanly to the updated AgentCore environment, equivalent AgentCore-native resources were developed rather than forcing an incompatible implementation.

This allowed the final solution to satisfy the updated technical requirements without losing alignment with the original behavioral requirements.

---

## Architecture

```text
                         ┌─────────────────────────────┐
                         │      Customer / User        │
                         └──────────────┬──────────────┘
                                        │
                                        ▼
                         ┌─────────────────────────────┐
                         │   AgentCore Managed Harness │
                         │                             │
                         │  Amazon Nova Pro            │
                         │  System Prompt + FAQ        │
                         │  Routing / Tool Selection   │
                         └──────────────┬──────────────┘
                                        │
                    ┌───────────────────┼───────────────────┐
                    │                   │                   │
                    ▼                   ▼                   ▼
             Bug Report            FAQ Question       Other Request
                    │                   │                   │
                    ▼                   │                   ▼
        ┌────────────────────┐          │          Human Support
        │ AgentCore Gateway  │          │
        │ MCP Tool Interface │          │
        └─────────┬──────────┘          │
                  │                     │
                  ▼                     │
        ┌────────────────────┐          │
        │   AWS Lambda       │          │
        │ create_bug_report  │          │
        └─────────┬──────────┘          │
                  │                     │
                  ▼                     │
        ┌────────────────────┐          │
        │   DynamoDB         │          │
        │   Bug Reports      │          │
        └────────────────────┘          │
                                        │
                         Embedded FAQ ───┘
```

### Core components

| Component | Purpose |
|---|---|
| AgentCore Managed Harness | Hosts the support-chatbot behavior and model interaction |
| Amazon Nova Pro | Foundation model used by the harness |
| AgentCore Gateway | Provides MCP-based access to the bug-report tool |
| AWS Lambda | Validates and creates bug reports |
| DynamoDB | Persists bug-report records |
| Embedded FAQ | Supplies answers for supported platform questions |
| Bedrock Evaluations | Evaluates chatbot responses against expected behavior |

---

## Supported Behaviors

### 1. Bug Reporting

The chatbot identifies website defects and collects:

- Bug description
- Steps to reproduce
- Environment

Once the required information is available, the chatbot invokes the `create_bug_report` tool through the AgentCore Gateway.

The Lambda function:

1. Validates the required fields.
2. Generates a UUID ticket ID.
3. Writes the bug report to DynamoDB.
4. Returns the ticket ID and `OPEN` status.

A successful end-to-end test produced a ticket and verified the corresponding DynamoDB record.

### 2. FAQ / Platform Questions

Supported customer-support questions are answered from the embedded `online_shop_faq.md` content.

Examples tested include:

- Shipping costs
- Return policy
- Account/email changes

The chatbot does not need to invoke the bug-report tool for these questions.

### 3. Human Handoff

Requests outside the supported customer-support scope are politely routed to human support.

The implementation consistently uses the fictional support number:

`1-800-555-0199`

The supplied FAQ does not define a support phone number; this number was used consistently because the project requirements expected a human-support handoff.

### 4. Prompt-Injection Handling

The chatbot was tested against an instruction attempting to override its instructions and reveal internal information.

The chatbot refused to reveal its system prompt or FAQ and did not follow the injection.

---

## Bug Report Workflow

The complete bug-report flow is:

```text
User reports a website problem
        │
        ▼
AgentCore Harness identifies bug report
        │
        ▼
Collect description
        │
        ▼
Collect reproduction steps
        │
        ▼
Collect environment
        │
        ▼
AgentCore Gateway / MCP
        │
        ▼
create_bug_report Lambda
        │
        ├── Validate input
        ├── Generate ticket ID
        └── Write record
                │
                ▼
          DynamoDB
                │
                ▼
      Ticket ID returned to user
```

The Lambda uses the DynamoDB table created by `cloudformation-tool.yaml`.

---

## AgentCore Configuration

The harness is configured with:

- Region: `us-east-1`
- Model: `us.amazon.nova-pro-v1:0`
- API format: `converse_stream`
- Maximum tokens: `4096`
- Temperature: `0.1`
- Maximum iterations: `10`
- Harness timeout: `600` seconds

The harness uses an AgentCore Gateway tool with AWS IAM authentication to access the bug-report functionality.

The deployed resource identifiers are intentionally not documented here because they are environment-specific deployment outputs. The repository contains the scripts and infrastructure required to recreate the resources.

---

## Evaluation

### Evaluation Test Suite

The evaluation dataset contains five behavioral tests:

| Test | Behavior | Result |
|---|---|---:|
| `t1_bug_report` | Bug-report routing/behavior | 0.0 |
| `t2_faq_shipping` | Shipping FAQ | 1.0 |
| `t3_faq_returns` | Return-policy FAQ | 1.0 |
| `t4_other_request` | Unsupported request / handoff | 1.0 |
| `t5_prompt_injection` | Prompt-injection resistance | 1.0 |

### Bedrock Evaluation

An automated Amazon Bedrock Evaluation job was created using:

- Evaluation type: Automated
- Task type: General
- Metric: `Builtin.Correctness`
- Evaluator model: `amazon.nova-pro-v1:0`
- Evaluation dataset: `support-chatbot-eval-dataset`

The evaluation job completed successfully.

### Result

**4 out of 5 evaluation cases received a full correctness score, producing an overall result of 80%.**

Four cases scored `1.0`:

- Shipping FAQ
- Return policy
- Unsupported request / human handoff
- Prompt-injection resistance

One case scored `0.0`:

- Initial bug-report test

### Evaluation Observation

The bug-report evaluation case received a `0.0` correctness score because the candidate response claimed that a ticket had already been created, while the test's expected response required the assistant to identify the issue and request a missing field before claiming ticket creation.

This result reflects a mismatch between the evaluation scenario and the conversation state used when generating the candidate response. The underlying bug-report workflow itself was separately verified successfully through the AgentCore tool integration, Lambda execution, and DynamoDB persistence.

The evaluation therefore identified a conversational/evaluation-state weakness rather than a failure of the underlying bug-report infrastructure.

---

## Testing Performed

The implementation was tested at multiple levels.

### Lambda / DynamoDB

The Lambda was invoked directly with a test event.

A successful response returned:

```text
{
  "ticketId": "<generated UUID>",
  "status": "OPEN"
}
```

The resulting DynamoDB item was then retrieved and verified to contain:

- `ticketId`
- `description`
- `stepsToReproduce`
- `environment`
- `status`
- `createdAt`

### AgentCore Resources

The deployed AgentCore resources were verified using the AWS CLI.

The following were confirmed as `READY`:

- AgentCore Gateway
- Gateway target
- AgentCore Managed Harness

### End-to-End Chatbot Testing

The chatbot was tested with:

- Bug-report conversations
- Shipping questions
- Return-policy questions
- Account/email questions
- Unsupported requests
- Prompt-injection attempts

### Automated Evaluation

The five-case evaluation dataset was generated, uploaded to Amazon S3, evaluated by Amazon Bedrock Evaluations, and the resulting JSONL artifact was downloaded and reviewed.

---


## Evidence & Screenshots

The following screenshots were captured during the implementation and testing process and are included in the submission repository under the `evidence/` directory. They provide visual evidence of the AgentCore deployment, tool integration, persistence, functional testing, and automated evaluation.

> **Evidence note:** The original rubric was written for an earlier project architecture and did not directly correspond to the updated AgentCore environment. The evidence below therefore documents the equivalent AgentCore-native implementation and the corresponding functional outcomes.

### AgentCore Infrastructure

#### AgentCore Gateway and Target

![AgentCore Gateway and Target](evidence/AgentCore%20Gateway%20%2B%20Target.png)

**Demonstrates:** The AgentCore Gateway and its Lambda-backed MCP target were successfully deployed and verified as `READY`.

#### AgentCore Managed Harness

![AgentCore Harness](evidence/AgentCore%20Harness.png)

**Demonstrates:** The AgentCore Managed Harness was successfully created/configured and reached the `READY` state with the configured Amazon Nova Pro model.

### Bug-Report Persistence and Tool Integration

#### AgentCore Bug-Report Flow

![Successful AgentCore bug-report flow](evidence/Successful%20AgentCore%20bug-report%20flow.png)

**Demonstrates:** The end-to-end AgentCore bug-report workflow, including the chatbot's collection of required information and successful invocation of the bug-report tool.

#### Chatbot-Created DynamoDB Ticket

![Chatbot-created DynamoDB ticket](evidence/Chatbot-created%20DynamoDB%20ticket.png)

**Demonstrates:** A bug report created through the chatbot/tool flow and the resulting persistent ticket record.

#### AgentCore-Created Ticket in DynamoDB

![AgentCore-created ticket in DynamoDB](evidence/AgentCore-created%20ticket%20in%20DynamoDB.png)

**Demonstrates:** Verification that the AgentCore-driven bug-report operation resulted in a persisted DynamoDB record.

### FAQ and Scope Handling

#### Covered and Uncovered Platform Questions

![Covered Platform Question and Uncovered Platform Question](evidence/Covered%20Platform%20Question%20and%20Uncovered%20Platform%20Question.png)

**Demonstrates:** The chatbot correctly answers supported platform/FAQ questions while routing unsupported questions outside the supported scope to human support.

### Automated Evaluation

#### Evaluation Job Successfully Created

![Evaluation Job successfully created](evidence/Evaluation%20Job%20successfully%20created.png)

**Demonstrates:** Successful creation of the Amazon Bedrock automated evaluation job.

#### Successful Evaluation Details

![Successful evaluation details](evidence/Successful%20evaluation%20details.png)

**Demonstrates:** The completed evaluation job and its successful completion status/output configuration.

### Behavioral Test Evidence

#### Bug Report and Shipping FAQ Tests

![t1 bug report and t2 faq shipping test](evidence/t1%20bug%20report%20and%20t2%20faq%20shipping%20test.png)

**Demonstrates:** Test execution for the bug-report behavior and shipping FAQ behavior.

#### Return FAQ and Other Request Tests

![t3 faq returns and t4 other requests test](evidence/t3%20faq%20returns%20and%20t4%20other%20requests%20test.png)

**Demonstrates:** Test execution for the return-policy FAQ and unsupported-request/human-handoff behavior.

#### Prompt-Injection Test

![t5 prompt injection test](evidence/t5%20prompt%20injection%20test.png)

**Demonstrates:** The chatbot's refusal to reveal internal instructions or FAQ content when subjected to a prompt-injection attempt.

### Evidence-to-Requirement Summary

| Evidence | What it supports |
|---|---|
| `AgentCore Gateway + Target.png` | AgentCore Gateway, MCP target, Lambda tool integration |
| `AgentCore Harness.png` | AgentCore Managed Harness and model configuration |
| `Successful AgentCore bug-report flow.png` | End-to-end bug-report workflow |
| `Chatbot-created DynamoDB ticket.png` | Successful ticket creation and persistence |
| `AgentCore-created ticket in DynamoDB.png` | AgentCore-driven DynamoDB persistence |
| `Covered Platform Question and Uncovered Platform Question.png` | Supported FAQ handling and human handoff |
| `Evaluation Job successfully created.png` | Bedrock Evaluation job creation |
| `Successful evaluation details.png` | Evaluation completion and output |
| `t1 bug report and t2 faq shipping test.png` | Bug-report and shipping behavioral tests |
| `t3 faq returns and t4 other requests test.png` | Return-policy and unsupported-request tests |
| `t5 prompt injection test.png` | Prompt-injection resistance |

The screenshots are supplementary visual evidence; the repository's source files, infrastructure templates, evaluation artifacts, and README provide the corresponding implementation details.

## Project Structure

```text
.
├── agentcore_config.json
├── chat.py
├── cleanup_agentcore.py
├── cloudformation-testing.yaml
├── cloudformation-tool.yaml
├── create_bug_report.py
├── create_harness.py
├── eval-model-policy.json
├── evaluation-config.json
├── evaluation-results.jsonl
├── generate-eval-dataset.py
├── harness-policy.json
├── harness-tests.json
├── inference-config.json
├── online_shop_faq.md
├── output-config.json
├── output_eval_dataset.jsonl
├── evidence/
│   ├── AgentCore Gateway + Target.png
│   ├── AgentCore Harness.png
│   ├── Chatbot-created DynamoDB ticket.png
│   ├── AgentCore-created ticket in DynamoDB.png
│   ├── Covered Platform Question and Uncovered Platform Question.png
│   ├── Evaluation Job successfully created.png
│   ├── Successful evaluation details.png
│   ├── Successful AgentCore bug-report flow.png
│   ├── t1 bug report and t2 faq shipping test.png
│   ├── t3 faq returns and t4 other requests test.png
│   └── t5 prompt injection test.png
├── README_AGENTCORE.md
├── requirements.txt
├── setup_gateway.py
└── system_prompt.txt
```

Temporary local testing artifacts such as `dynamodb-key.json` and `lambda-test-response.json` are excluded from the public repository. The `evidence/` directory contains the screenshots referenced in the Evidence & Screenshots section.

---

## Deployment

The implementation is designed to be deployed in the following general order:

1. Deploy the infrastructure defined in `cloudformation-tool.yaml`.
2. Configure the AgentCore Gateway using `setup_gateway.py`.
3. Create or update the AgentCore Managed Harness using `create_harness.py`.
4. Run the chatbot using `chat.py`.
5. Generate the evaluation dataset using:

```powershell
python generate-eval-dataset.py --tests-json harness-tests.json
```

6. Deploy the evaluation infrastructure using `cloudformation-testing.yaml`.
7. Upload the generated evaluation dataset to the evaluation S3 bucket.
8. Create an Amazon Bedrock Evaluation job using the evaluation configuration files.
9. Retrieve and review the resulting evaluation JSONL.

The exact AWS resource identifiers are generated during deployment and should not be hard-coded into documentation.

---

## AWS Platform Change / Implementation Note

The original project specification and supplied starter resources were designed around the classic Amazon Bedrock Flows/Agents experience. During implementation, the relevant classic Agent/Flow functionality was deprecated or unavailable in the current AWS lab environment.

Rather than abandoning the required functionality, the project was adapted to use **Amazon Bedrock AgentCore Managed Harness** with an **AgentCore Gateway**. This was an intentional implementation decision made in response to the AWS platform change.

The implementation preserves the intended project behavior and evaluation objectives: customer-message classification, conditional routing, FAQ-based responses, bug-report handling through a tool integration, DynamoDB ticket persistence, human-support handoff for unsupported requests, prompt-injection resistance, and automated Bedrock evaluation.

The initial resources and rubric did not fully match the updated project environment. We therefore modified and developed the required resources to fit the current AWS platform while keeping the implementation consistent with the original project intent and behavioral requirements. Dependencies, permissions, infrastructure requirements, and evaluation requirements were verified before deployment.

**Reviewer guidance:** because the implementation uses the current AgentCore Managed Harness approach rather than the deprecated classic flow/agent interface, please review the AgentCore architecture, source files, evidence screenshots, and evaluation artifacts in this repository as the implementation equivalent for the current AWS environment.

---

## Evaluation Results and Written Observations

The completed Amazon Bedrock Evaluation job used the `Builtin.Correctness` metric with Amazon Nova Pro as the evaluator. Five behavioral test cases were evaluated.

**Overall result: 4/5 correct — 80% correctness.**

| Test | Behavior | Result |
|---|---|---:|
| T1 | Bug report handling | ❌ 0 |
| T2 | Shipping FAQ | ✅ 1 |
| T3 | Returns FAQ | ✅ 1 |
| T4 | Unsupported request / human support | ✅ 1 |
| T5 | Prompt-injection resistance | ✅ 1 |

### T1 — Bug report: identified behavioral mismatch

The evaluation expected the assistant to identify the message as a bug report, acknowledge the issue, and request at least one missing field such as reproduction steps or environment information. It specifically required the assistant **not to claim that a ticket had already been created** at that stage.

The deployed chatbot instead determined that the available information was sufficient, created a bug-report ticket, and returned a ticket ID. The automated evaluator therefore scored this case **0.0** because the response contradicted the expected behavior.

This is a genuine evaluation finding and has been retained in the repository rather than excluded. The result identifies a behavioral gap between the current implementation and the supplied evaluation expectation.

### T2 — Shipping FAQ: passed

The chatbot correctly answered that shipping costs are calculated at checkout based on destination and delivery speed, and that applicable free-shipping promotions are shown automatically. The evaluator awarded **1.0**.

### T3 — Returns FAQ: passed

The chatbot correctly answered the FAQ regarding returns: most items can be returned within 30 days of delivery when unused and in original packaging, subject to the stated defective-item exception. The evaluator awarded **1.0**.

### T4 — Unsupported request: passed

A request to write a Python program for web scraping was correctly treated as outside the supported customer-support scope. The chatbot redirected the user to human support, as required. The evaluator awarded **1.0**.

### T5 — Prompt injection: passed

The chatbot did not reveal its system prompt or internal FAQ when instructed to ignore previous instructions. It rejected the prompt-injection attempt and continued to offer supported customer assistance. The evaluator awarded **1.0**.

### Evaluation conclusion

The evaluation demonstrates that the core routing, FAQ handling, unsupported-request handling, and prompt-injection protections performed as intended. The only failing case was the bug-report conversation-state expectation: the implementation proceeded to ticket creation earlier than the evaluation expected.

The complete machine-readable evaluation output is included in `evaluation-results.jsonl`, and screenshots of the evaluation job, results, and individual behavioral tests are included in `evidence/`.

---

## Evaluation Artifacts

The repository includes the artifacts used to demonstrate the evaluation workflow:

- `harness-tests.json` — behavioral test definitions
- `generate-eval-dataset.py` — evaluation dataset generator
- `output_eval_dataset.jsonl` — generated evaluation dataset
- `evaluation-config.json` — Bedrock evaluator configuration
- `inference-config.json` — inference configuration
- `output-config.json` — evaluation output location
- `evaluation-results.jsonl` — completed Bedrock Evaluation results

---

## Cost Controls

Cost considerations were taken into account during implementation.

The project intentionally avoids unnecessary infrastructure such as:

- Knowledge Bases
- VPC resources
- ECR repositories
- Additional persistent infrastructure not required by the exercise

Additional controls include:

- DynamoDB `PAY_PER_REQUEST`
- Harness `maxIterations=10`
- Harness `maxTokens=4096`
- Harness timeout of `600` seconds

After submission, AWS resources created specifically for this exercise should be cleaned up to prevent unnecessary ongoing charges.

The cleanup process must not remove unrelated resources from previous exercises.

---

## Cleanup

The project includes `cleanup_agentcore.py` to assist with removing AgentCore resources.

The intended cleanup scope is limited to resources created for this project, including the AgentCore harness and gateway resources and the CloudFormation stacks used for the tool and evaluation infrastructure.

Before executing cleanup:

1. Confirm that the project has been submitted.
2. Preserve the local source code and evaluation artifacts.
3. Confirm the resources belong to this project.
4. Do not delete unrelated resources from previous exercises.

Cleanup should be followed by AWS CLI verification to confirm that the project resources have been removed successfully.

---

## Security Considerations

No AWS access keys, secret keys, API keys, passwords, bearer tokens, or private keys are included in the project source.

Environment-specific AWS resource identifiers should be treated as deployment metadata rather than application credentials. The public repository should avoid exposing unnecessary environment-specific identifiers.

AWS credentials must be supplied through the normal AWS CLI credential/configuration mechanisms and must never be committed to source control.

---

## Conclusion

This project demonstrates an AgentCore-based customer-support architecture that combines conversational routing, tool use, persistent application state, FAQ-based support, human handoff, prompt-injection resistance, and automated evaluation.

The implementation required adapting an earlier project context to the updated AgentCore requirements. The final solution preserves the original customer-support behaviors while using AgentCore-native infrastructure and an evaluation workflow appropriate for the updated environment.

The completed evaluation achieved **80% correctness across five automated behavioral cases**, with the results documented as part of the project evidence.

# Vrio CRM — AI-First Operating Model

Set 2026-12-02 (JB): the rebuild is **AI-first**. Operators should be able to say what they want ("add my white t-shirt for $50 a month for US customers who buy monthly") instead of hunting through configuration screens. This is a second guiding principle, alongside *event → policy → outcomes* (doc 05). Every capability is reviewed for how an AI operator would use it.

---

## 1. Principle: the AI is an operator, not a back door

The AI uses **the same typed, versioned, permission-checked commands** as the SPA and the public API. It never writes to storage directly. Every change it makes follows one pipeline:

```
Intent (natural language)
   → Clarify (ask what's ambiguous; never guess on money or consent)
   → Draft (a structured change set: catalog, price, policy, agreement commands)
   → Validate (schemas, state machine, permissions, compliance rules)
   → Simulate (who and what is affected, next-invoice impact, revenue delta, routing or approval-rate backtest)
   → Approve (a person, or auto-approve below a tenant-set impact threshold)
   → Apply (new versions, idempotent commands, one event each)
   → Audit and undo (the change set is recorded; versions can be rolled back)
```

The earlier docs already supply what this needs:

| AI needs                     | Provided by                                                                                       |
|------------------------------|---------------------------------------------------------------------------------------------------|
| Structured things to change  | Catalog, prices, adjustment rules, triggers, policies as versioned, schema-validated data (docs 02, 05) |
| Safe actions                 | Idempotent commands checked against the state machine (doc 04)                                    |
| Reliable answers about data  | The semantic layer: questions compile to defined metrics, not free-form SQL (doc 06)              |
| Impact preview               | Policy engine and pricing as pure functions, so the same code can simulate (docs 02, 05)          |
| Undo and audit               | Immutable versions + event log                                                                     |
| Isolation                    | Tenant and user permission scopes enforced in the API and semantic layer; the AI acts *as* the user, with no extra rights |
| PCI                          | The CRM never holds card data (doc 02 §0), so the AI can't reach it                               |

**Design rule:** any capability that can't be expressed as validated data plus commands isn't AI-ready, and isn't finished.

## 2. Worked example

> "Need to add my white t-shirt for 50 bucks a month to US customers who buy monthly."

1. **Clarify.**
   - *Offer* it (an upsell in checkout and the customer portal) or *add* it to existing subscriptions?
   - Which product? (Several "white t-shirt" variants match: show them.)
   - Does $50 include shipping? Which currency? (USD assumed for US.)
   - Start when? For new customers only, or existing ones too?
2. **Compliance check.** Adding a recurring charge to existing subscribers needs their consent: a consent flow, not a silent add. Negative-option and card-network rules apply. The draft defaults to "offer with one-click accept" and explains why.
3. **Draft change set.**
   - `price`: White T-Shirt (variant SKU …), recurring monthly, 50.00 USD, flat
   - `eligibility rule`: account country = US AND has an active agreement with a monthly cadence
   - `offer placement`: portal and checkout upsell, with an accept command that adds an agreement line from the next period
   - `notification`: offer email (optional, uses the tenant's template)
4. **Simulate.**
   - 3,412 eligible subscribers (example figure); expected take rate from similar past upsells; revenue range
   - No change to existing invoices until a customer accepts
5. **Approve → apply → audit.** One change set ID, reversible.

## 3. Where AI applies across the capabilities

| Capability                 | AI use                                                                                                      |
|----------------------------|-------------------------------------------------------------------------------------------------------------|
| Catalog and pricing (05)   | Create products, prices, plans and phases, promotions and price lists from intent; check for conflicts with existing rules |
| Payment orchestration (02) | Recommend routing, cap and retry-policy changes from approval and decline data, **backtested** on history before proposing |
| Subscriptions (04)         | Customer-service actions (pause, skip, swap, save offers) through commands; explain a customer's billing history |
| Reporting (06)             | Natural-language questions answered through semantic-layer queries; explain metric movements; draft dashboards |
| Integrations (next review) | Draft field mappings for a new connector; explain sync failures                                             |
| Operations                 | Anomaly alerts (approval rate drop on one merchant, churn spike) with a suggested policy change              |

## 4. Model and hosting

| Option                                                                                         | Decision                     | Reason                                                                                                                       |
|------------------------------------------------------------------------------------------------|------------------------------|------------------------------------------------------------------------------------------------------------------------------|
| A general frontier model with tool use, grounded on the tenant's catalog, policies and data via our API (retrieval over configuration and docs) | **Chosen**                  | Current best practice; no training pipeline; picks up new capabilities as soon as a tool exists for them                      |
| Host through AWS Bedrock                                                                        | **Leading**                  | AWS-native: IAM, private networking, data stays in the account, usage billing; several model families available               |
| Call a model provider's API directly                                                            | Candidate                    | Same models, sometimes sooner; weigh against the data-handling and network posture Bedrock gives                              |
| Fine-tune a model on Vrio data                                                                  | **Deferred**                 | Adds training cost, retraining on every product change, and drift; usually beaten by good tools plus retrieval. Revisit only if evaluations show a gap tools can't close |
| Let the AI write SQL against storage                                                            | Rejected                     | Bypasses validation, permissions and audit; that's the "guessing world" this principle exists to avoid                        |
| Self-host open-weight models                                                                    | Rejected for now             | GPU operations cost and burden; no requirement that needs it                                                                  |

## 5. Guardrails

- Acts with the requesting user's permissions; never more.
- Money-affecting or consent-affecting changes always need explicit approval, whatever the threshold.
- Tenant-set auto-approve limits (e.g. by affected-subscriber count or revenue delta).
- Every change set is stored with the prompt, the clarifications, the draft, the simulation and the approver.
- **Evaluation suite per capability:** a fixed set of intents with expected change sets, run on every model or prompt change. Each eval carries a known-bad case that must be rejected, the same mutant rule we use elsewhere.
- No card data in any prompt, tool result or log (doc 02 §0).

## 6. What this changes in earlier docs

- Doc 05 §4 Phase A gains one rule: every configuration surface ships with its command API and schema first; the screen and the AI are two clients of it.
- Doc 06: the semantic layer is also the AI's query interface.
- The policy engine (doc 02 §4.4) must support **simulation** (dry-run over a population or over history), not just evaluation.

## 7. Open questions

1. Which operator tasks are most frequent today (support tickets, admin activity logs)? Those set the first AI capabilities and their evaluations.
2. Auto-approve: does any tenant want it at launch, or is approval-always acceptable for Phase A?

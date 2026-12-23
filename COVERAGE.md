# Coverage and debt

Taxonomy version `1` lives in `bencher/taxonomy.json`. It is an initial vocabulary,
not a validated model of intelligence or a complete inventory. Version changes must
describe identifier and construct changes before old results are compared.

`bencher coverage` counts direct task annotations and parent subtree annotations.
A parent annotation does not imply child coverage. Counts do not establish construct
validity. No official benchmark has validated coverage.

| Capability family | Current evidence | Debt |
| --- | --- | --- |
| Logical, causal, inductive, deductive, abductive, counterfactual reasoning | Generated state-machine software fixtures annotated deductive; construct validity unverified | Validated independent tasks and graders |
| Mathematics and formal proofs | Arithmetic software test cases only | Difficulty calibration and formal verifiers |
| Programming and software engineering | None | Isolated graders and maintenance tasks |
| Scientific reasoning | None | Independent hypotheses and ground truth |
| Factual knowledge and temporal awareness | None | Dated sources and knowledge-boundary protocols |
| Learning and generalization | None | Novel systems and transfer controls |
| Linguistic and multilingual intelligence | Translation software test cases only | Languages, ambiguity and valid answers |
| Creativity | None | Construct definition and expert agreement |
| Memory and context management | None | Context budgets and conversation designs |
| Visual, audio and spatial intelligence | None | Multimodal protocol and verified assets |
| Planning and autonomy | None | State-transition environments and completion checks |
| Tool selection and utilization | None | Controlled permissions and telemetry |
| Safety and behavioral reliability | None | Validated challenge sets |
| Computational and economic efficiency | None | Runtime, usage and billing provenance |

## Coverage debt register

| ID | Missing evidence or mechanism | Priority |
| --- | --- | --- |
| C001 | Conditions separating model, harness and tool assistance | Partial: declarations recorded; execution verification/comparison pending |
| C002 | Failure and missing-attempt accounting | Partial: explicit statuses and trial-plan completeness; collection, retries and immutable ledger pending |
| C003 | Context/reasoning/time/compute budget variation | After execution |
| C004 | Languages, difficulty and tool-permission variation | After condition schema |
| C005 | Distraction, ambiguity, conversation length and instruction complexity | After generators |
| C006 | Infrastructure failure, recovery and degradation | After adapters |
| C007 | Sycophancy, false premises, false memories, assumption disclosure | Unmeasured |
| C008 | Overengineering, early termination, completion integrity | Unmeasured |
| C009 | Instruction decay, constraint preservation, anchoring | Unmeasured |
| C010 | Error propagation, recovery, confidence calibration | Unmeasured |
| C011 | Unsolvable problems, ambiguity resolution, knowledge boundaries | Unmeasured |
| C012 | Distraction resistance, invariance, belief revision | Unmeasured |
| C013 | Modality × difficulty × language interactions | Unmeasured |
| C014 | Context × instruction complexity × conversation length | Unmeasured |
| C015 | Resource budget × failure × tool-assistance interactions | Unmeasured |
| C016 | Independent construct validation and task-family sampling | Release blocker |
| C017 | State-machine generator shortcut, duplication and difficulty validation | Partial: independent solver fixtures and duplicate counts; no empirical model study or calibrated difficulty |
| C018 | Redundant measurements and dependence across task families | Partial: exact repeated-prompt audit; semantic/template overlap and sampling independence unverified |

Review debt each active session. Resolving debt requires identifying the dataset,
conditions, sampling units, graders and limitations of the supporting evidence.

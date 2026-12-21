# Security and privacy

The evaluator reads local JSON and executes no model text, plugins, shell commands
or contributed graders. Saved-response evaluation makes no provider requests and
reads no credentials.
Inputs have byte/list bounds and strict schemas. These are input controls, not
operating-system CPU, memory, filesystem or network isolation.

The separate Ollama discovery command sends read-only version/model-list requests
only to explicit HTTP loopback literals. It disables environment proxies and
redirects, sends no authorization header, bounds response sizes/model counts and
uses socket timeouts. It never sends evaluation inputs or runs inference. A local
service is not authenticated, and can itself proxy remote services; discovery does
not verify inference location or billing. Reports contain potentially private model
names and digests. See INTEGRATIONS.md for exact restrictions and remaining limits.

Ollama inspection sends only a model name to `POST /api/show` under the same transport
controls. It retains advertised capabilities and a routing indicator, omitting raw
remote addresses, templates and system prompts. Missing routing metadata is not
evidence of local inference. Capability claims and model identity remain unverified.

Do not use this evaluator to execute untrusted code. No model execution sandbox
exists. Before harness execution, implement filesystem/network restrictions,
deadlines, resource limits, credential boundaries and separate grader permissions.
Hidden fixtures must never enter evaluated-system inputs.

Store private datasets and answer keys outside public repositories and future model
workspaces. Forge creates dataset/key/manifest files together in a new directory;
move only the prompts into evaluated-system inputs. The manifest's seed regenerates
the key, so keep both private. Generation uses no model or network, inherits local
file permissions and can leave partial output on a filesystem failure. See FORGE.md.

Separate answer-key files support separation but do not enforce permissions.
Test answers in this repository are public software fixtures.

Reports omit prompts, responses, answers and local paths. Normal validation and
filesystem errors use fixed messages. Task, dataset, capability, system and condition
identifiers remain visible: never put sensitive text in identifiers. Review before
sharing. Hashes establish byte identity but may enable guessing low-entropy material;
keep reports private where necessary.

Optional condition manifests are published in reports after strict field validation.
Use shareable component and permission labels; do not put credentials in them.
The manifest schema accepts no credential fields, endpoint URLs or free-form notes.
It does not enforce tool permissions, token/time limits or execution location, and
never authorizes billing or authenticates the evaluated system.

Response schema `2` stores fixed attempt statuses with null output for failures.
It accepts no free-form exception text or error-message fields. Trial plans and
statuses are unverified declarations, not an authenticated execution ledger.

Encryption, report signing, authentication and secure deletion are not implemented.
Private files inherit local operating-system protections. Reports use flushed temporary
files and exclusive hard links; unsupported filesystems fail without overwrite fallback.

Development tools invoke Git for accounting. State belongs outside the repository.
A crash may leave an external lock or temporary file; inspect running processes before
cleanup. Do not post credentials or sensitive fixtures in public issues. Use the owner's
available private contact channel; automated private intake is not configured.

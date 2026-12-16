# Skills catalog

153 skills, all copied from free/open-source upstream repositories. Each skill folder contains a `SKILL.md` with frontmatter. Load a skill only when its description matches the task.

Licences and attributions are in `_licenses/` and in each vendor section below.

## agent-browser

Upstream: [vercel-labs/agent-browser](https://github.com/vercel-labs/agent-browser) — Apache-2.0

| Skill | What it does | Path |
|---|---|---|
| `agent-browser` | Browser automation CLI for AI agents. Use when the user needs to interact with websites, including navigating pages, filling forms, clicking buttons, taking screenshot... | `skills/agent-browser/agent-browser/SKILL.md` |

## anthropic

Upstream: [anthropics/skills](https://github.com/anthropics/skills) — Apache-2.0 per skill

| Skill | What it does | Path |
|---|---|---|
| `algorithmic-art` | Creating algorithmic art using p5.js with seeded randomness and interactive parameter exploration. Use this when users request creating art using code, generative art,... | `skills/anthropic/algorithmic-art/SKILL.md` |
| `brand-guidelines` | Applies Anthropic's official brand colors and typography to any sort of artifact that may benefit from having Anthropic's look-and-feel. Use it when brand colors or st... | `skills/anthropic/brand-guidelines/SKILL.md` |
| `claude-api` | \|- | `skills/anthropic/claude-api/SKILL.md` |
| `doc-coauthoring` | Guide users through a structured workflow for co-authoring documentation. Use when user wants to write documentation, proposals, technical specs, decision docs, or sim... | `skills/anthropic/doc-coauthoring/SKILL.md` |
| `docx` | Use this skill whenever the user wants to create, read, edit, or manipulate Word documents (.docx files) or Word templates (.dotx files). Triggers include: any mention... | `skills/anthropic/docx/SKILL.md` |
| `frontend-design` | Guidance for distinctive, intentional visual design when building new UI or reshaping an existing one. Helps with aesthetic direction, typography, and making choices t... | `skills/anthropic/frontend-design/SKILL.md` |
| `internal-comms` | A set of resources to help me write all kinds of internal communications, using the formats that my company likes to use. Claude should use this skill whenever asked t... | `skills/anthropic/internal-comms/SKILL.md` |
| `mcp-builder` | Guide for creating high-quality MCP (Model Context Protocol) servers that enable LLMs to interact with external services through well-designed tools. Use when building... | `skills/anthropic/mcp-builder/SKILL.md` |
| `pdf` | Use this skill whenever the user wants to do anything with PDF files. This includes reading or extracting text/tables from PDFs, combining or merging multiple PDFs int... | `skills/anthropic/pdf/SKILL.md` |
| `pptx` | Use this skill any time a .pptx or .potx file is involved in any way — as input, output, or both. This includes: creating slide decks, pitch decks, or presentations; r... | `skills/anthropic/pptx/SKILL.md` |
| `skill-creator` | Create new skills, modify and improve existing skills, and measure skill performance. Use when users want to create a skill from scratch, edit, or optimize an existing... | `skills/anthropic/skill-creator/SKILL.md` |
| `theme-factory` | Toolkit for styling artifacts with a theme. These artifacts can be slides, docs, reportings, HTML landing pages, etc. There are 10 pre-set themes with colors/fonts tha... | `skills/anthropic/theme-factory/SKILL.md` |
| `web-artifacts-builder` | Suite of tools for creating elaborate, multi-component claude.ai HTML artifacts using modern frontend web technologies (React, Tailwind CSS, shadcn/ui). Use for comple... | `skills/anthropic/web-artifacts-builder/SKILL.md` |
| `webapp-testing` | Toolkit for interacting with and testing local web applications using Playwright. Supports verifying frontend functionality, debugging UI behavior, capturing browser s... | `skills/anthropic/webapp-testing/SKILL.md` |
| `xlsx` | Use this skill any time a spreadsheet file is the primary input or output. This means any task where the user wants to: open, read, edit, or fix an existing .xlsx, .xl... | `skills/anthropic/xlsx/SKILL.md` |

## discovery

Upstream: [vercel-labs/skills + LinklyAI/best-skills](https://github.com/LinklyAI/best-skills) — MIT / CC BY 4.0

| Skill | What it does | Path |
|---|---|---|
| `best-skills` | Daily cross-platform rankings of AI agent skills (skills.sh, ClawHub, Tencent SkillHub, GitHub, X/HN/Bluesky). Use when the user asks which agent skill to install, wha... | `skills/discovery/best-skills/SKILL.md` |
| `find-skills` | Helps users discover and install agent skills. Use when the user asks to find or install a skill, or asks whether one exists for a task. Skip ordinary how-to questions... | `skills/discovery/find-skills/SKILL.md` |

## mattpocock

Upstream: [mattpocock/skills](https://github.com/mattpocock/skills) — MIT

| Skill | What it does | Path |
|---|---|---|
| `ask-matt` | Ask which skill or flow fits your situation. A router over the skills in this repo. | `skills/mattpocock/ask-matt/SKILL.md` |
| `code-review` | Review the changes since a fixed point (commit, branch, tag, or merge-base) along two axes: Standards (does the code follow this repo's documented coding standards?) a... | `skills/mattpocock/code-review/SKILL.md` |
| `codebase-design` | Shared vocabulary for designing deep modules. Use when the user wants to design or improve a module's interface, find deepening opportunities, decide where a seam goes... | `skills/mattpocock/codebase-design/SKILL.md` |
| `diagnosing-bugs` | Diagnosis loop for hard bugs and performance regressions. Use when the user says "diagnose"/"debug this", or reports something broken/throwing/failing/slow. | `skills/mattpocock/diagnosing-bugs/SKILL.md` |
| `domain-modeling` | Build and sharpen a project's domain model. Use when discussing codebase terminology, writing or editing a GLOSSARY.md, or recording or editing an ADR. | `skills/mattpocock/domain-modeling/SKILL.md` |
| `grill-me` | A relentless interview to sharpen a plan or design. | `skills/mattpocock/grill-me/SKILL.md` |
| `grill-with-docs` | A relentless interview to sharpen a plan or design, which also creates docs (ADR's and glossary) as we go. | `skills/mattpocock/grill-with-docs/SKILL.md` |
| `grilling` | Grill the user relentlessly about a plan, decision, or idea. Use when the user wants to stress-test their thinking, or uses any 'grill' trigger phrases. | `skills/mattpocock/grilling/SKILL.md` |
| `handoff` | Compact the current conversation into a handoff document for another agent to pick up. | `skills/mattpocock/handoff/SKILL.md` |
| `implement` | Implement a piece of work based on a spec or set of tickets. | `skills/mattpocock/implement/SKILL.md` |
| `implement-spec` | Implement the result of /to-spec and /to-tickets in code. | `skills/mattpocock/implement-spec/SKILL.md` |
| `improve-codebase-architecture` | Scan a codebase for deepening opportunities, present them as a visual HTML report, then grill through whichever one you pick. | `skills/mattpocock/improve-codebase-architecture/SKILL.md` |
| `pr` | Use when writing a PR body. | `skills/mattpocock/pr/SKILL.md` |
| `prototype` | Build a throwaway prototype to answer a design question. Use when the user wants to sanity-check whether a state model or logic feels right, or explore what a UI shoul... | `skills/mattpocock/prototype/SKILL.md` |
| `research` | Investigate a question against high-trust primary sources and capture the findings as a Markdown file in the repo. Use when the user wants a topic researched, docs or ... | `skills/mattpocock/research/SKILL.md` |
| `retro` | Conduct a retrospective on a coding session. | `skills/mattpocock/retro/SKILL.md` |
| `setup-matt-pocock-skills` | Configure this repo for the engineering skills: set up its issue tracker, triage label vocabulary, and domain doc layout. Run once before first use of the other engine... | `skills/mattpocock/setup-matt-pocock-skills/SKILL.md` |
| `tdd` | Test-driven development. Use when the user wants to build features or fix bugs test-first, mentions "red-green-refactor", or wants integration tests. | `skills/mattpocock/tdd/SKILL.md` |
| `teach` | Teach the user a new skill or concept, within this workspace. | `skills/mattpocock/teach/SKILL.md` |
| `to-questionnaire` | Turn a decision you can't fully answer into a questionnaire for someone else to fill in. | `skills/mattpocock/to-questionnaire/SKILL.md` |
| `to-spec` | Turn the current conversation into a spec and publish it to the project issue tracker: no interview, just synthesis of what you've already discussed. | `skills/mattpocock/to-spec/SKILL.md` |
| `to-tickets` | Break a plan, spec, or the current conversation into a set of tracer-bullet tickets, each declaring its blocking edges, published to the configured tracker (edges as t... | `skills/mattpocock/to-tickets/SKILL.md` |
| `triage` | Move issues and external PRs through a state machine of triage roles, categorise, verify, grill if needed, and write agent-ready briefs. | `skills/mattpocock/triage/SKILL.md` |
| `wait-what` | Stop. That last message did not land: re-pitch it. | `skills/mattpocock/wait-what/SKILL.md` |
| `wayfinder` | Plan a huge chunk of work (more than one agent session can hold) as a shared map of decision tickets on your issue tracker, and resolve them one at a time until the wa... | `skills/mattpocock/wayfinder/SKILL.md` |
| `wizard` | Generate an interactive bash wizard that walks a human through steps only they can perform. Use when provisioning infrastructure, setting up credentials or CI secrets,... | `skills/mattpocock/wizard/SKILL.md` |
| `writing-for-agents` | Writing documents for agents. Use when creating or editing skills, or modifying AGENTS.md or CLAUDE.md. | `skills/mattpocock/writing-for-agents/SKILL.md` |

## n8n-community

Upstream: [czlonkowski/n8n-skills](https://github.com/czlonkowski/n8n-skills) — MIT

| Skill | What it does | Path |
|---|---|---|
| `n8n-agents` | Design n8n AI agents the right way. Use when building or editing any @n8n/n8n-nodes-langchain.* AI node — an AI Agent, LLM chain, Text Classifier, or Information Extra... | `skills/n8n-community/n8n-agents/SKILL.md` |
| `n8n-binary-and-data` | Handle files and binary data in n8n correctly. Use when working with files, images, PDFs, attachments, uploads or downloads, base64, vision/multimodal input, or when a... | `skills/n8n-community/n8n-binary-and-data/SKILL.md` |
| `n8n-code-javascript` | Write, review, or debug JavaScript in an n8n Code node. Use when a Code node is already in the workflow (editing it, fixing an error, choosing its mode, making it fast... | `skills/n8n-community/n8n-code-javascript/SKILL.md` |
| `n8n-code-python` | Write Python in n8n Code nodes (native Python, `language` pythonNative, n8n ≥ 2.0 incl. 3.x). Use when the user explicitly wants Python in a Code node, when migrating ... | `skills/n8n-community/n8n-code-python/SKILL.md` |
| `n8n-code-tool` | Write JavaScript or Python for the n8n Custom Code Tool (@n8n/n8n-nodes-langchain.toolCode) — the AI-agent-callable tool, NOT the workflow Code node. Use when building... | `skills/n8n-community/n8n-code-tool/SKILL.md` |
| `n8n-error-handling` | Wire n8n error handling so failures are loud, structured, and recoverable. Use when building any webhook/API workflow, a scheduled or unattended workflow, or any path ... | `skills/n8n-community/n8n-error-handling/SKILL.md` |
| `n8n-expression-syntax` | Validate n8n expression syntax and fix common errors. Use when writing n8n expressions, using {{}} syntax, accessing $json/$node variables, troubleshooting expression ... | `skills/n8n-community/n8n-expression-syntax/SKILL.md` |
| `n8n-mcp-tools-expert` | Expert guide for using n8n-mcp MCP tools effectively. Use when searching for nodes, validating configurations, accessing templates, managing workflows, organizing work... | `skills/n8n-community/n8n-mcp-tools-expert/SKILL.md` |
| `n8n-multi-instance` | Use when an n8n-mcp account targets more than one n8n instance — i.e. the `n8n_instances` tool is available, the user mentions multiple n8n instances or environments (... | `skills/n8n-community/n8n-multi-instance/SKILL.md` |
| `n8n-node-configuration` | Operation-aware node configuration guidance. Use when configuring nodes, understanding property dependencies, determining required fields, choosing between get_node de... | `skills/n8n-community/n8n-node-configuration/SKILL.md` |
| `n8n-self-hosting` | Deploy a production self-hosted n8n 3.x end-to-end to a fresh Linux VM over SSH — Docker Compose behind Caddy with automatic HTTPS and external task runners. Use whene... | `skills/n8n-community/n8n-self-hosting/SKILL.md` |
| `n8n-subworkflows` | Build reusable, composable n8n sub-workflows. Use when extracting shared logic, building anything multi-step or reused across workflows, or any workflow over ~10 nodes... | `skills/n8n-community/n8n-subworkflows/SKILL.md` |
| `n8n-validation-expert` | Interpret validation errors and guide fixing them. Use when encountering validation errors, validation warnings, false positives, operator structure issues, or need he... | `skills/n8n-community/n8n-validation-expert/SKILL.md` |
| `n8n-workflow-patterns` | Proven workflow architectural patterns from real n8n workflows. Use when building new workflows, designing workflow structure, choosing workflow patterns, planning wor... | `skills/n8n-community/n8n-workflow-patterns/SKILL.md` |
| `using-n8n-mcp-skills` | Use when building, editing, validating, testing, or debugging an n8n workflow through the n8n-mcp MCP server — designing a flow, configuring a node, writing an express... | `skills/n8n-community/using-n8n-mcp-skills/SKILL.md` |

## n8n-official

Upstream: [n8n-io/skills](https://github.com/n8n-io/skills) — Apache-2.0

| Skill | What it does | Path |
|---|---|---|
| `n8n-agents-official` | Use when the user wants an agent, assistant, or bot in n8n, or is building, editing, testing, publishing, or debugging a first-class n8n Agent. Covers choosing an Agen... | `skills/n8n-official/n8n-agents-official/SKILL.md` |
| `n8n-ai-nodes-official` | Use when building or editing AI inside an n8n workflow: the AI Agent node, Text Classifier, Information Extractor, Sentiment Analysis, Summarization Chain, Basic LLM C... | `skills/n8n-official/n8n-ai-nodes-official/SKILL.md` |
| `n8n-binary-and-data-official` | Use when handling files, images, attachments, or binary data in n8n, OR when an AI agent needs to take a user-uploaded file as tool input or return a generated file. F... | `skills/n8n-official/n8n-binary-and-data-official/SKILL.md` |
| `n8n-code-nodes-official` | Use when the user reaches for a Code node, mentions writing JavaScript or Python in n8n, or any custom logic comes up in workflow design. Triggers on "Code node", "Cod... | `skills/n8n-official/n8n-code-nodes-official/SKILL.md` |
| `n8n-credentials-and-security-official` | Use when handling any auth, API keys, tokens, OAuth, bearer tokens, basic auth, or secret values in n8n workflows. Triggers on "API key", "token", "bearer", "OAuth", "... | `skills/n8n-official/n8n-credentials-and-security-official/SKILL.md` |
| `n8n-data-tables-official` | Use when working with n8n's built-in Data Tables, designing schemas, inserting/updating/upserting rows, deduping, or querying. Triggers on "Data Table", "data table", ... | `skills/n8n-official/n8n-data-tables-official/SKILL.md` |
| `n8n-debugging-official` | Use when an n8n workflow isn't working, errors appear, results don't match what was expected, or the user says "this isn't working." Triggers on errors, unexpected out... | `skills/n8n-official/n8n-debugging-official/SKILL.md` |
| `n8n-error-handling-official` | Use when building any webhook-triggered workflow, scheduled/production-bound workflow, wiring a per-node error output, or any workflow where silent failure would drop ... | `skills/n8n-official/n8n-error-handling-official/SKILL.md` |
| `n8n-expressions-official` | Use when writing or reviewing n8n expressions (`{{...}}` syntax), `$json` / `$node` references, Luxon date code, or expression errors. Triggers on `{{}}`, `$json`, `$n... | `skills/n8n-official/n8n-expressions-official/SKILL.md` |
| `n8n-extending-mcp-official` | Use when you want to expose an n8n workflow as a tool the coding agent can call. Two cases. (1) Wrap n8n API capabilities the MCP doesn''t natively expose: folder dele... | `skills/n8n-official/n8n-extending-mcp-official/SKILL.md` |
| `n8n-loops-official` | Use when working with multi-item data, batches, paginated APIs, rate-limited APIs, fan-out across multiple branches, anything that needs to "do this for each", or any ... | `skills/n8n-official/n8n-loops-official/SKILL.md` |
| `n8n-node-configuration-official` | Use when configuring any n8n node: HTTP, webhooks, database, comms (Slack/Gmail/Discord), AI, triggers, Merge, anything. Triggers on any node-builder call (`node(...)`... | `skills/n8n-official/n8n-node-configuration-official/SKILL.md` |
| `n8n-subworkflows-official` | Use when building anything multi-step, anything that looks repeatable, anything the user mentions reusing, or any workflow with more than ~10 nodes. Triggers on "reuse... | `skills/n8n-official/n8n-subworkflows-official/SKILL.md` |
| `n8n-workflow-lifecycle-official` | Use when starting, designing, organizing, finishing, or shipping an n8n workflow. Covers visual layout (sticky notes), descriptions that capture the *why*, node names,... | `skills/n8n-official/n8n-workflow-lifecycle-official/SKILL.md` |
| `using-n8n-skills-official` | Use when working with n8n workflows in any capacity. The always-on protocol for the n8n-skills plugin, loaded by the SessionStart hook every session. Routes to the rig... | `skills/n8n-official/using-n8n-skills-official/SKILL.md` |

## remotion

Upstream: [remotion-dev/skills](https://github.com/remotion-dev/skills) — Remotion licence (see upstream)

| Skill | What it does | Path |
|---|---|---|
| `remotion-best-practices` | Router for all Remotion skills | `skills/remotion/remotion-best-practices/SKILL.md` |
| `remotion-captions` | Transcribing, displaying and animating captions | `skills/remotion/remotion-captions/SKILL.md` |
| `remotion-create` | Create a new Remotion video | `skills/remotion/remotion-create/SKILL.md` |
| `remotion-docs` | Search Remotion documentation | `skills/remotion/remotion-docs/SKILL.md` |
| `remotion-elements` | Installs Elements, reusable video components such as titles, backgrounds, charts and caption styles, into a Remotion project with `npx remotion elements use`. Register... | `skills/remotion/remotion-elements/SKILL.md` |
| `remotion-interactivity` | Structures Remotion markup so layers, timing and styles are editable in Remotion Studio. Use when writing a new composition or restructuring existing markup. | `skills/remotion/remotion-interactivity/SKILL.md` |
| `remotion-license` | Answer Remotion licensing questions, create a project for checkout, open checkout for a configured license, and manage project members and invitations. | `skills/remotion/remotion-license/SKILL.md` |
| `remotion-maps` | Remotion Map animation knowledge | `skills/remotion/remotion-maps/SKILL.md` |
| `remotion-markup` | Content, animation and effects best practices | `skills/remotion/remotion-markup/SKILL.md` |
| `remotion-multimedia` | Interacting with Mediabunny | `skills/remotion/remotion-multimedia/SKILL.md` |
| `remotion-render` | Export a Remotion video, still image, or editable OpenTimelineIO timeline | `skills/remotion/remotion-render/SKILL.md` |
| `remotion-saas` | Build an app with Remotion | `skills/remotion/remotion-saas/SKILL.md` |
| `remotion-studio` | Preview a Remotion video | `skills/remotion/remotion-studio/SKILL.md` |
| `remotion-upgrade` | Upgrade Remotion, and related packages | `skills/remotion/remotion-upgrade/SKILL.md` |

## security

Upstream: [trailofbits/skills](https://github.com/trailofbits/skills) — CC BY-SA 4.0

| Skill | What it does | Path |
|---|---|---|
| `algorand-vulnerability-scanner` | Scans Algorand smart contracts for 11 common vulnerabilities including rekeying attacks, unchecked transaction fees, missing field validations, and access control issu... | `skills/security/building-secure-contracts/skills/algorand-vulnerability-scanner/SKILL.md` |
| `audit-prep-assistant` | Prepares codebases for security review using Trail of Bits' checklist. Helps set review goals, runs static analysis tools, increases test coverage, removes dead code, ... | `skills/security/building-secure-contracts/skills/audit-prep-assistant/SKILL.md` |
| `cairo-vulnerability-scanner` | Scans Cairo/StarkNet smart contracts for 6 critical vulnerabilities including felt252 arithmetic overflow, L1-L2 messaging issues, address conversion problems, and sig... | `skills/security/building-secure-contracts/skills/cairo-vulnerability-scanner/SKILL.md` |
| `code-maturity-assessor` | Systematic code maturity assessment using Trail of Bits' 9-category framework. Analyzes codebase for arithmetic safety, auditing practices, access controls, complexity... | `skills/security/building-secure-contracts/skills/code-maturity-assessor/SKILL.md` |
| `cosmos-vulnerability-scanner` | Scans Cosmos SDK blockchain modules and CosmWasm contracts for consensus-critical vulnerabilities — chain halts, fund loss, state divergence. 25 core + 16 IBC + 10 EVM... | `skills/security/building-secure-contracts/skills/cosmos-vulnerability-scanner/SKILL.md` |
| `guidelines-advisor` | Smart contract development advisor based on Trail of Bits' best practices. Analyzes codebase to generate documentation/specifications, review architecture, check upgra... | `skills/security/building-secure-contracts/skills/guidelines-advisor/SKILL.md` |
| `secure-workflow-guide` | Guides through Trail of Bits' 5-step secure development workflow. Runs Slither scans, checks special features (upgradeability/ERC conformance/token integration), gener... | `skills/security/building-secure-contracts/skills/secure-workflow-guide/SKILL.md` |
| `solana-vulnerability-scanner` | Scans Solana programs for 6 critical vulnerabilities including arbitrary CPI, improper PDA validation, missing signer/ownership checks, and sysvar spoofing. Use when a... | `skills/security/building-secure-contracts/skills/solana-vulnerability-scanner/SKILL.md` |
| `substrate-vulnerability-scanner` | Scans Substrate/Polkadot pallets for 7 critical vulnerabilities including arithmetic overflow, panic DoS, incorrect weights, and bad origin checks. Use when auditing S... | `skills/security/building-secure-contracts/skills/substrate-vulnerability-scanner/SKILL.md` |
| `token-integration-analyzer` | Token integration and implementation analyzer based on Trail of Bits' token integration checklist. Analyzes token implementations for ERC20/ERC721 conformity, checks f... | `skills/security/building-secure-contracts/skills/token-integration-analyzer/SKILL.md` |
| `ton-vulnerability-scanner` | Scans TON (The Open Network) smart contracts for 3 critical vulnerabilities including integer-as-boolean misuse, fake Jetton contracts, and forward TON without gas che... | `skills/security/building-secure-contracts/skills/ton-vulnerability-scanner/SKILL.md` |
| `differential-review` | Performs security-focused differential review of code changes. Adapts analysis depth to codebase size, uses git blame for context, calculates blast radius by counting ... | `skills/security/differential-review/skills/differential-review/SKILL.md` |
| `modern-python` | Configures Python projects with modern tooling (uv, ruff, ty). Use when creating projects, writing standalone scripts, or migrating from pip/Poetry/mypy/black. | `skills/security/modern-python/skills/modern-python/SKILL.md` |
| `implement-patch` | Use when a confirmed local bug needs an invariant-level fix, variant search, tests, and one local commit. | `skills/security/patching-bugs/skills/implement-patch/SKILL.md` |
| `patching-bugs` | Use when a known bug or falsifiable bug hypothesis in a local codebase needs a patch commit and reviewable proof report. | `skills/security/patching-bugs/skills/patching-bugs/SKILL.md` |
| `prove-patch` | Use when a local security patch commit needs independent scoped and three-arm proof. | `skills/security/patching-bugs/skills/prove-patch/SKILL.md` |
| `reproduce-bug` | Use when a named runtime or compiler bug in a local repository needs independent reproduction. | `skills/security/patching-bugs/skills/reproduce-bug/SKILL.md` |
| `validate-bug` | Use when a bug PoC package needs an independent rerun and judgment before patching. | `skills/security/patching-bugs/skills/validate-bug/SKILL.md` |
| `property-based-testing` | Writes, reviews, and debugs property-based tests — Hypothesis, fast-check, proptest, jqwik, rapid, and Echidna or Medusa for Solidity invariants. Use whenever tests sh... | `skills/security/property-based-testing/skills/property-based-testing/SKILL.md` |
| `adjudicate-regression` | Use when deciding whether source and live reproduction evidence establish a new regression or an exclusion. | `skills/security/regression-hunt/skills/adjudicate-regression/SKILL.md` |
| `hunt-regressions` | Use when discovering possible regressions from a pinned change and its callers before reproduction. | `skills/security/regression-hunt/skills/hunt-regressions/SKILL.md` |
| `prepare-regression` | Use when pinning before/after sources and collecting PR or commit context for a regression investigation. | `skills/security/regression-hunt/skills/prepare-regression/SKILL.md` |
| `regression-hunt` | Use when investigating regressions in PRs or commits, coordinating a regression campaign, or resuming saved progress. | `skills/security/regression-hunt/skills/regression-hunt/SKILL.md` |
| `replay-regression` | Use when independently verifying a supplied PoC against fresh live before/after deployments. | `skills/security/regression-hunt/skills/replay-regression/SKILL.md` |
| `report-regressions` | Use when assembling or refreshing an evidence-linked regression report from saved campaign decisions. | `skills/security/regression-hunt/skills/report-regressions/SKILL.md` |
| `reproduce-regression` | Use when deploying before/after systems and building a live-system PoC for a regression candidate. | `skills/security/regression-hunt/skills/reproduce-regression/SKILL.md` |
| `second-opinion` | Gets independent code reviews from Codex or Antigravity for uncommitted changes, branch diffs, and commits. Use when the user requests an external review, a second opi... | `skills/security/second-opinion/skills/second-opinion/SKILL.md` |
| `semgrep-rule-creator` | Creates custom Semgrep rules for detecting security vulnerabilities, bug patterns, and code patterns. Use when writing Semgrep rules or building custom static analysis... | `skills/security/semgrep-rule-creator/skills/semgrep-rule-creator/SKILL.md` |
| `semgrep-rule-variant-creator` | Creates language variants of existing Semgrep rules. Use when porting a Semgrep rule to specified target languages. Takes an existing rule and target languages as inpu... | `skills/security/semgrep-rule-variant-creator/skills/semgrep-rule-variant-creator/SKILL.md` |
| `codeql` | >- | `skills/security/static-analysis/skills/codeql/SKILL.md` |
| `sarif-parsing` | >- | `skills/security/static-analysis/skills/sarif-parsing/SKILL.md` |
| `semgrep` | >- | `skills/security/static-analysis/skills/semgrep/SKILL.md` |
| `supply-chain-risk-auditor` | Audits a project's dependencies for supply-chain risk: version-matched advisories for direct dependencies and the full lockfile tree, abandoned or archived upstreams, ... | `skills/security/supply-chain-risk-auditor/skills/supply-chain-risk-auditor/SKILL.md` |

## superpowers

Upstream: [obra/superpowers](https://github.com/obra/superpowers) — MIT

| Skill | What it does | Path |
|---|---|---|
| `brainstorming` | You MUST use this before any creative work - creating features, building components, adding functionality, modifying behavior, or planning anything new, in software or... | `skills/superpowers/brainstorming/SKILL.md` |
| `diagnosing-superpowers` | Use when a superpowers session went wrong and your human partner wants to know why — repeated work, ignored plans, stumbles, poor results, a skill that didn't fire, "i... | `skills/superpowers/diagnosing-superpowers/SKILL.md` |
| `dispatching-parallel-agents` | Use when facing 2+ independent tasks that can be worked on without shared state or sequential dependencies | `skills/superpowers/dispatching-parallel-agents/SKILL.md` |
| `executing-plans` | Use when executing an implementation plan in the current session as the implementer yourself — your human partner chose inline execution, or no subagent tool is available | `skills/superpowers/executing-plans/SKILL.md` |
| `finishing-a-development-branch` | Use when implementation is complete, all tests pass, and you need to decide how to integrate the work | `skills/superpowers/finishing-a-development-branch/SKILL.md` |
| `receiving-code-review` | Use when receiving code review feedback, before implementing suggestions, especially if feedback seems unclear or technically questionable - requires technical rigor a... | `skills/superpowers/receiving-code-review/SKILL.md` |
| `requesting-code-review` | Use when completing tasks, implementing major features, or before merging to verify work meets requirements | `skills/superpowers/requesting-code-review/SKILL.md` |
| `subagent-driven-development` | Use when executing implementation plans with independent tasks in the current session | `skills/superpowers/subagent-driven-development/SKILL.md` |
| `systematic-debugging` | Use when encountering any bug, test failure, or unexpected behavior, before proposing fixes | `skills/superpowers/systematic-debugging/SKILL.md` |
| `test-driven-development` | Use when implementing any feature or bugfix, before writing implementation code | `skills/superpowers/test-driven-development/SKILL.md` |
| `using-git-worktrees` | Use when starting feature work that needs isolation from current workspace or before executing implementation plans - ensures an isolated workspace exists via native t... | `skills/superpowers/using-git-worktrees/SKILL.md` |
| `using-superpowers` | Use when starting any conversation - establishes how to find and use skills, requiring skill invocation before ANY response including clarifying questions | `skills/superpowers/using-superpowers/SKILL.md` |
| `verification-before-completion` | Use when about to claim work is complete, fixed, or passing, before committing or creating PRs - requires running verification commands and confirming output before ma... | `skills/superpowers/verification-before-completion/SKILL.md` |
| `writing-plans` | Use when you have a spec or requirements for a multi-step task, before touching code | `skills/superpowers/writing-plans/SKILL.md` |
| `writing-skills` | Use when creating new skills, editing existing skills, or verifying skills work before deployment | `skills/superpowers/writing-skills/SKILL.md` |

## uiux

Upstream: [nextlevelbuilder/ui-ux-pro-max-skill](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) — MIT

| Skill | What it does | Path |
|---|---|---|
| `banner-design` | Design banners for social media, ads, website heroes, creative assets, and print. Multiple art direction options with optional generated or supplied visuals. Actions: ... | `skills/uiux/banner-design/SKILL.md` |
| `brand` | Brand voice, visual identity, messaging frameworks, asset management, brand consistency. Activate for branded content, tone of voice, marketing assets, brand complianc... | `skills/uiux/brand/SKILL.md` |
| `design` | Comprehensive design skill: brand identity, design tokens, UI styling, logo generation (55 styles, Gemini, Atlas Cloud, MuAPI, or MartLLM AI), corporate identity progr... | `skills/uiux/design/SKILL.md` |
| `design-system` | Token architecture, component specifications, and slide generation. Three-layer tokens (primitive→semantic→component), CSS variables, spacing/typography scales, compon... | `skills/uiux/design-system/SKILL.md` |
| `slides` | Create strategic HTML presentations with Chart.js, design tokens, responsive layouts, copywriting formulas, and contextual slide strategies. | `skills/uiux/slides/SKILL.md` |
| `ui-styling` | Create beautiful, accessible user interfaces with shadcn/ui components (built on Radix UI + Tailwind), Tailwind CSS utility-first styling, and canvas-based visual desi... | `skills/uiux/ui-styling/SKILL.md` |
| `ui-ux-pro-max` | UI/UX design intelligence for web, mobile, and desktop. This skill should be used when designing, building, reviewing, or fixing interfaces, including pages, component... | `skills/uiux/ui-ux-pro-max/SKILL.md` |

## vercel

Upstream: [vercel-labs/agent-skills](https://github.com/vercel-labs/agent-skills) — MIT (see upstream)

| Skill | What it does | Path |
|---|---|---|
| `vercel-composition-patterns` |  | `skills/vercel/composition-patterns/SKILL.md` |
| `deploy-to-vercel` | Deploy applications and websites to Vercel. Use when the user requests deployment actions like "deploy my app", "deploy and give me the link", "push this live", or "cr... | `skills/vercel/deploy-to-vercel/SKILL.md` |
| `vercel-react-best-practices` | React and Next.js performance optimization guidelines from Vercel Engineering. This skill should be used when writing, reviewing, or refactoring React/Next.js code to ... | `skills/vercel/react-best-practices/SKILL.md` |
| `vercel-react-native-skills` |  | `skills/vercel/react-native-skills/SKILL.md` |
| `vercel-react-view-transitions` | Guide for implementing smooth, native-feeling animations using React's View Transition API (`<ViewTransition>` component, `addTransitionType`, and CSS view transition ... | `skills/vercel/react-view-transitions/SKILL.md` |
| `vercel-cli-with-tokens` | Deploy and manage projects on Vercel using token-based authentication. Use when working with Vercel CLI using access tokens rather than interactive login — e.g. "deplo... | `skills/vercel/vercel-cli-with-tokens/SKILL.md` |
| `vercel-optimize` | Use for Vercel cost and performance optimization on deployed projects, especially Next.js, SvelteKit, Nuxt, and limited Astro apps. Collect Vercel metrics, usage, proj... | `skills/vercel/vercel-optimize/SKILL.md` |
| `web-design-guidelines` | Review UI code for Web Interface Guidelines compliance. Use when asked to "review my UI", "check accessibility", "audit design", "review UX", or "check my site against... | `skills/vercel/web-design-guidelines/SKILL.md` |
| `writing-guidelines` | Review docs/prose for Writing Guidelines compliance. Use when asked to "review my docs", "check writing style", "audit prose", "review docs voice and tone", or "check ... | `skills/vercel/writing-guidelines/SKILL.md` |

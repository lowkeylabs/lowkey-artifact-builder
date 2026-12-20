# Test-Driven Development

## Purpose and authority

Develop correct manufacturing Products with minimal unnecessary code, operator actions and computation. ARCHITECTURE.md, applicable Model DEFINITION.md files and the CLI README define contracts; HEAD and tests provide implementation evidence. CHANGEPLAN is temporary; FUTURE is nonnormative. Resolve meaningful conflicts before tests establish new behavior.

## Coherent capability cycle

1. Inspect HEAD, relevant specifications, implementation and tests. Credit existing behavior and identify the unmet requirement and its owner.
2. Specify the behavioral contract, including unsupported cases and compatibility. Resolve material ambiguity before RED.
3. Construct coordinated behavioral tests. Prefer one meaningful capability over separate cycles for helpers, parameters or incidental refactoring.
4. Observe RED against unchanged production code when the operator requests a separate RED checkpoint. Evaluate actual failures before GREEN. For an explicitly requested combined delivery, provide source and tests together and identify the intended RED boundary; do not claim RED was observed.
5. Implement the smallest coherent correct change. Refine tests or specifications only for justified contract decisions, not merely to obtain GREEN.
6. VERIFY focused behavior, applicable regression suites, Ruff, Pyright and manufacturing acceptance. Reconcile documentation and remaining work before closeout.

## Execution and delivery

All project execution is operator-managed. The assistant must not run tests, install dependencies or establish a remote development environment. Supply complete repository-relative files or requested patches in a ZIP. The operator installs, runs and reports results, and owns commits and pushes. Distinguish inspection, expected results and actual operator-reported evidence. A combined source/test delivery does not establish observed RED or GREEN.

## Test design

Test behavior at the narrowest meaningful owning boundary, not the smallest function or the entire inventory of current Features, Variants, Stages, Products or defaults. Assert exact inventories only when completeness is contractual. Use synthetic Models for generic infrastructure and real Models for manufacturing semantics. Use realistic minimal fixtures, preserve typing, and inspect actual APIs before writing tests. Prefer real geometry and external-tool acceptance when their behavior matters; mark expensive tests according to existing conventions. Mocks should represent actual contracts, not conceal integration defects.

Cover meaningful positive, negative, compatibility and boundary cases. For dependency changes verify producer selection, minimal execution, freshness, isolation and source-change propagation as applicable. For geometry verify registration, dimensions, occupied regions, color identity, and manufacturing correctness. Do not equate a visually correct rendering with correct physical geometry.

## Change types

- Bug: reproduce the actual failure and protect the corrected contract.
- Model or Feature: specify ownership, parameters, participation, Products and dependencies; test only relevant behavior.
- Variant: prefer sparse configuration and existing Feature tests; verify the new offering without freezing the catalog.
- CLI: test operator-visible behavior and structured errors; keep reusable operations below Click.
- Refactor: preserve behavior and use existing coverage; add tests only for meaningful gaps.

## Diagnose failures

Classify failures as production defects, obsolete or overspecified tests, fixture or typing errors, unresolved contracts, or environmental failures. Investigate clusters and shared causes before changing individual assertions. Invalid imports and invented APIs are not meaningful RED. Distinguish planning from consumption. Never weaken valid requirements to make tests pass. Unexpected invariant failures must remain distinguishable from expected operator errors.

## Verification and closeout

Recommend relevant local commands and acceptance cases, including focused tests, applicable slow/non-slow suites, Ruff and Pyright. Manufacturing acceptance must observe actual importer or slicer behavior where required. Report outstanding checks and limitations; do not declare completion from focused tests alone. Preserve Product identity, configuration, persistence, registration and dependency semantics unless explicitly revised. Update normative documents when contracts change, remove completed work from CHANGEPLAN, and suggest a concise Conventional Commit subject. The operator decides acceptance and commits.

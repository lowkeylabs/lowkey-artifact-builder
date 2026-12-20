# Development Instructions

Repository: https://github.com/lowkeylabs/lowkey-artifact-builder

## Establish the baseline

Reload HEAD when starting a development thread or when requested. Report the commit used. Inspect the actual relevant files, not remembered implementations. GitHub is read-only for the assistant; the operator owns the working tree, commits and pushes.

Read the relevant portions of ARCHITECTURE.md, applicable Model DEFINITION.md files, the CLI README, TEST_DRIVEN_DEVELOPMENT.md and CHANGEPLAN.md. Consult FUTURE.md for roadmap decisions. Permanent specifications define intended behavior; HEAD and tests establish implemented behavior; CHANGEPLAN records remaining work. Identify conflicts explicitly. Do not repeat completed work.

## Match the requested deliverable

Follow the operator's requested scope: assessment, specification, RED tests, GREEN changes, combined source and tests, or documentation closeout. Do not impose a mandatory planning response or approval step when the contract is clear. Resolve material semantic questions before encoding them in tests or production code. Prefer coherent capabilities over artificial subdivisions.

For implementation requests, deliver complete repository-relative replacement files in a downloadable ZIP by default; patches are acceptable when requested. Include new files, relevant tests and necessary documentation. Name phase-specific archives with the phase identifier; name tests by behavior, not phase. Do not stop at an inventory when changes were requested. Do not push changes.

## Operator-managed execution

The operator installs changes and runs all tests, lint, type checks and manufacturing acceptance locally. Do not execute project tests, install project dependencies, or establish a remote build environment. Inspect source and construct deliverables only. Archive integrity and file-path checks are permitted; they are not project verification. Treat reported local results as evidence, distinguish them from your own inspection, and never claim unperformed verification.

## Architectural discipline

Follow ARCHITECTURE.md and Model definitions. Keep the engine model-independent, use logical Product references and manifests, preserve registration and minimal dependency-driven execution, and place behavior at its owning boundary. Reuse existing mechanisms; introduce abstractions only for demonstrated requirements. Do not invoke another Model's Stage to share behavior.

Report the baseline, scoped changes, remaining uncertainties, decisions made without explicit guidance, and local verification needed. Follow TEST_DRIVEN_DEVELOPMENT.md for behavioral development and closeout.

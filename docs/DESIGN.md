# Design principles

This project is deliberately narrow: a dependency-free chatbot/dialogue
platform in pure Python (standard library only) — NLU pipeline, Naive Bayes
intent classification, slot filling, dialogue state machine, sessions,
analytics, CLI and API facade.

## What this is not

- Not a wrapper around a hosted LLM API, and not a framework for one.
- Not a pretrained model. Intent classification is trained from the data
  you give it, in code you can read end to end.
- No third-party packages, no network calls, no API keys.

## Principles

1. **Small enough to read.** Every stage of the pipeline is a plain Python
   module. If a behaviour surprises you, the cause is in this repository,
   not inside a dependency.
2. **Zero configuration to start.** Clone, run the CLI, read the example.
   Configuration exists for the cases that need it, not as a toll gate.
3. **Honest status.** Where a component is a prototype or a teaching-grade
   implementation, the docs say so plainly instead of implying production
   scale.
4. **Tested in integration.** Pipeline, state machine, sessions and the
   API facade are exercised together, not only unit by unit.

## Start here

1. Read `README.md` for the module map.
2. Run the CLI example from the README.
3. Read `docs/architecture.md`, then `docs/dialogue_design.md`.
4. Change one intent in the training data and re-run: the whole loop
   (train, classify, fill slots, advance state) stays visible.

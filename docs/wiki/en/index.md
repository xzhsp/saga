# Project Wiki Index

This index is the English entry point for the project wiki. It helps future design, implementation, and review work find the current knowledge structure quickly.

## Core Pages

- [overview.md](./overview.md)  
  Project overview, scope baseline, and the role of the wiki in the engineering workflow.

- [product-vision.md](./product-vision.md)  
  Product shape and experience goals, including why this project is a resident desktop agent instead of a large workbench UI.

- [architecture.md](./architecture.md)  
  High-level system architecture and layer boundaries across Desktop App, Agent Service, DeerFlow Adapter, Publishing Runtime, Safety Guard, and Storage.

- [system-components.md](./system-components.md)  
  Component responsibilities, interface boundaries, and decomposition rules.

- [runtime-and-safety.md](./runtime-and-safety.md)  
  Baseline rules for runtime control, action whitelisting, risk handling, human takeover, and execution evidence.

- [storage-model.md](./storage-model.md)  
  Persistence model covering SQLite metadata and local artifact storage.

- [roadmap-mvp.md](./roadmap-mvp.md)  
  MVP scope, delivery phases, initial capabilities, and explicit non-goals.

- [glossary.md](./glossary.md)  
  Shared vocabulary for future design and implementation discussions.

- [wiki-standards.md](./wiki-standards.md)  
  Wiki generation and maintenance standards, including bilingual mirroring, index rules, log rules, and future update workflow.

- [content-pipeline.md](./content-pipeline.md)  
  Content assembly pipeline from raw article input to a publish-ready draft package.

- [content-package.md](./content-package.md)  
  Canonical content package model covering title, summary, body, images, cover, and publishing metadata.

- [media-assets.md](./media-assets.md)  
  Image and media asset strategy covering user-supplied images, extracted article images, and template-based covers.

- [wechat-publishing-workflow.md](./wechat-publishing-workflow.md)  
  WeChat Official Account web publishing flow, including draft landing, editor-page filling, and human-confirmed publish boundaries.

- [publishing-safety.md](./publishing-safety.md)  
  Publishing safety rules for account state, login assumptions, draft saves, failure pauses, and the ban on automatic final publish.

- [implementation-modules.md](./implementation-modules.md)  
  Implementation-facing summary of module responsibilities, deployment shape, core functions, and development order.

- [repository-structure.md](./repository-structure.md)  
  Recommended repository layout for initializing the codebase and placing modules.

- [interface-contracts.md](./interface-contracts.md)  
  Interface contracts covering APIs, internal module calls, and publishing action interfaces.

- [skills-system.md](./skills-system.md)  
  Skills / prompt-tip management layer: `SKILL.md` structure, SkillRegistry matching, and prompt injection.

- [middleware.md](./middleware.md)  
  Pipeline middleware hook chain: before/after/on_error hooks and SafetyGuard / observability wiring.

- [memory.md](./memory.md)  
  Shallow memory layer: on-disk format for user preferences and domain constraints, plus match and injection policy.

- [observation.md](./observation.md)  
  Three-layer observation split (steps / verifier / middleware) and the responsibility boundary of SafetyBridgeMiddleware.

## Operational Pages

- [log.md](./log.md)  
  Append-only chronological record of design, decision, implementation, and wiki maintenance activity.

## Current Baseline

- Platform: `macOS`
- Product form: `resident desktop agent app`
- Initial domain: `content assembly and WeChat Official Account web draft publishing`
- Framework strategy: `use DeerFlow 2 as a replaceable orchestration layer, not as the whole product framework`
- Core constraints: `safety, observability, pauseability, replayability`

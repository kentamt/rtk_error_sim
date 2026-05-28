# Memory Table of Contents

This directory contains lessons learned, solutions to common issues, and documentation of major implementations completed during development.

**Note**: This memory system uses structured YAML frontmatter and canonical section headings for agent retrieval. See [DOCS.md](./DOCS.md) for implementation guidelines.

---

## Quick Reference

**🔍 SEARCH THIS SECTION FIRST** - Find solutions by symptom, task, or keyword

### Implementation Records

*What we've built and how we did it*

- Memory system architecture and setup → Check [Memory System Initial Setup](./memory_system_setup.md)
- v0.1 of the rtk_error_sim package: hidden mode vs reported status, state-machine + duration-hold hybrid, scintillation scaling, YAML deep-merge → Check [v0.1 Package Implementation Notes](./v0_1_package_implementation.md)

### Architectural Principles

*How we build things in this project*

- Memory documentation standards and templates → Check [DOCS.md](./DOCS.md)
- Memory-first development workflow → Check [Memory System Initial Setup](./memory_system_setup.md)
- Always distinguish public (reported) measurement view from evaluation (hidden mode + true bias) view — false-fix demands it → Check [v0.1 Package Implementation Notes](./v0_1_package_implementation.md)
- One-step events (JUMP/cycle slip) via `duration_range: [0,0]` + high exit rates rather than special-case transient hooks → Check [v0.1 Package Implementation Notes](./v0_1_package_implementation.md)

### Common Issues

*Problems we've solved with their solutions*

- "Stay in NORMAL_FIX forever" tests transition unexpectedly: deep-merge keeps default transitions when user supplies `{normal_fix: {}}`. Fix: per-from-mode override (replace, not merge) under `state_machine.transition_rate_per_sec` → Check [v0.1 Package Implementation Notes](./v0_1_package_implementation.md)
- Noise-scale assertion fails for 2D horizontal error: `|err_xy|` is Rayleigh, std ≈ 0.6551·σ_xy, not σ_xy → Check [v0.1 Package Implementation Notes](./v0_1_package_implementation.md)
- Pyright "Import could not be resolved" for newly-created sibling modules: editor-cache lag, not a real error. Verify with `python -c "import ..."` and pytest → Check [v0.1 Package Implementation Notes](./v0_1_package_implementation.md)

---

## All Memory Documents

### Setup & Configuration
- [memory_system_setup.md](./memory_system_setup.md) - Initial memory system setup

### Implementation Records
- [v0_1_package_implementation.md](./v0_1_package_implementation.md) - rtk_error_sim v0.1 architecture and lessons

### Documentation Standards
- [DOCS.md](./DOCS.md) - Memory documentation format and guidelines

---

## How to Use This Memory System

### For Developers

**Before starting work:**
1. Read this Quick Reference section
2. Search for relevant issues or patterns
3. Read the linked memory document
4. Apply the documented solution

**After solving a problem:**
1. Use `/documentmemory` command in Claude Code
2. Follow the prompts to document your solution
3. Update this TOC with a Quick Reference entry

### For AI Assistants

**Every task must start with:**
1. Reading `_memory/TOC.md` (this file)
2. Searching Quick Reference for relevant entries
3. Reading relevant memory documents
4. Applying documented solutions

**After solving novel issues:**
- Create new memory document via `/documentmemory`
- Add Quick Reference entry to this file

---

## Memory System Files

- **TOC.md** (this file) - Quick Reference index and navigation
- **DOCS.md** - Documentation standards and templates
- **memory_system_setup.md** - Setup documentation

---

*Last updated: 2026-05-28*

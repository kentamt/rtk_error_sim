# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

**Project**: rtk_error_sim (RTK-GNSS Positioning Fault Simulator)
**Description**: Python-based simulation package for generating realistic RTK-GNSS positioning errors for autonomous systems. Operates at the positioning-solution level, transforming ground-truth poses into corrupted GNSS-like measurements with realistic fault modes.
**Language**: Python
**Purpose**: Enable research and development of autonomous vehicles, mobile robots, fleet coordination, and localisation algorithms that must operate under degraded GNSS conditions (false Fix, Float, outage, scintillation, multipath, etc.).

See `doc/rtk_gnss_positioning_fault_simulator_design.md` for the full design specification.

---

## 🚨 MANDATORY MEMORY CHECK PROTOCOL 🚨

**⚠️ STOP: BEFORE ANY TROUBLESHOOTING ERRORS OR IMPLEMENTING NEW FEATURES - CHECK MEMORY FIRST ⚠️**

### STEP 1: ALWAYS READ `_memory/TOC.md` FIRST
- Before investigating ANY issue
- Before implementing ANY feature
- Before making ANY architectural decisions
- Before suggesting ANY solutions

### STEP 2: SEARCH THE QUICK REFERENCE
- Look for exact symptom matches
- Check implementation patterns
- Find related architectural guidance

### STEP 3: READ THE RELEVANT MEMORY DOCUMENT
- Follow documented solutions EXACTLY
- Use implementation insights and patterns
- Understand why previous decisions were made

### STEP 4: ONLY IF NO MEMORY EXISTS
- Proceed with investigation
- CREATE A NEW MEMORY DOCUMENT after solving

---

## ❌ COMMON MEMORY VIOLATION EXAMPLES ❌

**DON'T DO THESE** (violations we've seen repeatedly):

- ❌ Starting to investigate an error without checking `_memory/TOC.md` first
- ❌ Implementing a feature without checking if similar patterns exist in memory
- ❌ Solving an issue without documenting it afterward
- ❌ Ignoring architectural principles documented in memory
- [Add your project-specific anti-patterns here as they emerge]

**CRITICAL**: The memory system contains solutions to dozens of issues. Ignoring it wastes hours and repeats mistakes.

---

## Golden Rules

1. **🚨 MEMORY FIRST - NO EXCEPTIONS**: The memory check protocol above is MANDATORY. Any work that doesn't start with memory consultation violates this rule and wastes development time.

2. **Read Before Writing**: Always understand existing code before making changes. Check memory documents for context on architectural decisions.

3. **Test Your Changes**: Ensure all changes are tested before committing. Include verification steps in memory documents.

4. **Clear Communication**: Write code that is self-documenting with clear variable names and helpful comments.

5. **Follow Patterns**: Maintain consistency with existing code patterns. If you find a better pattern, document it in memory and refactor systematically.

6. **Security First**: Never commit secrets, API keys, or sensitive data. Use environment variables and configuration files.

7. **Document Lessons Learned**: After solving significant issues OR completing major implementations, add them to `_memory/` with proper documentation. See `_memory/DOCS.md` for standardized format requirements.

---

## Project Structure

```
rtk_error_sim/  # repo root
├── _memory/                    # Institutional memory system
│   ├── TOC.md                 # Quick Reference - CHECK THIS FIRST
│   ├── DOCS.md                # Documentation standards
│   └── *.md                   # Memory documents
├── .claude/
│   └── commands/
│       └── documentmemory.md  # /documentmemory slash command
├── doc/
│   └── rtk_gnss_positioning_fault_simulator_design.md  # Design spec
├── CLAUDE.md                  # This file
└── [Source code to be added per design spec section 5]
```

---

## Development Workflow

### Before Starting Any Work

1. **Consult Memory**: Read `_memory/TOC.md` and search for relevant issues/patterns
2. **Understand Context**: Read related memory documents to understand previous decisions
3. **Plan Approach**: Based on memory insights, plan your implementation

### During Development

1. **Follow Patterns**: Use architectural patterns documented in memory
2. **Write Clean Code**: Follow project conventions and best practices
3. **Test Continuously**: Verify your changes work as expected

### After Completing Work

1. **Document Significant Work**: Use `/documentmemory` for:
   - Issues that took > 30 minutes to solve
   - New features or architectural changes
   - Important decisions or patterns
   - Non-obvious solutions or workarounds

2. **Update TOC**: Ensure your memory document is added to `_memory/TOC.md` Quick Reference

3. **Review**: Check that documentation is complete and helpful for future reference

---

## Using the Memory System

### Quick Start

```bash
# Before investigating any issue:
cat _memory/TOC.md | grep "keyword"

# After solving an issue:
# In Claude Code, run:
/documentmemory
```

### Memory Document Types

- **incident**: Bugs, errors, and issues you've solved
- **implementation**: Features and systems you've built
- **pattern**: Best practices and architectural guidelines
- **decision**: Important technical decisions and trade-offs

See `_memory/DOCS.md` for complete documentation standards.

---

## Technology Stack

- **Language**: Python
- **Key dependencies (planned)**: NumPy, PyYAML, pandas (for CSV I/O), matplotlib (for visualization)
- **Optional integration**: ROS 2 (via wrapper package, not core)
- **Configuration**: YAML
- **Data exchange**: CSV (input ground-truth, output measurements)

---

## Common Commands

```bash
# (To be added once the package is scaffolded)
# Example planned CLI:
# rtk-error-sim run --input truth.csv --config configs/mining_open_pit.yaml --output measurements.csv --seed 42
# rtk-error-sim plot --truth truth.csv --measurements measurements.csv --output results/
```

---

## Getting Help

- **Memory System**: Check `_memory/TOC.md` for documented solutions
- **Documentation**: Review `_memory/DOCS.md` for standards and guidelines
- **Design Spec**: See `doc/rtk_gnss_positioning_fault_simulator_design.md`

---

## Notes for AI Assistants

- Always start by reading `_memory/TOC.md`
- Follow documented solutions exactly
- Create memory documents for significant work
- Update TOC.md when adding new memory documents
- Use the `/documentmemory` command for guided documentation
- Respect the Golden Rules above

---

*This file should be customized as the project evolves. Update it with project-specific information, conventions, and guidelines.*

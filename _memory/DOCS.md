# Memory Documentation Standards

This document defines the standardized format for all memory documentation to enable efficient agent retrieval and human readability.

## YAML Frontmatter (Required)

All memory documents must include structured metadata:

```yaml
---
id: filename_without_extension
title: Human Readable Title
type: implementation | incident | pattern | decision
date: YYYY-MM-DD
status: done | active | deprecated
severity: low | medium | high | critical  # incidents only
components: [component1, component2, etc.]
tags: [tag1, tag2, etc.]
summary: >
  One or two lines describing the content for agent context
---
```

## Canonical Section Headings

### For Implementation Documents
```markdown
## Overview
## What was implemented
## Architecture
## Implementation details
## Verification
## Lessons learned
## Related
```

### For Incident Documents
```markdown
## Problem
## Symptoms
## Root cause
## Fix
## Verification
## Prevention
## Related
```

### For Pattern Documents
```markdown
## Overview
## Context
## Pattern description
## Examples
## When to apply
## Anti-patterns
## Related
```

### For Decision Documents
```markdown
## Context
## Decision
## Consequences
## Alternatives Considered
## Related
```

## Document Types

- **implementation**: Features built, systems created, architectural improvements
- **incident**: Problems encountered and solutions implemented
- **pattern**: Best practices, methodologies, and architectural guidelines
- **decision**: Architectural decisions and trade-offs

## Canonical Component Names

Update this section to match your project architecture:

```yaml
components:
- core           # Core application logic
- utils          # Utility functions and helpers
- models         # Data models and schemas
- api            # API endpoints and interfaces
- config         # Configuration management
- tests          # Testing infrastructure
- docs           # Documentation
```

**Customize this list** to match your project's actual components.

## Common Tags

- `architecture` - Architectural decisions and patterns
- `bug-fix` - Bug fixes and corrections
- `refactoring` - Code refactoring and cleanup
- `performance` - Performance optimization
- `security` - Security-related changes
- `testing` - Test-related work
- `documentation` - Documentation improvements
- `setup` - Project setup and configuration
- `dependencies` - Dependency management
- `data-handling` - Data processing and management

**Customize this list** to match your project's common concerns.

## When to Create Memory Documents

1. **After solving significant issues** - Any problem that took substantial investigation (> 30 minutes)
2. **After completing major implementations** - New features, architectural changes
3. **When documenting patterns** - Best practices, guidelines, methodologies
4. **For architectural decisions** - Important trade-offs and design choices

## Writing Guidelines

1. **Clear summaries** - Make the summary immediately useful for agent context
2. **Complete sections** - Include all canonical sections, even if brief
3. **Code examples** - Include relevant code snippets where helpful
4. **Cross-references** - Link to related memory documents
5. **Concrete details** - Avoid vague descriptions; be specific about symptoms and solutions
6. **Searchable language** - Use terms developers would naturally search for
7. **Verification steps** - Include how to test or verify solutions

## File Naming Convention

Use snake_case for memory document filenames:

**Examples:**
- `memory_system_setup.md`
- `database_connection_issue.md`
- `api_authentication_implementation.md`
- `dependency_injection_pattern.md`

## Quality Checklist

Before considering a memory document complete, verify:

- [ ] YAML frontmatter is complete and valid
- [ ] All canonical sections for the document type are present
- [ ] Summary is clear and provides context
- [ ] Problem/solution is specific with examples
- [ ] Code snippets are included where relevant
- [ ] Document is added to TOC.md Quick Reference
- [ ] Related documents are cross-referenced
- [ ] Verification steps are included

---
description: Create a memory document for a solved issue or completed implementation
allowed-tools: ["Write", "Edit", "Read"]
---

Create a structured memory document for a recently solved issue or completed implementation and add it to the project's knowledge base.

This command will:
1. Guide you through creating a comprehensive memory document
2. Follow the established memory template format
3. Add the new documentation to the memory table of contents
4. Ensure knowledge is preserved for future reference

## When to Use

### For Issue Documentation
Use immediately after solving any significant issue, especially:
- Bugs that took more than 30 minutes to diagnose
- Configuration problems with unclear error messages
- Issues that required deep investigation or multiple attempts
- Problems that are likely to recur or affect other developers
- Any time you learn something non-obvious about the codebase

### For Implementation Documentation
Use after completing major implementations, especially:
- New architectural components or services
- Significant refactoring or system changes
- Complex features with multiple moving parts
- Implementations that others will need to understand or extend
- Architecture decisions that impact future development

## Memory Document Structure

The command will create a document with sections appropriate to the type:

### For Issue Documentation
#### Required Sections
- **Problem Description**: Clear, concise description of the issue
- **Symptoms Observed**: What the user/developer sees when the problem occurs
- **Root Cause Analysis**: Technical explanation of why the problem happens
- **Solution**: Step-by-step fix with code examples where applicable
- **Prevention Tips**: How to avoid this issue in the future

### For Implementation Documentation
#### Required Sections
- **Overview**: What was accomplished and why
- **Architecture Overview**: Key architectural decisions and components
- **Implementation Details**: Technical approach and key features
- **Lessons Learned**: Insights gained during development
- **Future Considerations**: Migration paths, improvements, or extensions

## File Naming Convention

Memory files are named using snake_case and should be descriptive:

### Issue Documentation:
- `component_feature_missing.md`
- `library_integration_issue.md`
- `data_serialization_bug.md`

### Implementation Documentation:
- `service_name_implementation.md`
- `feature_refactoring.md`
- `architecture_optimization.md`

## Integration with Memory System

The command will automatically:
- Create the memory document in `_memory/` directory
- Add an entry to `_memory/TOC.md` in the appropriate category
- Update the Quick Reference section with searchable patterns
- Follow the established template structure for the document type

## Best Practices

### Writing Effective Issue Documentation
- **Be Specific**: Include exact error messages, file paths, and symptoms
- **Include Context**: Explain when/how the issue typically occurs
- **Show Code**: Provide before/after code examples for clarity
- **Think Future**: Write for someone who has never seen this problem before
- **Test Instructions**: Verify that your solution steps actually work

### Writing Effective Implementation Documentation
- **Explain Decisions**: Document why specific architectural choices were made
- **Include Examples**: Show key code patterns and usage examples
- **Cover Tradeoffs**: Explain what was considered but not chosen
- **Future-Oriented**: Document migration paths and extension points
- **Performance Data**: Include benchmarks and optimization insights

## Workflow

When you invoke `/documentmemory`, the assistant will:

1. **Gather Information** - Ask about:
   - Document type (incident, implementation, pattern, or decision)
   - Problem/feature description
   - Key components affected
   - Relevant details based on type

2. **Create Document** - Generate a properly formatted document with:
   - Complete YAML frontmatter
   - All canonical sections
   - Code examples
   - Clear explanations

3. **Update TOC** - Add entries to `_memory/TOC.md`:
   - Quick Reference entry with searchable description
   - Link in appropriate category
   - Update last modified date

4. **Verify** - Check that:
   - All required sections are present
   - YAML frontmatter is valid
   - Document follows standards from DOCS.md
   - TOC has been updated

## Compliance

This command supports the project's memory-first development approach by ensuring that all significant work is properly documented and discoverable for future reference.

By using this command consistently, you help build the project's institutional knowledge and prevent future developers from:
- Re-solving the same problems
- Re-implementing existing architectural patterns
- Making the same mistakes during development
- Missing important implementation details when extending systems

---

**Remember**: Every significant issue solved or feature implemented should be documented. The memory system is only valuable if it's kept current and comprehensive.

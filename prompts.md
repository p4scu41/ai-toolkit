```markdown
Use Solo MCP to spawn Codex subagent to review PR #123. This should use the `toolkit-code-review` skill.
```

```markdown
Submit the Review as `Approve`, the Review body is a brief overview of the review.
```

```markdown
Post findings 1 and 2 as inline comment review (use the finding format used by the skill). Submit the Review as `Request changes`, the Review body is a brief overview of the review.
```

```markdown
Use Solo MCP to spawn parallel Claude Code Subagents to work on the tickets PROJ-123 and PROJ-456. For each task, use the `toolkit-implement` skill.
```

```markdown
Use Solo MCP to spawn a Codex subagent to review the branch `feature-branch`. This should use the `toolkit-code-review` skill. When it finishes, get the result and address any findings using the `toolkit-resolve-comments` skill.
```

```markdown
Write a documentation that a developer can follow to implement this package in their own project. The reader is a developer who has never used the package; the documentation succeeds if they can go from zero to a working integration without reading the source code or asking anyone for help. Write for scanning: clear headings, short explanations, and code over prose wherever code communicates better. Explain why a step or option matters when it isn't self-evident, so developers can adapt the examples to their own project rather than copying them blindly. Create a Markdown file with all the content.
```

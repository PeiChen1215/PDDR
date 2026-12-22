# Generator prompt (template)

You are implementing a Python function from the task below.

Task:

{{TASK}}

Context:

{{CONTEXT}}

{{#if HYPOTHESES}}
The following are preliminary risk hypotheses to consider while implementing.
They are hypotheses, not proven facts. Do not force a fix if it does not apply.

{{HYPOTHESES}}
{{/if}}

Return pure Python code only, no explanation, no markdown fence.

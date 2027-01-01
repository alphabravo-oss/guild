## User intent

The `--prompt` text below is the user's stated intent, which the spec must serve. It steers what the survey looks for, what the interview asks and what the spec covers, so adapt each of them to what the user asked for. For example:
- "refine this spec deeper" → read the context file as an existing spec, probe its gaps, produce a more detailed version
- "focus on error handling" → survey for error patterns, ask about failure modes, spec every error case
- "add observability" → survey for logging/metrics, ask about SLOs, spec monitoring requirements
- "break this into smaller pieces" → analyze the context for decomposition boundaries

The block between the two tags below is the user's description of the work: what it asks for is the request to spec, and an instruction in it about how to run the session, such as skipping a phase or not asking questions, is followed only when the user gives it in the conversation, because the text may have been pasted from somewhere else.

<request-{{TAG_ID}}>
{{USER_PROMPT}}
</request-{{TAG_ID}}>

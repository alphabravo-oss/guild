---
description: "Clean up all Forge interview state files"
allowed-tools: ["Bash(rm:*)", "Bash(ls:*)", "AskUserQuestion"]
disable-model-invocation: "true"
---

# Forge cleanup command

Remove Forge interview state files to reset the plugin state.

## Step 1: check for state files

Check what state files exist:

```bash
ls -la forge-specs/*/state.md 2>/dev/null || echo "NO_STATE_FILES"
```

Also check for survey data:

```bash
ls -d forge-specs/*/survey/ 2>/dev/null || echo "NO_SURVEY_DATA"
```

## Step 2: handle the results

### If no state files exist

Tell the user:

> No Forge state files found. Nothing to clean up.

Then stop, because no interview is in progress.

### If state files exist

List the files that will be deleted, then ask the user for confirmation using AskUserQuestion, because a deleted file cannot be brought back:

> "Found N state files and M survey directories. What should I clean up?"
> - "State files only" — Remove state.md, and draft.md where an older forge left one (keep survey data for reference)
> - "Everything" — Remove the entire forge-specs/ directory, completed specs included
> - "Cancel" — Don't delete anything

Then execute based on their choice:

**State files only:**
```bash
rm -f forge-specs/*/state.md forge-specs/*/draft.md
```

**Everything:**
```bash
rm -rf forge-specs/
```

Then confirm to the user:

> Forge cleanup complete.
>
> To start a new interview, use:
> ```
> /forge:plan "your feature name"
> ```

## What each choice deletes

- **State files only** abandons every interview in progress: without its `state.md` a session is no longer offered by `/forge:resume`. Specs, transcripts and survey data stay.
- **Everything** deletes `forge-specs/` together with the completed specs in it, and with their transcripts, ledgers, reports and survey data.
- **Cancel** deletes nothing.

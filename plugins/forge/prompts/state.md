---
active: true
engine: forge
version: "2.0.0"
phase: "R0_SURVEY"  # kept current by forge (see `forge status`); do not edit
max_questions: {{MAX_QUESTIONS}}  # 0 = no limit
started_at: "{{STARTED_AT}}"
spec_type: ""  # Set in the R-pre first look: GREENFIELD, MIGRATION, BUG_FIX, REFACTOR
entrypoint_node_id: ""  # Set in R2 INTERVIEW (brownfield only): flow-graph node ID where new work attaches, user-confirmed in references/brownfield.md R2 step 3
entrypoint_anchor: ""  # Set in R2 INTERVIEW (brownfield only): file:line of the confirmed entrypoint node's anchor
feature_name: "{{FEATURE_NAME}}"
feature_slug: "{{FEATURE_SLUG}}"
output_dir: "{{OUTPUT_DIR}}"
spec_path: "{{SPEC_PATH}}"
json_path: "{{JSON_PATH}}"
progress_path: "{{PROGRESS_PATH}}"
transcript_path: "{{TRANSCRIPT_PATH}}"
state_path: "{{STATE_PATH}}"
survey_dir: "{{SURVEY_DIR}}"
reality_path: "{{REALITY_PATH}}"
context_file: "{{CONTEXT_FILE}}"
no_survey: {{NO_SURVEY}}
first_principles: {{FIRST_PRINCIPLES}}
focus_dirs: "{{FOCUS_DIRS}}"
user_prompt: "{{USER_PROMPT}}"
---

{{INTERVIEW_PROMPT}}

# Getting test reports from CI

Use only tools the session already has: a CLI that is installed and signed in, or a connected MCP tool. Never ask for a token, never put credentials in a command or URL, and never call a CI API with `curl`. If nothing below works, say which tool would connect it and ask the user for the report file.

Download into a folder outside the project and never commit it:

```bash
dir="$(mktemp -d)"
```

`.qa/profile.json` may name the CI system: `"integrations": {"ci": "github" | "gitlab" | "jenkins"}`. `detect_stack.py` prints it under `integrations`.

## GitHub Actions (`gh`)

Check first: `gh auth status` and `gh repo view --json nameWithOwner`.

```bash
gh run list --branch main --workflow <workflow file or name> --limit 10 --json databaseId,conclusion,createdAt,headSha
gh run download <run id> --dir "$dir/<run id>" --pattern '*junit*'     # report artifacts; adjust the pattern to the artifact name
gh run view <run id> --log-failed                                      # no report artifact: the failed steps' logs
```

- `gh run view <run id> --json jobs` lists the jobs and their conclusions; `gh run list --status failure` lists only red runs.
- For history (`testcraft:detect-flake`), take runs of one branch and one workflow, and keep `createdAt` to order them oldest first.
- If no run uploads a JUnit report, say so: the user can add an upload step (`actions/upload-artifact`) for the report file.

## GitLab CI (`glab`)

Check first: `glab auth status`.

```bash
glab ci list --per-page 20 --output json                  # recent pipelines (ref, status, id), newest first
glab ci get --pipeline-id <pipeline id> --output json      # one pipeline's jobs and their status (non-interactive)
glab job artifact <ref> <job name> --path "$dir/<job>"     # artifacts of the latest pipeline on <ref>
glab ci trace <job id>                                     # job log when there is no report
```

GitLab keeps JUnit results declared under `artifacts:reports:junit`; when the job also keeps the file under `artifacts:paths`, `glab job artifact` downloads it.

## Jenkins

- A connected Jenkins MCP tool (its name contains `jenkins`): use its build-list, test-report or artifact tools.
- Otherwise ask the user for the JUnit file or the console log of the failed build. Do not log in or `curl` the Jenkins API.

## Other CI or a pasted log

Ask for the report file. A console log is enough for `testcraft:triage-failure`: extract one `{"test", "message"}` object per failure (see `parsers.md`).

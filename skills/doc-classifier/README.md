# DocClassifier · Sprint 32 preview

Extract the ZIP into a new directory. It contains one folder named doc-classifier. Open a terminal in that folder. Python 3.12 and a one-time dependency download are required. No web server, database or API credentials are needed.

## Quick start

Windows PowerShell

~~~powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -I -B scripts/run.py preview examples/inbox --label "Học bổng" --label "Hợp đồng"
~~~

Linux or macOS

~~~sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -I -B scripts/run.py preview examples/inbox --label "Học bổng" --label "Hợp đồng"
~~~

Expect scholarship.txt to match Học bổng and contract.txt to match Hợp đồng. Replace examples/inbox with a trusted folder and repeat --label for each candidate. Use --review to select numbers separated by commas, a for all, n to reject or Enter to skip. Add --output with a new .json path to save the report. Review records decisions only.

## Agent installation

Extract the ZIP into the project under .agents/skills for Codex or .claude/skills for Claude Code. Verify that doc-classifier/SKILL.md exists under that directory. Use a fresh folder and run the setup above there. Keep .venv out of source control. Start a new session in the project.

- Codex prompt — `$doc-classifier Preview the bundled examples using labels Học bổng and Hợp đồng.`
- Claude Code prompt — `/doc-classifier Preview the bundled examples using labels Học bổng and Hợp đồng.`

If the agent cannot run local Python, use the terminal commands. Agent output can reveal filenames and label decisions. For confidential data run directly in a trusted local terminal.

## Optional local model

From the installed folder, run in PowerShell with a fresh temporary directory.

~~~powershell
$dir = New-Item -ItemType Directory -Path (Join-Path $env:TEMP ([guid]::NewGuid().ToString()))
$model = Join-Path $dir.FullName "model.json"
$py = ".\.venv\Scripts\python.exe"
$digest = & $py -I -B scripts/run.py train examples/train.jsonl $model
if ($LASTEXITCODE -ne 0) { throw "Training failed" }
& $py -I -B scripts/run.py preview examples/inbox --model $model --sha256 $digest --review --output (Join-Path $dir.FullName "review.json")
$dir.FullName
~~~

The tiny synthetic training set demonstrates the workflow only. For your own model use permitted UTF-8 JSONL examples with text and labels fields. Keep the original digest and private model outside the skill. The vocabulary can expose training data. The digest checks integrity only. Use models you created yourself. Never include real examples, reports or model files when sharing this skill.

# ELSEWHERE — CrewAI Development Flow

This branch contains an initial CrewAI Flow scaffold for ELSEWHERE. Its intended responsibilities are asset/technical research, feature planning, review, and progress reporting.

## Inputs

- `work_item` — required; the question, feature, change, or development item.
- `focus_area` — optional; defaults to `all`. Accepted values: `all`, `research`, `planning`, `review`, `progress`.
- `review_depth` — optional; defaults to `standard`. Accepted values: `quick`, `standard`, `deep`.
- `write_mode` — optional; defaults to `report_only`. No other mode is currently permitted.

## Safety boundaries

- Reports are written locally to `reports/crewai-test/`.
- No GitHub write action is enabled in this first scaffold.
- GitHub is the only planned AMP integration. Its live action selectors must be discovered from the connected AMP workspace before wiring tools; action names must not be guessed.
- The flow does not claim to inspect source files unless repository content is supplied through a connected tool.
- Test values are held in `TEST_INPUTS` in `src/elsewhere_dev_crew/main.py`, not used as production defaults.
- Secrets belong in `.env`; never commit that file.

## Requirements and local setup

- Python >=3.10,<3.14 (Python 3.12 is a suitable starting point)
- `uv`
- An OpenAI API key and a CrewAI-supported OpenAI model identifier

The official CrewAI documentation currently lists v1.15.14 installation, quickstart, CLI, and skills guides. Follow those guides if the CLI behavior differs from these notes.

```bash
# Windows PowerShell: install uv if it is not already installed
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"

# macOS/Linux alternative:
# curl -LsSf https://astral.sh/uv/install.sh | sh

uv tool install crewai
npx skills add crewaiinc/skills
uv sync
```

Copy `.env.example` to `.env`, set `MODEL` to an OpenAI model identifier supported by the installed CrewAI/LiteLLM provider, and add `OPENAI_API_KEY`.

## Run

```bash
uv run elsewhere-dev-crew
# or
uv run python -m elsewhere_dev_crew.main
```

The command uses `TEST_INPUTS`. For a different request, instantiate `ElsewhereDevelopmentFlow`, assign a `DevelopmentRequest` to `flow.state.request`, and call `flow.kickoff()`.

## Evaluation and AMP

After local dependency installation, run the flow and verify the output. Then configure AMP tracing and create a formal evaluation suite. Do not treat a run as validated until `crewai run`, `crewai eval`, and trace inspection have actually succeeded.

Before connecting GitHub tools:
1. Run `crewai login` and complete browser confirmation.
2. Connect GitHub in CrewAI AMP integrations.
3. Prove the connection with a read-only action.
4. Use exact action selectors from the live integration catalog.
5. Keep writes disabled until the user approves a specific test write. If approved, enforce branch `crewai-agent-test` and path prefix `reports/crewai-test/` in code.

Deployment commands (not yet executed):

```bash
crewai deploy validate
crewai deploy create
crewai deploy status
```

## Implementation status

- [x] Bootstrap repository and create `crewai-agent-test` branch.
- [x] Add project conventions, package metadata, environment template, and initial Flow source.
- [ ] Install `uv`, CrewAI CLI, and official CrewAI skills in a Python 3.10–3.13 runtime.
- [ ] Compare/complete the CLI-generated scaffold and inspect its generated `AGENTS.md`.
- [ ] Execute the flow and repair any runtime issues.
- [ ] Add formal evaluations and inspect traces.
- [ ] Connect GitHub in AMP and verify read-only actions.
- [ ] Deploy to CrewAI AMP after validation and explicit approval.

The source has been committed, but it has not been executed or evaluated in a Python runtime yet. No AMP deployment has been created.

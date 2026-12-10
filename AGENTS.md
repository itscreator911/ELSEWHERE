# ELSEWHERE — Project Conventions

## Project context
ELSEWHERE is a peaceful first-person exploration and photography game for Windows. The experience prioritizes atmosphere, landscape exploration, photography, and discovery; it is not a combat or survival game.

The planned technology direction is Babylon.js + Havok, Electron, TypeScript, and Vite. Treat these as project decisions to verify against the repository as implementation evolves, not as proof that the stack already exists.

## CrewAI workflow conventions
- Use Python >=3.10,<3.14 and manage the environment with `uv`.
- Keep orchestration and deterministic validation in Flow methods; use Crews for research, synthesis, planning, and code-review reasoning.
- Required flow inputs must have no default and must include a description. Optional inputs must have a default and a description. Internal working state fields may have defaults without descriptions.
- Keep test values only in a `TEST_INPUTS` mapping. Never encode test data as production defaults.
- Configure the LLM explicitly through `MODEL`; do not rely on a framework default. Set request timeouts for LLM calls.
- Keep credentials in `.env`. Never commit secrets. Update `.env.example` whenever environment variables change.
- External writes are disabled by default. The first run must use report-only mode.
- Any future GitHub write must target branch `crewai-agent-test` and path prefix `reports/crewai-test/` unless the user explicitly approves a different target.
- Validate branch and path constraints in code before any write. Never rely only on agent prompt instructions for safety.
- Any external write must return and validate its resulting identifier; raise an error if it is missing.
- Do not claim an action succeeded until its tool response confirms success.
- Do not cache tools whose answers can change.
- Keep source URLs and evidence in research reports. Distinguish verified facts, assumptions, and recommendations.
- Run `crewai run` and `crewai eval` after meaningful behavior changes. Do not weaken evaluation criteria merely to obtain a passing grade.
- Inspect traces to confirm expected tool calls occurred.
- Ask before enabling real external writes, creating a deployment, publishing to an organization, or running paid model comparisons.

## Current guardrails
- Default `write_mode`: `report_only`.
- Test branch: `crewai-agent-test`.
- Test report directory: `reports/crewai-test/`.
- GitHub is the only planned external integration.

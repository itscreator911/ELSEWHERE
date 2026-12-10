from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

from crewai import Agent, Crew, LLM, Process, Task
from crewai.flow.flow import Flow, listen, start
from pydantic import BaseModel, Field

PROJECT_ROOT = Path(__file__).resolve().parents[2]
REPORT_ROOT = PROJECT_ROOT / "reports" / "crewai-test"

# Test values live here only; they are not production defaults.
TEST_INPUTS: dict[str, Any] = {
    "work_item": "Assess the first playable slice of The Old Forest and identify the highest-value next development tasks.",
    "focus_area": "all",
    "review_depth": "standard",
    "write_mode": "report_only",
}


class DevelopmentRequest(BaseModel):
    work_item: str = Field(description="The project question, feature, change, or development item to work on.")
    focus_area: str = Field(default="all", description="One of: research, planning, review, progress, or all.")
    review_depth: str = Field(default="standard", description="Review depth: quick, standard, or deep.")
    write_mode: str = Field(default="report_only", description="External write policy. The only enabled mode is report_only.")


class DevelopmentState(BaseModel):
    request: DevelopmentRequest | None = None
    report_markdown: str = ""
    report_path: str = ""


def _build_llm() -> LLM:
    model = os.getenv("MODEL", "").strip()
    if not model:
        raise RuntimeError("MODEL is required. Set it in .env; no implicit model default is allowed.")
    return LLM(
        model=model,
        api_key=os.getenv("OPENAI_API_KEY") or None,
        timeout=120,
        max_retries=2,
    )


def _project_context() -> str:
    return (
        "Project: ELSEWHERE, a peaceful first-person exploration and photography game for Windows. "
        "Core experience: atmospheric landscape exploration, photography, discovery, and solitude; "
        "no combat, enemies, survival meters, or forced quests. The intended technical direction is "
        "Babylon.js + Havok, Electron, TypeScript, and Vite, but verify the repository before treating "
        "that stack as implemented. Target hardware includes integrated Intel Iris Xe graphics, so "
        "performance budgets, LOD, instancing, culling, and careful lighting matter. "
        "The first region is The Old Forest: a woodland valley with meadows, mature tree clusters, "
        "rolling hills, a creek, bridge, rocks, cabin, trails, and viewpoints. Clearly label assumptions "
        "and do not invent repository facts."
    )


def _crew_for(request: DevelopmentRequest) -> Crew:
    llm = _build_llm()
    context = _project_context()

    researcher = Agent(
        role="Game Development Research Analyst",
        goal="Find useful, credible references and extract practical implications for ELSEWHERE.",
        backstory="You research game production, real-time rendering, environment art, performance, and player experience. You separate evidence from assumptions.",
        llm=llm,
        verbose=True,
        allow_delegation=False,
        max_iter=5,
    )
    planner = Agent(
        role="Technical Game Producer",
        goal="Turn the work item into a prioritized, feasible implementation plan.",
        backstory="You plan small, testable milestones for indie game teams and account for scope, dependencies, and hardware constraints.",
        llm=llm,
        verbose=True,
        allow_delegation=False,
        max_iter=5,
    )
    reviewer = Agent(
        role="Senior Game Code Reviewer",
        goal="Review available implementation context for correctness, maintainability, performance, and risks.",
        backstory="You are a cautious reviewer. You never claim to have inspected files or run tests unless evidence is provided.",
        llm=llm,
        verbose=True,
        allow_delegation=False,
        max_iter=5,
    )

    research_task = Task(
        description=(
            f"Work item: {request.work_item}\nFocus area: {request.focus_area}\n\n"
            f"{context}\n\n"
            "Research relevant technical or production considerations. If no web-search or repository tools are available, "
            "state that limitation and provide only clearly labeled baseline knowledge. Include source URLs when sources are used. "
            "Do not invent citations, benchmark results, repository files, or tool activity."
        ),
        expected_output="A concise research brief with findings, source URLs, implications, unknowns, and confidence labels.",
        agent=researcher,
    )
    planning_task = Task(
        description=(
            "Create a prioritized development plan for the work item. Use the research brief as input. "
            "Include objective, acceptance criteria, dependencies, implementation sequence, risks, and a practical test plan. "
            "Keep scope appropriate for a small team and the target integrated-GPU hardware."
        ),
        expected_output="A prioritized plan with small actionable tasks and measurable acceptance criteria.",
        agent=planner,
        context=[research_task],
    )
    review_task = Task(
        description=(
            f"Review depth: {request.review_depth}. Focus area: {request.focus_area}.\n"
            "Review the research and plan for unsupported claims, missing dependencies, scope risks, test gaps, "
            "performance risks, and contradictions with the ELSEWHERE project constraints. "
            "No source repository files are attached to this run unless explicitly supplied as input; do not pretend to inspect them. "
            "Return severity-ranked findings and specific corrections."
        ),
        expected_output="A severity-ranked review with evidence boundaries, risks, and actionable corrections.",
        agent=reviewer,
        context=[research_task, planning_task],
    )
    return Crew(
        agents=[researcher, planner, reviewer],
        tasks=[research_task, planning_task, review_task],
        process=Process.sequential,
        verbose=True,
    )


class ElsewhereDevelopmentFlow(Flow[DevelopmentState]):
    @start()
    def validate_request(self) -> dict[str, Any]:
        raw = self.state.request
        if raw is None:
            raise ValueError("A DevelopmentRequest must be supplied before running the flow.")
        if raw.focus_area not in {"all", "research", "planning", "review", "progress"}:
            raise ValueError("focus_area must be one of: all, research, planning, review, progress.")
        if raw.review_depth not in {"quick", "standard", "deep"}:
            raise ValueError("review_depth must be one of: quick, standard, deep.")
        if raw.write_mode != "report_only":
            raise PermissionError("Only report_only is enabled. External writes are disabled.")
        return raw.model_dump()

    @listen(validate_request)
    def run_development_crew(self, _validated: dict[str, Any]) -> str:
        assert self.state.request is not None
        result = _crew_for(self.state.request).kickoff()
        self.state.report_markdown = str(result)
        return self.state.report_markdown

    @listen(run_development_crew)
    def save_report(self, report: str) -> str:
        REPORT_ROOT.mkdir(parents=True, exist_ok=True)
        safe_name = "development-report.md"
        output_path = REPORT_ROOT / safe_name
        output_path.write_text(
            "# ELSEWHERE Development Report\n\n"
            f"**Work item:** {self.state.request.work_item if self.state.request else 'Unknown'}\n\n"
            f"**Focus:** {self.state.request.focus_area if self.state.request else 'all'}\n\n"
            f"**Mode:** report_only\n\n"
            "---\n\n"
            f"{report}\n",
            encoding="utf-8",
        )
        self.state.report_path = str(output_path)
        return self.state.report_path


def run() -> None:
    load_dotenv(PROJECT_ROOT / ".env")
    request = DevelopmentRequest(**TEST_INPUTS)
    flow = ElsewhereDevelopmentFlow()
    flow.state.request = request
    result = flow.kickoff()
    print(json.dumps({"status": "completed", "report_path": flow.state.report_path, "result": str(result)}, indent=2))


if __name__ == "__main__":
    run()

from __future__ import annotations

import argparse
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import TypedDict

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import END, START, StateGraph

ROOT = Path(__file__).resolve().parents[2]
REPORTS = ROOT / "reports" / "langgraph"


class WorkflowState(TypedDict, total=False):
    work_item: str
    context: str
    focus: str
    research: str
    plan: str
    review: str
    report: str


PROJECT_CONTEXT = """
ELSEWHERE is a peaceful first-person exploration and photography game for Windows.
The intended experience is atmospheric exploration, photography, discovery, and solitude.
It is not a combat, survival, or quest-driven game. The intended technology direction is
Babylon.js + Havok, Electron, TypeScript, and Vite; do not assume this stack is already
implemented unless repository evidence is supplied. The first planned region is The Old
Forest: a woodland valley with meadows, mature tree clusters, rolling hills, a creek,
bridge, rocks, cabin, trails, and viewpoints. The target PC includes integrated Intel
Iris Xe graphics, so performance and scope must be treated carefully.
""".strip()


def get_model() -> ChatOpenAI:
    if not os.getenv("OPENAI_API_KEY"):
        raise RuntimeError(
            "OPENAI_API_KEY is missing. Copy .env.example to .env and add your key locally."
        )
    return ChatOpenAI(
        model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        temperature=0.2,
        timeout=120,
        max_retries=2,
    )


def ask(model: ChatOpenAI, system: str, user: str) -> str:
    result = model.invoke(
        [
            SystemMessage(content=system),
            HumanMessage(content=user),
        ]
    )
    return str(result.content)


def research_node(state: WorkflowState) -> dict[str, str]:
    model = get_model()
    answer = ask(
        model,
        "You are the research analyst for an indie game project. Be evidence-conscious. "
        "Do not invent sources, URLs, benchmarks, repository files, or claims of browsing. "
        "This first version has no web-search or GitHub tools. Work only from the supplied "
        "context and your general knowledge; label general knowledge and unknowns clearly. "
        "Give practical implications, not generic advice.",
        f"Project context:\n{state.get('context', PROJECT_CONTEXT)}\n\n"
        f"Work item: {state['work_item']}\nFocus: {state.get('focus', 'all')}\n\n"
        "Produce a short research brief with: known context, relevant considerations, "
        "assumptions, unknowns requiring verification, and confidence levels.",
    )
    return {"research": answer}


def planning_node(state: WorkflowState) -> dict[str, str]:
    model = get_model()
    answer = ask(
        model,
        "You are a pragmatic technical producer for a small indie game team. "
        "Create a realistic, testable plan. Prioritize small milestones and measurable "
        "acceptance criteria. Do not assume access to files or tools not supplied.",
        f"Project context:\n{state.get('context', PROJECT_CONTEXT)}\n\n"
        f"Work item: {state['work_item']}\n\nResearch brief:\n{state['research']}\n\n"
        "Return: objective, prioritized tasks, dependencies, acceptance criteria, "
        "risks, and a test plan. Keep scope suitable for the stated hardware.",
    )
    return {"plan": answer}


def review_node(state: WorkflowState) -> dict[str, str]:
    model = get_model()
    answer = ask(
        model,
        "You are an independent senior reviewer. Challenge unsupported claims and "
        "identify missing dependencies, scope creep, technical risks, performance risks, "
        "and test gaps. Be direct. Never claim to have inspected source code or run tests.",
        f"Work item: {state['work_item']}\n\nResearch:\n{state['research']}\n\n"
        f"Plan:\n{state['plan']}\n\n"
        "Review the quality of this work. Rank findings by severity and state what evidence "
        "would be needed to resolve each uncertainty.",
    )
    return {"review": answer}


def report_node(state: WorkflowState) -> dict[str, str]:
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    report = (
        "# ELSEWHERE Development Report\n\n"
        f"**Generated:** {stamp}  \n"
        f"**Work item:** {state['work_item']}  \n"
        f"**Focus:** {state.get('focus', 'all')}  \n"
        "**Execution mode:** report-only; no repository files or GitHub data were changed.\n\n"
        "## Research brief\n\n"
        f"{state['research']}\n\n"
        "## Development plan\n\n"
        f"{state['plan']}\n\n"
        "## Independent review\n\n"
        f"{state['review']}\n"
    )
    REPORTS.mkdir(parents=True, exist_ok=True)
    safe_stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    path = REPORTS / f"report-{safe_stamp}.md"
    path.write_text(report, encoding="utf-8")
    return {"report": str(path)}


def build_graph():
    graph = StateGraph(WorkflowState)
    graph.add_node("research", research_node)
    graph.add_node("plan", planning_node)
    graph.add_node("review", review_node)
    graph.add_node("report", report_node)
    graph.add_edge(START, "research")
    graph.add_edge("research", "plan")
    graph.add_edge("plan", "review")
    graph.add_edge("review", "report")
    graph.add_edge("report", END)
    return graph.compile()


def main() -> None:
    load_dotenv(ROOT / ".env")
    parser = argparse.ArgumentParser(description="Run the ELSEWHERE development workflow.")
    parser.add_argument("work_item", help="What should the workflow research, plan, and review?")
    parser.add_argument(
        "--focus",
        default="all",
        choices=["all", "assets", "technical", "feature", "performance", "progress"],
    )
    parser.add_argument("--context", default=PROJECT_CONTEXT, help="Additional project context.")
    args = parser.parse_args()

    result = build_graph().invoke(
        {
            "work_item": args.work_item,
            "focus": args.focus,
            "context": args.context,
        }
    )
    print(f"Report saved to: {result['report']}")


if __name__ == "__main__":
    main()

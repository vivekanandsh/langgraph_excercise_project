# =============================================================================
# MindEase -- Mental Wellness Practice Coach  (LangGraph learning project, v2)
# =============================================================================
#
# You describe how you feel, how much time you have and where you are.
# A LangGraph workflow then:
#   1. screens the message for crisis language (safety first)
#   2. understands your mood (emotions + severity) with structured output
#   3. runs 4 specialist coaches IN PARALLEL: breathing, mindfulness,
#      movement and reflection / self-compassion
#   4. fans in and decides QUICK (<5 min) or DEEP (10-15 min) session,
#      respecting the time you have
#   5. builds a step-by-step plan, which you can follow with a guided timer
#
# LANGGRAPH CONCEPTS COVERED
#   State (Pydantic, nested models)   - typed data flowing through the graph
#   Nodes                             - one job per function
#   Conditional edges                 - safety routing and quick/deep routing
#   Conditional FAN-OUT               - a router returning a list of nodes
#   Parallel execution + fan-in       - 4 coaches, then one decision node
#   Structured output                 - no fragile json.loads parsing
#   Streaming (stream_mode="updates") - live progress in the terminal
#
# GRAPH
#
#   START -> safety_screen --(crisis words)--------------------> crisis_support -> END
#                 |                                                 ^
#           understand_mood --(model flags a safety concern)--------+
#                 |
#     +-----------+-------------+----------------+
#   breathing  mindfulness   movement       reflection      (parallel)
#     +-----------+-------------+----------------+
#                 |
#          pick_best_practice --(quick)--> quick_practice -> END
#                             \-(deep)---> deep_practice  -> END
#
# RUN
#   python mental_wellness_graph.py              interactive app
#   python mental_wellness_graph.py --graph      print the graph as Mermaid
#   python mental_wellness_graph.py --feeling "I can't sleep" --minutes 10
#
# This is a self-care tool, not medical advice or a substitute for professional care.
# =============================================================================

from __future__ import annotations

import argparse
import json
import operator
import os
import re
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Annotated, Literal, Optional

from dotenv import load_dotenv
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field
from rich import box
from rich.align import Align
from rich.console import Console, Group
from rich.markup import escape
from rich.panel import Panel
from rich.progress import BarColumn, Progress, TextColumn, TimeRemainingColumn
from rich.prompt import IntPrompt, Prompt
from rich.rule import Rule
from rich.table import Table
from rich.text import Text

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
load_dotenv()

console = Console()
APP_NAME = "MindEase"
MODEL_NAME = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")
SESSIONS_DIR = Path(os.getenv("WELLNESS_SESSIONS_DIR", "wellness_sessions"))

# Support lines (Singapore). Verified Dec 2026; IMH's old 6389 2222 line was
# replaced by national mindline 1771 in June 2025.
SUPPORT_LINES = [
    ("Emergency ambulance (Singapore)", "995", "or go to the nearest A&E"),
    ("Samaritans of Singapore (SOS)", "1767", "24 hours - call, or WhatsApp CareText 9151 1767"),
    ("national mindline 1771", "1771", "24 hours - call, WhatsApp 6669 1771, or mindline.sg"),
    ("Outside Singapore", "findahelpline.com", "free, local crisis lines in most countries"),
]
SUPPORT_FOOTER = "Need to talk to someone now?  SOS 1767  ·  mindline 1771  ·  Emergency 995"

# =============================================================================
# Structured outputs
# =============================================================================


class MoodAnalysis(BaseModel):
    acknowledgement: str = Field(description="1-2 warm, validating sentences speaking directly to the user")
    emotions: list[str] = Field(description="1-3 likely emotions, single words, e.g. ['stressed', 'tired']")
    severity: Literal["MILD", "MODERATE", "HIGH"]
    core_need: str = Field(description="What would help most, in a few words, e.g. 'calm a racing mind'")
    safety_concern: bool = Field(description="True ONLY if there are signs of suicidal thoughts, self-harm, "
                                             "harm to others, abuse, or a medical emergency")


class Practice(BaseModel):
    name: str = Field(description="Name of the practice, e.g. 'Box Breathing'")
    minutes: float = Field(description="Duration in minutes")
    steps: list[str] = Field(description="3-4 short, clear steps")
    why_it_helps: str = Field(description="One sentence on why this helps this person")


class Decision(BaseModel):
    needs_deep_session: bool
    lead_approach: Literal["breathing", "mindfulness", "movement", "reflection"]
    reason: str = Field(description="One friendly sentence explaining the choice")


class PlanStep(BaseModel):
    title: str = Field(description="Short step title, e.g. 'Settle: Box Breathing'")
    minutes: float
    instruction: str = Field(description="Clear, warm, second-person instructions (2-4 sentences)")


class WellnessPlan(BaseModel):
    title: str
    intro: str = Field(description="One encouraging sentence before starting")
    steps: list[PlanStep]
    closing: str = Field(description="A kind closing affirmation (1-2 sentences)")
    carry_forward_tip: str = Field(description="One small, practical tip for the rest of the day")


# =============================================================================
# State
# =============================================================================


class WellnessState(BaseModel):
    # inputs
    user_feeling: str = ""
    minutes_available: int = 10
    setting: str = "At home"
    # results
    crisis_detected: bool = False
    mood: Optional[MoodAnalysis] = None
    breathing: Optional[Practice] = None
    mindfulness: Optional[Practice] = None
    movement: Optional[Practice] = None
    reflection: Optional[Practice] = None
    needs_deep_session: bool = False
    lead_approach: str = ""
    practice_reason: str = ""
    session_type: str = ""          # quick | deep | crisis
    plan: Optional[WellnessPlan] = None
    messages: Annotated[list[str], operator.add] = []


# =============================================================================
# LLM (created lazily so the file can be imported and tested without a key)
# =============================================================================

_llm = None


def get_llm():
    global _llm
    if _llm is None:
        from langchain_openai import ChatOpenAI
        _llm = ChatOpenAI(model=MODEL_NAME, temperature=0.7)
    return _llm


def set_llm(llm) -> None:
    global _llm
    _llm = llm


def ask_structured(schema, prompt: str):
    return get_llm().with_structured_output(schema).invoke(prompt)


def context(state: WellnessState) -> str:
    mood = state.mood
    lines = [f"The user says: \"{state.user_feeling}\"",
             f"Time available: {state.minutes_available} minutes",
             f"Where they are: {state.setting}"]
    if mood:
        lines.append(f"Emotions: {', '.join(mood.emotions)} | Severity: {mood.severity} | Need: {mood.core_need}")
    return "\n".join(lines)


# =============================================================================
# Nodes
# =============================================================================

CRISIS_PATTERNS = re.compile(
    r"suicid|kill(ing)? myself|end (it all|my life)|take my (own )?life|self[- ]?harm|"
    r"hurt(ing)? myself|cut(ting)? myself|want to die|wanna die|better off dead|"
    r"better off without me|no reason to live|don'?t want to (live|be alive|wake up|exist)|overdose",
    re.IGNORECASE,
)


def safety_screen(state: WellnessState) -> dict:
    """Deterministic first check: never send crisis messages to a breathing exercise."""
    hit = bool(CRISIS_PATTERNS.search(state.user_feeling))
    return {"crisis_detected": hit, "messages": [f"[safety_screen] crisis_language={hit}"]}


def understand_mood(state: WellnessState) -> dict:
    mood = ask_structured(MoodAnalysis, (
        "You are a compassionate mental wellness assistant (not a therapist).\n"
        f"{context(state)}\n\n"
        "Acknowledge their feeling warmly without clichés, identify likely emotions, rate severity "
        "(MILD = everyday low mood/stress, MODERATE = clearly struggling, HIGH = overwhelmed, panicky "
        "or unable to cope), and name what would help most. If the message is vague (e.g. 'not good'), "
        "be gentle and assume MILD unless there are signs otherwise."
    ))
    flag = " safety_concern=True" if mood.safety_concern else ""
    return {"mood": mood, "messages": [f"[understand_mood] severity={mood.severity} "
                                       f"emotions={', '.join(mood.emotions)}{flag}"]}


def _coach(role: str, ask: str, field: str):
    def node(state: WellnessState) -> dict:
        practice = ask_structured(Practice, (
            f"You are a {role}.\n{context(state)}\n\n"
            f"Suggest ONE specific {ask} that suits their feelings, time and place "
            "(keep it discreet if they are at work or in public; nothing strenuous). "
            "Use simple, kind language."
        ))
        return {field: practice, "messages": [f"[suggest_{field}] {practice.name} ({practice.minutes:g} min)"]}
    node.__name__ = f"suggest_{field}"
    return node


suggest_breathing = _coach("breathing exercise specialist", "breathing technique with exact counts", "breathing")
suggest_mindfulness = _coach("mindfulness and meditation guide", "mindfulness or grounding exercise", "mindfulness")
suggest_movement = _coach("gentle movement and body wellness coach", "gentle stretch or movement", "movement")
suggest_reflection = _coach("self-compassion and journaling coach",
                            "reflection, self-compassion or journaling prompt", "reflection")


def pick_best_practice(state: WellnessState) -> dict:
    options = "\n\n".join(
        f"{label.upper()}: {p.name} ({p.minutes:g} min) - {p.why_it_helps}"
        for label, p in [("breathing", state.breathing), ("mindfulness", state.mindfulness),
                         ("movement", state.movement), ("reflection", state.reflection)] if p
    )
    decision = ask_structured(Decision, (
        "You are a wellness decision system.\n"
        f"{context(state)}\n\nSpecialist suggestions:\n{options}\n\n"
        "Decide whether this person needs a QUICK practice (under 5 min, for mild/moderate feelings) "
        "or a DEEP session (10-15 min, for high stress, anxiety or overwhelm), and which approach "
        "should lead the session."
    ))
    deep = decision.needs_deep_session or state.mood.severity == "HIGH"
    reason = decision.reason
    if deep and state.minutes_available < 10:  # respect the user's time
        deep = False
        reason += f" Since you have about {state.minutes_available} minutes, here's a short version for now."
    return {"needs_deep_session": deep, "lead_approach": decision.lead_approach, "practice_reason": reason,
            "messages": [f"[pick_best_practice] deep={deep} lead={decision.lead_approach}"]}


def route_after_screen(state: WellnessState) -> str:
    return "crisis_support" if state.crisis_detected else "understand_mood"


COACH_NODES = ["suggest_breathing", "suggest_mindfulness", "suggest_movement", "suggest_reflection"]


def route_after_mood(state: WellnessState):
    if state.mood and state.mood.safety_concern:
        return "crisis_support"
    return COACH_NODES  # returning a list = run these nodes in parallel


def route_after_decision(state: WellnessState) -> str:
    return "deep" if state.needs_deep_session else "quick"


def _suggestions(state: WellnessState) -> str:
    return "\n".join(
        f"{label}: {p.name} - " + " / ".join(p.steps)
        for label, p in [("BREATHING", state.breathing), ("MINDFULNESS", state.mindfulness),
                         ("MOVEMENT", state.movement), ("REFLECTION", state.reflection)] if p
    )


def quick_practice(state: WellnessState) -> dict:
    plan = ask_structured(WellnessPlan, (
        "You are a friendly wellness coach.\n"
        f"{context(state)}\nLead approach: {state.lead_approach}\n\n"
        f"Specialist suggestions:\n{_suggestions(state)}\n\n"
        "Create a SHORT practice of 3-4 steps, total under 5 minutes, led by the lead approach and "
        "borrowing the best of the others. Give every step its minutes. Be warm and easy to follow."
    ))
    return {"plan": plan, "session_type": "quick",
            "messages": [f"[quick_practice] {len(plan.steps)} steps, {sum(s.minutes for s in plan.steps):g} min"]}


def deep_practice(state: WellnessState) -> dict:
    plan = ask_structured(WellnessPlan, (
        "You are a compassionate wellness coach.\n"
        f"{context(state)}\nLead approach: {state.lead_approach}\n\n"
        f"Specialist suggestions:\n{_suggestions(state)}\n\n"
        f"Create a DEEPER session of 10-{min(15, state.minutes_available)} minutes in 4 phases, in order: "
        "'Settle' (breathing), 'Ground' (mindfulness), 'Release' (movement), 'Reflect' (self-compassion). "
        "Start each step title with the phase name. Give every step its minutes and clear, warm instructions."
    ))
    return {"plan": plan, "session_type": "deep",
            "messages": [f"[deep_practice] {len(plan.steps)} phases, {sum(s.minutes for s in plan.steps):g} min"]}


def crisis_support(state: WellnessState) -> dict:
    """No LLM here on purpose: a fixed, safe, caring response."""
    return {"session_type": "crisis", "messages": ["[crisis_support] showed support lines"]}


# =============================================================================
# Graph
# =============================================================================


def build_graph():
    g = StateGraph(WellnessState)
    g.add_node("safety_screen", safety_screen)
    g.add_node("understand_mood", understand_mood)
    g.add_node("suggest_breathing", suggest_breathing)
    g.add_node("suggest_mindfulness", suggest_mindfulness)
    g.add_node("suggest_movement", suggest_movement)
    g.add_node("suggest_reflection", suggest_reflection)
    g.add_node("pick_best_practice", pick_best_practice)
    g.add_node("quick_practice", quick_practice)
    g.add_node("deep_practice", deep_practice)
    g.add_node("crisis_support", crisis_support)

    g.add_edge(START, "safety_screen")
    g.add_conditional_edges("safety_screen", route_after_screen, ["crisis_support", "understand_mood"])
    g.add_conditional_edges("understand_mood", route_after_mood, ["crisis_support", *COACH_NODES])
    for node in COACH_NODES:                                   # fan-in: waits for all 4
        g.add_edge(node, "pick_best_practice")
    g.add_conditional_edges("pick_best_practice", route_after_decision,
                            {"quick": "quick_practice", "deep": "deep_practice"})
    g.add_edge("quick_practice", END)
    g.add_edge("deep_practice", END)
    g.add_edge("crisis_support", END)
    return g.compile()


app = build_graph()

NODE_LABELS = {
    "safety_screen": "Safety check",
    "understand_mood": "Understanding how you feel",
    "suggest_breathing": "Breathing coach",
    "suggest_mindfulness": "Mindfulness guide",
    "suggest_movement": "Movement coach",
    "suggest_reflection": "Self-compassion coach",
    "pick_best_practice": "Choosing the best approach",
    "quick_practice": "Building your quick practice",
    "deep_practice": "Building your deeper session",
    "crisis_support": "Finding support for you",
}


def run_wellness_check(feeling: str, minutes: int = 10, setting: str = "At home",
                       show_progress: bool = True) -> WellnessState:
    """Run the graph, streaming live progress, and return the final state."""
    values: dict = {"user_feeling": feeling, "minutes_available": minutes, "setting": setting, "messages": []}
    status = console.status("[cyan]Starting...", spinner="dots") if show_progress else None
    if status:
        status.start()
    try:
        for update in app.stream(values.copy(), stream_mode="updates"):
            for node, changes in update.items():
                for key, val in (changes or {}).items():
                    values[key] = values.get(key, []) + val if key == "messages" else val
                if show_progress:
                    console.print(f"  [green]✓[/] {NODE_LABELS.get(node, node)}")
                    status.update(f"[cyan]Working on your practice...")
    finally:
        if status:
            status.stop()
    return WellnessState.model_validate(values)


# =============================================================================
# Presentation
# =============================================================================

SEVERITY_STYLE = {"MILD": ("green", "Mild"), "MODERATE": ("yellow", "Moderate"), "HIGH": ("red", "High")}
APPROACH_ICON = {"breathing": "🌬", "mindfulness": "🧘", "movement": "🤸", "reflection": "💛"}


def fmt_min(m: float) -> str:
    secs = round(m * 60)
    mins, rest = divmod(secs, 60)
    if not mins:
        return f"{rest} sec"
    return f"{mins} min" + (f" {rest} sec" if rest else "")


def show_header() -> None:
    title = Text(f"🌿  {APP_NAME}", style="bold green")
    title.append("  ·  Mental Wellness Practice Coach", style="bold white")
    body = Group(
        Align.center(title),
        Align.center(Text("Tell me how you're feeling and I'll build a short, personal practice for you.",
                          style="dim")),
    )
    console.print(Panel(body, box=box.ROUNDED, border_style="green", padding=(1, 2)))


def show_crisis(state: WellnessState) -> None:
    table = Table(box=box.SIMPLE_HEAVY, show_header=False, padding=(0, 1))
    table.add_column(style="bold")
    table.add_column(style="bold cyan", no_wrap=True)
    table.add_column(style="dim")
    for name, number, note in SUPPORT_LINES:
        table.add_row(name, number, note)
    msg = Text.assemble(
        ("Thank you for telling me. ", "bold"),
        "What you're going through sounds really painful, and you deserve support from a real person "
        "right now - not just an exercise on a screen.\n\n"
        "Please reach out to one of these services. They're free and answered by trained people:",
    )
    console.print(Panel(Group(msg, table, Text(
        "\nIf you're in immediate danger, call 995 or go to your nearest A&E.\n"
        "If you can, let someone you trust know how you're feeling and ask them to stay with you.",
        style="italic")), title="[bold]You don't have to go through this alone[/]",
        border_style="magenta", box=box.ROUNDED, padding=(1, 2)))


def show_result(state: WellnessState, debug: bool = False) -> None:
    if state.session_type == "crisis":
        show_crisis(state)
        return

    mood, plan = state.mood, state.plan
    color, label = SEVERITY_STYLE[mood.severity]
    deep = state.session_type == "deep"

    # 1. How you're feeling
    chips = Text()
    for e in mood.emotions:
        chips.append(f" {e} ", style="black on bright_cyan")
        chips.append("  ")
    info = Table.grid(padding=(0, 2))
    info.add_row(Text("Intensity", style="dim"), Text(f"● {label}", style=f"bold {color}"))
    info.add_row(Text("What may help", style="dim"), Text(mood.core_need))
    info.add_row(Text("Session", style="dim"),
                 Text("Deeper session (10-15 min)" if deep else "Quick practice (under 5 min)", style="bold"))
    console.print()
    console.print(Panel(Group(Text(mood.acknowledgement, style="italic"), Text(), chips, Text(), info,
                              Text(), Text(state.practice_reason, style="dim")),
                        title="[bold]How you're feeling[/]", border_style=color, box=box.ROUNDED, padding=(1, 2)))

    # 2. What the specialists suggested
    coaches = Table(box=box.SIMPLE_HEAD, header_style="bold", expand=True, padding=(0, 1))
    coaches.add_column("Approach", no_wrap=True)
    coaches.add_column("Practice", style="bold")
    coaches.add_column("Time", justify="right", no_wrap=True)
    coaches.add_column("Why it helps", style="dim", ratio=2)
    for key in ("breathing", "mindfulness", "movement", "reflection"):
        p: Practice = getattr(state, key)
        star = " ★" if key == state.lead_approach else ""
        coaches.add_row(f"{APPROACH_ICON[key]} {key.title()}{star}", p.name, fmt_min(p.minutes), p.why_it_helps)
    console.print(Panel(coaches, title="[bold]Ideas from your 4 coaches[/]  [dim](★ leads your session)[/]",
                        border_style="blue", box=box.ROUNDED))

    # 3. The plan
    steps = Table(box=box.ROUNDED, header_style="bold white on dark_green", expand=True, show_lines=True)
    steps.add_column("#", justify="center", width=3)
    steps.add_column("Step", style="bold green", ratio=1)
    steps.add_column("Time", justify="right", no_wrap=True)
    steps.add_column("What to do", ratio=3)
    for i, s in enumerate(plan.steps, 1):
        steps.add_row(str(i), s.title, fmt_min(s.minutes), s.instruction)
    total = sum(s.minutes for s in plan.steps)
    console.print(Panel(Group(Text(plan.intro, style="italic"), Text(), steps,
                              Align.right(Text(f"Total: about {fmt_min(total)}", style="bold"))),
                        title=f"[bold]🌿 {plan.title}[/]", border_style="green", box=box.HEAVY, padding=(1, 2)))

    # 4. Closing
    console.print(Panel(Group(Text(plan.closing, style="bold"), Text(),
                              Text.assemble(("💡 For later today: ", "bold yellow"), plan.carry_forward_tip)),
                        border_style="yellow", box=box.ROUNDED, padding=(1, 2)))

    if debug:
        log = Table(title="Behind the scenes (graph trace)", box=box.MINIMAL, title_style="dim", style="dim")
        log.add_column("Step", justify="right")
        log.add_column("Node output")
        for i, m in enumerate(state.messages, 1):
            log.add_row(str(i), escape(m))
        console.print(log)


def show_footer() -> None:
    console.print(Align.center(Text(SUPPORT_FOOTER, style="dim magenta")))
    console.print(Align.center(Text("MindEase is a self-care tool, not medical advice or a substitute "
                                    "for professional care.", style="dim")))


# =============================================================================
# Guided session with timers
# =============================================================================


def guided_session(plan: WellnessPlan) -> bool:
    """Walk through each step with an optional countdown. Returns True if completed."""
    console.print(Rule("[bold green]Guided session[/]  [dim]Enter = start timer · s = skip · q = stop[/]"))
    for i, step in enumerate(plan.steps, 1):
        console.print(Panel(step.instruction, title=f"[bold]Step {i}/{len(plan.steps)} · {step.title}[/]",
                            subtitle=fmt_min(step.minutes), border_style="green", box=box.ROUNDED, padding=(1, 2)))
        choice = Prompt.ask("  Ready?", choices=["", "s", "q"], default="", show_choices=False,
                            show_default=False).lower()
        if choice == "q":
            console.print("  [dim]Stopped. Even a few moments of care count.[/]")
            return False
        if choice == "s":
            continue
        seconds = max(10, int(step.minutes * 60))
        try:
            with Progress(TextColumn("  [green]{task.description}"), BarColumn(bar_width=40),
                          TimeRemainingColumn(), console=console, transient=True) as progress:
                task = progress.add_task(step.title, total=seconds)
                for _ in range(seconds):
                    time.sleep(1)
                    progress.advance(task)
            console.print(f"  [green]✓[/] {step.title} done")
        except KeyboardInterrupt:
            console.print("  [dim]Timer skipped.[/]")
    console.print(Panel(Text("You finished your practice. Well done for taking this time for yourself. 🌿",
                             justify="center"), border_style="green", box=box.ROUNDED))
    return True


# =============================================================================
# Saving and history
# =============================================================================


def save_session(state: WellnessState, mood_before: Optional[int], mood_after: Optional[int],
                 completed: bool) -> Optional[Path]:
    if state.session_type == "crisis" or not state.plan:
        return None
    SESSIONS_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now()
    plan, mood = state.plan, state.mood
    md = [f"# {plan.title}", "",
          f"*{stamp:%A, %d %B %Y · %H:%M}*", "",
          f"**You said:** \"{state.user_feeling}\"  ",
          f"**Emotions:** {', '.join(mood.emotions)} · **Intensity:** {mood.severity.title()} · "
          f"**Session:** {state.session_type.title()}  "]
    if mood_before is not None:
        after = f" → after: {mood_after}/10" if mood_after is not None else ""
        md.append(f"**Mood:** before: {mood_before}/10{after}  ")
    md += ["", f"> {mood.acknowledgement}", "", plan.intro, "", "## Your practice", ""]
    for i, s in enumerate(plan.steps, 1):
        md += [f"### {i}. {s.title} ({fmt_min(s.minutes)})", s.instruction, ""]
    md += ["## Closing", plan.closing, "", f"**For later today:** {plan.carry_forward_tip}", "", "---",
           f"*{SUPPORT_FOOTER}*"]
    path = SESSIONS_DIR / f"{stamp:%Y%m%d_%H%M%S}_{state.session_type}_session.md"
    path.write_text("\n".join(md), encoding="utf-8")

    record = {"time": stamp.isoformat(timespec="seconds"), "feeling": state.user_feeling,
              "severity": mood.severity, "emotions": mood.emotions, "session": state.session_type,
              "practice": plan.title, "mood_before": mood_before, "mood_after": mood_after,
              "completed": completed}
    with (SESSIONS_DIR / "history.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(record) + "\n")
    return path


def show_history(limit: int = 10) -> None:
    file = SESSIONS_DIR / "history.jsonl"
    if not file.exists():
        console.print("  [dim]No sessions yet. Your first one will appear here.[/]")
        return
    rows = [json.loads(line) for line in file.read_text(encoding="utf-8").splitlines() if line.strip()][-limit:]
    t = Table(title="Your recent sessions", box=box.ROUNDED, header_style="bold")
    for col in ("When", "You said", "Intensity", "Practice", "Mood"):
        t.add_column(col)
    for r in rows:
        color = SEVERITY_STYLE.get(r["severity"], ("white", ""))[0]
        mood = ""
        if r.get("mood_before") is not None:
            mood = f"{r['mood_before']}"
            if r.get("mood_after") is not None:
                diff = r["mood_after"] - r["mood_before"]
                arrow = "[green]▲[/]" if diff > 0 else "[red]▼[/]" if diff < 0 else "="
                mood += f" → {r['mood_after']} {arrow}"
        t.add_row(r["time"][5:16].replace("T", " "), r["feeling"][:30], f"[{color}]{r['severity'].title()}[/]",
                  r["practice"], mood)
    console.print(t)


# =============================================================================
# CLI
# =============================================================================

TIME_OPTIONS = {"1": 3, "2": 5, "3": 10, "4": 15}
SETTINGS = {"1": "At my desk / at work", "2": "At home", "3": "In bed, winding down", "4": "Out and about / in public"}


def ask_choice(question: str, options: dict, default: str) -> str:
    console.print(f"\n  [bold]{question}[/]")
    console.print("  " + "   ".join(f"[cyan]{k}[/] {v}" for k, v in options.items()))
    return Prompt.ask("  Choose", choices=list(options), default=default)


def check_api_key() -> None:
    key = os.getenv("OPENAI_API_KEY", "")
    if not key or key.startswith("sk-your"):
        console.print("[red]OPENAI_API_KEY is not set.[/] Copy .env.example to .env and add your key.")
        sys.exit(1)


def one_session(debug: bool) -> None:
    console.print(Rule(style="green"))
    feeling = ""
    while len(feeling) < 2:
        feeling = Prompt.ask("\n  [bold green]How are you feeling right now?[/]").strip()
    if feeling.lower() in ("quit", "exit", "q"):
        raise SystemExit

    mood_before = None
    if not CRISIS_PATTERNS.search(feeling):
        minutes = {"1": 3, "2": 5, "3": 10, "4": 15}[ask_choice("How much time do you have?",
                                                                 {k: f"{v} min" for k, v in TIME_OPTIONS.items()},
                                                                 "3")]
        setting = SETTINGS[ask_choice("Where are you?", SETTINGS, "2")]
        mood_before = IntPrompt.ask("\n  [bold]On a scale of 1 (very low) to 10 (great), how's your mood?[/]",
                                    choices=[str(i) for i in range(1, 11)], default=5, show_choices=False)
    else:
        minutes, setting = 10, "Unknown"

    console.print()
    try:
        state = run_wellness_check(feeling, minutes, setting)
    except Exception as e:  # keep the app alive on network / API errors
        console.print(f"\n  [red]Sorry, something went wrong:[/] {e}\n  Please check your connection and API key.")
        return

    show_result(state, debug)
    if state.session_type == "crisis":
        return

    completed, mood_after = False, None
    if Prompt.ask("\n  Start the guided session with timers now?", choices=["y", "n"], default="y") == "y":
        completed = guided_session(state.plan)
        mood_after = IntPrompt.ask("\n  [bold]How's your mood now (1-10)?[/]",
                                   choices=[str(i) for i in range(1, 11)], default=mood_before, show_choices=False)
        diff = mood_after - mood_before
        if diff > 0:
            console.print(f"  [green]Your mood went up by {diff} point{'s' if diff > 1 else ''}. Lovely. 🌱[/]")
        else:
            console.print("  [dim]That's okay. Some days are heavier, and showing up for yourself still matters.[/]")

    path = save_session(state, mood_before, mood_after, completed)
    if path:
        console.print(f"\n  [dim]💾 Saved your practice to[/] [cyan]{path}[/]")


def main() -> None:
    parser = argparse.ArgumentParser(description=f"{APP_NAME} - Mental Wellness Practice Coach")
    parser.add_argument("--feeling", help="Run once for this feeling and exit")
    parser.add_argument("--minutes", type=int, default=10, choices=[3, 5, 10, 15])
    parser.add_argument("--setting", default="At home")
    parser.add_argument("--debug", action="store_true", help="Show the graph trace")
    parser.add_argument("--graph", action="store_true", help="Print the graph as Mermaid and exit")
    args = parser.parse_args()

    if args.graph:
        print(app.get_graph().draw_mermaid())
        return

    check_api_key()
    show_header()

    if args.feeling:
        state = run_wellness_check(args.feeling, args.minutes, args.setting)
        show_result(state, args.debug)
        save_session(state, None, None, False)
        show_footer()
        return

    try:
        while True:
            console.print("\n  [cyan]1[/] New practice   [cyan]2[/] My history   [cyan]q[/] Quit")
            pick = Prompt.ask("  Choose", choices=["1", "2", "q"], default="1")
            if pick == "q":
                break
            if pick == "2":
                show_history()
                continue
            one_session(args.debug)
            show_footer()
    except (KeyboardInterrupt, EOFError, SystemExit):
        pass
    console.print("\n  [green]Take care of yourself. 🌿 Goodbye![/]\n")


if __name__ == "__main__":
    main()

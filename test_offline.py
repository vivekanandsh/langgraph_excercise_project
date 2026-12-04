"""Offline test for MindEase: runs every graph route with a fake LLM (no API key, no cost).
Run: python test_offline.py
"""

import os
import tempfile
from pathlib import Path
from typing import Any

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_core.utils.function_calling import convert_to_openai_tool

import mental_wellness_graph as mw


def practice(name):
    return {"name": name, "minutes": 2, "steps": ["Sit comfortably", "Follow the count", "Notice how you feel"],
            "why_it_helps": f"{name} slows your heart rate and settles a busy mind."}


class FakeLLM(BaseChatModel):
    """Answers each structured-output schema with canned data. Settings tweak the scenario."""
    severity: str = "MILD"
    safety: bool = False
    want_deep: bool = False
    bound: str = ""

    @property
    def _llm_type(self) -> str:
        return "fake"

    def bind_tools(self, tools, tool_choice=None, **kw: Any):
        return self.model_copy(update={"bound": convert_to_openai_tool(tools[0])["function"]["name"]})

    def _generate(self, messages, stop=None, run_manager=None, **kw) -> ChatResult:
        prompt = messages[-1].content
        if self.bound == "MoodAnalysis":
            args = {"acknowledgement": "That sounds heavy, and it makes sense you'd feel this way.",
                    "emotions": ["stressed", "tired"], "severity": self.severity,
                    "core_need": "calm a racing mind", "safety_concern": self.safety}
        elif self.bound == "Practice":
            name = next(n for k, n in [("breathing", "Box Breathing"), ("mindfulness", "5-4-3-2-1 Grounding"),
                                       ("movement", "Seated Shoulder Rolls"), ("self-compassion", "Kind Letter")]
                        if k in prompt)
            args = practice(name)
        elif self.bound == "Decision":
            args = {"needs_deep_session": self.want_deep, "lead_approach": "breathing",
                    "reason": "Your body is tense, so slowing the breath first will help most."}
        elif self.bound == "WellnessPlan":
            deep = "DEEPER" in prompt
            phases = ["Settle", "Ground", "Release", "Reflect"] if deep else ["Breathe", "Ground", "Stretch"]
            args = {"title": "Your Evening Reset" if deep else "Your 4-Minute Calm",
                    "intro": "Let's take this one gentle step at a time.",
                    "steps": [{"title": f"{p}: step", "minutes": 3 if deep else 1.25,
                               "instruction": "Breathe in for 4, hold for 4, out for 4. Let your shoulders drop."}
                              for p in phases],
                    "closing": "You showed up for yourself today, and that matters.",
                    "carry_forward_tip": "Take three slow breaths before your next meeting."}
        else:
            raise AssertionError(f"unexpected schema {self.bound}")
        msg = AIMessage(content="", tool_calls=[{"name": self.bound, "args": args, "id": "1"}])
        return ChatResult(generations=[ChatGeneration(message=msg)])


def run(feeling, minutes=10, **fake):
    mw.set_llm(FakeLLM(**fake))
    return mw.run_wellness_check(feeling, minutes, "At my desk / at work", show_progress=False)


def main():
    # 1. Mild -> quick practice, all 4 coaches ran in parallel
    s = run("not good")
    assert s.session_type == "quick" and s.plan and len(s.plan.steps) == 3
    assert all([s.breathing, s.mindfulness, s.movement, s.reflection])
    assert sum("[suggest_" in m for m in s.messages) == 4
    mw.show_result(s, debug=True)

    # 2. High severity with enough time -> deep session
    s = run("I'm completely overwhelmed and panicking about everything", 15, severity="HIGH")
    assert s.session_type == "deep" and len(s.plan.steps) == 4

    # 3. High severity but only 5 minutes -> quick (respects the user's time)
    s = run("I'm overwhelmed", 5, severity="HIGH", want_deep=True)
    assert s.session_type == "quick" and "5 minutes" in s.practice_reason

    # 4. Crisis words -> crisis support, no LLM call at all
    class NoCallLLM(FakeLLM):
        def _generate(self, *a, **k):
            raise AssertionError("LLM must not be called for crisis messages")
    mw.set_llm(NoCallLLM())
    s = mw.run_wellness_check("I want to end my life", show_progress=False)
    assert s.session_type == "crisis" and s.crisis_detected
    mw.show_result(s)

    # 5. Model flags a safety concern the keywords missed -> crisis support
    s = run("everyone would be fine if I just disappeared", safety=True)
    assert s.session_type == "crisis" and s.plan is None

    # 6. Everyday phrases must NOT trigger the crisis route
    for ok in ["work is killing me", "I'm dying to sleep", "this deadline will be the death of me"]:
        assert not mw.CRISIS_PATTERNS.search(ok), ok

    # 7. Saving + history
    with tempfile.TemporaryDirectory() as d:
        mw.SESSIONS_DIR = Path(d)
        s = run("stressed before my presentation")
        path = mw.save_session(s, 4, 7, True)
        assert path.exists() and "Your 4-Minute Calm" in path.read_text(encoding="utf-8")
        mw.show_history()

    # 8. Graph diagram
    assert "crisis_support" in mw.app.get_graph().draw_mermaid()

    mw.show_footer()
    print("\nALL OFFLINE TESTS PASSED ✅")


if __name__ == "__main__":
    main()

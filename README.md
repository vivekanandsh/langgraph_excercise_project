# MindEase: Mental Wellness Practice Coach (LangGraph v2)

You describe how you feel, how much time you have and where you are. A LangGraph workflow
checks for crisis language first, understands your mood, asks 4 specialist coaches in parallel,
then builds a quick (under 5 min) or deeper (10-15 min) practice that you can follow with guided timers.

## Setup
```bash
pip install -r requirements.txt
cp .env.example .env          # add your OpenAI key
python test_offline.py        # optional: tests every route without using your key
python mental_wellness_graph.py
```

## Options
```bash
python mental_wellness_graph.py --debug                    # also show the graph trace
python mental_wellness_graph.py --graph                    # print the graph as Mermaid
python mental_wellness_graph.py --feeling "I can't sleep" --minutes 10 --setting "In bed, winding down"
```

## Graph
```
START -> safety_screen --(crisis words)------------------> crisis_support -> END
              |                                               ^
        understand_mood --(model flags safety concern)--------+
              |
  breathing | mindfulness | movement | reflection        (run in parallel)
              |
       pick_best_practice --quick--> quick_practice -> END
                          \--deep--> deep_practice  -> END
```

## What's new compared with v1
| Area | v1 | v2 |
|---|---|---|
| Safety | none | keyword screen + model check, routes to crisis support lines (no LLM) |
| Inputs | feeling only | feeling, time available, where you are, mood 1-10 |
| Coaches | 3 | 4 (adds reflection and self-compassion) |
| Parsing | `json.loads` (could fail) | structured output with Pydantic models |
| Severity | printed only | used for routing, and the time you have is respected |
| Output | plain text | Rich panels, emotion tags, coach table, step table with timings |
| Extras | none | live progress, guided timers, mood before/after, saved Markdown sessions, history |

## Concepts covered
Pydantic state with nested models · nodes · conditional edges · conditional fan-out (a router
returning a list) · parallel execution and fan-in · structured output · streaming updates.

> MindEase is a self-care tool, not medical advice or a substitute for professional care.
> Singapore: SOS 1767 (24h, WhatsApp 9151 1767) · national mindline 1771 (24h, WhatsApp 6669 1771) · Emergency 995.
> Elsewhere: findahelpline.com

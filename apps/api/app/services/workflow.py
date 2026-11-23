"""Bounded research, analysis, and verification.

Filtering and deduplication stay in ordinary code. These three steps only
attach a short note from the mock model. They do not browse, buy, or call Ollama.
"""


class FixtureModel:
    def __init__(self) -> None:
        self.calls = 0

    def run(self, task: str = "", *args, **kwargs) -> str:
        del task, args, kwargs
        self.calls += 1
        return "Checked the supplied demo fixtures. No live model was called."


def _swarm_available() -> bool:
    try:
        import swarms
        from swarms import Agent

        return callable(Agent) and swarms.__name__ == "swarms"
    except Exception:
        return False


def bounded_review(task: str, titles: list[str], max_calls: int = 3) -> dict:
    model = FixtureModel()
    swarm_used = _swarm_available()
    steps = []
    for role in ("research", "analysis", "verification"):
        if model.calls >= max_calls:
            break
        steps.append(
            {
                "role": role,
                "note": model.run(task),
                "titles": titles[:5],
            }
        )
    return {"provider": "mock", "swarm": swarm_used, "llm_calls": model.calls, "steps": steps}

"""A scripted stand-in for the Anthropic client, so agent tests run offline."""

import copy
from types import SimpleNamespace


def text(value):
    return SimpleNamespace(type="text", text=value)


def tool_use(name, arguments=None, id="toolu_1"):
    return SimpleNamespace(type="tool_use", id=id, name=name, input=arguments or {})


def reply(*blocks):
    stop = "tool_use" if any(b.type == "tool_use" for b in blocks) else "end_turn"
    return SimpleNamespace(content=list(blocks), stop_reason=stop)


class FakeClient:
    def __init__(self, *responses):
        self.responses = list(responses)
        self.requests = []
        self.messages = self

    def create(self, **kwargs):
        # Snapshot: the agent keeps appending to the same messages list.
        self.requests.append(copy.deepcopy(kwargs))
        return self.responses.pop(0)

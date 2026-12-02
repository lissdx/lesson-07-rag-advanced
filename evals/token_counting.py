"""TokenCounter: the calls and tokens of each model, as OpenAI reports them in its responses (design D4).

The eval gives its OpenAI client an HTTP client with `count_response` as its
response hook, so every call of query and of the judges is counted without a
change to any strategy:

    OpenAIClient(http_client=DefaultHttpxClient(event_hooks={"response": [token_counter.count_response]}))
"""

import json
import threading
from dataclasses import dataclass

import httpx2


@dataclass(frozen=True)
class ModelTokens:
    """The calls of one model in a run and their tokens; the output tokens hold the reasoning tokens."""

    model: str  # as OpenAI names it in the response
    calls: int
    input_tokens: int
    output_tokens: int  # reasoning tokens included, as OpenAI counts them
    reasoning_tokens: int


class TokenCounter:
    """Adds up the `usage` of every successful JSON response, per model; yapypl calls handlers from worker threads."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._counts: dict[str, list[int]] = {}  # model -> [calls, input, output, reasoning]

    def count_response(self, response: httpx2.Response) -> None:
        """The response hook: count the response when it is a success whose JSON body has `model` and `usage`."""
        if not response.is_success:
            return
        response.read()  # the client reads the body right after the hook anyway
        try:
            body = json.loads(response.content)
        except ValueError:
            return
        usage = body.get("usage") if isinstance(body, dict) else None
        model = body.get("model") if isinstance(body, dict) else None
        if not isinstance(usage, dict) or not isinstance(model, str):
            return
        input_tokens = usage.get("input_tokens", usage.get("prompt_tokens", 0)) or 0
        output_tokens = usage.get("output_tokens", 0) or 0
        reasoning_tokens = (usage.get("output_tokens_details") or {}).get("reasoning_tokens", 0) or 0
        with self._lock:
            counts = self._counts.setdefault(model, [0, 0, 0, 0])
            counts[0] += 1
            counts[1] += input_tokens
            counts[2] += output_tokens
            counts[3] += reasoning_tokens

    def take(self) -> tuple[ModelTokens, ...]:
        """Return the counts since the last take, by model name, and start anew."""
        with self._lock:
            counts, self._counts = self._counts, {}
        return tuple(ModelTokens(model, *counts[model]) for model in sorted(counts))

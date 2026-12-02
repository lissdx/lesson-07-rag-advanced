"""Tests of TokenCounter, as the response hook of an OpenAI client over a mock transport; no network is used."""

import httpx2
import openai
import pytest
from openai import DefaultHttpxClient
from openai import OpenAI as OpenAIClient

from evals.token_counting import ModelTokens, TokenCounter

RESPONSES_BODY = {
    "id": "resp_1",
    "object": "response",
    "created_at": 0,
    "model": "gpt-6-luna-2026-11-01",
    "output": [],
    "usage": {
        "input_tokens": 120,
        "input_tokens_details": {"cached_tokens": 0},
        "output_tokens": 900,
        "output_tokens_details": {"reasoning_tokens": 800},
        "total_tokens": 1020,
    },
}
EMBEDDINGS_BODY = {
    "object": "list",
    "data": [{"object": "embedding", "index": 0, "embedding": [0.1, 0.2]}],
    "model": "text-embedding-3-large",
    "usage": {"prompt_tokens": 7, "total_tokens": 7},
}


def create_openai_client(token_counter: TokenCounter, status_code: int = 200) -> OpenAIClient:
    def answer(request: httpx2.Request) -> httpx2.Response:
        if status_code != 200:
            return httpx2.Response(status_code, json={"error": {"message": "server error"}})
        body = EMBEDDINGS_BODY if request.url.path.endswith("/embeddings") else RESPONSES_BODY
        return httpx2.Response(200, json=body)

    http_client = DefaultHttpxClient(
        transport=httpx2.MockTransport(answer), event_hooks={"response": [token_counter.count_response]}
    )
    return OpenAIClient(api_key="test", base_url="http://openai.test/v1", http_client=http_client, max_retries=0)


def test_token_counter_counts_the_calls_and_tokens_of_each_model():
    token_counter = TokenCounter()
    client = create_openai_client(token_counter)
    client.responses.create(model="gpt-6-luna", input="a question")
    client.responses.create(model="gpt-6-luna", input="another question")
    client.embeddings.create(model="text-embedding-3-large", input=["a question"], encoding_format="float")
    assert token_counter.take() == (
        ModelTokens("gpt-6-luna-2026-11-01", calls=2, input_tokens=240, output_tokens=1800, reasoning_tokens=1600),
        ModelTokens("text-embedding-3-large", calls=1, input_tokens=7, output_tokens=0, reasoning_tokens=0),
    )


def test_token_counter_take_starts_anew():
    token_counter = TokenCounter()
    create_openai_client(token_counter).responses.create(model="gpt-6-luna", input="a question")
    token_counter.take()
    assert token_counter.take() == ()


def test_token_counter_counts_no_failed_response():
    token_counter = TokenCounter()
    with pytest.raises(openai.InternalServerError):
        create_openai_client(token_counter, status_code=500).responses.create(model="gpt-6-luna", input="a question")
    assert token_counter.take() == ()

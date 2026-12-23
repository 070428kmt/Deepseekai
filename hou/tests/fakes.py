from types import SimpleNamespace


class FakeDelta:
    def __init__(self, content=None, extra=None):
        self.content = content
        self.model_extra = extra or {}


class FakeChunk:
    def __init__(self, delta=None, choices=True):
        self.choices = [SimpleNamespace(delta=delta)] if choices else []


class FakeStream:
    def __init__(self, chunks, exc=None):
        self._chunks = list(chunks)
        self.exc = exc
        self.closed = False

    def __aiter__(self):
        return self._gen()

    async def _gen(self):
        for c in self._chunks:
            yield c
        if self.exc is not None:
            raise self.exc

    async def close(self):
        self.closed = True


class FakeCompletions:
    def __init__(self, chunks=(), raise_exc=None, stream_exc=None):
        self.calls = []
        self.stream = FakeStream(chunks, stream_exc)
        self.raise_exc = raise_exc

    async def create(self, **kwargs):
        self.calls.append(kwargs)
        if self.raise_exc is not None:
            raise self.raise_exc
        return self.stream


class FakeClient:
    def __init__(self, chunks=(), raise_exc=None, stream_exc=None):
        self.chat = SimpleNamespace(
            completions=FakeCompletions(chunks, raise_exc, stream_exc)
        )


def install_fake(monkeypatch, chunks=(), raise_exc=None, stream_exc=None):
    from app.services import llm

    fake = FakeClient(chunks, raise_exc, stream_exc)
    monkeypatch.setattr(llm, "make_client", lambda settings: fake)
    return fake
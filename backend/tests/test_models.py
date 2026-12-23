async def test_models_requires_auth(client):
    assert (await client.get("/api/models")).status_code == 401


async def test_models_returns_config(client, auth_headers):
    r = await client.get("/api/models", headers=auth_headers)
    assert r.status_code == 200
    assert r.json() == [
        {"id": "chat", "name": "对话", "reasoning": False},
        {"id": "reasoner", "name": "思考", "reasoning": True},
    ]
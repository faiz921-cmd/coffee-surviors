"""Integration check for the shared 50-connection WebSocket capacity gate."""
import asyncio

from aiohttp import ClientSession, web
from aiohttp.test_utils import TestServer

import connection_limit


async def websocket_handler(request):
    ws = web.WebSocketResponse()
    await ws.prepare(request)
    async for _ in ws:
        pass
    return ws


async def check_capacity():
    app = web.Application(middlewares=[connection_limit.websocket_capacity])
    app.router.add_get("/ws", websocket_handler)
    server = TestServer(app)
    await server.start_server()
    session = ClientSession()
    sockets = []
    try:
        url = server.make_url("/ws")
        for _ in range(connection_limit.MAX_WEBSOCKET_CONNECTIONS):
            sockets.append(await session.ws_connect(url))

        rejected = await session.get(url)
        assert rejected.status == 503, f"expected 503, got {rejected.status}"
        body = await rejected.json()
        assert body == {"error": "capacity", "limit": 50}, body
        await rejected.release()

        await sockets[0].close()
        for _ in range(100):
            if connection_limit.active_websockets < 50:
                break
            await asyncio.sleep(0.01)
        else:
            raise AssertionError("closed WebSocket did not release its slot")

        replacement = await session.ws_connect(url)
        await replacement.close()
    finally:
        for ws in sockets:
            if not ws.closed:
                await ws.close()
        await session.close()
        await server.close()


if __name__ == "__main__":
    asyncio.run(check_capacity())
    print("WebSocket capacity checks passed")

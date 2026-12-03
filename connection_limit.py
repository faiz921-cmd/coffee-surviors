"""Per-process connection cap for the standalone WebSocket endpoints.

The standard and tower WebSocket routes share this single counter. The check
and increment contain no await, so they are atomic with respect to the aiohttp
event loop. Run one application process per deployment instance for a global
limit of 50; multiple replicas each get their own limit.
"""
from aiohttp import web

MAX_WEBSOCKET_CONNECTIONS = 50
WEBSOCKET_PATHS = frozenset(("/ws", "/ws-run"))
active_websockets = 0


@web.middleware
async def websocket_capacity(request, handler):
    global active_websockets

    if request.path not in WEBSOCKET_PATHS:
        return await handler(request)

    if active_websockets >= MAX_WEBSOCKET_CONNECTIONS:
        return web.json_response(
            {"error": "capacity", "limit": MAX_WEBSOCKET_CONNECTIONS},
            status=503,
            headers={"Retry-After": "5"},
        )

    active_websockets += 1
    try:
        return await handler(request)
    finally:
        active_websockets -= 1

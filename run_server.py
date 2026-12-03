"""Start standalone.py with the shared WebSocket capacity middleware enabled."""
from aiohttp import web

import connection_limit
import standalone


_original_application = web.Application


def _application_with_connection_limit(*args, **kwargs):
    middlewares = list(kwargs.pop("middlewares", ()))
    middlewares.insert(0, connection_limit.websocket_capacity)
    kwargs["middlewares"] = middlewares
    return _original_application(*args, **kwargs)


# standalone.main() constructs the aiohttp app; inject the explicit middleware
# without changing its existing routes or game/API behavior.
standalone.web.Application = _application_with_connection_limit
standalone.main()

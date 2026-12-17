from starlette.exceptions import HTTPException
from starlette.types import ASGIApp, Receive, Scope, Send

from student_helpdesk.api.errors import error_response


class BodySizeLimit:
    """Stops any request bigger than `max_bytes` while it is still arriving."""

    def __init__(self, app: ASGIApp, max_bytes: int):
        self.app = app
        self.max_bytes = max_bytes

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            return await self.app(scope, receive, send)

        declared = dict(scope["headers"]).get(b"content-length", b"")  # the size the client CLAIMS
        if declared.isdigit() and int(declared) > self.max_bytes:
            return await error_response(413, "file_too_large", self._message())(
                scope, receive, send
            )

        received = 0  # the bytes that REALLY arrive, counted piece by piece

        async def counting_receive():
            nonlocal received
            message = await receive()
            if message["type"] == "http.request":
                received += len(message.get("body", b""))
                if received > self.max_bytes:
                    raise HTTPException(status_code=413, detail=self._message())
            return message

        await self.app(scope, counting_receive, send)

    def _message(self) -> str:
        return f"The request is bigger than the {self.max_bytes // (1024 * 1024)} MB limit."

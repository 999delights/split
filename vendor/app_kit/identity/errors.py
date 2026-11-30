"""The one error type the HTTP layer turns into a JSON answer."""


class AuthError(Exception):
    """A refusal with a stable machine code and an HTTP status. The code never carries personal data."""

    def __init__(self, code, status=400):
        super().__init__(code)
        self.code, self.status = code, status

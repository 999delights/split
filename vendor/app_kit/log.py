"""The one place where the kit writes operational lines.

They go to stdout (read by pm2 / journald). Callers never pass a token, a password, an address or message text.
"""


def line(message):
    """Write one operational line."""
    print(message, flush=True)

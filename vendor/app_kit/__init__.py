"""Shared identity and notifications code for the app backends.

Each app vendors a pinned, checksum-verified copy of this package (tools/vendor.py) and plugs in through one
ProductConfig (app_kit.config). Every app keeps its own server and its own database.
"""
__version__ = '0.2.1'

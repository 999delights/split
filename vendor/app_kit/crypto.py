"""Encryption for queued email payloads: AES-256-GCM with a key ring.

The ring is written "id:key,oldid:oldkey". The first key encrypts, every key decrypts, so a key is rotated by
putting the new one first and dropping the old one once nothing encrypted with it is left. Keys are 32 random bytes
in URL-safe base64, which is also the format of a Fernet key: an existing single Fernet email key can be the ring
(read as id "k0") and the values it encrypted before still decrypt.

Every value is bound to its context (AAD), e.g. template and recipient, so a stored value cannot be moved to
another row.
"""
import base64
import binascii
import os
import re

from cryptography.exceptions import InvalidTag
from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from .config import ConfigError

_ID = re.compile(r'[A-Za-z0-9_-]{1,16}')
PREFIX = 'v1'


class DecryptError(Exception):
    """A value that no key in the ring opens (or that was moved to another context)."""


def _key_bytes(text):
    try:
        raw = base64.urlsafe_b64decode(text.encode() + b'=' * (-len(text) % 4))
    except (binascii.Error, ValueError):
        raise ConfigError('Email encryption key is not base64') from None
    if len(raw) != 32:
        raise ConfigError('Email encryption keys must be 32 bytes')
    return raw


class KeyRing:
    """Parse "id:key,oldid:oldkey"; a bare key without id is accepted as id k0."""

    def __init__(self, spec):
        if not isinstance(spec, str) or not spec.strip():
            raise ConfigError('Email encryption key missing')
        self.keys = {}
        self.order = []
        for part in spec.strip().split(','):
            part = part.strip()
            key_id, _, key = part.rpartition(':') if ':' in part else ('k0', '', part)
            if not _ID.fullmatch(key_id):
                raise ConfigError('Invalid email key id')
            if key_id in self.keys:
                raise ConfigError('Duplicate email key id')
            self.keys[key_id] = (_key_bytes(key), key)
            self.order.append(key_id)

    @staticmethod
    def generate(key_id='k1'):
        """A new ring entry for provisioning."""
        if not _ID.fullmatch(key_id):
            raise ConfigError('Invalid email key id')
        return key_id + ':' + base64.urlsafe_b64encode(os.urandom(32)).decode()

    @property
    def current(self):
        return self.order[0]

    def encrypt(self, data, aad):
        """Encrypt bytes with the first key, bound to aad (bytes)."""
        key_id = self.current
        nonce = os.urandom(12)
        sealed = AESGCM(self.keys[key_id][0]).encrypt(nonce, data, aad)
        return '.'.join((PREFIX, key_id, base64.urlsafe_b64encode(nonce + sealed).decode()))

    def decrypt(self, value, aad):
        """Open a value from encrypt(), or a legacy Fernet value made with any key of the ring."""
        if not isinstance(value, str) or not value:
            raise DecryptError()
        if value.startswith(PREFIX + '.'):
            try:
                _prefix, key_id, blob = value.split('.', 2)
                raw = base64.urlsafe_b64decode(blob.encode())
                return AESGCM(self.keys[key_id][0]).decrypt(raw[:12], raw[12:], aad)
            except (KeyError, ValueError, binascii.Error, InvalidTag):
                raise DecryptError() from None
        for key_id in self.order:
            try:
                return Fernet(self.keys[key_id][1].encode()).decrypt(value.encode())
            except (InvalidToken, ValueError):
                continue
        raise DecryptError()

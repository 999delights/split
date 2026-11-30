"""Push to phones through Firebase Cloud Messaging (HTTP v1), iPhone and Android alike, without the Firebase SDK.

The Firebase project's service account signs a short request for an access token, kept until shortly before it
ends. Nothing here logs a token, a key or a message: the caller logs one line per push from the PushResult.
"""
import json
import os
import threading
import time
from collections import namedtuple

import jwt
import requests

SCOPE = 'https://www.googleapis.com/auth/firebase.messaging'
# status: 'ok' | 'gone' (the phone no longer has this token: forget it) | 'failed'; http: Firebase's code on refusal
PushResult = namedtuple('PushResult', 'status http')


class Fcm:
    def __init__(self, account, http=requests, clock=time.time):
        self.account, self.http, self.clock = account, http, clock
        self.lock = threading.Lock()
        self.token, self.until = None, 0

    @classmethod
    def from_file(cls, path):
        """The sender, or None when no service account file is configured (lists and emails still work)."""
        if not path or not os.path.isfile(path):
            return None
        with open(path, encoding='utf-8') as file:
            return cls(json.load(file))

    @classmethod
    def from_environment(cls, variable='FIREBASE_SERVICE_ACCOUNT_FILE', environ=os.environ):
        return cls.from_file(environ.get(variable))

    def access_token(self):
        with self.lock:
            now = int(self.clock())
            if self.token and now < self.until - 60:
                return self.token
            assertion = jwt.encode({'iss': self.account['client_email'], 'scope': SCOPE, 'aud': self.account['token_uri'],
                                    'iat': now, 'exp': now + 3600}, self.account['private_key'], algorithm='RS256')
            response = self.http.post(self.account['token_uri'], timeout=8, data={
                'grant_type': 'urn:ietf:params:oauth:grant-type:jwt-bearer', 'assertion': assertion})
            response.raise_for_status()
            answer = response.json()
            self.token, self.until = answer['access_token'], now + int(answer.get('expires_in', 3600))
            return self.token

    def send(self, token, title, body, data=None):
        """Send one message; returns a PushResult."""
        message = {'message': {
            'token': token,
            'notification': {'title': title, 'body': body},
            'data': {str(k): str(v) for k, v in (data or {}).items()},
            'android': {'priority': 'high'},
            'apns': {'payload': {'aps': {'sound': 'default'}}},
        }}
        try:
            response = self.http.post(f"https://fcm.googleapis.com/v1/projects/{self.account['project_id']}/messages:send",
                                      json=message, timeout=8, headers={'Authorization': 'Bearer ' + self.access_token()})
        except Exception:
            return PushResult('failed', None)
        if response.status_code == 200:
            return PushResult('ok', 200)
        if response.status_code == 404:
            return PushResult('gone', 404)
        try:
            details = response.json().get('error', {}).get('details', [])
            code = next((d.get('errorCode') for d in details if d.get('errorCode')), '')
        except (ValueError, AttributeError, TypeError):
            code = ''
        # only UNREGISTERED (and 404) mean the phone dropped the token; INVALID_ARGUMENT is usually our message
        return PushResult('gone' if code == 'UNREGISTERED' else 'failed', response.status_code)

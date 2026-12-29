"""Capability tokens: scoped, time limited, and only narrowable on delegation."""
from __future__ import annotations

import hashlib
import hmac
import json
import time
from dataclasses import dataclass
from typing import Callable, Iterable


MAX_TTL = 300.0  # NFR2: no token lives longer than five minutes.


class TokenError(Exception):
    """Raised when a token cannot be issued, delegated or verified."""


@dataclass(frozen=True)
class Token:
    agent_id: str
    task_id: str
    scope: frozenset[str]
    expires_at: float
    parent: str | None
    signature: str


class TokenService:
    def __init__(self, secret: bytes, default_ttl: float = MAX_TTL,
                 clock: Callable[[], float] = time.time) -> None:
        if not 0 < default_ttl <= MAX_TTL:
            raise ValueError("default token lifetime must be between 0 and 300 seconds")
        self._secret = secret
        self._default_ttl = default_ttl
        self._clock = clock
        self._revoked: set[str] = set()
        self._lineage: dict[str, str | None] = {}  # token signature -> parent signature
        self._expiry: dict[str, float] = {}  # token signature -> expiry time
        self._sweep_at = 1024

    def issue(self, agent_id: str, task_id: str, scope: Iterable[str],
              ttl: float | None = None) -> Token:
        """Issue a token for one task, limited to the named actions."""
        lifetime = self._default_ttl if ttl is None else ttl
        if not 0 < lifetime <= MAX_TTL:
            raise TokenError("token lifetime must be between 0 and 300 seconds")
        return self._build(agent_id, task_id, frozenset(scope),
                           self._clock() + lifetime, None)

    def attenuate(self, token: Token, agent_id: str, scope: Iterable[str],
                  ttl: float | None = None) -> Token:
        """Create a delegated token. It can never hold more than its parent."""
        self.verify(token)
        new_scope = frozenset(scope)
        if not new_scope <= token.scope:
            raise TokenError("delegated scope exceeds parent scope")
        expires_at = token.expires_at
        if ttl is not None:
            expires_at = min(expires_at, self._clock() + ttl)
        return self._build(agent_id, token.task_id, new_scope, expires_at, token.signature)

    def verify(self, token: Token) -> None:
        """Raise TokenError unless the token is authentic, current and not revoked."""
        expected = self._sign(token.agent_id, token.task_id, token.scope,
                              token.expires_at, token.parent)
        if not hmac.compare_digest(expected, token.signature):
            raise TokenError("invalid signature")
        if self._clock() >= token.expires_at:
            raise TokenError("token expired")
        if self._revoked_in_chain(token):
            raise TokenError("token revoked")

    def revoke(self, token: Token) -> None:
        """Revoke a token and every token delegated from it, at any depth."""
        self._revoked.add(token.signature)
        self._expiry.setdefault(token.signature, token.expires_at)

    def tracked(self) -> int:
        """How many tokens the service still keeps a record of."""
        return len(self._expiry)

    def _revoked_in_chain(self, token: Token) -> bool:
        """Walk from the token up to the root and look for a revoked ancestor."""
        signature: str | None = token.signature
        parent = token.parent
        while signature is not None:
            if signature in self._revoked:
                return True
            signature, parent = parent, self._lineage.get(parent)
        return False

    def _build(self, agent_id: str, task_id: str, scope: frozenset[str],
               expires_at: float, parent: str | None) -> Token:
        signature = self._sign(agent_id, task_id, scope, expires_at, parent)
        if len(self._expiry) >= self._sweep_at:
            self._forget_expired()
        self._lineage[signature] = parent
        self._expiry[signature] = expires_at
        return Token(agent_id, task_id, scope, expires_at, parent, signature)

    def _forget_expired(self) -> None:
        """Drop the records of tokens that expired more than one default lifetime ago.

        An expired token already fails on its expiry time. Its record is kept a
        little longer so that a clock that steps back cannot revive a revoked token.
        """
        limit = self._clock() - self._default_ttl
        old = [s for s, expires_at in self._expiry.items() if expires_at <= limit]
        for signature in old:
            del self._expiry[signature]
            self._lineage.pop(signature, None)
            self._revoked.discard(signature)
        self._sweep_at = max(1024, 2 * len(self._expiry))

    def _sign(self, agent_id: str, task_id: str, scope: frozenset[str],
              expires_at: float, parent: str | None) -> str:
        message = json.dumps(
            [agent_id, task_id, sorted(scope), expires_at, parent]
        ).encode()
        return hmac.new(self._secret, message, hashlib.sha256).hexdigest()

"""Identity service: gives every agent a signed credential and checks it."""
from __future__ import annotations

import hashlib
import hmac


class IdentityService:
    def __init__(self, secret: bytes) -> None:
        self._secret = secret
        self._agents: dict[str, str] = {}

    def register(self, agent_id: str, role: str) -> str:
        """Register an agent and return its credential."""
        self._agents[agent_id] = role
        return self._sign(agent_id, role)

    def authenticate(self, agent_id: str, credential: str) -> bool:
        """Return True only for a registered agent with a valid credential."""
        role = self._agents.get(agent_id)
        if role is None:
            return False
        return hmac.compare_digest(self._sign(agent_id, role), credential)

    def revoke(self, agent_id: str) -> None:
        """Remove an agent. Its credential stops working, so it gets no new task."""
        self._agents.pop(agent_id, None)

    def role_of(self, agent_id: str) -> str | None:
        return self._agents.get(agent_id)

    def _sign(self, agent_id: str, role: str) -> str:
        message = f"{agent_id}|{role}".encode()
        return hmac.new(self._secret, message, hashlib.sha256).hexdigest()

"""Audit log: append only, hash chained, and free of payload data."""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass


@dataclass(frozen=True)
class AuditRecord:
    agent_id: str
    action: str
    allowed: bool
    reason: str
    previous_hash: str
    record_hash: str


class AuditLog:
    def __init__(self) -> None:
        self._records: list[AuditRecord] = []

    def append(self, agent_id: str, action: str, allowed: bool, reason: str) -> AuditRecord:
        previous_hash = self._records[-1].record_hash if self._records else ""
        record_hash = self._hash(agent_id, action, allowed, reason, previous_hash)
        record = AuditRecord(agent_id, action, allowed, reason, previous_hash, record_hash)
        self._records.append(record)
        return record

    def records(self) -> tuple[AuditRecord, ...]:
        return tuple(self._records)

    def verify_chain(self) -> bool:
        """Return False if any record was changed or removed."""
        previous_hash = ""
        for record in self._records:
            expected = self._hash(record.agent_id, record.action, record.allowed,
                                  record.reason, previous_hash)
            if record.previous_hash != previous_hash or record.record_hash != expected:
                return False
            previous_hash = record.record_hash
        return True

    @staticmethod
    def _hash(agent_id: str, action: str, allowed: bool, reason: str,
              previous_hash: str) -> str:
        message = json.dumps([agent_id, action, allowed, reason, previous_hash]).encode()
        return hashlib.sha256(message).hexdigest()

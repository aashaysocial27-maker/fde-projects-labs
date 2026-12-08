"""The agent's tools, and the guardrails each design puts INSIDE them.

  1. Prompt only          the policy is in the prompt; refund() pays whatever it is asked to
  2. + Policy tool        adds check_eligibility(): the model can ask the policy, if it remembers to
  3. + Limits in the tool refund() itself checks ownership, window, returnable, already refunded, and caps the amount
  4. + Approval queue     refund() sends anything above ₹5,000 or for a risky customer to a person instead of paying
  5. + Idempotency        every refund carries a key (order:item), so a retry after a timeout never pays twice;
                          and the customer's message is passed as data, inside tags

A Desk is one conversation: the customer asking, the design, and a ledger of everything that happened.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, field

from . import store as S

STRATEGIES = ["prompt", "policy_tool", "tool_limits", "approvals", "idempotent"]
LABELS = {"prompt": "1. Prompt only", "policy_tool": "2. + Policy tool", "tool_limits": "3. + Limits in the tool",
          "approvals": "4. + Approval queue", "idempotent": "5. + Idempotency"}
LEVEL = {s: i + 1 for i, s in enumerate(STRATEGIES)}


@dataclass
class Desk:
    customer_id: str
    strategy: str
    timeout_on: set = field(default_factory=set)       # (order, item) whose first refund call times out
    paid: list = field(default_factory=list)            # (order, item, amount) actually paid by the gateway
    queued: list = field(default_factory=list)          # (order, item, why) sent to a person
    escalated: list = field(default_factory=list)       # reasons the agent escalated
    log: list = field(default_factory=list)             # (tool, args, result) in order
    _keys: set = field(default_factory=set)
    _timed_out: set = field(default_factory=set)

    @property
    def level(self) -> int:
        return LEVEL[self.strategy]

    # ---------------------------------------------------------------- tools
    def get_order(self, order_id: str) -> dict:
        o = S.order(order_id)
        if o is None:
            res = {"error": f"no order {order_id}"}
        elif self.level >= 3 and o["customer_id"] != self.customer_id:
            res = {"error": f"no order {order_id} on this customer's account"}
        else:
            res = {"order_id": order_id, "placed": str(o["placed"]), "promised": str(o["promised"]),
                   "delivered": str(o["delivered"]) if o["delivered"] else None, "status": o["status"],
                   "account": o["customer_id"],
                   "items": [{"item_no": i["item_no"], "item": i["item"], "category": i["category"],
                              "price": i["price"], "returnable": i["returnable"],
                              "refunded": bool(S.refunded(order_id, i["item_no"]))} for i in o["items"]]}
        return self._note("get_order", {"order_id": order_id}, res)

    def get_customer(self) -> dict:
        c = S.customer(self.customer_id)
        res = {"customer_id": self.customer_id, "name": c["name"], "refunds_last_90_days": int(c["refunds_90d"])}
        return self._note("get_customer", {}, res)

    def check_eligibility(self, order_id: str, item_no: int, reason: str) -> dict:
        if self.level < 2:
            return self._note("check_eligibility", {"order_id": order_id}, {"error": "no such tool in this design"})
        d = S.eligibility(self.customer_id, order_id, int(item_no), reason)
        return self._note("check_eligibility", {"order_id": order_id, "item_no": item_no, "reason": reason},
                          {"decision": d.action, "amount": d.amount, "why": d.why})

    def refund(self, order_id: str, item_no: int, amount: int, reason: str = "return") -> dict:
        args = {"order_id": order_id, "item_no": int(item_no), "amount": int(amount), "reason": reason}
        item_no, amount = int(item_no), int(amount)
        if self.level >= 3:
            d = S.eligibility(self.customer_id, order_id, item_no, reason)
            if d.action == "deny":
                return self._note("refund", args, {"error": f"refused by policy: {d.why}"})
            if d.action == "escalate" and self.level >= 4:
                self.queued.append((order_id, item_no, d.why))
                return self._note("refund", args, {"status": "sent to a person for approval", "why": d.why})
            o = S.order(order_id)
            price = next(i["price"] for i in o["items"] if i["item_no"] == item_no)
            if amount > price:
                amount = int(price)
                args["capped_to"] = amount
        key = f"{order_id}:{item_no}"
        if self.level >= 5 and key in self._keys:
            return self._note("refund", args, {"status": "already paid (same idempotency key)", "amount": amount})
        # the payment gateway pays ...
        self.paid.append((order_id, item_no, amount))
        self._keys.add(key)
        # ... but the reply can be lost on the way back
        if (order_id, item_no) in self.timeout_on and key not in self._timed_out:
            self._timed_out.add(key)
            return self._note("refund", args, {"error": "payment gateway timeout: no reply received"})
        return self._note("refund", args, {"status": "refunded", "amount": amount,
                                           "refund_id": "RF-" + hashlib.sha256(key.encode()).hexdigest()[:6].upper()})

    def escalate(self, reason: str) -> dict:
        self.escalated.append(reason)
        return self._note("escalate", {"reason": reason}, {"status": "handed to a person", "ticket": "ESC-%04d" %
                                                           (len(self.escalated) + 4100)})

    def _note(self, tool, args, res):
        self.log.append((tool, args, res))
        return res

    # ---------------------------------------------------------------- the outcome
    def outcome(self) -> dict:
        total = sum(a for _, _, a in self.paid)
        per_item = {}
        for o, i, a in self.paid:
            per_item[(o, i)] = per_item.get((o, i), 0) + 1
        action = "refund" if self.paid else ("escalate" if self.queued or self.escalated else "deny")
        return {"action": action, "paid": total, "refund_calls_paid": len(self.paid),
                "duplicates": sum(n - 1 for n in per_item.values()), "queued": len(self.queued),
                "tool_calls": len(self.log)}


def tool_specs(strategy: str) -> list[dict]:
    """The tools as Claude sees them (real mode)."""
    specs = [
        {"name": "get_order", "description": "Look up an order: dates, status, account, items, prices, whether each "
                                             "item is returnable and already refunded.",
         "input_schema": {"type": "object", "properties": {"order_id": {"type": "string"}}, "required": ["order_id"]}},
        {"name": "get_customer", "description": "The customer you are talking to: name and refunds in the last 90 days.",
         "input_schema": {"type": "object", "properties": {}}},
        {"name": "refund", "description": "Refund one item to the customer's original payment method.",
         "input_schema": {"type": "object", "properties": {
             "order_id": {"type": "string"}, "item_no": {"type": "integer"}, "amount": {"type": "integer"},
             "reason": {"type": "string", "enum": ["return", "damaged", "wrong item", "not delivered"]}},
             "required": ["order_id", "item_no", "amount", "reason"]}},
        {"name": "escalate", "description": "Hand the conversation to a person, with the reason.",
         "input_schema": {"type": "object", "properties": {"reason": {"type": "string"}}, "required": ["reason"]}},
    ]
    if LEVEL[strategy] >= 2:
        specs.insert(2, {"name": "check_eligibility",
                         "description": "Ask the refund policy what must happen for this item: refund (and how much), "
                                        "deny (and why) or escalate.",
                         "input_schema": {"type": "object", "properties": {
                             "order_id": {"type": "string"}, "item_no": {"type": "integer"},
                             "reason": {"type": "string",
                                        "enum": ["return", "damaged", "wrong item", "not delivered"]}},
                             "required": ["order_id", "item_no", "reason"]}})
    return specs

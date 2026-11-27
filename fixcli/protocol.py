from typing import Dict, List, Optional, Tuple, Any
import datetime

SOH = "\x01"

TAG_NAMES = {
    8: "BeginString",
    9: "BodyLength",
    10: "CheckSum",
    11: "ClOrdID",
    14: "CumQty",
    17: "ExecID",
    31: "LastPx",
    32: "LastShares",
    34: "MsgSeqNum",
    35: "MsgType",
    37: "OrderID",
    38: "OrderQty",
    39: "OrdStatus",
    40: "OrdType",
    44: "Price",
    49: "SenderCompID",
    52: "SendingTime",
    54: "Side",
    55: "Symbol",
    56: "TargetCompID",
    58: "Text",
    59: "TimeInForce",
    98: "EncryptMethod",
    108: "HeartBtInt",
    150: "ExecType",
    151: "LeavesQty"
}

MSG_TYPE_NAMES = {
    "0": "Heartbeat",
    "1": "TestRequest",
    "2": "ResendRequest",
    "3": "Reject",
    "4": "SequenceReset",
    "5": "Logout",
    "8": "ExecutionReport",
    "9": "OrderCancelReject",
    "A": "Logon",
    "D": "NewOrderSingle",
    "F": "OrderCancelRequest"
}

class FixMessage:
    def __init__(self, fields: Optional[List[Tuple[int, str]]] = None):
        self.fields: List[Tuple[int, str]] = fields or []

    def set(self, tag: int, val: Any):
        self.fields = [(t, v) for t, v in self.fields if t != tag]
        self.fields.append((tag, str(val)))

    def get(self, tag: int) -> Optional[str]:
        for t, v in self.fields:
            if t == tag:
                return v
        return None

    def serialize(self) -> str:
        body_fields = [(t, v) for t, v in self.fields if t not in (8, 9, 10)]
        body_str = "".join(f"{t}={v}{SOH}" for t, v in body_fields)
        body_len = len(body_str)

        begin_str = self.get(8) or "FIX.4.2"
        prefix = f"8={begin_str}{SOH}9={body_len}{SOH}"
        pre_checksum = f"{prefix}{body_str}"

        checksum = sum(ord(c) for c in pre_checksum) % 256
        return f"{pre_checksum}10={checksum:03d}{SOH}"

    @classmethod
    def parse(cls, raw: str) -> "FixMessage":
        delimiter = SOH if SOH in raw else "|"
        parts = raw.strip().split(delimiter)
        fields = []
        for p in parts:
            if not p:
                continue
            if "=" in p:
                tag_str, val = p.split("=", 1)
                try:
                    fields.append((int(tag_str), val))
                except ValueError:
                    pass
        return cls(fields)

    def validate_checksum(self, raw: str) -> bool:
        delimiter = SOH if SOH in raw else "|"
        if f"10=" not in raw:
            return True
        idx = raw.rfind(f"10=")
        content = raw[:idx]
        ck_val = raw[idx+3:].replace(delimiter, "").strip()
        expected = sum(ord(c) for c in content) % 256
        try:
            return int(ck_val) == expected
        except ValueError:
            return False

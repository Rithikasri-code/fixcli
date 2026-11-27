import datetime
import uuid
from typing import Optional, List, Tuple
from .protocol import FixMessage, SOH

class FixSession:
    def __init__(self, sender_comp_id: str, target_comp_id: str, fix_version: str = "FIX.4.2", heart_bt_int: int = 30):
        self.sender_comp_id = sender_comp_id
        self.target_comp_id = target_comp_id
        self.fix_version = fix_version
        self.heart_bt_int = heart_bt_int
        self.out_seq_num = 1
        self.in_seq_num = 1
        self.logged_on = False

    def _create_base_message(self, msg_type: str) -> FixMessage:
        msg = FixMessage()
        msg.set(8, self.fix_version)
        msg.set(35, msg_type)
        msg.set(49, self.sender_comp_id)
        msg.set(56, self.target_comp_id)
        msg.set(34, self.out_seq_num)
        msg.set(52, datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%d-%H:%M:%S.%f")[:21])
        self.out_seq_num += 1
        return msg

    def build_logon(self) -> FixMessage:
        msg = self._create_base_message("A")
        msg.set(98, 0)
        msg.set(108, self.heart_bt_int)
        return msg

    def build_heartbeat(self, test_req_id: Optional[str] = None) -> FixMessage:
        msg = self._create_base_message("0")
        if test_req_id:
            msg.set(112, test_req_id)
        return msg

    def build_order_single(self, cl_ord_id: str, symbol: str, side: str, qty: int, price: float, ord_type: str = "2", tif: str = "1") -> FixMessage:
        msg = self._create_base_message("D")
        msg.set(11, cl_ord_id)
        msg.set(55, symbol)
        msg.set(54, "1" if side.upper() == "BUY" else "2")
        msg.set(38, qty)
        msg.set(40, ord_type)
        msg.set(44, f"{price:.2f}")
        msg.set(59, tif)
        return msg

    def handle_incoming(self, raw_str: str) -> FixMessage:
        msg = FixMessage.parse(raw_str)
        seq_str = msg.get(34)
        if seq_str:
            self.in_seq_num = int(seq_str) + 1
        msg_type = msg.get(35)
        if msg_type == "A":
            self.logged_on = True
        elif msg_type == "5":
            self.logged_on = False
        return msg

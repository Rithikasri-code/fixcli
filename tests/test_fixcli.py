import pytest
from fixcli.protocol import FixMessage, SOH
from fixcli.session import FixSession

def test_fix_serialization_and_checksum():
    msg = FixMessage()
    msg.set(8, "FIX.4.2")
    msg.set(35, "A")
    msg.set(49, "CLIENT")
    msg.set(56, "BROKER")
    msg.set(34, "1")
    msg.set(98, "0")
    msg.set(108, "30")

    raw = msg.serialize()
    assert raw.startswith("8=FIX.4.2\x019=")
    assert "10=" in raw

    parsed = FixMessage.parse(raw)
    assert parsed.get(35) == "A"
    assert parsed.get(49) == "CLIENT"
    assert parsed.get(108) == "30"
    assert parsed.validate_checksum(raw) is True

def test_fix_session_order_creation():
    session = FixSession("CLIENT", "BROKER")
    order = session.build_order_single("cl_123", "AAPL", "BUY", 50, 150.25)

    assert order.get(35) == "D"
    assert order.get(11) == "cl_123"
    assert order.get(55) == "AAPL"
    assert order.get(54) == "1"
    assert order.get(38) == "50"
    assert order.get(44) == "150.25"
    assert session.out_seq_num == 2

def test_fix_pipe_delimited_parsing():
    raw_pipe = "8=FIX.4.2|9=40|35=0|49=CLIENT|56=BROKER|34=2|10=123|"
    msg = FixMessage.parse(raw_pipe)
    assert msg.get(35) == "0"
    assert msg.get(34) == "2"

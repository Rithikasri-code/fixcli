import asyncio
import uuid
import datetime
from .protocol import FixMessage, SOH
from .session import FixSession

class FixBrokerSimulator:
    def __init__(self, host: str = "127.0.0.1", port: int = 9800, sender: str = "BROKER", target: str = "CLIENT"):
        self.host = host
        self.port = port
        self.sender = sender
        self.target = target
        self._server = None
        self.session = FixSession(sender, target)
        self.orders_received = 0

    async def start(self):
        self._server = await asyncio.start_server(self._handle_client, self.host, self.port)

    async def stop(self):
        if self._server:
            self._server.close()
            await self._server.wait_closed()

    async def _handle_client(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
        buffer = ""
        try:
            while True:
                data = await reader.read(4096)
                if not data:
                    break
                buffer += data.decode("latin1")
                while SOH in buffer and "10=" in buffer:
                    idx = buffer.find("10=")
                    end_idx = buffer.find(SOH, idx)
                    if end_idx == -1:
                        break
                    raw_msg = buffer[:end_idx + 1]
                    buffer = buffer[end_idx + 1:]

                    msg = FixMessage.parse(raw_msg)
                    msg_type = msg.get(35)

                    if msg_type == "A":
                        logon_reply = self.session.build_logon()
                        writer.write(logon_reply.serialize().encode("latin1"))
                        await writer.drain()

                    elif msg_type == "D":
                        self.orders_received += 1
                        cl_ord_id = msg.get(11) or "UNKNOWN"
                        symbol = msg.get(55) or "UNKNOWN"
                        side = msg.get(54) or "1"
                        qty = msg.get(38) or "100"
                        price = msg.get(44) or "100.00"

                        rep = FixMessage()
                        rep.set(8, "FIX.4.2")
                        rep.set(35, "8")
                        rep.set(49, self.sender)
                        rep.set(56, self.target)
                        rep.set(34, self.session.out_seq_num)
                        self.session.out_seq_num += 1
                        rep.set(52, datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%d-%H:%M:%S.%f")[:21])
                        rep.set(37, f"ord_{self.orders_received}")
                        rep.set(11, cl_ord_id)
                        rep.set(17, f"exec_{uuid.uuid4().hex[:8]}")
                        rep.set(150, "2")
                        rep.set(39, "2")
                        rep.set(55, symbol)
                        rep.set(54, side)
                        rep.set(38, qty)
                        rep.set(44, price)
                        rep.set(32, qty)
                        rep.set(31, price)
                        rep.set(151, "0")
                        rep.set(14, qty)

                        writer.write(rep.serialize().encode("latin1"))
                        await writer.drain()

                    elif msg_type == "0":
                        hb = self.session.build_heartbeat()
                        writer.write(hb.serialize().encode("latin1"))
                        await writer.drain()

        except Exception:
            pass
        finally:
            writer.close()
            await writer.wait_closed()

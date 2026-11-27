import argparse
import asyncio
import sys
import uuid
from .protocol import FixMessage, SOH, TAG_NAMES, MSG_TYPE_NAMES
from .session import FixSession
from .simulator import FixBrokerSimulator

def format_colorized_fix(msg: FixMessage) -> str:
    parts = []
    for tag, val in msg.fields:
        name = TAG_NAMES.get(tag, str(tag))
        if tag == 35:
            type_name = MSG_TYPE_NAMES.get(val, val)
            parts.append(f"\033[1;33m{tag}({name})={val}[{type_name}]\033[0m")
        elif tag in (11, 37):
            parts.append(f"\033[1;36m{tag}({name})={val}\033[0m")
        elif tag == 44:
            parts.append(f"\033[1;32m{tag}({name})={val}\033[0m")
        else:
            parts.append(f"{tag}({name})={val}")
    return " | ".join(parts)

async def run_client(host: str, port: int, sender: str, target: str, symbol: str, side: str, qty: int, price: float):
    session = FixSession(sender, target)
    reader, writer = await asyncio.open_connection(host, port)

    logon = session.build_logon()
    print("-" * 80)
    print("FIXCLI // SENDING LOGON")
    print(format_colorized_fix(logon))
    writer.write(logon.serialize().encode("latin1"))
    await writer.drain()

    data = await reader.read(4096)
    if data:
        reply = session.handle_incoming(data.decode("latin1"))
        print("\nFIXCLI // RECEIVED LOGON REPLY")
        print(format_colorized_fix(reply))

    cl_ord_id = f"cl_{uuid.uuid4().hex[:8]}"
    order = session.build_order_single(cl_ord_id, symbol, side, qty, price)
    print("\nFIXCLI // SENDING NEW ORDER SINGLE (35=D)")
    print(format_colorized_fix(order))
    writer.write(order.serialize().encode("latin1"))
    await writer.drain()

    data2 = await reader.read(4096)
    if data2:
        exec_rep = session.handle_incoming(data2.decode("latin1"))
        print("\nFIXCLI // RECEIVED EXECUTION REPORT (35=8)")
        print(format_colorized_fix(exec_rep))

    writer.close()
    await writer.wait_closed()
    print("-" * 80)
    print("SESSION TERMINATED CLEANLY")

def main():
    parser = argparse.ArgumentParser(description="FIXCLI: Interactive FIX Protocol Terminal and Gateway Tester")
    subparsers = parser.add_subparsers(dest="command")

    sim_parser = subparsers.add_parser("server")
    sim_parser.add_argument("--port", type=int, default=9800)

    client_parser = subparsers.add_parser("order")
    client_parser.add_argument("--host", default="127.0.0.1")
    client_parser.add_argument("--port", type=int, default=9800)
    client_parser.add_argument("--sender", default="CLIENT")
    client_parser.add_argument("--target", default="BROKER")
    client_parser.add_argument("--symbol", default="AAPL")
    client_parser.add_argument("--side", choices=["BUY", "SELL"], default="BUY")
    client_parser.add_argument("--qty", type=int, default=100)
    client_parser.add_argument("--price", type=float, default=150.50)

    parse_parser = subparsers.add_parser("parse")
    parse_parser.add_argument("raw", help="Raw FIX message string with pipe or SOH delimiters")

    args = parser.parse_args()
    if not args.command:
        parser.print_help()
        sys.exit(0)

    if args.command == "server":
        sim = FixBrokerSimulator(port=args.port)
        print(f"Starting FIX Broker Simulator on port {args.port}...")
        try:
            asyncio.run(sim.start())
            asyncio.get_event_loop().run_forever()
        except KeyboardInterrupt:
            pass

    elif args.command == "order":
        asyncio.run(run_client(args.host, args.port, args.sender, args.target, args.symbol, args.side, args.qty, args.price))

    elif args.command == "parse":
        msg = FixMessage.parse(args.raw)
        valid = msg.validate_checksum(args.raw)
        print("Parsed FIX Message:")
        print(format_colorized_fix(msg))
        print(f"Checksum Valid: {valid}")

if __name__ == "__main__":
    main()

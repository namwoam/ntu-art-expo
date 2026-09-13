"""Interactive serial host with heartbeat; never arms automatically."""
import argparse
import queue
import sys
import threading
import time


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port')
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    if not args.dry_run and not args.port:
        parser.error('--port is required unless --dry-run is used')
    connection = None
    if not args.dry_run:
        import serial
        connection = serial.Serial(args.port, 115200, timeout=0, write_timeout=1)
    commands = queue.Queue()

    def read_stdin():
        for line in sys.stdin:
            commands.put(line.strip())
        commands.put(None)

    def send(command):
        data = (command + '\n').encode('ascii')
        if len(data) > 80:
            print('Command exceeds the firmware line limit.', flush=True)
            return
        if connection:
            connection.write(data)
        elif command != 'PING':
            print('DRY RUN > ' + command, flush=True)

    threading.Thread(target=read_stdin, daemon=True).start()
    print('Console ready. Type STATUS; calibration and ARM are manual. Ctrl-C exits.', flush=True)
    next_ping = time.monotonic()
    try:
        while True:
            now = time.monotonic()
            if now >= next_ping:
                send('PING')
                next_ping = now + 1
            if connection and connection.in_waiting:
                sys.stdout.write(connection.read(connection.in_waiting).decode('ascii', errors='replace'))
                sys.stdout.flush()
            try:
                command = commands.get(timeout=.02)
            except queue.Empty:
                continue
            if command is None or command.upper() in {'EXIT', 'QUIT'}:
                break
            if command:
                try:
                    send(command)
                except UnicodeEncodeError:
                    print('Commands must be ASCII.', flush=True)
    except KeyboardInterrupt:
        pass
    finally:
        try:
            send('DISARM')
        finally:
            if connection:
                connection.close()


if __name__ == '__main__':
    main()

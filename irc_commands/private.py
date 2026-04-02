"""
IRC PRIVMSG command implementation
RFC 1459 Section 4.4.1
"""
import time


class PRIVMSGCommand:
    def __init__(self, receiver, text):
        self.receiver = receiver
        self.text = text

    def validate(self):
        if not self.receiver or not self.text:
            return False
        if '\r' in self.receiver or '\n' in self.receiver:
            return False
        if '\r' in self.text or '\n' in self.text:
            return False
        return True

    def execute(self, server, client_socket, address):
        prefix = server._get_prefix(address)

        for target in self.receiver.split(','):
            target = target.strip()
            if not target:
                continue

            if target.startswith('#') or target.startswith('&'):
                # Channel message
                if target not in server.channels:
                    server._send_numeric(client_socket, address, 403,
                                         f"{target} :No such channel")
                    continue

                chan = server.channels[target]

                if 'n' in chan.get('modes', set()) and address not in chan['members']:
                    server._send_numeric(client_socket, address, 404,
                                         f"{target} :Cannot send to channel")
                    continue

                if 'm' in chan.get('modes', set()):
                    if (address not in chan['operators'] and
                            address not in chan['voiced'] and
                            not server._is_operator(address)):
                        server._send_numeric(client_socket, address, 404,
                                             f"{target} :Cannot send to channel")
                        continue

                msg = f":{prefix} PRIVMSG {target} :{self.text}\r\n"
                server._send_to_channel(target, msg, exclude=address)
            else:
                # User message
                target_lower = target.lower()
                if target_lower not in server.nicknames:
                    server._send_numeric(client_socket, address, 401,
                                         f"{target} :No such nick/channel")
                    continue

                target_addr = server.nicknames[target_lower]
                target_client = server.clients.get(target_addr)
                if target_client:
                    msg = f":{prefix} PRIVMSG {target} :{self.text}\r\n"
                    server._send(target_client['socket'], msg)

                    if target_client.get('away_message'):
                        server._send_numeric(client_socket, address, 301,
                                             f"{target} :{target_client['away_message']}")

                    server.clients[address]['last_activity'] = time.time()

    def to_irc_string(self):
        return f"PRIVMSG {self.receiver} :{self.text}"

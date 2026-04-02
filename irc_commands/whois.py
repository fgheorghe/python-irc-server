"""
WHOIS command implementation according to RFC 1459 Section 4.5.2
"""
import fnmatch
import time


class WHOISCommand:
    def __init__(self, nickmask=None):
        self.nickmask = nickmask

    def validate(self):
        if not self.nickmask:
            return False
        return True

    def execute(self, server, client_socket, address):
        for nickmask in self.nickmask.split(','):
            nickmask = nickmask.strip()
            if not nickmask:
                continue

            found = False
            for addr, client in server.clients.items():
                if not client.get('registered') or not client['nickname']:
                    continue
                if fnmatch.fnmatch(client['nickname'].lower(), nickmask.lower()):
                    found = True
                    nick = client['nickname']
                    user = client.get('username', '*')
                    host = client.get('hostname', '*')
                    realname = client.get('realname', '')

                    server._send_numeric(client_socket, address, 311,
                                         f"{nick} {user} {host} * :{realname}")

                    chans = []
                    for cname, chan in server.channels.items():
                        if addr in chan['members']:
                            if ('s' in chan.get('modes', set()) and
                                    address not in chan['members']):
                                continue
                            prefix = ''
                            if addr in chan['operators']:
                                prefix = '@'
                            elif addr in chan['voiced']:
                                prefix = '+'
                            chans.append(f"{prefix}{cname}")
                    if chans:
                        server._send_numeric(client_socket, address, 319,
                                             f"{nick} :{' '.join(chans)}")

                    server._send_numeric(client_socket, address, 312,
                                         f"{nick} {server.server_name} "
                                         f":{server.server_version}")

                    if 'o' in client.get('modes', set()):
                        server._send_numeric(client_socket, address, 313,
                                             f"{nick} :is an IRC operator")

                    idle_secs = int(time.time() - client.get('last_activity', time.time()))
                    server._send_numeric(client_socket, address, 317,
                                         f"{nick} {idle_secs} :seconds idle")

                    if client.get('away_message'):
                        server._send_numeric(client_socket, address, 301,
                                             f"{nick} :{client['away_message']}")

            if not found:
                server._send_numeric(client_socket, address, 401,
                                     f"{nickmask} :No such nick/channel")

            server._send_numeric(client_socket, address, 318,
                                 f"{nickmask} :End of /WHOIS list")

    def to_irc_string(self):
        return f"WHOIS {self.nickmask}"

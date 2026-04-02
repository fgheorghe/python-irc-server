"""
IRC Server Implementation according to RFC 1459
Handles client connections and delegates command logic to irc_commands/ classes.
"""

import configparser
import os
import socket
import threading
import time

from irc_commands.password import PASSWORDCommand
from irc_commands.nick import NICKCommand
from irc_commands.user import USERCommand
from irc_commands.server import SERVERCommand
from irc_commands.oper import OPERCommand
from irc_commands.quit import QUITCommand
from irc_commands.squit import SQUITCommand
from irc_commands.join import JOINCommand
from irc_commands.part import PARTCommand
from irc_commands.mode import MODECommand
from irc_commands.topic import TOPICCommand
from irc_commands.names import NAMESCommand
from irc_commands.list import LISTCommand
from irc_commands.invite import INVITECommand
from irc_commands.kick import KICKCommand
from irc_commands.private import PRIVMSGCommand
from irc_commands.notice import NOTICECommand
from irc_commands.who import WHOCommand
from irc_commands.whois import WHOISCommand
from irc_commands.whowas import WHOWASCommand
from irc_commands.kill import KILLCommand
from irc_commands.ping import PINGCommand
from irc_commands.pong import PONGCommand
from irc_commands.error import ERRORCommand
from irc_commands.away import AWAYCommand
from irc_commands.rehash import REHASHCommand
from irc_commands.restart import RESTARTCommand
from irc_commands.summon import SUMMONCommand
from irc_commands.users import USERSCommand
from irc_commands.wallops import WALLOPSCommand
from irc_commands.userhost import USERHOSTCommand
from irc_commands.ison import ISONCommand
from irc_commands.version import VERSIONCommand
from irc_commands.stats import STATSCommand
from irc_commands.links import LINKSCommand
from irc_commands.time_cmd import TIMECommand
from irc_commands.connect import CONNECTCommand
from irc_commands.trace import TRACECommand
from irc_commands.admin import ADMINCommand
from irc_commands.info import INFOCommand
from irc_commands.motd import MOTDCommand


class IRCServer:
    def __init__(self, config_path='config.ini'):
        self.config_path = config_path
        self._load_config()

        self.server_version = "RFC1459-1.0"
        self.server_created = time.strftime("%a %b %d %Y at %H:%M:%S %Z")

        self.clients = {}       # address -> client info dict
        self.nicknames = {}     # lowercase nick -> address
        self.channels = {}      # channel name -> channel info dict
        self.whowas_history = []
        self.command_stats = {}

        self.running = False
        self.server_socket = None
        self.lock = threading.Lock()

    def _load_config(self):
        config = configparser.ConfigParser()
        config.read(self.config_path)

        self.host = config.get('server', 'host', fallback='localhost')
        self.port = config.getint('server', 'port', fallback=6667)
        self.server_name = config.get('server', 'name', fallback=self.host)
        self.server_password = config.get('server', 'password', fallback='') or None

        motd_raw = config.get('server', 'motd_file', fallback='')
        if motd_raw and not os.path.isabs(motd_raw):
            motd_raw = os.path.join(os.path.dirname(os.path.abspath(self.config_path)), motd_raw)
        self.motd_file = motd_raw or None

        self.max_nick_length = config.getint('server', 'max_nick_length', fallback=9)

        self.admin_info = {
            'server': self.server_name,
            'location1': config.get('admin', 'location1', fallback='IRC Server Admin'),
            'location2': config.get('admin', 'location2', fallback='IRC Network'),
            'email': config.get('admin', 'email', fallback='admin@localhost'),
        }

        self.oper_credentials = {}
        if config.has_section('operators'):
            for user in config.options('operators'):
                self.oper_credentials[user] = config.get('operators', user)

    # ---- Server lifecycle ----

    def start(self):
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            self.server_socket.bind((self.host, self.port))
            self.server_socket.listen(5)
            self.running = True
            print(f"IRC Server started on {self.host}:{self.port}")
            while self.running:
                try:
                    client_socket, address = self.server_socket.accept()
                    print(f"New connection from {address}")
                    t = threading.Thread(target=self.handle_client,
                                         args=(client_socket, address))
                    t.daemon = True
                    t.start()
                except Exception as e:
                    if self.running:
                        print(f"Error accepting connection: {e}")
        except Exception as e:
            print(f"Error starting server: {e}")
        finally:
            self.stop()

    def stop(self):
        self.running = False
        if self.server_socket:
            self.server_socket.close()
        print("IRC Server stopped")

    # ---- Helpers (used by command execute() methods) ----

    def _send(self, client_socket, message):
        try:
            client_socket.send(message.encode('utf-8'))
        except Exception:
            pass

    def _get_nick(self, address):
        client = self.clients.get(address)
        if client and client['nickname']:
            return client['nickname']
        return '*'

    def _get_prefix(self, address):
        client = self.clients.get(address)
        if client:
            nick = client['nickname'] or '*'
            user = client['username'] or '*'
            host = client['hostname'] or address[0]
            return f"{nick}!{user}@{host}"
        return '*'

    def _send_numeric(self, client_socket, address, numeric, params):
        nick = self._get_nick(address)
        msg = f":{self.server_name} {numeric:03d} {nick} {params}\r\n"
        self._send(client_socket, msg)

    def _send_welcome(self, client_socket, address):
        self._send_numeric(client_socket, address, 1,
                           f":Welcome to the IRC Network {self._get_prefix(address)}")
        self._send_numeric(client_socket, address, 2,
                           f":Your host is {self.server_name}, running version {self.server_version}")
        self._send_numeric(client_socket, address, 3,
                           f":This server was created {self.server_created}")
        self._send_numeric(client_socket, address, 4,
                           f"{self.server_name} {self.server_version} iwso oipstnmlbvk")
        MOTDCommand().execute(self, client_socket, address)

    def _check_registered(self, client_socket, address):
        client = self.clients.get(address)
        if not client or not client.get('registered'):
            self._send_numeric(client_socket, address, 451, ":You have not registered")
            return False
        return True

    def _is_operator(self, address):
        client = self.clients.get(address)
        return client and 'o' in client.get('modes', set())

    def _get_client_channels(self, address):
        return [name for name, chan in self.channels.items()
                if address in chan['members']]

    def _send_to_channel(self, channel_name, message, exclude=None):
        chan = self.channels.get(channel_name)
        if not chan:
            return
        for addr in chan['members']:
            if addr == exclude:
                continue
            client = self.clients.get(addr)
            if client:
                self._send(client['socket'], message)

    def _remove_client_from_channels(self, address, quit_msg):
        prefix = self._get_prefix(address)
        for name in list(self.channels.keys()):
            chan = self.channels[name]
            if address in chan['members']:
                self._send_to_channel(name,
                                      f":{prefix} QUIT :{quit_msg}\r\n",
                                      exclude=address)
                chan['members'].discard(address)
                chan['operators'].discard(address)
                chan['voiced'].discard(address)
                if not chan['members']:
                    del self.channels[name]

    def _add_whowas(self, address):
        client = self.clients.get(address)
        if client and client['nickname']:
            self.whowas_history.append({
                'nickname': client['nickname'],
                'username': client.get('username', '*'),
                'hostname': client.get('hostname', address[0]),
                'realname': client.get('realname', ''),
                'server': self.server_name,
                'timestamp': time.time(),
            })
            if len(self.whowas_history) > 200:
                self.whowas_history = self.whowas_history[-200:]

    def _send_names_for_channel(self, client_socket, address, channel_name):
        chan = self.channels.get(channel_name)
        if not chan:
            return
        names = []
        for member_addr in chan['members']:
            member = self.clients.get(member_addr)
            if member and member['nickname']:
                prefix_char = ''
                if member_addr in chan['operators']:
                    prefix_char = '@'
                elif member_addr in chan['voiced']:
                    prefix_char = '+'
                names.append(f"{prefix_char}{member['nickname']}")
        if 's' in chan.get('modes', set()):
            chan_type = '@'
        elif 'p' in chan.get('modes', set()):
            chan_type = '*'
        else:
            chan_type = '='
        self._send_numeric(client_socket, address, 353,
                           f"{chan_type} {channel_name} :{' '.join(names)}")
        self._send_numeric(client_socket, address, 366,
                           f"{channel_name} :End of /NAMES list")

    def _try_complete_registration(self, client_socket, address):
        client = self.clients.get(address)
        if not client or client['registered']:
            return
        if client['nickname'] and client['username']:
            client['registered'] = True
            self._send_welcome(client_socket, address)

    def _track_command(self, command):
        self.command_stats[command] = self.command_stats.get(command, 0) + 1

    # ---- Client handling ----

    def handle_client(self, client_socket, address):
        try:
            with self.lock:
                self.clients[address] = {
                    'socket': client_socket,
                    'nickname': None,
                    'username': None,
                    'hostname': address[0],
                    'servername': None,
                    'realname': None,
                    'registered': False,
                    'password': None,
                    'modes': set(),
                    'away_message': None,
                    'last_activity': time.time(),
                    'signon_time': time.time(),
                }

            buffer = ""
            while self.running:
                try:
                    data = client_socket.recv(4096).decode('utf-8')
                    if not data:
                        break
                    buffer += data
                    while '\r\n' in buffer:
                        line, buffer = buffer.split('\r\n', 1)
                        if line:
                            self.process_message(client_socket, address, line)
                    while '\n' in buffer and '\r\n' not in buffer:
                        line, buffer = buffer.split('\n', 1)
                        if line.rstrip('\r'):
                            self.process_message(client_socket, address,
                                                  line.rstrip('\r'))
                except Exception as e:
                    print(f"Error processing message from {address}: {e}")
                    break
        except Exception as e:
            print(f"Error handling client {address}: {e}")
        finally:
            with self.lock:
                self._add_whowas(address)
                nick = self._get_nick(address)
                if nick != '*':
                    nick_lower = nick.lower()
                    if (nick_lower in self.nicknames and
                            self.nicknames[nick_lower] == address):
                        del self.nicknames[nick_lower]
                self._remove_client_from_channels(address, "Connection closed")
                if address in self.clients:
                    del self.clients[address]
            client_socket.close()
            print(f"Client {address} disconnected")

    # ---- Message dispatch ----

    def process_message(self, client_socket, address, message):
        print(f"Received from {address}: {message}")

        if message.startswith(':'):
            parts = message.split(' ', 2)
            if len(parts) < 2:
                return
            command = parts[1].upper()
            args = parts[2] if len(parts) > 2 else ''
        else:
            parts = message.split(' ', 1)
            command = parts[0].upper()
            args = parts[1] if len(parts) > 1 else ''

        self._track_command(command)

        pre_reg_commands = {'PASS', 'NICK', 'USER', 'QUIT', 'SERVER'}
        if command not in pre_reg_commands:
            if not self._check_registered(client_socket, address):
                return

        handler = getattr(self, f'handle_{command.lower()}', None)
        if handler:
            handler(client_socket, address, args)
        else:
            self._send_numeric(client_socket, address, 421,
                               f"{command} :Unknown command")

    # ---- Thin command handlers ----
    # Each parses args, creates command object, validates, delegates to execute().

    def handle_pass(self, client_socket, address, args):
        client = self.clients.get(address)
        if client and client.get('registered'):
            self._send_numeric(client_socket, address, 462, ":You may not reregister")
            return
        if not args:
            self._send_numeric(client_socket, address, 461, "PASS :Not enough parameters")
            return
        cmd = PASSWORDCommand(args[1:] if args.startswith(':') else args)
        if cmd.validate():
            cmd.execute(self, client_socket, address)

    def handle_nick(self, client_socket, address, args):
        if not args:
            self._send_numeric(client_socket, address, 431, ":No nickname given")
            return
        nickname = args.split(' ', 1)[0]
        cmd = NICKCommand(nickname)
        if not cmd.validate(max_length=self.max_nick_length):
            self._send_numeric(client_socket, address, 432,
                               f"{nickname} :Erroneus nickname")
            return
        cmd.execute(self, client_socket, address)

    def handle_user(self, client_socket, address, args):
        client = self.clients.get(address)
        if client and client.get('registered'):
            self._send_numeric(client_socket, address, 462, ":You may not reregister")
            return
        if not args:
            self._send_numeric(client_socket, address, 461, "USER :Not enough parameters")
            return
        params = args.split(' ', 3)
        if len(params) < 4:
            self._send_numeric(client_socket, address, 461, "USER :Not enough parameters")
            return
        realname = params[3][1:] if params[3].startswith(':') else params[3]
        cmd = USERCommand(params[0], params[1], params[2], realname)
        if not cmd.validate():
            self._send_numeric(client_socket, address, 461, "USER :Not enough parameters")
            return
        cmd.execute(self, client_socket, address)

    def handle_server(self, client_socket, address, args):
        cmd = SERVERCommand('*', 0, '*')
        cmd.execute(self, client_socket, address)

    def handle_oper(self, client_socket, address, args):
        if not args:
            self._send_numeric(client_socket, address, 461, "OPER :Not enough parameters")
            return
        params = args.split(' ', 1)
        if len(params) < 2:
            self._send_numeric(client_socket, address, 461, "OPER :Not enough parameters")
            return
        cmd = OPERCommand(params[0], params[1])
        if cmd.validate():
            cmd.execute(self, client_socket, address)

    def handle_quit(self, client_socket, address, args):
        quit_msg = (args[1:] if args.startswith(':') else args) if args else "Client quit"
        cmd = QUITCommand(quit_msg)
        cmd.execute(self, client_socket, address)

    def handle_squit(self, client_socket, address, args):
        if not args:
            self._send_numeric(client_socket, address, 461, "SQUIT :Not enough parameters")
            return
        params = args.split(' ', 1)
        server_name = params[0]
        comment = (params[1][1:] if params[1].startswith(':') else params[1]) if len(params) > 1 else ''
        if not comment:
            self._send_numeric(client_socket, address, 461, "SQUIT :Not enough parameters")
            return
        cmd = SQUITCommand(server_name, comment)
        if cmd.validate():
            cmd.execute(self, client_socket, address)

    def handle_join(self, client_socket, address, args):
        if not args:
            self._send_numeric(client_socket, address, 461, "JOIN :Not enough parameters")
            return
        params = args.split(' ', 1)
        cmd = JOINCommand(params[0], params[1] if len(params) > 1 else None)
        if not cmd.validate():
            self._send_numeric(client_socket, address, 403,
                               f"{params[0]} :No such channel")
            return
        cmd.execute(self, client_socket, address)

    def handle_part(self, client_socket, address, args):
        if not args:
            self._send_numeric(client_socket, address, 461, "PART :Not enough parameters")
            return
        params = args.split(' ', 1)
        part_msg = (params[1][1:] if params[1].startswith(':') else params[1]) if len(params) > 1 else None
        cmd = PARTCommand(params[0], part_msg)
        if not cmd.validate():
            self._send_numeric(client_socket, address, 403,
                               f"{params[0]} :No such channel")
            return
        cmd.execute(self, client_socket, address)

    def handle_mode(self, client_socket, address, args):
        if not args:
            self._send_numeric(client_socket, address, 461, "MODE :Not enough parameters")
            return
        params = args.split(' ')
        target = params[0]
        mode_str = params[1] if len(params) > 1 else None
        mode_params = ' '.join(params[2:]) if len(params) > 2 else None
        cmd = MODECommand(target, mode_str, mode_params)
        if not cmd.validate():
            return
        cmd.execute(self, client_socket, address)

    def handle_topic(self, client_socket, address, args):
        if not args:
            self._send_numeric(client_socket, address, 461, "TOPIC :Not enough parameters")
            return
        params = args.split(' ', 1)
        channel = params[0]
        topic = (params[1][1:] if params[1].startswith(':') else params[1]) if len(params) > 1 else None
        cmd = TOPICCommand(channel, topic)
        if not cmd.validate():
            self._send_numeric(client_socket, address, 403,
                               f"{channel} :No such channel")
            return
        cmd.execute(self, client_socket, address)

    def handle_names(self, client_socket, address, args):
        cmd = NAMESCommand(args if args else None)
        if cmd.validate():
            cmd.execute(self, client_socket, address)

    def handle_list(self, client_socket, address, args):
        channels = None
        server_target = None
        if args:
            params = args.split(' ', 1)
            channels = params[0]
            if len(params) > 1:
                server_target = params[1]
        cmd = LISTCommand(channels, server_target)
        if cmd.validate():
            cmd.execute(self, client_socket, address)

    def handle_invite(self, client_socket, address, args):
        if not args:
            self._send_numeric(client_socket, address, 461, "INVITE :Not enough parameters")
            return
        params = args.split(' ', 1)
        if len(params) < 2:
            self._send_numeric(client_socket, address, 461, "INVITE :Not enough parameters")
            return
        cmd = INVITECommand(params[0], params[1])
        if not cmd.validate():
            self._send_numeric(client_socket, address, 461, "INVITE :Not enough parameters")
            return
        cmd.execute(self, client_socket, address)

    def handle_kick(self, client_socket, address, args):
        if not args:
            self._send_numeric(client_socket, address, 461, "KICK :Not enough parameters")
            return
        params = args.split(' ', 2)
        if len(params) < 2:
            self._send_numeric(client_socket, address, 461, "KICK :Not enough parameters")
            return
        comment = (params[2][1:] if params[2].startswith(':') else params[2]) if len(params) > 2 else None
        cmd = KICKCommand(params[0], params[1], comment)
        if not cmd.validate():
            self._send_numeric(client_socket, address, 461, "KICK :Not enough parameters")
            return
        cmd.execute(self, client_socket, address)

    def handle_privmsg(self, client_socket, address, args):
        if not args:
            self._send_numeric(client_socket, address, 411,
                               ":No recipient given (PRIVMSG)")
            return
        params = args.split(' ', 1)
        if len(params) < 2 or not params[1]:
            self._send_numeric(client_socket, address, 412, ":No text to send")
            return
        text = params[1][1:] if params[1].startswith(':') else params[1]
        cmd = PRIVMSGCommand(params[0], text)
        if cmd.validate():
            cmd.execute(self, client_socket, address)

    def handle_notice(self, client_socket, address, args):
        # NOTICE must not generate error replies per RFC
        if not args:
            return
        params = args.split(' ', 1)
        if len(params) < 2:
            return
        text = params[1][1:] if params[1].startswith(':') else params[1]
        if not text:
            return
        cmd = NOTICECommand(params[0], text)
        if cmd.validate():
            cmd.execute(self, client_socket, address)

    def handle_who(self, client_socket, address, args):
        name = None
        operator_only = False
        if args:
            params = args.split(' ', 1)
            name = params[0]
            if len(params) > 1 and params[1].strip() == 'o':
                operator_only = True
        cmd = WHOCommand(name, operator_only)
        cmd.execute(self, client_socket, address)

    def handle_whois(self, client_socket, address, args):
        if not args:
            self._send_numeric(client_socket, address, 431, ":No nickname given")
            return
        # WHOIS [<server>] <nickmask>[,<nickmask>[,...]]
        params = args.split(' ', 1)
        nickmask = params[1] if len(params) > 1 else params[0]
        cmd = WHOISCommand(nickmask)
        if cmd.validate():
            cmd.execute(self, client_socket, address)

    def handle_whowas(self, client_socket, address, args):
        if not args:
            self._send_numeric(client_socket, address, 431, ":No nickname given")
            return
        params = args.split(' ', 2)
        nickname = params[0]
        count = params[1] if len(params) > 1 else None
        server_target = params[2] if len(params) > 2 else None
        cmd = WHOWASCommand(nickname, count, server_target)
        if cmd.validate():
            cmd.execute(self, client_socket, address)

    def handle_kill(self, client_socket, address, args):
        if not args:
            self._send_numeric(client_socket, address, 461, "KILL :Not enough parameters")
            return
        params = args.split(' ', 1)
        nickname = params[0]
        comment = (params[1][1:] if params[1].startswith(':') else params[1]) if len(params) > 1 else ''
        if not comment:
            self._send_numeric(client_socket, address, 461, "KILL :Not enough parameters")
            return
        cmd = KILLCommand(nickname, comment)
        if cmd.validate():
            cmd.execute(self, client_socket, address)

    def handle_ping(self, client_socket, address, args):
        if not args:
            self._send_numeric(client_socket, address, 409, ":No origin specified")
            return
        cmd = PINGCommand(args)
        cmd.execute(self, client_socket, address)

    def handle_pong(self, client_socket, address, args):
        cmd = PONGCommand(args or self.server_name)
        cmd.execute(self, client_socket, address)

    def handle_error(self, client_socket, address, args):
        cmd = ERRORCommand((args[1:] if args.startswith(':') else args) if args else '')
        cmd.execute(self, client_socket, address)

    def handle_away(self, client_socket, address, args):
        message = (args[1:] if args.startswith(':') else args) if args else None
        cmd = AWAYCommand(message)
        cmd.execute(self, client_socket, address)

    def handle_rehash(self, client_socket, address, args):
        cmd = REHASHCommand()
        cmd.execute(self, client_socket, address)

    def handle_restart(self, client_socket, address, args):
        cmd = RESTARTCommand()
        cmd.execute(self, client_socket, address)

    def handle_summon(self, client_socket, address, args):
        if not args:
            self._send_numeric(client_socket, address, 461, "SUMMON :Not enough parameters")
            return
        params = args.split(' ', 1)
        cmd = SUMMONCommand(params[0], params[1] if len(params) > 1 else None)
        if cmd.validate():
            cmd.execute(self, client_socket, address)

    def handle_users(self, client_socket, address, args):
        cmd = USERSCommand(args if args else None)
        cmd.execute(self, client_socket, address)

    def handle_wallops(self, client_socket, address, args):
        if not args:
            self._send_numeric(client_socket, address, 461, "WALLOPS :Not enough parameters")
            return
        cmd = WALLOPSCommand(args[1:] if args.startswith(':') else args)
        if cmd.validate():
            cmd.execute(self, client_socket, address)

    def handle_userhost(self, client_socket, address, args):
        if not args:
            self._send_numeric(client_socket, address, 461, "USERHOST :Not enough parameters")
            return
        cmd = USERHOSTCommand(args)
        if cmd.validate():
            cmd.execute(self, client_socket, address)

    def handle_ison(self, client_socket, address, args):
        if not args:
            self._send_numeric(client_socket, address, 461, "ISON :Not enough parameters")
            return
        cmd = ISONCommand(args)
        if cmd.validate():
            cmd.execute(self, client_socket, address)

    def handle_version(self, client_socket, address, args):
        cmd = VERSIONCommand(args if args else None)
        cmd.execute(self, client_socket, address)

    def handle_stats(self, client_socket, address, args):
        query = None
        server_target = None
        if args:
            params = args.split(' ', 1)
            query = params[0] if params[0] else None
            server_target = params[1] if len(params) > 1 else None
        cmd = STATSCommand(query, server_target)
        if cmd.validate():
            cmd.execute(self, client_socket, address)

    def handle_links(self, client_socket, address, args):
        remote_server = None
        server_mask = None
        if args:
            params = args.split(' ', 1)
            if len(params) > 1:
                remote_server = params[0]
                server_mask = params[1]
            else:
                server_mask = params[0]
        cmd = LINKSCommand(remote_server, server_mask)
        cmd.execute(self, client_socket, address)

    def handle_time(self, client_socket, address, args):
        cmd = TIMECommand(args if args else None)
        cmd.execute(self, client_socket, address)

    def handle_connect(self, client_socket, address, args):
        if not args:
            self._send_numeric(client_socket, address, 461, "CONNECT :Not enough parameters")
            return
        params = args.split(' ', 2)
        target = params[0]
        port = params[1] if len(params) > 1 else None
        remote = params[2] if len(params) > 2 else None
        cmd = CONNECTCommand(target, port, remote)
        if cmd.validate():
            cmd.execute(self, client_socket, address)

    def handle_trace(self, client_socket, address, args):
        cmd = TRACECommand(args if args else None)
        cmd.execute(self, client_socket, address)

    def handle_admin(self, client_socket, address, args):
        cmd = ADMINCommand(args if args else None)
        cmd.execute(self, client_socket, address)

    def handle_info(self, client_socket, address, args):
        cmd = INFOCommand(args if args else None)
        cmd.execute(self, client_socket, address)

    def handle_motd(self, client_socket, address, args):
        cmd = MOTDCommand(args if args else None)
        cmd.execute(self, client_socket, address)


def main():
    config_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'config.ini')
    server = IRCServer(config_path)
    try:
        server.start()
    except KeyboardInterrupt:
        print("\nShutting down server...")
        server.stop()

if __name__ == "__main__":
    main()

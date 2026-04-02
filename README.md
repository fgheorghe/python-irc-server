# RFC 1459 IRC Server

A clean, from-scratch IRC server implementation in Python, fully compliant with [RFC 1459](https://tools.ietf.org/html/rfc1459). No external dependencies — uses only the Python standard library.

This project was written collaboratively with **Claude** (Anthropic) and **Qwen** (Alibaba Cloud) as an AI-assisted development experiment.

## Features

- Full RFC 1459 command set (41 commands)
- Channel management with modes, bans, invites, keys, and user limits
- Operator privileges and administrative commands
- WHOWAS nickname history
- MOTD (Message of the Day) support
- Live configuration reload via REHASH
- Thread-per-client connection handling
- Docker/Podman support

## Quick Start

### Run directly

```bash
python server.py
```

The server reads `config.ini` from the same directory. Connect with any IRC client to `localhost:6667`.

### Run with Docker/Podman

```bash
docker compose up -d
# or
podman-compose up -d
```

`config.ini` and `motd.txt` are mounted as volumes — edit them on the host and REHASH to apply changes without restarting.

## Configuration

All server settings live in `config.ini`. The file is self-documented with inline comments. Key settings:

| Setting | Section | Description |
|---|---|---|
| `host` | `[server]` | Bind address (`0.0.0.0` for all interfaces) |
| `port` | `[server]` | Listen port (default `6667`) |
| `name` | `[server]` | Server name shown in replies |
| `password` | `[server]` | Optional connection password |
| `motd_file` | `[server]` | Path to MOTD text file |
| `max_nick_length` | `[server]` | Maximum nickname length (RFC default is 9) |
| `location1` | `[admin]` | Admin location line 1 (RPL_ADMINLOC1) |
| `location2` | `[admin]` | Admin location line 2 (RPL_ADMINLOC2) |
| `email` | `[admin]` | Admin email (RPL_ADMINEMAIL) |
| `<user> = <pass>` | `[operators]` | Operator credentials (one per line) |

Operators can live-reload the config by issuing the `REHASH` command.

## Implemented Commands

### Connection Registration (RFC 4.1)

| Command | Description |
|---|---|
| PASS | Set connection password |
| NICK | Set or change nickname |
| USER | Register username and real name |
| SERVER | Server-to-server registration (rejected from clients) |
| OPER | Obtain operator privileges |
| QUIT | End client session |
| SQUIT | Disconnect a server (operator only) |

### Channel Operations (RFC 4.2)

| Command | Description |
|---|---|
| JOIN | Join a channel (creates it if new; creator gets operator status) |
| PART | Leave a channel |
| MODE | Query/set channel modes (+o/p/s/i/t/n/m/l/b/v/k) or user modes (+i/w/s/o) |
| TOPIC | Query or set channel topic |
| NAMES | List nicknames on a channel |
| LIST | List channels and their topics |
| INVITE | Invite a user to a channel |
| KICK | Remove a user from a channel |

### Server Queries (RFC 4.3)

| Command | Description |
|---|---|
| VERSION | Query server version |
| STATS | Query server statistics (m=commands, u=uptime, l=connections) |
| LINKS | List known servers |
| TIME | Query server local time |
| CONNECT | Force server connection (operator only) |
| TRACE | Trace route to server / list connections |
| ADMIN | Query administrative info |
| INFO | Query server info |

### Messaging (RFC 4.4)

| Command | Description |
|---|---|
| PRIVMSG | Send a message to a user or channel |
| NOTICE | Send a notice (no automatic replies generated) |

### User Queries (RFC 4.5)

| Command | Description |
|---|---|
| WHO | Query users matching a pattern |
| WHOIS | Query detailed info about a user |
| WHOWAS | Query info about a previously used nickname |

### Miscellaneous (RFC 4.6)

| Command | Description |
|---|---|
| KILL | Disconnect a user (operator only) |
| PING | Test connection liveness |
| PONG | Reply to PING |
| ERROR | Report errors (server-to-server) |

### Optional Commands (RFC 5)

| Command | Description |
|---|---|
| AWAY | Set or remove away message |
| REHASH | Reload server configuration (operator only) |
| RESTART | Restart the server (operator only) |
| SUMMON | Disabled — returns ERR_SUMMONDISABLED |
| USERS | List connected users |
| WALLOPS | Send message to all users with +w mode |
| USERHOST | Query hostname info for up to 5 nicknames |
| ISON | Check if nicknames are online |
| MOTD | Display Message of the Day |

## Architecture

```
server.py                  Main server — networking, state, thin command dispatch
config.ini                 Server configuration (mounted as volume in Docker)
motd.txt                   Message of the Day (mounted as volume in Docker)
irc_commands/              One module per IRC command
    nick.py                Each command class has:
    join.py                  - validate()  — parameter format checking
    mode.py                  - execute()   — business logic against server state
    ...                      - to_irc_string() — IRC protocol formatting
```

### Design

**server.py** owns all shared state:

- `clients` — connected client info (nick, user, host, modes, away status, etc.)
- `nicknames` — lowercase nick to client address mapping
- `channels` — channel state (topic, members, operators, voiced, modes, bans, invites, key, limit)
- `whowas_history` — nickname change history

It exposes helper methods that command classes call during execution:

- `_send()` / `_send_numeric()` — send raw or numeric replies
- `_get_prefix()` — build `nick!user@host` prefix
- `_send_to_channel()` — broadcast to channel members
- `_send_names_for_channel()` — send RPL_NAMREPLY/RPL_ENDOFNAMES
- `_is_operator()` — check IRC operator status
- `_add_whowas()` — record nickname history

**Command handlers** in server.py are thin — they parse the raw IRC message arguments, construct the command object, call `validate()`, and delegate to `execute(server, client_socket, address)`.

**Command classes** in `irc_commands/` contain all the logic for their respective IRC command: permission checks, state mutations, and response formatting. They interact with server state through the `server` parameter passed to `execute()`.

### Threading

Each client connection runs in its own daemon thread. Shared state mutations are protected by `server.lock`.

## Project Files

| File | Purpose |
|---|---|
| `server.py` | IRC server entry point |
| `config.ini` | Server configuration |
| `motd.txt` | Message of the Day |
| `irc_commands/` | Command implementations (41 files) |
| `Dockerfile` | Container image definition |
| `docker-compose.yml` | Container orchestration |
| `.dockerignore` | Build context exclusions |
| `rfc1459.txt` | Reference RFC specification |

## AI-Assisted Development

This IRC server was built as a collaborative experiment between human direction and AI code generation:

- **Qwen** (Alibaba Cloud) produced the initial project scaffold and early command stubs
- **Claude** (Anthropic) implemented the full RFC 1459 command set, rewrote the server with proper state management, added all numeric reply codes, refactored command logic into `execute()` methods, and added configuration, Docker support, and MOTD

The entire codebase uses zero external dependencies — only Python's standard library (`socket`, `threading`, `time`, `configparser`, `fnmatch`, `os`).

## License

This project is provided as-is for educational and experimental purposes.

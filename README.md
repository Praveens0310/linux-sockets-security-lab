# Linux Sockets & System Monitor Lab

A local, hands-on lab for Linux systems/networking fundamentals — built and
tested on my own machine. **Honest scope:** this is a learning lab, not
production security tooling, not kernel work, and not employment experience.

## What's inside

1. **C++ TCP server/client** (`src/`)
   - `tcp_server.cpp` — single-threaded, `epoll`-based (edge of the classic
     reactor pattern) TCP echo server using POSIX sockets, non-blocking I/O
     and `SO_REUSEADDR`. Binds loopback only.
   - `tcp_client.cpp` — connects, sends one message, prints the echo.
2. **Python `/proc` system monitor** (`monitor/sysmon.py`)
   - Parses `/proc/stat` (CPU busy % between samples), `/proc/meminfo`
     (memory used %) and `/proc/<pid>/stat` (process-state counts R/S/D/Z/…)
     directly — no third-party dependencies. Parsing is separated from I/O so
     it is unit-testable.

## Build & test

```bash
make        # g++ -std=c++17 -> build/tcp_server, build/tcp_client
make test   # 9 unittest tests: loopback integration (echo round-trip,
            # C++ client, 20 concurrent clients, 4 KB payload) + /proc parsers
```

Run manually:

```bash
./build/tcp_server 8080 &
./build/tcp_client 8080 "hello tcp"
python3 monitor/sysmon.py
```

## What I practised

- TCP/IP client–server flow (socket/bind/listen/accept/connect), byte streams
  vs. messages, partial reads, `MSG_NOSIGNAL`, clean connection teardown
- I/O multiplexing with `epoll` vs. thread-per-connection trade-offs
- Linux `/proc` as a user-space window into kernel state: CPU jiffies,
  iowait, memory availability, process states — including the classic
  parsing trap of spaces/parentheses inside a process name

## Limits

Loopback only, no TLS, no authentication, no protocol framing beyond one
message per connection in the client, no load testing. Next steps would be
length-prefixed framing, `epoll` edge-triggering with read loops, and TLS via
OpenSSL.

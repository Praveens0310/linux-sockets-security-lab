// epoll-based TCP echo server (local lab).
// Usage: tcp_server [port]   (port 0 = ephemeral; prints "LISTENING <port>")
#include <arpa/inet.h>
#include <netinet/in.h>
#include <sys/epoll.h>
#include <sys/socket.h>
#include <unistd.h>
#include <fcntl.h>
#include <cstring>
#include <iostream>
#include <string>
#include <vector>

static bool set_nonblocking(int fd) {
    int flags = fcntl(fd, F_GETFL, 0);
    return flags >= 0 && fcntl(fd, F_SETFL, flags | O_NONBLOCK) == 0;
}

int main(int argc, char** argv) {
    int port = argc > 1 ? std::stoi(argv[1]) : 0;
    int listener = socket(AF_INET, SOCK_STREAM, 0);
    if (listener < 0) { perror("socket"); return 1; }
    int opt = 1;
    setsockopt(listener, SOL_SOCKET, SO_REUSEADDR, &opt, sizeof(opt));
    sockaddr_in addr{};
    addr.sin_family = AF_INET;
    addr.sin_addr.s_addr = htonl(INADDR_LOOPBACK);  // loopback only: lab scope
    addr.sin_port = htons(static_cast<uint16_t>(port));
    if (bind(listener, reinterpret_cast<sockaddr*>(&addr), sizeof(addr)) < 0) { perror("bind"); return 1; }
    if (listen(listener, 16) < 0) { perror("listen"); return 1; }
    socklen_t len = sizeof(addr);
    getsockname(listener, reinterpret_cast<sockaddr*>(&addr), &len);
    std::cout << "LISTENING " << ntohs(addr.sin_port) << std::endl;

    set_nonblocking(listener);
    int ep = epoll_create1(0);
    epoll_event ev{}; ev.events = EPOLLIN; ev.data.fd = listener;
    epoll_ctl(ep, EPOLL_CTL_ADD, listener, &ev);
    std::vector<epoll_event> events(32);
    for (;;) {
        int n = epoll_wait(ep, events.data(), events.size(), -1);
        if (n < 0) { perror("epoll_wait"); return 1; }
        for (int i = 0; i < n; ++i) {
            int fd = events[i].data.fd;
            if (fd == listener) {
                for (;;) {
                    int c = accept(listener, nullptr, nullptr);
                    if (c < 0) break;
                    set_nonblocking(c);
                    epoll_event cev{}; cev.events = EPOLLIN; cev.data.fd = c;
                    epoll_ctl(ep, EPOLL_CTL_ADD, c, &cev);
                }
            } else {
                char buf[4096];
                ssize_t r = recv(fd, buf, sizeof(buf), 0);
                if (r <= 0) {
                    epoll_ctl(ep, EPOLL_CTL_DEL, fd, nullptr);
                    close(fd);
                } else {
                    // Echo back; ignore a leading "QUIT" line by closing after reply.
                    std::string msg(buf, static_cast<size_t>(r));
                    send(fd, msg.data(), msg.size(), MSG_NOSIGNAL);
                    if (msg.rfind("QUIT", 0) == 0) {
                        epoll_ctl(ep, EPOLL_CTL_DEL, fd, nullptr);
                        close(fd);
                    }
                }
            }
        }
    }
}

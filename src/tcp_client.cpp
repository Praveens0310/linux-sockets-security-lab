// TCP client: connects, sends one message, prints the echo reply.
// Usage: tcp_client <port> <message>
#include <arpa/inet.h>
#include <netinet/in.h>
#include <sys/socket.h>
#include <unistd.h>
#include <cstring>
#include <iostream>
#include <string>

int main(int argc, char** argv) {
    if (argc < 3) { std::cerr << "usage: tcp_client <port> <message>\n"; return 2; }
    int port = std::stoi(argv[1]);
    std::string msg = argv[2];
    int fd = socket(AF_INET, SOCK_STREAM, 0);
    if (fd < 0) { perror("socket"); return 1; }
    sockaddr_in addr{};
    addr.sin_family = AF_INET;
    addr.sin_port = htons(static_cast<uint16_t>(port));
    inet_pton(AF_INET, "127.0.0.1", &addr.sin_addr);
    if (connect(fd, reinterpret_cast<sockaddr*>(&addr), sizeof(addr)) < 0) { perror("connect"); return 1; }
    send(fd, msg.data(), msg.size(), MSG_NOSIGNAL);
    char buf[4096];
    ssize_t r = recv(fd, buf, sizeof(buf), 0);
    if (r > 0) std::cout << std::string(buf, static_cast<size_t>(r)) << std::endl;
    close(fd);
    return r > 0 ? 0 : 1;
}

CXX ?= g++
CXXFLAGS ?= -std=c++17 -O2 -Wall -Wextra

all: build/tcp_server build/tcp_client

build/tcp_server: src/tcp_server.cpp
	mkdir -p build
	$(CXX) $(CXXFLAGS) -o $@ $<

build/tcp_client: src/tcp_client.cpp
	mkdir -p build
	$(CXX) $(CXXFLAGS) -o $@ $<

test: all
	python3 -m unittest discover -s tests -v

clean:
	rm -rf build

.PHONY: all test clean

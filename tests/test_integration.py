"""Loopback integration test: start the epoll server on an ephemeral port,
exercise it with the C++ client and raw Python sockets (incl. concurrency)."""
import os, socket, subprocess, sys, threading, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SERVER = os.path.join(ROOT, "build", "tcp_server")
CLIENT = os.path.join(ROOT, "build", "tcp_client")


class TcpLabTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.proc = subprocess.Popen([SERVER, "0"], stdout=subprocess.PIPE, text=True)
        line = cls.proc.stdout.readline().strip()
        assert line.startswith("LISTENING "), line
        cls.port = int(line.split()[1])

    @classmethod
    def tearDownClass(cls):
        cls.proc.terminate()
        cls.proc.wait(timeout=5)

    def echo(self, msg):
        with socket.create_connection(("127.0.0.1", self.port), timeout=5) as s:
            s.sendall(msg.encode())
            return s.recv(4096).decode()

    def test_echo_roundtrip(self):
        self.assertEqual(self.echo("hello tcp"), "hello tcp")

    def test_cpp_client(self):
        out = subprocess.run([CLIENT, str(self.port), "ping-from-cpp"],
                             capture_output=True, text=True, timeout=5)
        self.assertEqual(out.returncode, 0)
        self.assertEqual(out.stdout.strip(), "ping-from-cpp")

    def test_concurrent_clients(self):
        results, errors = {}, []
        def worker(i):
            try:
                results[i] = self.echo(f"msg-{i}")
            except Exception as e:  # noqa: BLE001
                errors.append(e)
        threads = [threading.Thread(target=worker, args=(i,)) for i in range(20)]
        [t.start() for t in threads]
        [t.join(timeout=10) for t in threads]
        self.assertEqual(errors, [])
        self.assertEqual(results, {i: f"msg-{i}" for i in range(20)})

    def test_large_payload(self):
        payload = "x" * 4000
        self.assertEqual(self.echo(payload), payload)


if __name__ == "__main__":
    unittest.main()

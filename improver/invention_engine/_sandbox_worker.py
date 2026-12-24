"""Trusted bootstrap mounted into a fresh OS sandbox; not an application CLI."""
import json
import hashlib
import math
import os
import resource
import sys


def send(value):
    print(json.dumps(value, allow_nan=False), flush=True)


class RNG:
    def __init__(self, request):
        self.request = request

    def random(self):
        return self.request(["random"])

    def randrange(self, bound):
        return self.request(["randrange", bound])


def set_limits():
    for item, limit in (
        (resource.RLIMIT_AS, 128 * 1024 * 1024), (resource.RLIMIT_CPU, 1),
        (resource.RLIMIT_CORE, 0), (resource.RLIMIT_FSIZE, 0), (resource.RLIMIT_NPROC, 0),
        (resource.RLIMIT_NOFILE, 16),
    ):
        hard = resource.getrlimit(item)[1]
        limit = min(limit, hard) if hard != resource.RLIM_INFINITY else limit
        resource.setrlimit(item, (limit, limit))


def main():
    if (os.getuid() != 65534 or os.getgid() != 65534 or os.getgroups()
            or dict(os.environ) != {"LC_ALL": "C", "PWD": "/"}):
        return 2
    set_limits()
    send(["ready", 1])
    header = []
    try:
        version, invocation, digest, source, n_arms, budget = json.loads(sys.stdin.buffer.readline(50000))
        header = [version, invocation, digest]
        if (type(version) is not int or version != 1
                or hashlib.sha256(source.encode("ascii")).hexdigest() != digest):
            return 2

        def request(value):
            send([*header, *value])
            response = json.loads(sys.stdin.buffer.readline(256))
            if len(response) != 4 or response[:3] != header or type(response[3]) not in (int, float):
                raise ValueError("invalid response")
            return response[3]

        scope = {"__builtins__": dict(range=range, len=len, max=max, min=min, sum=sum, sorted=sorted,
                                     list=list, enumerate=enumerate), "math": math}
        exec(compile(source, "<candidate>", "exec"), scope)
        result = scope["choose_arm"](n_arms, budget, lambda arm: request(["pull", arm]), RNG(request))
        if type(result) is not int or not 0 <= result < n_arms:
            send([*header, "invalid_result"])
            return 1
        send([*header, "result", result])
        return 0
    except MemoryError:
        send([*header, "memory_limit"])
    except Exception:
        send([*header, "worker_error"])
    return 1


if __name__ == "__main__":
    raise SystemExit(main())

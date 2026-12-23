"""CAIN-42 independent audit kit: git object access with independent verification.

Written for the audit; imports nothing from CAIN-42. Object *retrieval* uses the stock `git` binary
(`git cat-file --batch`), but every object read is re-hashed here (SHA-1 over "<type> <len>\\0<body>") and
rejected on mismatch, trees are parsed here from their binary format, and commit ancestry is walked here
from parsed parent lines. A git binary that returned altered content would therefore be detected.
"""
import hashlib, os, subprocess, zlib


class EvidenceError(Exception):
    """Raised when evidence is missing or fails an integrity check."""


class GitStore:
    def __init__(self, repo_dir, verify_objects=True):
        if not os.path.isdir(os.path.join(repo_dir, ".git")) and not os.path.isfile(os.path.join(repo_dir, "HEAD")):
            raise EvidenceError(f"not a git repository: {repo_dir}")
        self.repo = repo_dir
        self.verify_objects = verify_objects
        self._p = None
        self._cache = {}
        self.objects_read = 0
        self.objects_verified = 0
        self.overrides = {}          # used only by the self-test to simulate tampered objects
        self.deleted_paths = set()   # used only by the self-test to simulate missing files

    def _proc(self):
        if self._p is None:
            env = dict(os.environ, GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull, GIT_TERMINAL_PROMPT="0")
            self._p = subprocess.Popen(["git", "-C", self.repo, "cat-file", "--batch"], stdin=subprocess.PIPE,
                                       stdout=subprocess.PIPE, env=env)
        return self._p

    def _abandon(self):
        p, self._p = self._p, None
        if p:
            p.kill(); p.wait(); p.stdout.close()
            try:
                p.stdin.close()
            except OSError:
                pass

    def close(self):
        if self._p:
            try:
                self._p.stdin.close()
            except OSError:
                pass
            self._p.wait(); self._p = None

    def raw(self, oid):
        """Return (type, body) for an object id, verified by re-hashing."""
        if oid in self._cache:
            return self._cache[oid]
        try:
            p = self._proc()
            p.stdin.write((oid + "\n").encode()); p.stdin.flush()
            header = p.stdout.readline().decode("utf-8", "replace").split()
            if len(header) < 3 or header[1] == "missing":
                raise EvidenceError(f"object missing or unreadable: {oid}")
            typ, size = header[1], int(header[2])
            body = p.stdout.read(size)
            if len(body) != size or p.stdout.read(1) != b"\n":
                raise EvidenceError(f"object truncated: {oid}")
        except (OSError, ValueError, EvidenceError) as e:
            self._abandon()  # git stops at a corrupt object; the next read starts a new process
            raise e if isinstance(e, EvidenceError) else EvidenceError(f"object unreadable: {oid} ({type(e).__name__})") from e
        self.objects_read += 1
        body = self.overrides.get(oid, body)
        if self.verify_objects:
            h = hashlib.sha1(f"{typ} {len(body)}\0".encode() + body).hexdigest()
            if h != oid:
                raise EvidenceError(f"object hash mismatch: expected {oid}, content hashes to {h}")
            self.objects_verified += 1
        self._cache[oid] = (typ, body)
        return typ, body

    def commit(self, oid):
        typ, body = self.raw(oid)
        if typ != "commit":
            raise EvidenceError(f"{oid} is a {typ}, not a commit")
        head, _, msg = body.decode("utf-8", "replace").partition("\n\n")
        tree, parents = None, []
        for ln in head.splitlines():
            if ln.startswith("tree "):
                tree = ln[5:]
            elif ln.startswith("parent "):
                parents.append(ln[7:])
        return {"tree": tree, "parents": parents, "subject": msg.splitlines()[0] if msg else ""}

    def tree(self, oid):
        typ, body = self.raw(oid)
        if typ != "tree":
            raise EvidenceError(f"{oid} is a {typ}, not a tree")
        out, i = {}, 0
        while i < len(body):
            sp = body.index(b" ", i); nul = body.index(b"\0", sp)
            mode, name = body[i:sp].decode(), body[sp + 1:nul].decode("utf-8", "surrogateescape")
            out[name] = (mode, body[nul + 1:nul + 21].hex()); i = nul + 21
        return out

    def resolve(self, commit_oid, path):
        """Return (mode, oid) of `path` inside commit, or None if absent."""
        if (commit_oid, path) in self.deleted_paths:
            return None
        node = self.commit(commit_oid)["tree"]
        parts = [p for p in path.strip("/").split("/") if p]
        mode = "40000"
        for k, part in enumerate(parts):
            entries = self.tree(node)
            if part not in entries:
                return None
            mode, node = entries[part]
        return mode, node

    def read(self, commit_oid, path):
        r = self.resolve(commit_oid, path)
        if r is None:
            raise EvidenceError(f"missing file {path} at {commit_oid[:12]}")
        typ, body = self.raw(r[1])
        if typ != "blob":
            raise EvidenceError(f"{path} is not a file")
        return body

    def exists(self, commit_oid, path):
        return self.resolve(commit_oid, path) is not None

    def walk(self, commit_oid, prefix):
        """Yield every file path under prefix (recursively) in the commit."""
        r = self.resolve(commit_oid, prefix)
        if r is None:
            return
        stack = [(prefix.strip("/"), r[1])]
        while stack:
            base, oid = stack.pop()
            for name, (mode, child) in self.tree(oid).items():
                p = f"{base}/{name}" if base else name
                if (commit_oid, p) in self.deleted_paths:
                    continue
                if mode.startswith("40"):
                    stack.append((p, child))
                else:
                    yield p

    def exists_commit(self, oid):
        try:
            self.commit(oid); return True
        except EvidenceError:
            return False

    def is_ancestor(self, anc, desc, limit=100000):
        """Walk parents from desc (breadth-first) using our own commit parser."""
        seen, todo = set(), [desc]
        while todo and len(seen) < limit:
            c = todo.pop()
            if c == anc:
                return True
            if c in seen:
                continue
            seen.add(c)
            try:
                todo.extend(self.commit(c)["parents"])
            except EvidenceError:
                return False
        return False

    def local_ref(self, name):
        r = subprocess.run(["git", "-C", self.repo, "rev-parse", "-q", "--verify", name + "^{commit}"], capture_output=True, text=True)
        return r.stdout.strip() or None

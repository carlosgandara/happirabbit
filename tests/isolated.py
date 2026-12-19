"""Disposable fixtures only. Never accept a caller-provided database URL or PG service."""
import atexit
import os
from pathlib import Path
import secrets
import shutil
import socket
import subprocess
import tempfile

sandbox = tempfile.TemporaryDirectory(prefix="rabbit-tests-")
root = Path(sandbox.name)
atexit.register(sandbox.cleanup)


class LocalCluster:
    def __init__(self):
        if os.name == "nt":
            self.bin = Path(os.environ["ProgramFiles"]) / "PostgreSQL" / "18" / "bin"
        else:
            self.bin = Path(subprocess.check_output(["pg_config","--bindir"],text=True).strip())
        self.data = str(root / "cluster")
        password = secrets.token_hex(32)
        key = root / "password"
        key.write_text(password + "\n", encoding="ascii")
        with socket.socket() as port:
            port.bind(("127.0.0.1",0))
            self.port = port.getsockname()[1]
        self.env = {k:v for k,v in os.environ.items() if not k.startswith("PG")}
        self.tool("initdb","-D",self.data,"-U","tester","-A","scram-sha-256",
                  "--pwfile="+str(key),"--no-locale","-E","UTF8")
        key.unlink()
        self.tool("pg_ctl","-D",self.data,"-l",str(root/"server.log"),
                  "-o",f"-h 127.0.0.1 -p {self.port}" + (" -k " + str(root) if os.name != "nt" else ""),"-w","start")
        atexit.register(self.tool,"pg_ctl","-D",self.data,"-m","fast","-w","stop")
        self.env.update(PGHOST="127.0.0.1", PGUSER="tester", PGPORT=str(self.port), PGPASSWORD=password)
        self.url = f"postgresql+psycopg2://tester:{password}@127.0.0.1:{self.port}/postgres"

    def tool(self, name, *args):
        exe = self.bin / (name + (".exe" if os.name=="nt" else ""))
        subprocess.run([str(exe),*args],env=self.env,check=True,timeout=90,
                       stdout=subprocess.DEVNULL,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))


if os.getenv("HAPPI_TEST_ENGINE", "postgres") != "postgres":
    raise RuntimeError("Application tests require disposable PostgreSQL.")
cluster = LocalCluster()
url = cluster.url

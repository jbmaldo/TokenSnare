import os
import tempfile
import subprocess
import shutil
import sys
from .gen_base import BaseGenerator

GO_TEMPLATE = """
package main

import (
    "net/http"
    "time"
)

func main() {
    client := &http.Client{Timeout: 5 * time.Second}
    client.Get("%s")
}
"""

GO_ARCH_MAP = {
    "win":   ("windows", "amd64"),
    "windows": ("windows", "amd64"),
    "linux":   ("linux",   "amd64"),
    "darwin":  ("darwin",  "amd64"),
    "macos":   ("darwin",  "amd64"),
    #here we can define new pairs of OS & Architecture and GO itself will compile the binary for said pair
}

class BinGenerator(BaseGenerator):
    """
    Generador de honeytokens binarios ejecutables usando Go para cross-compilación real.
    """
    def __init__(self, output_path, callback_url, source=None, target_os=None):
        super().__init__(output_path, callback_url)
        self.source = source
        self.target_os = (target_os or sys.platform).lower()

    def generate(self):
        # Map user OS to Go OS/ARCH
        go_os, go_arch = GO_ARCH_MAP.get(self.target_os, (None, None)) #go_arch is here to support other architectures in cross compilation
        if not go_os:
            raise ValueError(f"Unsupported target OS: {self.target_os}")

        with tempfile.TemporaryDirectory() as tmpdir:
            go_file = os.path.join(tmpdir, "honeytoken.go")
            with open(go_file, "w", encoding="utf-8") as f:
                f.write(GO_TEMPLATE % self.callback_url)

            # Always set .exe extension for Windows targets
            if go_os == "windows":
                # Ensure output_path ends with .exe
                if not self.output_path.lower().endswith(".exe"):
                    self.output_path = self.output_path + ".exe"
                
            output_bin = os.path.join(tmpdir, "honeytoken")

            # Prepare Go build command
            env = os.environ.copy()
            env["GOOS"] = go_os
            env["GOARCH"] = go_arch

            build_cmd = [
                "go", "build", "-o", output_bin, go_file
            ]

            print(f"[INFO] Compiling Go binary for {go_os}/{go_arch} ...")
            try:
                subprocess.run(build_cmd, check=True, env=env)
            except FileNotFoundError:
                raise RuntimeError("Go compiler not found. Please install Go and ensure it is in your PATH.")
            except subprocess.CalledProcessError as e:
                raise RuntimeError(f"Go build failed: {e}")

            shutil.move(output_bin, self.output_path)
            print(f"[OK] Executable generated at {self.output_path}")
            
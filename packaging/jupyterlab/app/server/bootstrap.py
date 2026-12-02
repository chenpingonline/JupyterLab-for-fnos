"""Register an isolated default kernel on first use; reuse existing kernels on upgrade."""
import json
import os
import subprocess
from pathlib import Path


def prepare_default_kernel(data, wheels):
    spec = data / "jupyter/kernels/python3/kernel.json"
    if spec.is_file():
        return

    env = data / "environments/python3/default"
    python = env / "bin/python"
    subprocess.run(["/var/apps/python312/target/bin/python3", "-m", "venv", env], check=True)
    subprocess.run([python, "-m", "pip", "install", "--no-index", "--find-links", wheels, "ipykernel"],
                   check=True)
    subprocess.run([python, "-c", "import ipykernel_launcher"], check=True)
    spec.parent.mkdir(parents=True, exist_ok=True)
    kernel = {
        "argv": [str(python), "-m", "ipykernel_launcher", "-f", "{connection_file}"],
        "display_name": "Python 3.12",
        "language": "python",
        "env": {"PATH": f"{python.parent}:/usr/local/bin:/usr/bin:/bin", "VIRTUAL_ENV": str(env)},
    }
    temp = spec.with_suffix(".tmp")
    temp.write_text(json.dumps(kernel), encoding="utf-8")
    temp.replace(spec)


if __name__ == "__main__":
    prepare_default_kernel(Path(os.environ["TRIM_PKGVAR"]), Path(os.environ["TRIM_APPDEST"]) / "wheels")

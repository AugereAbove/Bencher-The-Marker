import argparse
import json
from pathlib import Path
import re
import subprocess
import tempfile
import venv


ROOT = Path(__file__).resolve().parents[1]


def run(command: list[str], directory: Path) -> None:
    subprocess.run(command, cwd=directory, check=True, timeout=120)


def verify(wheel: Path) -> None:
    documents = re.findall(r"```json\n(.*?)\n```", (ROOT / "README.md").read_text(encoding="utf-8"), re.DOTALL)
    if len(documents) != 3:
        raise ValueError("expected dataset, answer-key and response examples in README")
    with tempfile.TemporaryDirectory(prefix="bencher-wheel-") as temporary:
        directory = Path(temporary)
        environment = directory / "venv"
        venv.EnvBuilder(with_pip=True).create(environment)
        scripts = environment / ("Scripts" if (environment / "Scripts").is_dir() else "bin")
        python = scripts / ("python.exe" if (scripts / "python.exe").is_file() else "python")
        executable = scripts / ("bencher.exe" if python.suffix == ".exe" else "bencher")
        run([str(python), "-I", "-m", "pip", "--isolated", "install", "--no-index", "--no-deps", "--no-user", str(wheel)], directory)
        run([str(executable), "--version"], directory)
        for name, document in zip(("dataset", "key", "responses"), documents, strict=True):
            json.loads(document)
            (directory / f"{name}.json").write_text(document, encoding="utf-8")
        run([
            str(python), "-I", "-m", "bencher", "evaluate", "--dataset", "dataset.json",
            "--key", "key.json", "--responses", "responses.json", "--report", "report.json",
        ], directory)
        report = json.loads((directory / "report.json").read_bytes())
        if report["summary"]["macro_task_accuracy"] != 1.0 or report["summary"]["task_count"] != 1:
            raise ValueError("installed wheel produced an unexpected example score")
        run([
            str(executable), "coverage", "--dataset", "dataset.json", "--report", "coverage.json",
        ], directory)
        coverage = json.loads((directory / "coverage.json").read_bytes())
        arithmetic = next(row for row in coverage["capabilities"] if row["id"] == "mathematics.arithmetic")
        if arithmetic["direct_tasks"] != 1 or coverage["validity_verified"] is not False:
            raise ValueError("installed wheel produced unexpected taxonomy coverage")
    print("installed wheel verification passed")


def main() -> None:
    parser = argparse.ArgumentParser(description="Verify an installed wheel against the README examples.")
    parser.add_argument("wheel_directory", type=Path)
    arguments = parser.parse_args()
    wheels = list(arguments.wheel_directory.resolve().glob("bencher_the_marker-*.whl"))
    if len(wheels) != 1:
        raise ValueError("expected exactly one Bencher wheel in the supplied directory")
    verify(wheels[0])


if __name__ == "__main__":
    main()

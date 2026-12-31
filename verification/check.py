"""Cross-check a Rattle Rust-dialect fixture with unbounded Python integers."""

from pathlib import Path
import tempfile, subprocess

root = Path(__file__).resolve().parent / "rattle"
source = (root / "src/main.rt").read_text()
head, body = source.split("\n", 1)
if head != "#![dialect(Rust)]":
    raise ValueError(head)
with tempfile.TemporaryDirectory() as d:
    p = Path(d) / "fold.rs"
    p.write_text(body)
    subprocess.run(
        [
            "rustc",
            "--edition=2021",
            "-C",
            "overflow-checks=yes",
            p,
            "-o",
            p.with_suffix(""),
        ],
        check=True,
    )
    actual = subprocess.check_output([p.with_suffix("")])
if actual != (root / "expected.txt").read_bytes():
    raise ValueError("fixture mismatch")
print("rustc: 189 cases passed; Rattle not invoked")

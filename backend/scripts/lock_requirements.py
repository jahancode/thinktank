"""Record the installed runtime dependency closure (including requested extras)."""

from importlib import metadata
from packaging.requirements import Requirement
from packaging.utils import canonicalize_name
from pathlib import Path

root = Path(__file__).resolve().parents[1]
queue = [
    Requirement(x)
    for x in (root / "requirements.txt").read_text(encoding="utf8").splitlines()
    if x.strip() and not x.startswith("#")
]
seen = {}
pins = {}
while queue:
    req = queue.pop()
    name = canonicalize_name(req.name)
    extras = set(req.extras) | {""}
    if name in seen and extras.issubset(seen[name]):
        continue
    seen.setdefault(name, set()).update(extras)
    distribution = metadata.distribution(req.name)
    pins[distribution.metadata["Name"]] = distribution.version
    for value in distribution.requires or []:
        dep = Requirement(value)
        if not dep.marker or any(dep.marker.evaluate({"extra": e}) for e in extras):
            queue.append(dep)
(root / "requirements.lock.txt").write_text(
    "# Tested runtime resolution; Python 3.13\n"
    + "\n".join(
        f"{name}=={version}"
        for name, version in sorted(pins.items(), key=lambda x: x[0].lower())
    )
    + "\n",
    encoding="utf8",
)
print("Runtime pins:", len(pins))

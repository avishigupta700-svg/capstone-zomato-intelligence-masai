from hashlib import sha256
from pathlib import Path
import json
import pandas as pd


def digest(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def table(data, index=False):
    return pd.DataFrame(data).to_markdown(index=index, floatfmt=".5g")


def write_report(path, title, sections):
    body = ["# " + title]
    for heading, content in sections:
        body.extend(["## " + heading, str(content)])
    Path(path).write_text("\n\n".join(body) + "\n")


def read_json(path):
    return json.loads(Path(path).read_text())


def save_json(path, data):
    Path(path).write_text(json.dumps(data, indent=2) + "\n")

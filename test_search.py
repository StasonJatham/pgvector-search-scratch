import json
import math
from pathlib import Path

from search import DIMENSIONS, pdf_chunks, vector

sample = Path(__file__).with_name("examples") / "field-notes.pdf"
chunks = list(pdf_chunks(sample.read_bytes()))
assert [(page, number) for page, number, _ in chunks] == [(1, 1), (2, 1), (3, 1)]
assert vector("Encrypted Backups!") == vector("encrypted backups")

query = json.loads(vector("restore encrypted backups"))
assert len(query) == DIMENSIONS
scores = []
for page, _, passage in chunks:
    coordinates = json.loads(vector(passage))
    scores.append((sum(x * y for x, y in zip(query, coordinates)) / math.hypot(*coordinates), page))
assert max(scores)[1] == 1
print("PDF extraction and vector ranking passed.")

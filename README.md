# Vector search scratchpad

I’m trying out pgvector on the text of a short PDF. The script pulls the text from each page, splits it into passages, and saves each passage and its vector in PostgreSQL. Searching ranks passages by cosine distance and prints the filename, page, and a snippet.

## Run it

Install the Python dependencies and set `DATABASE_URL` in `.env` to a PostgreSQL test database. Enable the `vector` extension once with `CREATE EXTENSION IF NOT EXISTS vector;`. The connection needs permission to create the `pdf_passages` table on the first import.

```sh
python -m pip install -r requirements.txt
python search.py ingest examples/field-notes.pdf
python search.py search "restore encrypted backups"
python search.py search "greenhouse watering" --limit 1
```

The example PDF has three short notes on different topics. Importing the same PDF again leaves its existing passages in place. The vectors use 512 local word-count buckets, so searches work best when query and passage share words. Scanned pages need OCR before import.

Run `python search.py` for the original two-dimensional L2 distance demo or `python test_search.py` for a check that skips PostgreSQL.

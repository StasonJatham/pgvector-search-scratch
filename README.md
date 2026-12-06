# Vector search scratchpad

I’m trying out pgvector’s L2 distance operator with a few two-dimensional vectors before wiring in embeddings.

Install with `python -m pip install -r requirements.txt`, set `DATABASE_URL` in `.env` to point at a PostgreSQL database with the `vector` extension enabled. Run `python search.py` to print the two nearest items.

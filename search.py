import argparse
from collections import Counter
import hashlib
from io import BytesIO
import math
import os
from pathlib import Path
import re

import psycopg
from dotenv import load_dotenv
from pypdf import PdfReader

DIMENSIONS = 512
WORDS_PER_CHUNK = 180
TOKEN = re.compile(r"[^\W_]+", re.UNICODE)


def vector(text):
    counts = Counter(TOKEN.findall(text.casefold()))
    if not counts:
        raise ValueError("Provide some searchable words.")
    coordinates = [0.0] * DIMENSIONS
    for word, count in counts.items():
        digest = hashlib.blake2b(word.encode(), digest_size=8).digest()
        coordinates[int.from_bytes(digest, "big") % DIMENSIONS] += 1 + math.log(count)
    return "[" + ",".join(map(str, coordinates)) + "]"


def pdf_chunks(pdf):
    for page_number, page in enumerate(PdfReader(BytesIO(pdf)).pages, start=1):
        words = (page.extract_text() or "").replace("\x00", "").split()
        for start in range(0, len(words), WORDS_PER_CHUNK):
            passage = " ".join(words[start : start + WORDS_PER_CHUNK])
            if TOKEN.search(passage):
                yield page_number, start // WORDS_PER_CHUNK + 1, passage


def ingest(conn, path, pdf, chunks):
    conn.execute(
        f"""
        CREATE TABLE IF NOT EXISTS pdf_passages (
            document_hash text NOT NULL,
            filename text NOT NULL,
            page_number integer NOT NULL,
            passage_number integer NOT NULL,
            passage text NOT NULL,
            embedding vector({DIMENSIONS}) NOT NULL,
            PRIMARY KEY (document_hash, page_number, passage_number)
        )
        """
    )
    document_hash = hashlib.sha256(pdf).hexdigest()
    with conn.cursor() as cursor:
        cursor.executemany(
            """
            INSERT INTO pdf_passages VALUES (%s, %s, %s, %s, %s, %s::vector)
            ON CONFLICT (document_hash, page_number, passage_number) DO NOTHING
            """,
            (
                (document_hash, path.name, page, number, passage, vector(passage))
                for page, number, passage in chunks
            ),
        )
        print(f"{path.name}: added {cursor.rowcount} of {len(chunks)} passages")


def search(conn, embedding, limit):
    rows = conn.execute(
        """
        SELECT filename, page_number, passage, embedding <=> %s::vector AS distance
        FROM pdf_passages
        ORDER BY distance, document_hash, page_number, passage_number
        LIMIT %s
        """,
        (embedding, limit),
    ).fetchall()
    for filename, page, passage, distance in rows:
        snippet = passage[:200] + ("..." if len(passage) > 200 else "")
        print(f"{filename}, page {page} (distance {distance:.3f})\n  {snippet}")
    if not rows:
        print("No passages found.")


def demo(conn):
    for label, distance in conn.execute(
        """
        SELECT label, embedding <-> %s::vector AS distance
        FROM (VALUES
            ('basil', '[0.9,0.2]'::vector),
            ('mint', '[0.7,0.4]'::vector),
            ('lemon', '[0.1,0.9]'::vector)
        ) AS samples(label, embedding)
        ORDER BY distance
        LIMIT 2
        """,
        ("[0.8,0.3]",),
    ):
        print(f"{label}: {distance:.3f}")


def main():
    parser = argparse.ArgumentParser(description="Index and search PDF passages with pgvector.")
    commands = parser.add_subparsers(dest="command")
    commands.add_parser("ingest", help="add the text from a PDF").add_argument("pdf", type=Path)
    query = commands.add_parser("search", help="look up passages by cosine distance")
    query.add_argument("query")
    query.add_argument("--limit", default=3, type=int)
    args = parser.parse_args()
    if args.command == "ingest":
        pdf = args.pdf.read_bytes()
        chunks = list(pdf_chunks(pdf))
        if not chunks:
            parser.error("PDF contains no searchable text.")
    if args.command == "search":
        if args.limit < 1:
            parser.error("--limit must be positive.")
        try:
            embedding = vector(args.query)
        except ValueError as error:
            parser.error(str(error))

    load_dotenv()
    with psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=10) as conn:
        if args.command == "ingest":
            ingest(conn, args.pdf, pdf, chunks)
        elif args.command == "search":
            search(conn, embedding, args.limit)
        else:
            demo(conn)


if __name__ == "__main__":
    main()

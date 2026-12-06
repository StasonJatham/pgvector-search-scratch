import os

import psycopg
from dotenv import load_dotenv

load_dotenv()

with psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=10) as conn:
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

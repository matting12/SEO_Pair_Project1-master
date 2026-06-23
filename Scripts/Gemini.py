import os
from pathlib import Path
from google import genai
from google.genai import types
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")
my_api_key = os.getenv('GEMINI_API_KEY')

genai.api_key = my_api_key

import requests
import pandas as pd
import sqlalchemy as db

# 1. Point SQLAlchemy at the same .db file you already created.
# If this script lives in a different folder, give an absolute or ../relative path.
def Call_Gemini():
    while True:
        db_path = Path(__file__).resolve().parent.parent / "DB_Conn" / "SumVids.db"
        engine = db.create_engine(f"sqlite:///{db_path}", future=True)
        # 2. Pull the table into a DataFrame in one shot
        row = None
        with engine.connect() as conn:
            # ① show the menu
            
            # df = pd.read_sql('SELECT id, "snippet.title" AS title FROM summeries;', conn)
            # print(df.to_string(index=False))

            # ② ask the user until we get a hit or they quit
            while True:
                video_title_id = input("Title ID (or 'quit'): ").strip()
                if video_title_id.lower() == "quit":
                    row = video_title_id.lower()
                    break

                row = conn.execute(
                    db.text('SELECT "snippet.title", "snippet.description" FROM summaries WHERE id = :id'),
                    {"id": video_title_id}
                ).fetchone()
                
                if row:             
                    title = row[0]           # <- single string, not DataFrame
                    description = row[1]
                    break
                print("No video with that ID. Try again.")

            if row and row != "quit":
                # --- DEMO MODE: skips the real API call and prints a mock summary ---
                print(f"\n[AI Summary - Demo Mode]\n")
                print(
                    f'"{title}" is a trending video on YouTube. '
                    f"In a nutshell: {description[:200].rstrip()}... "
                    f"Worth a watch if the topic interests you."
                )
            else:
                print("AI summerization stopped")
                break



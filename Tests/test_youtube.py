import sys
import unittest
from pathlib import Path
from unittest.mock import patch, MagicMock, ANY
import sqlalchemy as db

# ── Path setup ────────────────────────────────────────────────────────────────
# Python needs to know where our source modules live.
# We resolve the project root from this file's location and add both
# source folders so `from Youtube import ...` and `from DB import ...` work.
project_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(project_root / "Scripts"))
sys.path.insert(0, str(project_root / "DB_Conn"))

# Import the two functions we'll be testing
from Youtube import fetch_trending_videos
from DB import Grab_Titles


# ─────────────────────────────────────────────────────────────────────────────
# UNIT TEST
# A unit test checks one function in complete isolation.
# Every external dependency (network calls, keyboard input) is replaced with
# a controlled fake so the test never touches the real world.
# ─────────────────────────────────────────────────────────────────────────────
class TestFetchTrendingVideos(unittest.TestCase):

    # @patch swaps out a real object with a MagicMock for the duration of the test.
    # Decorators stack bottom-up, so the bottom decorator's mock is the first
    # argument after `self`, the next one is second, and so on.
    @patch("Youtube.build")       # replaces the YouTube API client factory
    @patch("builtins.input")      # replaces keyboard input so we don't wait on a human
    def test_returns_items_from_api(self, mock_input, mock_build):

        # Simulate the user typing "5" on the first prompt, then "US" on the second
        mock_input.side_effect = ["5", "US"]

        # Build a minimal fake API response — just enough for the function to return
        fake_items = [{"id": "vid1", "snippet": {"title": "Test Video"}}]

        # Wire the mock so build(…).videos().list().execute() returns our fake data
        mock_youtube = MagicMock()
        mock_youtube.videos().list().execute.return_value = {"items": fake_items}
        mock_build.return_value = mock_youtube

        # Call the real function — it uses our mocks instead of hitting the network
        result = fetch_trending_videos()

        # The function should return the items list exactly as the API gave them
        self.assertEqual(result, fake_items)

        # The API client should have been constructed with the right service and version
        # ANY is used for the API key since its value isn't what this test is about
        mock_build.assert_called_once_with("youtube", "v3", developerKey=ANY)


# ─────────────────────────────────────────────────────────────────────────────
# INTEGRATION TEST
# An integration test checks that multiple components work together correctly.
# Here we mock only the external API call (YouTube), but let the real
# pandas + SQLAlchemy pipeline run against a lightweight in-memory database.
# ─────────────────────────────────────────────────────────────────────────────
class TestGrabTitles(unittest.TestCase):

    # Patch the YouTube fetch so we don't hit the real API
    # Patch create_engine so all DB writes go to RAM instead of a file on disk
    @patch("DB.db.create_engine")
    @patch("DB.fetch_trending_videos")
    def test_data_is_written_to_db(self, mock_fetch, mock_create_engine):

        # A fake video item with all the columns that Grab_Titles expects to find
        mock_fetch.return_value = [{
            "id": "abc123",
            "snippet": {
                "title":        "Sample Video",
                "publishedAt":  "2025-01-01T00:00:00Z",
                "channelTitle": "Test Channel",
                "description":  "A test video description",
            },
            "contentDetails": {"duration": "PT5M", "caption": "true"},
            "statistics":     {"viewCount": "1000", "likeCount": "50"},
        }]

        # sqlite:///:memory: creates a real SQLite database that lives only in RAM.
        # This means every test run starts with a clean slate and leaves no files behind.
        in_memory_engine = db.create_engine("sqlite:///:memory:")
        mock_create_engine.return_value = in_memory_engine

        # Run the full Grab_Titles pipeline:
        #   fetch → pd.json_normalize → select columns → write to DB → print summary
        Grab_Titles()

        # Query the in-memory DB to confirm our video was actually persisted
        with in_memory_engine.connect() as conn:
            rows = conn.execute(db.text('SELECT id FROM summaries')).fetchall()

        # There should be exactly one row, matching the ID we provided above
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][0], "abc123")


if __name__ == "__main__":
    unittest.main()

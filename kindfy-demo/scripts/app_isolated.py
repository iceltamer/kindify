"""Import the untouched Kindify app, but keep demo runs out of the user's own Run History."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
DEMO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DEMO.parent))
from kindify import history
history.HistoryStore.__init__.__defaults__ = (DEMO / "assets" / "recording" / "demo_history.sqlite3",)
import app  # noqa: E402
if __name__ == "__main__":
    import gradio as gr
    import httpx
    from gradio import networking
    # Gradio's own check allows 3 s; a busy laptop can need longer on the first page render.
    networking.url_ok = lambda url: httpx.head(url, timeout=30).status_code == 200
    app.get_predictor()          # warm the model so the recording shows real, not cold-start, latency
    app.demo.queue().launch(server_name="127.0.0.1", server_port=7861, css=app.CSS,
                            theme=gr.themes.Soft(primary_hue="purple", secondary_hue="violet"))

"""Run via quiet.py. Exercise six actions without delivering FocusOut first."""
import json
from concurrent.futures import Future
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

from studio import Studio


def pitch(doc):
    return doc["objects"][0]["params"]["pitch"]


def check(app, root):
    qa = Path("workstreams/05-windows/qa/QA")
    original = json.loads((qa / "ridge.json").read_text(encoding="utf8"))
    old = next(qa.glob("ridge-*/export"))
    errors = []
    app.report_callback_exception = lambda *args: errors.append(args)

    for action in ("export", "ctrl-e", "ctrl-s", "preview", "select", "close"):
        for valid in (False, True):
            app.saved = original
            app.update_doc(original, 0)
            app.cache = old
            app.path = root / (action + ".json")
            entry = app.entries["pitch"]
            entry.focus_force()
            app.update()
            entry.delete(0, "end")
            entry.insert(0, "0.62" if valid else "99")
            assert app.focus_get() == entry and app.pending() and pitch(app.doc) == 0.45
            rendered = []

            def submit(fn, doc, folder):
                # Stand in for the CLI. Mark the exact submitted value in the
                # copied folder so a stale-cache export cannot pass the test.
                rendered.append(pitch(doc))
                folder.mkdir()
                (folder / "pitch").write_text(str(pitch(doc)))
                (folder / "audit.json").write_bytes((old / "audit.json").read_bytes())
                result = Future()
                result.set_result(([("#123456", [(0, 0), (1, 1)])], (25, 25)))
                return result

            out = root / action
            out.mkdir(exist_ok=True)
            with (patch.object(app.pool, "submit", side_effect=submit),
                  patch("studio.filedialog.askdirectory", return_value=str(out)) as choose,
                  patch.object(app, "ask_save", return_value="儲存") as ask,
                  patch.object(app, "destroy") as destroy):
                if action == "export":
                    app.buttons["匯出 DST"].invoke()
                elif action.startswith("ctrl-"):
                    entry.event_generate("<Control-" + action[-1] + ">")
                elif action == "preview":
                    app.buttons["重算預覽"].invoke()
                elif action == "select":
                    app.rows.selection_set("1")
                else:
                    app.close()
                app.update()
                assert not errors, errors
                assert pitch(app.doc) == (0.62 if valid else 0.45), action
                assert app.index == int(valid and action == "select")
                assert ask.called == destroy.called == (valid and action == "close")
                assert app.path.exists() == (valid and action in ("ctrl-s", "close"))
                if app.path.exists():
                    assert pitch(json.loads(app.path.read_text(encoding="utf8"))) == 0.62
                export = valid and action in ("export", "ctrl-e")
                assert choose.called == export
                assert rendered == ([0.62] if export or (valid and action == "preview") else [])
                folders = list(out.glob("Studio-*"))
                assert len(folders) == int(export)
                if export:
                    assert (folders[0] / "pitch").read_text() == "0.62"
                if not valid:
                    assert "介於" in app.errors["pitch"]["text"] and app.pending()
        print("PASS", action, "valid and invalid")


if __name__ == "__main__":
    root = Path("output") / ("pending-" + uuid4().hex)
    root.mkdir(parents=True)
    with patch("studio.tempfile.TemporaryDirectory") as tmp:
        tmp.return_value.name = str(root)
        app = Studio()
    try:
        check(app, root)
    finally:
        app.pool.shutdown()
        app.destroy()

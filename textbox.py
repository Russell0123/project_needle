"""所有輸入框共用的復原規則：Ctrl+Z、Ctrl+Y、Ctrl+Shift+Z 只動這一格的字。

綁在輸入框的種類上，所以主畫面和每個小視窗裡的輸入框都自動適用，以後新增的也是。
"""

KINDS = "Entry", "Spinbox", "Text", "TEntry", "TSpinbox", "TCombobox"
KEYS = {"<Control-z>": True, "<Control-y>": False, "<Control-Shift-Z>": False}


def install(app):
    def enter(event):
        event.widget.before, event.widget.after = read(event.widget), None

    def step(event, back):
        box = event.widget
        key = next((k for k, entry in app.entries.items() if entry is box), None)
        if key and not app.draft:
            app.step_field(key, back)
        else:
            step_box(app, box, back)
        return "break"  # 不再往外傳，設計和標註都不會跟著退

    for kind in KINDS:
        app.bind_class(kind, "<FocusIn>", enter, add="+")
        for keys, back in KEYS.items():
            app.bind_class(kind, keys, lambda e, back=back: step(e, back))


def read(box):
    return box.get("1.0", "end-1c") if box.winfo_class() == "Text" else box.get()


def step_box(app, box, back):
    now, then = read(box), getattr(box, "before" if back else "after", None)
    if then is None or then == now or str(box["state"]) == "disabled" or box.winfo_class() == "Text":
        app.tell(nothing(app, back, box))
        return
    if back:
        box.after = now
    name = str(box["textvariable"])
    if name:
        box.setvar(name, then)
    elif box.winfo_class() == "TCombobox":
        box.set(then)
    else:
        box.delete(0, "end")
        box.insert(0, then)
    if box.winfo_class() == "TCombobox":
        box.event_generate("<<ComboboxSelected>>")


def nothing(app, back, box=None):
    word = "復原" if back else "重做"
    if box is not None and box.winfo_toplevel() is not app:
        return f"這一格沒有可{word}的字。"
    return f"這一格沒有可{word}的字。要{word}設計，{'先按 Enter' if app.mode else '先點一下畫布'}。"

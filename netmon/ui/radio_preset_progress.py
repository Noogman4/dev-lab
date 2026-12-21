"""Preset manager status and background imports for either Radio window."""

from queue import Empty, SimpleQueue
from threading import Event, Thread
import tkinter as tk
from tkinter import ttk


def configure_radio_progress_style(widget):
    name = "RadioGreen.Horizontal.TProgressbar"
    ttk.Style(widget).configure(
        name,
        background="#2e7d32",
        troughcolor="#d9d9d9",
        bordercolor="#d9d9d9",
        lightcolor="#43a047",
        darkcolor="#1b5e20",
    )
    return name


class PresetProgress:
    def __init__(self, popup, frame, app, count_presets):
        self.popup = popup
        self.app = app
        self.count_presets = count_presets
        self.events = SimpleQueue()
        self.closed = Event()
        self.busy = False
        self.count = None
        self.scan_generation = 0
        self.buttons = ()
        self.count_label = ttk.Label(frame)
        self.count_label.grid(row=7, column=0, sticky="w", pady=(12, 0))
        self.status = ttk.Label(frame, wraplength=460)
        self.status.grid(row=8, column=0, sticky="w", pady=(3, 0))
        self.bar = ttk.Progressbar(
            frame, maximum=100, style=configure_radio_progress_style(frame)
        )
        self.bar.grid(row=9, column=0, sticky="ew", pady=(4, 0))
        self._refresh_count()
        Thread(target=self._scan, args=(self.scan_generation,), daemon=True).start()
        self.timer = popup.after(80, self._poll)
        popup.bind("<Destroy>", self._destroy, add="+")

    def _scan(self, generation):
        try:
            count = self.count_presets()
        except (OSError, ValueError):
            count = "—"
        self.events.put(("count", generation, count))

    def _refresh_count(self):
        app = self.app
        request = vars(app).get("radio_projectm_proc")
        read_state = getattr(request, "preset_state", None)
        loaded = len(read_state()[0]) if read_state is not None else 0
        self.count_label.configure(
            text=app.tr(
                "radio_projectm_preset_counts",
                "Visualizations: {count} in library · {loaded} loaded",
            ).format(count="…" if self.count is None else self.count, loaded=loaded)
        )

    def start(self, operation, confirm_version, finish, *, downloading=False):
        if self.busy:
            return False
        self.busy = True
        self.scan_generation += 1
        generation = self.scan_generation
        self.finish, self.confirm_version = finish, confirm_version
        for button in self.buttons:
            button.state(["disabled"])
        text = (
            self.app.tr(
                "radio_projectm_preset_download_running", "Downloading preset ZIP…"
            )
            if downloading
            else self.app.tr("radio_projectm_preset_checking", "Checking preset files…")
        )
        self.status.configure(text=text)
        self.bar.configure(mode="indeterminate", value=0)
        self.bar.start()

        def confirm(*changes):
            answered = Event()
            answer = []
            self.events.put(("confirm", changes, answered, answer))
            while not answered.wait(0.1):
                if self.closed.is_set():
                    return False
            return bool(answer and answer[0])

        def run():
            try:
                result = operation(
                    confirm_version=confirm,
                    progress=lambda done, total: self.events.put(
                        ("progress", done, total)
                    ),
                )
            except Exception as error:
                self.events.put(("done", None, error))
            else:
                self.events.put(("done", result, None))
            self._scan(generation)

        Thread(target=run, name="projectm-preset-import").start()
        return True

    def _poll(self):
        self.timer = None
        try:
            while not self.closed.is_set():
                event, *args = self.events.get_nowait()
                if event == "count":
                    generation, count = args
                    if generation == self.scan_generation:
                        self.count = count
                elif event == "progress":
                    self._show_progress(*args)
                elif event == "confirm":
                    changes, answered, answer = args
                    try:
                        answer.append(self.confirm_version(*changes))
                    except tk.TclError:
                        pass
                    finally:
                        answered.set()
                elif event == "done":
                    self._finish(*args)
        except Empty:
            pass
        if not self.closed.is_set():
            self._refresh_count()
            self.timer = self.popup.after(150, self._poll)

    def _show_progress(self, done, total):
        self.bar.stop()
        self.bar.configure(mode="determinate", value=min(99, 100 * done / total))
        self.status.configure(
            text=self.app.tr(
                "radio_projectm_preset_copying", "Importing files: {done} / {total}"
            ).format(done=done, total=total)
        )

    def _finish(self, result, error):
        self.bar.stop()
        status = result.get("status") if result else None
        self.bar.configure(mode="determinate", value=100 if status == "imported" else 0)
        message = self.finish(result, error)
        if self.closed.is_set():
            return
        self.status.configure(text=message)
        self.busy = False
        for button in self.buttons:
            button.state(["!disabled"])

    def _destroy(self, event):
        if event.widget is self.popup:
            self.closed.set()
            if self.timer is not None:
                self.popup.after_cancel(self.timer)

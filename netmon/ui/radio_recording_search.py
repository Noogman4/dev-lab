"""Search controls for the existing radio recordings list."""

import os
from queue import Empty, SimpleQueue
from threading import Event, Thread
import time
import tkinter as tk
from tkinter import ttk

from netmon.core import radio_recording_catalog


class RecordingSearch(ttk.Frame):
    def __init__(self, parent, tr, extensions, on_change):
        super().__init__(parent)
        self.tr = tr
        self.extensions = extensions
        self.on_change = on_change
        self.root = ""
        self.records = ()
        self.rows = None
        self.status = ""
        self.incomplete = False
        self.sources = []
        self.worker = None
        self.requested = False
        self.debounce = None
        self.poll_id = None
        self.closed = Event()
        self.results = SimpleQueue()
        self.query = tk.StringVar(self)
        self.columnconfigure(1, weight=1)

        ttk.Label(self, text=tr("radio_recording_search", "Search")).grid(
            row=0, column=0, sticky="w", padx=(0, 6)
        )
        self.entry = ttk.Entry(self, textvariable=self.query, width=15)
        self.entry.grid(row=0, column=1, sticky="ew")
        self.entry.bind("<Escape>", self.reset)
        self.entry.bind("<Return>", self.apply)
        self.source = ttk.Combobox(self, state="readonly", width=19)
        self.source.grid(row=0, column=2, padx=(6, 0), sticky="ew")
        self._set_sources()
        self.period = ttk.Combobox(
            self,
            state="readonly",
            width=14,
            values=(
                tr("radio_recording_all_dates", "All dates"),
                tr("radio_recording_last_7_days", "Last 7 days"),
                tr("radio_recording_last_30_days", "Last 30 days"),
                tr("radio_recording_last_365_days", "Last 365 days"),
            ),
        )
        self.period.grid(row=0, column=3, padx=(6, 0), sticky="ew")
        self.period.current(0)
        ttk.Button(
            self, text=tr("radio_recording_refresh", "Refresh"), command=self.refresh
        ).grid(row=0, column=4, padx=(6, 0))
        self.source.bind("<<ComboboxSelected>>", self.apply)
        self.period.bind("<<ComboboxSelected>>", self.apply)
        self.query.trace_add("write", self._schedule_apply)
        self.bind("<Destroy>", self._stop)

    def _stop(self, _event):
        self.closed.set()
        for callback in (self.poll_id, self.debounce):
            if callback is not None:
                self.after_cancel(callback)

    def _schedule_apply(self, *_):
        if self.debounce is not None:
            self.after_cancel(self.debounce)
        self.debounce = self.after(120, self.apply)

    def reset(self, _event=None):
        self.query.set("")
        self.source.current(0)
        self.period.current(0)
        self.apply()
        return "break"

    def _set_sources(self, selected=None):
        self.sources = sorted(
            {item.source for item in self.records if item.source}, key=str.casefold
        )
        self.source.configure(
            values=(
                self.tr("radio_recording_all_sources", "Station / folder"),
                *self.sources,
            )
        )
        self.source.current(
            1 + self.sources.index(selected) if selected in self.sources else 0
        )

    def set_root(self, root):
        root = os.path.abspath(root)
        if self.root != root:
            self.root = root
            self.records = ()
            self.incomplete = False
            self.reset()
            self._set_sources()
            self.refresh()

    def refresh(self):
        if not self.root or self.closed.is_set():
            return
        self.requested = True
        if self.worker is None:
            self._start()
        self.apply()

    def _start(self):
        root = self.root
        self.requested = False
        results, extensions, closed = self.results, self.extensions, self.closed

        def scan():
            try:
                records, incomplete = radio_recording_catalog.scan(
                    root, extensions, closed
                )
            except (OSError, ValueError):
                records, incomplete = (), True
            results.put((root, records, incomplete))

        self.worker = Thread(target=scan, daemon=True)
        self.worker.start()
        self.poll_id = self.after(50, self._poll)

    def _poll(self):
        self.poll_id = None
        try:
            root, records, incomplete = self.results.get_nowait()
        except Empty:
            self.poll_id = self.after(50, self._poll)
            return
        self.worker = None
        if root == self.root:
            selected = self.source.get() if self.source.current() > 0 else None
            self.records, self.incomplete = records, incomplete
            self._set_sources(selected)
        if self.requested:
            self._start()
        self.apply(reload_folder=True)

    def apply(self, _event=None, *, reload_folder=False):
        if self.debounce is not None:
            self.after_cancel(self.debounce)
            self.debounce = None
        query = self.query.get().strip()
        source = self.source.get() if self.source.current() > 0 else None
        period = self.period.current()
        self.rows = None
        if query or source is not None or period > 0:
            since = (
                time.time() - (0, 7, 30, 365)[period] * 86400 if period > 0 else None
            )
            matches = radio_recording_catalog.search(
                self.records, query, source=source, since=since
            )
            self.rows = {
                item.path: (
                    f"{title}  ·  {item.relative_path}" if title else item.relative_path
                )
                for item, title in matches
            }
        count = len(self.records) if self.rows is None else len(self.rows)
        if self.worker is not None:
            self.status = self.tr("radio_recording_indexing", "Indexing recordings …")
        elif self.incomplete:
            self.status = self.tr(
                "radio_recording_index_partial",
                "Some folders could not be read · {count} found",
            ).format(count=count)
        elif self.rows is None:
            self.status = self.tr(
                "radio_recording_indexed", "{count} recordings indexed"
            ).format(count=count)
        else:
            self.status = self.tr(
                "radio_recording_matches", "{count} recordings found"
            ).format(count=count)
        if self.root:
            self.on_change(reload_folder)
        return "break"

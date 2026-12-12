"""Cleanup Assistant view for leftover dpkg configuration."""

import json
import subprocess
import threading
import tkinter as tk
from dataclasses import asdict
from pathlib import Path
from queue import Empty, SimpleQueue
from tkinter import messagebox, simpledialog, ttk

try:
    from netmon.core import package_residue
    from netmon.core.trusted_sudo import sudo_environment, trusted_sudo_path
except ModuleNotFoundError:
    from core import package_residue
    from core.trusted_sudo import sudo_environment, trusted_sudo_path


class PackageResidueTab(ttk.Frame):
    def __init__(self, assistant):
        super().__init__(assistant.subtabs, padding=10)
        self.assistant = assistant
        self.app = assistant.app
        self.items = {}
        self.checked = set()
        self.busy = False
        self.loaded = False
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        header = ttk.Frame(self)
        header.grid(row=0, column=0, sticky="ew", pady=(0, 6))
        header.columnconfigure(0, weight=1)
        self.status = tk.StringVar(
            value=self.app.tr("residue_idle", "Ready to check package remnants.")
        )
        ttk.Label(header, textvariable=self.status).grid(row=0, column=0, sticky="w")
        self.refresh_button = ttk.Button(
            header,
            text=self.app.tr("residue_check", "Check again"),
            command=self.refresh,
        )
        self.refresh_button.grid(row=0, column=1, sticky="e")

        table_frame = ttk.Frame(self)
        table_frame.grid(row=1, column=0, sticky="nsew")
        table_frame.columnconfigure(0, weight=1)
        table_frame.rowconfigure(0, weight=1)
        columns = (
            ("choose", "residue_select", "Select", 65, False),
            ("package", "residue_package", "Package", 240, True),
            ("version", "residue_version", "Version", 165, False),
            ("assessment", "residue_assessment", "Assessment", 245, True),
        )
        self.table = ttk.Treeview(
            table_frame,
            columns=tuple(column[0] for column in columns),
            show="headings",
            selectmode="browse",
            height=12,
        )
        for column, key, label, width, stretch in columns:
            self.table.heading(column, text=self.app.tr(key, label))
            self.table.column(column, width=width, stretch=stretch)
        scroll = ttk.Scrollbar(table_frame, command=self.table.yview)
        self.table.configure(yscrollcommand=scroll.set)
        self.table.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")
        self.table.bind("<Button-1>", self._choose_clicked)
        self.table.bind("<space>", self._choose_focused)
        self.table.bind("<<TreeviewSelect>>", self._show_details)

        detail_frame = ttk.Frame(self)
        detail_frame.grid(row=2, column=0, sticky="ew", pady=(6, 0))
        detail_frame.columnconfigure(0, weight=1)
        self.details = tk.Text(detail_frame, wrap="word", height=5, state="disabled")
        detail_scroll = ttk.Scrollbar(detail_frame, command=self.details.yview)
        self.details.configure(yscrollcommand=detail_scroll.set)
        self.details.grid(row=0, column=0, sticky="ew")
        detail_scroll.grid(row=0, column=1, sticky="ns")

        actions = ttk.Frame(self)
        actions.grid(row=3, column=0, sticky="ew", pady=(6, 0))
        self.recommend_button = ttk.Button(
            actions,
            text=self.app.tr("residue_select_recommended", "Select recommended"),
            command=self._select_recommended,
        )
        self.recommend_button.pack(side="left", padx=(0, 6))
        self.preview_button = ttk.Button(
            actions,
            text=self.app.tr("residue_preview", "Preview cleanup"),
            command=self._preview,
        )
        self.preview_button.pack(side="left")
        self.chad_button = ttk.Button(
            actions,
            text=self.app.tr("residue_analyze_with_chad", "Analyze with Chad"),
            command=self._analyze_with_chad,
        )
        self.chad_button.pack(side="right", padx=(6, 0))
        self._update_buttons()

    def open(self):
        if not self.loaded and not self.busy:
            self.refresh()

    def refresh(self):
        if self.busy:
            return
        self.status.set(self.app.tr("residue_checking", "Checking package remnants…"))
        self._run_task(package_residue.scan, self._show_scan)

    def _run_task(self, task, finished, *, keep_running=False):
        self.busy = True
        self._update_buttons()
        responses = SimpleQueue()

        def work():
            try:
                responses.put((task(), None))
            except Exception as exc:
                responses.put((None, exc))

        def poll():
            try:
                result, error = responses.get_nowait()
            except Empty:
                self.after(80, poll)
                return
            self.busy = False
            self._update_buttons()
            finished(result, error)

        threading.Thread(target=work, daemon=not keep_running).start()
        self.after(80, poll)

    def _show_scan(self, items, error):
        self.checked.clear()
        self.items = {item.package: item for item in (items or [])}
        self.table.delete(*self.table.get_children())
        self._set_details("")
        if error is not None:
            self.loaded = False
            self.status.set(
                self.app.tr("residue_check_failed", "Package check failed.")
            )
            self._set_details(str(error))
        else:
            self.loaded = True
            for item in items:
                self.table.insert(
                    "", "end", iid=item.package, values=self._row_values(item)
                )
            self._update_count()
        self._update_buttons()

    def _row_values(self, item):
        checkbox = "☑" if item.package in self.checked else "☐"
        if item.group == "running_kernel":
            checkbox = "–"
        return checkbox, item.package, item.version, self._assessment(item)

    def _assessment(self, item):
        key, fallback = {
            "old_kernel": ("residue_old_kernel", "Removed kernel · recommended"),
            "installed_kernel": (
                "residue_installed_kernel",
                "Installed kernel · review",
            ),
            "running_kernel": ("residue_running_kernel", "Running kernel · protected"),
            "configuration": ("residue_review", "Old configuration · review"),
        }[item.group]
        return self.app.tr(key, fallback)

    def _set_details(self, text):
        self.details.configure(state="normal")
        self.details.delete("1.0", "end")
        self.details.insert("1.0", text)
        self.details.configure(state="disabled")

    def _show_details(self, _event=None):
        item = self.items.get(self.table.focus())
        if item is None:
            return
        try:
            paths = package_residue.configuration_files(item.package)
        except Exception as exc:
            self._set_details(f"{item.package} · {self._assessment(item)}\n{exc}")
            return
        text = f"{item.package} · {self._assessment(item)}"
        if paths:
            text += (
                "\n"
                + self.app.tr("residue_files", "Registered configuration files")
                + "\n"
            )
            text += "\n".join(paths)
        else:
            text += "\n" + self.app.tr(
                "residue_no_files", "The package lists no configuration files."
            )
        self._set_details(text)

    def _choose_clicked(self, event):
        if self.table.identify_column(event.x) != "#1":
            return
        package = self.table.identify_row(event.y)
        if package in self.items:
            self.table.focus(package)
            self.table.selection_set(package)
            self._toggle(package)
            return "break"

    def _choose_focused(self, _event):
        self._toggle(self.table.focus())
        return "break"

    def _toggle(self, package):
        item = self.items.get(package)
        if self.busy or item is None or item.group == "running_kernel":
            return
        self.checked.symmetric_difference_update({package})
        self.table.item(package, values=self._row_values(item))
        self._update_count()
        self._update_buttons()

    def _select_recommended(self):
        self.checked.update(
            item.package for item in self.items.values() if item.group == "old_kernel"
        )
        for item in self.items.values():
            self.table.item(item.package, values=self._row_values(item))
        self._update_count()
        self._update_buttons()

    def _update_count(self):
        self.status.set(
            self.app.tr(
                "residue_count", "{count} remnants · {selected} selected"
            ).format(count=len(self.items), selected=len(self.checked))
        )

    def _update_buttons(self):
        recommended = any(item.group == "old_kernel" for item in self.items.values())
        for button, enabled in (
            (self.refresh_button, True),
            (self.recommend_button, recommended),
            (self.preview_button, bool(self.checked)),
            (self.chad_button, bool(self.checked)),
        ):
            button.configure(
                state="normal" if enabled and not self.busy else "disabled"
            )

    def _analyze_with_chad(self):
        if self.busy or not self.checked:
            return
        selection = [self.items[name] for name in sorted(self.checked)]
        rows = [
            f"- {item.package} · {item.version} · {self._assessment(item)}"
            for item in selection
        ]
        self.app.prepare_chad_analysis(
            self.app.tr("residue_tab_title", "Package remnants"),
            "\n".join(rows),
        )

    def _preview(self):
        selection = tuple(self.items[name] for name in sorted(self.checked))
        if self.busy or not selection:
            return
        self.status.set(self.app.tr("residue_preparing", "Preparing APT preview…"))
        self._run_task(
            lambda: package_residue.preview(selection),
            lambda _result, error: self._confirm(selection, error),
        )

    def _confirm(self, selection, error):
        self._update_count()
        title = self.app.tr("residue_preview", "Preview cleanup")
        if error is not None:
            messagebox.showwarning(title, str(error), parent=self)
            return
        preview = ResiduePreview(self, selection, title)
        if not preview.result:
            return
        if not Path(package_residue.HELPER).is_file():
            messagebox.showwarning(
                title,
                self.app.tr(
                    "residue_helper_missing",
                    "Install this NetMon build to use the protected package helper.",
                ),
                parent=self,
            )
            return
        reason = self.app.tr("residue_purge", "Permanently remove package remnants")
        if not self.app.ensure_sudo_session(reason):
            return
        self.status.set(
            self.app.tr("residue_cleaning", "Cleaning the selected package remnants…")
        )
        self.assistant._append_protocol(
            self.app.tr("residue_selected_log", "Selected remnants: {packages}").format(
                packages=", ".join(item.package for item in selection)
            )
        )
        self._run_task(
            lambda: self._purge(selection), self._after_purge, keep_running=True
        )

    def _purge(self, selection):
        return subprocess.run(
            [
                trusted_sudo_path(),
                "-n",
                "--",
                "/usr/bin/python3",
                "-I",
                "-B",
                "-c",
                package_residue.BOOTSTRAP,
            ],
            input=json.dumps([asdict(item) for item in selection]),
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            env=sudo_environment(),
            check=False,
        )

    def _after_purge(self, completed, error):
        if error is None and completed.returncode == 0:
            message = self.app.tr("residue_done", "Selected remnants cleaned.")
            self.assistant._record_cleanup_history("package_residue", message)
            self.assistant._append_protocol(message)
        else:
            heading = self.app.tr("residue_failed", "Cleanup could not be completed.")
            details = str(error or completed.stderr.strip() or completed.stdout.strip())
            self.assistant._append_protocol(f"{heading}\n{details}")
            messagebox.showwarning(heading, details[-2500:] or heading, parent=self)
        self.refresh()
        try:
            from netmon.features.security_audit_controller import (
                refresh_package_residue_baseline,
            )
        except ModuleNotFoundError:
            from features.security_audit_controller import (
                refresh_package_residue_baseline,
            )
        refresh_package_residue_baseline(self.app)


class ResiduePreview(simpledialog.Dialog):
    def __init__(self, parent, selection, title):
        self.app = parent.app
        self.selection = selection
        super().__init__(parent, title)

    def body(self, master):
        master.columnconfigure(0, weight=1)
        message = self.app.tr(
            "residue_confirm_intro",
            "APT confirmed only the selected remnants. Cleanup removes system configuration permanently and may run package scripts.",
        )
        ttk.Label(master, text=message, wraplength=500, justify="left").grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 8)
        )
        packages = tk.Text(master, width=68, height=10, wrap="none")
        packages.insert(
            "1.0",
            "\n".join(f"{item.package}  {item.version}" for item in self.selection),
        )
        packages.configure(state="disabled")
        packages.grid(row=1, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(master, command=packages.yview)
        scrollbar.grid(row=1, column=1, sticky="ns")
        packages.configure(yscrollcommand=scrollbar.set)
        return packages

    def buttonbox(self):
        actions = ttk.Frame(self)
        actions.pack(fill="x", padx=8, pady=8)
        ttk.Button(
            actions, text=self.app.tr("residue_cancel", "Cancel"), command=self.cancel
        ).pack(side="right", padx=(6, 0))
        ttk.Button(
            actions,
            text=self.app.tr("residue_purge", "Permanently remove package remnants"),
            command=self.ok,
        ).pack(side="right")
        self.bind("<Escape>", self.cancel)

    def apply(self):
        self.result = True

"""Start the packaged Tk radio with the animated Linux Command Reader logo."""

from pathlib import Path
import sys
import tkinter as tk
from tkinter import messagebox

from PIL import Image, ImageTk

from netmon import netmon_radio_app, netmon_radio_core

ASSETS = Path(__file__).resolve().with_name("radio-assets")


def show_splash(duration_ms=6000):
    root = None
    try:
        with Image.open(ASSETS / "netmonroots-startup.gif") as image:
            root = tk.Tk()
            root.overrideredirect(True)
            root.configure(background="#05070d")
            size = max(
                1,
                min(
                    430,
                    root.winfo_screenwidth() * 4 // 5,
                    root.winfo_screenheight() * 4 // 5,
                ),
            )
            scale = size / max(image.size)
            width, height = (
                max(1, round(dimension * scale)) for dimension in image.size
            )
            x = (root.winfo_screenwidth() - width) // 2
            y = (root.winfo_screenheight() - height) // 2
            root.geometry(f"{width}x{height}+{x}+{y}")
            label = tk.Label(root, background="#05070d", borderwidth=0)
            label.pack()
            timer = None

            def frame(index):
                nonlocal timer
                image.seek(index)
                pixels = image.convert("RGBA").resize(
                    (width, height), Image.Resampling.LANCZOS
                )
                label.image = ImageTk.PhotoImage(pixels, master=root)
                label.configure(image=label.image)
                delay = max(20, image.info.get("duration") or 100)
                timer = root.after(delay, frame, (index + 1) % image.n_frames)

            def dismiss(_event=None):
                if timer is not None:
                    root.after_cancel(timer)
                root.quit()

            root.bind("<Button-1>", dismiss)
            root.bind("<Escape>", dismiss)
            frame(0)
            deadline = root.after(duration_ms, dismiss)
            root.mainloop()
            root.after_cancel(deadline)
    except (OSError, tk.TclError):
        pass
    finally:
        if root is not None:
            root.destroy()


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    if "--headless-smoke" in args or "--help" in args or "-h" in args:
        return netmon_radio_app.main(args)
    if netmon_radio_core.standalone_radio_is_running():
        netmon_radio_core.request_standalone_radio_show()
        return 0
    if netmon_radio_core.radio_host_is_running("embedded"):
        messagebox.showinfo(
            "NetMon Radio",
            "Das Radio ist in NetMon geöffnet. Löse es dort zuerst, um das Radio separat zu nutzen.",
        )
        return 0
    show_splash()
    return netmon_radio_app.main(args)


if __name__ == "__main__":
    raise SystemExit(main())

import sys

# ---- Windows DPI fix (must run BEFORE creating Tk) ----
if sys.platform.startswith("win"):
    try:
        import ctypes
        # Per-monitor DPI aware (best on Win10/11)
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        try:
            import ctypes
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass

from ui.app import CryptoGUI

if __name__ == "__main__":
    app = CryptoGUI()

    # Optional: force Tk scaling (1.0 often looks crisp; change if too small)
    try:
        app.tk.call("tk", "scaling", 1.0)
    except Exception:
        pass

    app.mainloop()

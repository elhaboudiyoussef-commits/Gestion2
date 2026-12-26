"""Entry point: python main.py"""
import logging
import warnings

logging.getLogger("matplotlib").setLevel(logging.WARNING)
logging.getLogger("matplotlib.category").setLevel(logging.ERROR)
logging.getLogger("PIL").setLevel(logging.WARNING)
warnings.filterwarnings("ignore", category=UserWarning, module="matplotlib")

from database.db import init_db
from services import backup_service
from utils.logger import get_logger, setup_file_logging


def main():
    setup_file_logging()
    log = get_logger("main")
    init_db()
    try:
        backup_service.sauvegarde_auto_si_necessaire()
    except Exception:
        log.exception("Startup backup failed")

    from utils.window import installer_placement_auto
    installer_placement_auto()

    from ui.app import App
    app = App()

    def _on_close():
        try:
            backup_service.sauvegarde_auto_si_necessaire(force=True)
        except Exception:
            log.exception("Closing backup failed")
        finally:
            app.destroy()

        app.protocol("WM_DELETE_WINDOW", _on_close)
        default_report_cb = app.report_callback_exception

    def _report_callback_exception(exc, val, tb):
        if exc is AttributeError and "'NoneType' object has no attribute 'winfo_exists'" in str(val):
            return
        log.error("Tkinter callback error", exc_info=(exc, val, tb))
        default_report_cb(exc, val, tb)

    app.report_callback_exception = _report_callback_exception

    app.mainloop()


if __name__ == "__main__":
    main()

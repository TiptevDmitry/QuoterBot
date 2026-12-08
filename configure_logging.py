import logging


def configure_logging(level: int | str):
    logging.basicConfig(level=level, datefmt="%Y-%m-%d %H:%M:%S",
                        format="[%(asctime)s.%(msecs)03d] %(module)-10s:%(lineno)-4d %(funcName)-25s %(levelname)-7s - %(message)s")

    logging.getLogger("aiogram").setLevel(logging.WARNING)
    logging.getLogger("aiosqlite").setLevel(logging.WARNING)
    logging.getLogger("apscheduler").setLevel(logging.WARNING)

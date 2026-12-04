import logging
from logging.handlers import RotatingFileHandler
import sys

def setup_logging(directory):
    directory.mkdir(parents=True, exist_ok=True)
    handler = RotatingFileHandler(directory / 'tankobon.log', maxBytes=1024*1024, backupCount=3, encoding='utf-8')
    handler.setFormatter(logging.Formatter('%(asctime)s %(levelname)s %(name)s %(message)s'))
    root = logging.getLogger()
    root.addHandler(handler)
    root.setLevel(logging.INFO)
    original = sys.excepthook
    def hook(kind, value, trace):
        logging.getLogger('tankobon').error('Unhandled exception', exc_info=(kind,value,trace))
        original(kind,value,trace)
    sys.excepthook = hook

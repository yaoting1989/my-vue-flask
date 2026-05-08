import os
import gzip
import json
import logging
import logging.handlers
from datetime import datetime
from pathlib import Path

LOG_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'logs')
Path(LOG_DIR).mkdir(exist_ok=True)

class GzipRotator:
    def __call__(self, source, dest):
        with open(source, 'rb') as f_in:
            with gzip.open(dest + '.gz', 'wb') as f_out:
                f_out.writelines(f_in)
        os.remove(source)

    def rotation_filename(self, name):
        return name

class CompressedJsonFormatter(logging.Formatter):
    def format(self, record):
        obj = {
            'time': datetime.fromtimestamp(record.created).strftime('%Y-%m-%d %H:%M:%S.%f')[:-3],
            'level': record.levelname,
            'name': record.name,
            'message': record.getMessage(),
        }
        if hasattr(record, 'req_data') and record.req_data:
            obj['req'] = self._compress(record.req_data)
        if hasattr(record, 'resp_data') and record.resp_data:
            obj['resp'] = self._compress(record.resp_data)
        if hasattr(record, 'ctx') and record.ctx:
            obj['ctx'] = self._compress(record.ctx)
        if record.exc_info and record.exc_info[0]:
            obj['error'] = self.formatException(record.exc_info)
        return json.dumps(obj, ensure_ascii=False)

    def _compress(self, data):
        text = json.dumps(data, ensure_ascii=False, default=str)
        if len(text) > 200:
            compressed = gzip.compress(text.encode())
            return {
                '_compressed': True,
                'original_size': len(text),
                'compressed_size': len(compressed),
                'preview': text[:100] + '...'
            }
        return data

def setup_logging():
    root = logging.getLogger()
    root.setLevel(logging.INFO)

    json_fmt = CompressedJsonFormatter()

    # File handler with daily rotation + gzip
    fh = logging.handlers.TimedRotatingFileHandler(
        os.path.join(LOG_DIR, 'app.log'),
        when='midnight',
        interval=1,
        backupCount=30,
        encoding='utf-8'
    )
    fh.setLevel(logging.INFO)
    fh.setFormatter(json_fmt)
    fh.rotator = GzipRotator()
    root.addHandler(fh)

    # Console handler
    ch = logging.StreamHandler()
    ch.setLevel(logging.DEBUG)
    ch.setFormatter(logging.Formatter(
        '[%(asctime)s] %(levelname)-5s %(name)s: %(message)s',
        datefmt='%H:%M:%S'
    ))
    root.addHandler(ch)

    return logging.getLogger('app')

logger = setup_logging()

def get_logger(name):
    return logging.getLogger(name)

def read_logs(lines=100, level=None):
    log_file = os.path.join(LOG_DIR, 'app.log')
    if not os.path.exists(log_file):
        return []

    result = []
    try:
        raw = open(log_file, 'r', encoding='utf-8').readlines()
        for line in raw[-lines:]:
            line = line.strip()
            if not line:
                continue
            try:
                entry = json.loads(line)
                if level and entry.get('level') != level:
                    continue
                result.append(entry)
            except json.JSONDecodeError:
                result.append({'time': '', 'level': 'RAW', 'message': line[:200]})
    except Exception as e:
        result.append({'time': '', 'level': 'ERROR', 'message': f'读取日志失败: {e}'})
    return result

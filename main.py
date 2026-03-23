from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import unquote_plus
from pathlib import Path
from datetime import datetime
import json
import mimetypes

from jinja2 import Environment, FileSystemLoader

BASE_DIR = Path(__file__).parent
STORAGE_DIR = BASE_DIR / 'storage'
DATA_FILE = STORAGE_DIR / 'data.json'
TEMPLATES_DIR = BASE_DIR / 'templates'

env = Environment(loader=FileSystemLoader(TEMPLATES_DIR))


def ensure_storage() -> None:
    STORAGE_DIR.mkdir(exist_ok=True)
    if not DATA_FILE.exists():
        DATA_FILE.write_text('{}', encoding='utf-8')


def parse_form_data(body: bytes) -> dict[str, str]:
    parsed_data: dict[str, str] = {}
    raw_data = body.decode('utf-8')
    if not raw_data:
        return parsed_data

    for element in raw_data.split('&'):
        if '=' in element:
            key, value = element.split('=', 1)
            parsed_data[unquote_plus(key)] = unquote_plus(value)
    return parsed_data


def load_messages() -> dict:
    ensure_storage()
    try:
        with open(DATA_FILE, 'r', encoding='utf-8') as file:
            return json.load(file)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def save_message(data: dict[str, str]) -> None:
    messages = load_messages()
    messages[str(datetime.now())] = {
        'username': data.get('username', ''),
        'message': data.get('message', ''),
    }
    with open(DATA_FILE, 'w', encoding='utf-8') as file:
        json.dump(messages, file, ensure_ascii=False, indent=2)


class HomeworkHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        routes = {
            '/': 'index.html',
            '/index.html': 'index.html',
            '/message': 'message.html',
            '/message.html': 'message.html',
            '/style.css': 'style.css',
            '/logo.png': 'logo.png',
        }

        if self.path == '/read':
            self.send_read_page()
        elif self.path in routes:
            filename = routes[self.path]
            if filename.endswith('.html'):
                self.send_html_file(filename)
            else:
                self.send_static_file(filename)
        else:
            self.send_html_file('error.html', status=404)

    def do_POST(self) -> None:
        if self.path == '/message':
            content_length = int(self.headers.get('Content-Length', 0))
            body = self.rfile.read(content_length)
            data = parse_form_data(body)
            save_message(data)

            self.send_response(302)
            self.send_header('Location', '/read')
            self.end_headers()
        else:
            self.send_html_file('error.html', status=404)

    def send_html_file(self, filename: str, status: int = 200) -> None:
        file_path = BASE_DIR / filename
        try:
            with open(file_path, 'rb') as file:
                content = file.read()
            self.send_response(status)
            self.send_header('Content-type', 'text/html; charset=utf-8')
            self.end_headers()
            self.wfile.write(content)
        except FileNotFoundError:
            self.send_response(404)
            self.send_header('Content-type', 'text/plain; charset=utf-8')
            self.end_headers()
            self.wfile.write(b'404 Not Found')

    def send_static_file(self, filename: str) -> None:
        file_path = BASE_DIR / filename
        try:
            with open(file_path, 'rb') as file:
                content = file.read()
            mime_type, _ = mimetypes.guess_type(str(file_path))
            self.send_response(200)
            self.send_header('Content-type', mime_type or 'application/octet-stream')
            self.end_headers()
            self.wfile.write(content)
        except FileNotFoundError:
            self.send_html_file('error.html', status=404)

    def send_read_page(self) -> None:
        messages = load_messages()
        template = env.get_template('read.html')
        html = template.render(messages=messages)

        self.send_response(200)
        self.send_header('Content-type', 'text/html; charset=utf-8')
        self.end_headers()
        self.wfile.write(html.encode('utf-8'))


def run() -> None:
    ensure_storage()
    server = HTTPServer(('', 3000), HomeworkHandler)
    print('Server started on http://localhost:3000')
    server.serve_forever()


if __name__ == '__main__':
    run()

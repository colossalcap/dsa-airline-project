import logging

from app import create_app

logging.basicConfig(level=logging.INFO, format="%(message)s")

app = create_app()

if __name__ == '__main__':
    app.run(port=5000)

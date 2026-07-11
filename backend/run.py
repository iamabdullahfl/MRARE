import os
from app import create_app

app = create_app()

if __name__ == '__main__':
    env = os.getenv('FLASK_ENV', 'development')
    if env == 'production':
        from waitress import serve
        serve(app, host='0.0.0.0', port=8000)
    else:
        app.run(debug=True, port=5000)
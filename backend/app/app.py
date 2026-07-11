from flask import Flask, jsonify, request

app=Flask(__name__)
@app.route('/frontend')
def frontend():
    return jsonify({'message': 'Hello from the backend!'})  
"""
ARCHER Memory Microservice  
Runs in separate venv_memory environment
Provides REST API for conversation memory and RAG
"""

from flask import Flask, request, jsonify
from mem0 import Memory
import os

app = Flask(__name__)

# Initialize memory
print("🧠 Initializing memory system...")
memory = Memory()

@app.route('/health', methods=['GET'])
def health():
    """Health check endpoint"""
    return jsonify({'status': 'healthy', 'service': 'memory'})

@app.route('/remember', methods=['POST'])
def remember():
    """
    Store a memory
    POST /remember
    {
        "text": "User prefers coffee with oat milk",
        "user_id": "default",
        "metadata": {"category": "preference"}
    }
    """
    data = request.json
    text = data.get('text', '')
    user_id = data.get('user_id', 'default')
    metadata = data.get('metadata', {})
    
    if not text:
        return jsonify({'error': 'No text provided'}), 400
    
    try:
        result = memory.add(text, user_id=user_id, metadata=metadata)
        return jsonify({'status': 'success', 'memory_id': result.get('id')})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/recall', methods=['POST'])
def recall():
    """
    Search memories
    POST /recall
    {
        "query": "coffee preferences",
        "user_id": "default",
        "limit": 5
    }
    """
    data = request.json
    query = data.get('query', '')
    user_id = data.get('user_id', 'default')
    limit = data.get('limit', 5)
    
    if not query:
        return jsonify({'error': 'No query provided'}), 400
    
    try:
        results = memory.search(query, user_id=user_id, limit=limit)
        return jsonify({'status': 'success', 'memories': results})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/conversation/add', methods=['POST'])
def add_conversation():
    """
    Add a conversation turn
    POST /conversation/add
    {
        "user_message": "What's the weather?",
        "assistant_message": "It's 72°F and sunny",
        "user_id": "default"
    }
    """
    data = request.json
    user_msg = data.get('user_message', '')
    assistant_msg = data.get('assistant_message', '')
    user_id = data.get('user_id', 'default')
    
    if not user_msg or not assistant_msg:
        return jsonify({'error': 'Both messages required'}), 400
    
    try:
        # Store conversation context
        conversation = f"User: {user_msg}\nAssistant: {assistant_msg}"
        result = memory.add(conversation, user_id=user_id, metadata={'type': 'conversation'})
        return jsonify({'status': 'success', 'memory_id': result.get('id')})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/conversation/history', methods=['POST'])
def get_conversation_history():
    """
    Get recent conversation history
    POST /conversation/history
    {
        "user_id": "default",
        "limit": 10
    }
    """
    data = request.json
    user_id = data.get('user_id', 'default')
    limit = data.get('limit', 10)
    
    try:
        results = memory.get_all(user_id=user_id, limit=limit)
        # Filter for conversations
        conversations = [r for r in results if r.get('metadata', {}).get('type') == 'conversation']
        return jsonify({'status': 'success', 'history': conversations})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/clear', methods=['POST'])
def clear_memory():
    """
    Clear all memories for a user
    POST /clear
    {
        "user_id": "default"
    }
    """
    data = request.json
    user_id = data.get('user_id', 'default')
    
    try:
        memory.delete_all(user_id=user_id)
        return jsonify({'status': 'success', 'message': 'Memory cleared'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    print("=" * 60)
    print("ARCHER MEMORY MICROSERVICE")
    print("=" * 60)
    print("Starting Memory service on http://localhost:5002")
    print("Endpoints:")
    print("  GET  /health              - Health check")
    print("  POST /remember            - Store memory")
    print("  POST /recall              - Search memories")
    print("  POST /conversation/add    - Add conversation")
    print("  POST /conversation/history - Get history")
    print("  POST /clear               - Clear memories")
    print("=" * 60)
    
    app.run(host='0.0.0.0', port=5002, debug=False)

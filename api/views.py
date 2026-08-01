from flask import Blueprint, request, jsonify
from mm.ai.analysis import AIEngine  # <-- Use the updated AI engine

ai_bp = Blueprint('ai', __name__, url_prefix='/api')

@ai_bp.route('/analyze', methods=['POST'])
def analyze():
    """
    Expected JSON payload:
    {
        "program_ids": ["SMI", "LAT", "AZU"],  # Optional – if omitted, all programs are used
        "route": "BR-GRU/EUR",               # Optional – filter by route
        "demo": false                         # Optional – forces demo mode
    }
    """
    payload = request.get_json(force=True)
    demo = payload.get("demo", False)
    
    engine = AIEngine(demo=demo)
    
    # Forward route or program_ids from the request
    route = payload.get("route", "")
    program_ids = payload.get("program_ids")
    
    result = engine.ai_analyze(program_ids=program_ids, route=route)
    
    return jsonify(result)
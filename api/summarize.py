from http.server import BaseHTTPRequestHandler
import json
import re


def summarize_notes(text):
    """
    Processes messy bullet notes and extracts:
    - Title
    - Key points
    - Action items
    - Questions
    """
    if not text or not text.strip():
        return {
            "title": "",
            "key_points": [],
            "action_items": [],
            "questions": [],
            "word_count": 0
        }
    
    lines = [line.strip() for line in text.split('\n') if line.strip()]
    
    # Extract questions (lines ending with ?)
    questions = []
    key_points = []
    action_items = []
    
    action_patterns = [
        r'^(?:-|\*|\d+\.)?\s*(?:need to|must|should|will|todo|action|do|implement|create|fix|update|review|follow up|schedule|send|meet)',
        r'^(?:-|\*|\d+\.)?\s*\[(?:action|todo|do)\]',
    ]
    
    action_keywords = ['action', 'todo', 'follow up', 'need to', 'must', 'should', 'will do']
    
    for line in lines:
        if line.endswith('?'):
            clean_question = re.sub(r'^[-*\d+\.]\s*', '', line)
            questions.append(clean_question)
            continue
        
        is_action = False
        line_lower = line.lower()
        for pattern in action_patterns:
            if re.search(pattern, line_lower, re.IGNORECASE):
                is_action = True
                break
        
        if not is_action:
            for keyword in action_keywords:
                if keyword in line_lower:
                    is_action = True
                    break
        
        if is_action:
            clean_action = re.sub(r'^[-*\d+\.]\s*', '', line)
            action_items.append(clean_action)
        else:
            clean_point = re.sub(r'^[-*\d+\.]\s*', '', line)
            if clean_point:
                key_points.append(clean_point)
    
    title = ""
    if lines:
        first_line = re.sub(r'^[-*\d+\.]\s*', '', lines[0])
        # Use first line if it's short, otherwise create from first few words
        if len(first_line) < 60:
            title = first_line
        else:
            title = first_line[:57] + "..."
    
    word_count = len(text.split())
    
    return {
        "title": title,
        "key_points": key_points,
        "action_items": action_items,
        "questions": questions,
        "word_count": word_count
    }


class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        try:
            content_length = int(self.headers.get('Content-Length', 0))
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode('utf-8'))
            
            text = data.get('text', '')
            result = summarize_notes(text)
            
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.send_header('Access-Control-Allow-Methods', 'POST, OPTIONS')
            self.send_header('Access-Control-Allow-Headers', 'Content-Type')
            self.end_headers()
            
            self.wfile.write(json.dumps(result).encode('utf-8'))
            
        except Exception as e:
            self.send_response(500)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps({"error": str(e)}).encode('utf-8'))
    
    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()

